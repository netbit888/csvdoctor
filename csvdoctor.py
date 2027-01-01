#!/usr/bin/env python3
"""csvdoctor - 零依赖 CSV 数据体检 CLI.

用法:
    python csvdoctor.py data.csv
    python csvdoctor.py data.csv --json report.json
    python csvdoctor.py data.csv --fail-on warn
    python csvdoctor.py --demo

退出码: 0 = 通过, 1 = 触发 --fail-on 阈值, 2 = 文件/参数错误
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

VERSION = "0.1.0"
NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
DATE_FORMATS = (
    "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y%m%d",
    "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M",
)
NULLS = {"", "null", "none", "nan", "na", "n/a", "-"}
LEVEL_ORDER = {"INFO": 0, "WARN": 1, "ERROR": 2}


def read_text(path: Path) -> tuple[str, str, bool]:
    """返回 (文本, 编码, 是否有 UTF-8 BOM)."""
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc), enc, bom
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1"), "latin-1", bom


def sniff_delimiter(text: str) -> str:
    sample = text[:65536]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def parse_date(value: str) -> datetime | None:
    v = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(v, fmt)
        except ValueError:
            continue
    return None


def is_null(value: str) -> bool:
    return value.strip().lower() in NULLS


def quantile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * q
    lo, hi = int(pos), min(int(pos) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


class Issue:
    def __init__(self, level: str, code: str, message: str, rows: list[int] | None = None, column: str | None = None):
        self.level = level
        self.code = code
        self.message = message
        self.rows = (rows or [])[:8]
        self.column = column

    def to_dict(self) -> dict:
        d = {"level": self.level, "code": self.code, "message": self.message}
        if self.rows:
            d["rows"] = self.rows
        if self.column:
            d["column"] = self.column
        return d


def analyze(path: Path) -> dict:
    text, encoding, bom = read_text(path)
    delimiter = sniff_delimiter(text)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    all_rows = list(reader)

    issues: list[Issue] = []
    if not all_rows:
        issues.append(Issue("ERROR", "empty_file", "文件为空"))
        return _finish(path, encoding, bom, delimiter, [], 0, issues)

    header = all_rows[0]
    body = all_rows[1:]
    if len(header) == 0 or all(not c.strip() for c in header):
        issues.append(Issue("ERROR", "empty_header", "表头为空"))
        return _finish(path, encoding, bom, delimiter, header, len(body), issues)

    if bom:
        issues.append(Issue("INFO", "utf8_bom", "文件含 UTF-8 BOM，部分工具可能把首列名读成带 BOM 的字符串"))

    # 表头检查
    blank_cols = [i + 1 for i, c in enumerate(header) if not c.strip()]
    if blank_cols:
        issues.append(Issue("ERROR", "blank_header_col", f"{len(blank_cols)} 个空列名（第 {blank_cols[:8]} 列）"))
    dup_names = [name for name, n in Counter(c.strip() for c in header).items() if n > 1 and name]
    if dup_names:
        issues.append(Issue("ERROR", "duplicate_header", f"重复列名：{dup_names[:5]}"))
    padded = [c for c in header if c != c.strip() and c.strip()]
    if padded:
        issues.append(Issue("WARN", "header_whitespace", f"{len(padded)} 个列名含首尾空格，如 {padded[:3]!r}"))

    # 行级检查
    ncols = len(header)
    mismatch_rows, empty_rows, row_hashes = [], [], {}
    duplicate_rows = []
    for idx, row in enumerate(body, start=2):
        if not row or all(is_null(c) for c in row):
            empty_rows.append(idx)
            continue
        if len(row) != ncols:
            mismatch_rows.append(idx)
        key = tuple(c.strip() for c in row)
        if key in row_hashes:
            duplicate_rows.append(idx)
        else:
            row_hashes[key] = idx

    if mismatch_rows:
        issues.append(Issue("ERROR", "column_count_mismatch",
                            f"{len(mismatch_rows)} 行列数与表头({ncols}列)不一致", mismatch_rows))
    if empty_rows:
        issues.append(Issue("WARN", "empty_rows", f"{len(empty_rows)} 个全空行", empty_rows))
    if duplicate_rows:
        issues.append(Issue("WARN", "duplicate_rows", f"{len(duplicate_rows)} 行完全重复", duplicate_rows))

    # 列级检查
    profiles = []
    for ci, col in enumerate(header):
        name = col.strip() or f"<空列{ci + 1}>"
        vals = [r[ci] if ci < len(r) else "" for r in body if r and not all(is_null(c) for c in r)]
        nonempty = [v.strip() for v in vals if not is_null(v)]
        missing = len(vals) - len(nonempty)

        num_vals, num_bad = [], []
        date_vals, date_bad = [], []
        for offset, v in enumerate(vals):
            if is_null(v):
                continue
            lineno = offset + 2
            s = v.strip()
            if NUM_RE.match(s):
                num_vals.append(float(s))
            else:
                num_bad.append(lineno)
            d = parse_date(s)
            if d is not None:
                date_vals.append((lineno, d))
            else:
                date_bad.append(lineno)

        n = len(nonempty)
        if n and not num_bad:
            ctype = "integer" if all(float(s).is_integer() for s in nonempty) else "number"
        elif n and not date_bad:
            ctype = "datetime" if any(":" in s for s in nonempty) else "date"
        elif n and len(num_vals) > len(num_bad) and len(num_vals) >= n * 0.8:
            ctype = "mixed_number"
        else:
            ctype = "text"

        if ctype == "mixed_number":
            issues.append(Issue("WARN", "type_mixed",
                                f"{len(num_bad)} 个非数值混在数值列中", num_bad, name))
        if ctype in ("number", "integer", "mixed_number"):
            neg = [i + 2 for i, v in enumerate(vals) if not is_null(v) and NUM_RE.match(v.strip()) and float(v.strip()) < 0]
            if neg:
                issues.append(Issue("WARN", "negative_value", f"{len(neg)} 个负值", neg, name))
            if len(num_vals) >= 8:
                sv = sorted(num_vals)
                q1, q3 = quantile(sv, 0.25), quantile(sv, 0.75)
                iqr = q3 - q1
                if iqr > 0:
                    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                    out = [i + 2 for i, v in enumerate(vals)
                           if not is_null(v) and NUM_RE.match(v.strip()) and not (lo <= float(v.strip()) <= hi)]
                    if out:
                        issues.append(Issue("INFO", "outliers_iqr", f"{len(out)} 个 IQR 离群值", out, name))
        if ctype in ("date", "datetime"):
            seq = [d for _, d in date_vals]
            drops = [date_vals[i][0] for i in range(1, len(seq)) if seq[i] < seq[i - 1]]
            if drops:
                issues.append(Issue("WARN", "date_not_monotonic", f"时间列非升序，{len(drops)} 处倒退", drops, name))

        pad = sum(1 for v in vals if not is_null(v) and v != v.strip())
        if pad:
            issues.append(Issue("INFO", "cell_whitespace", f"{pad} 个单元格含首尾空格", None, name))
        if missing and missing / max(len(vals), 1) >= 0.3:
            issues.append(Issue("WARN", "high_missing",
                                f"缺失率 {missing / max(len(vals), 1):.0%}（{missing}/{len(vals)}）", None, name))

        profiles.append({
            "column": name, "type": ctype,
            "non_empty": n, "missing": missing,
            "unique": len(set(nonempty)),
        })

    return _finish(path, encoding, bom, delimiter, header, len(body), issues, profiles)


def _finish(path, encoding, bom, delimiter, header, row_count, issues, profiles=None) -> dict:
    counts = Counter(i.level for i in issues)
    score = max(0, 100 - counts["ERROR"] * 10 - counts["WARN"] * 3 - counts["INFO"])
    return {
        "file": str(path), "version": VERSION,
        "encoding": encoding, "bom": bom, "delimiter": delimiter,
        "columns": len(header), "rows": row_count,
        "score": score,
        "counts": {"ERROR": counts["ERROR"], "WARN": counts["WARN"], "INFO": counts["INFO"]},
        "issues": [i.to_dict() for i in issues],
        "profiles": profiles or [],
    }


def render(report: dict) -> str:
    p = Path(report["file"])
    lines = [
        f"csvdoctor {VERSION} · {p.name}",
        "─" * 56,
        f"编码 {report['encoding']}{' (BOM)' if report['bom'] else ''} · 分隔符 {report['delimiter']!r} · "
        f"{report['columns']} 列 · {report['rows']} 行",
        f"健康分 {report['score']}/100 · ERROR {report['counts']['ERROR']} · "
        f"WARN {report['counts']['WARN']} · INFO {report['counts']['INFO']}",
    ]
    if report["issues"]:
        lines.append("")
        for i in report["issues"]:
            rowinfo = f" 行 {i['rows']}" if i.get("rows") else ""
            colinfo = f" [{i['column']}]" if i.get("column") else ""
            lines.append(f"[{i['level']:5}] {i['code']}{colinfo}: {i['message']}{rowinfo}")
    else:
        lines.append("\n未发现问题。")

    if report["profiles"]:
        lines += ["", "列概览", f"  {'列名':<22}{'类型':<13}{'非空':>7}{'缺失':>7}{'唯一':>7}"]
        for c in report["profiles"]:
            lines.append(f"  {c['column'][:20]:<22}{c['type']:<13}{c['non_empty']:>7}{c['missing']:>7}{c['unique']:>7}")
    return "\n".join(lines)


DEMO_CSV = """下单时间,子订单编号,选购商品,商品数量,订单应付金额,优惠总金额,退款金额,达人名称,订单状态
2026-12-28,D001,北欧实木餐椅,1,599.00,50.00,0.00,@甜甜的生活,已完成
2026-12-28,D002,无线降噪耳机,2,798.00,0.00,0.00,@家居阿May,已完成
2026-12-28,D001,北欧实木餐椅,1,599.00,50.00,0.00,@甜甜的生活,已完成
2026-12-27,D003,水洗亚麻四件套,1,268.00,20.00,268.00,,退款成功
2026-12-30,D004,平板支架,1,abc,,0.00,@小鹿测评,已完成
2026-12-30,D005,香薰蜡烛,1,99.00,10.00,-5.00,,已完成
2026-12-31,D006,无线降噪耳机,1,399.00,0.00,0.00,@甜甜的生活,
2026-12-31,D007,陶瓷马克杯,1  ,68.00,0.00,0.00,,已完成
2026-12-30,D008,毛巾套装,2,
"""


def main() -> int:
    ap = argparse.ArgumentParser(prog="csvdoctor", description="零依赖 CSV 数据体检 CLI")
    ap.add_argument("file", nargs="?", help="待检查的 CSV 文件路径")
    ap.add_argument("--json", metavar="OUT", help="输出 JSON 报告到文件（'-' 表示 stdout）")
    ap.add_argument("--fail-on", choices=("error", "warn", "never"), default="error",
                    help="达到该级别时返回退出码 1（默认 error）")
    ap.add_argument("--demo", action="store_true", help="用内置脏数据演示")
    ap.add_argument("--version", action="version", version=f"csvdoctor {VERSION}")
    args = ap.parse_args()

    tmp = None
    if args.demo:
        import tempfile
        tmp = tempfile.NamedTemporaryFile("w", suffix=".csv", encoding="utf-8", delete=False, newline="")
        tmp.write(DEMO_CSV)
        tmp.close()
        path = Path(tmp.name)
    elif args.file:
        path = Path(args.file)
        if not path.is_file():
            print(f"文件不存在: {path}", file=sys.stderr)
            return 2
    else:
        ap.error("需要指定 CSV 文件或使用 --demo")
        return 2

    try:
        report = analyze(path)
    finally:
        if tmp:
            Path(tmp.name).unlink(missing_ok=True)
    if args.demo:
        report["file"] = "<demo_dirty.csv>"

    if args.json:
        payload = json.dumps(report, ensure_ascii=False, indent=2)
        if args.json == "-":
            print(payload)
        else:
            Path(args.json).write_text(payload, encoding="utf-8")
    else:
        print(render(report))

    if args.fail_on != "never":
        threshold = LEVEL_ORDER[args.fail_on.upper()]
        if any(LEVEL_ORDER[i["level"]] >= threshold for i in report["issues"]):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
