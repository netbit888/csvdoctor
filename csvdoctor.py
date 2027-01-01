#!/usr/bin/env python3
"""csvdoctor - 零依赖 CSV / Excel 数据体检 CLI.

用法:
    python csvdoctor.py data.csv
    python csvdoctor.py a.csv b.xlsx dir/ --json report.json
    python csvdoctor.py data.csv --fail-on warn
    python csvdoctor.py book.xlsx --sheet 订单明细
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
import zipfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from xml.etree import ElementTree as ET

VERSION = "0.3.0"
NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
DATE_FORMATS = (
    "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y%m%d",
    "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M",
)
NULLS = {"", "null", "none", "nan", "na", "n/a", "-"}
LEVEL_ORDER = {"INFO": 0, "WARN": 1, "ERROR": 2}
EXCEL_EXTS = {".xlsx", ".xlsm"}
DATA_EXTS = {".csv", ".tsv", ".txt"} | EXCEL_EXTS
BUILTIN_DATE_FMT_IDS = set(range(14, 23)) | {45, 46, 47}
NS_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
NS_PKG_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"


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


def _col_index(ref: str) -> int:
    """Excel 单元格引用 'BC12' -> 列序号（1 起）。"""
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + (ord(ch.upper()) - ord("A") + 1)
    return n


def _row_index(ref: str) -> int:
    m = re.search(r"\d+", ref)
    return int(m.group()) if m else 0


def _date_style_ids(zf: zipfile.ZipFile) -> set[int]:
    """从 styles.xml 找出日期格式的 xf 索引。"""
    try:
        root = ET.fromstring(zf.read("xl/styles.xml"))
    except (KeyError, ET.ParseError):
        return set()
    custom_date = set()
    for nf in root.findall(f"{NS_MAIN}numFmts/{NS_MAIN}numFmt"):
        code = (nf.get("formatCode") or "").lower()
        code = re.sub(r'"[^"]*"', "", code)
        code = re.sub(r"\[[^\]]*\]", "", code)
        if any(k in code for k in ("y", "m", "d", "h", "s")):
            custom_date.add(int(nf.get("numFmtId", -1)))
    date_ids = BUILTIN_DATE_FMT_IDS | custom_date
    result = set()
    xfs = root.find(f"{NS_MAIN}cellXfs")
    if xfs is None:
        return result
    for idx, xf in enumerate(xfs.findall(f"{NS_MAIN}xf")):
        if int(xf.get("numFmtId", 0)) in date_ids:
            result.add(idx)
    return result


def _excel_serial_to_str(serial: float) -> str:
    """Excel 序列号 -> ISO 日期/时间字符串。"""
    try:
        days = int(serial)
        frac = serial - days
        # 1900 闰年缺陷：serial >= 60 需减去 1900-02-29 多算的一天
        base = datetime(1899, 12, 30) if days >= 60 else datetime(1899, 12, 31)
        dt = base + timedelta(days=serial)
    except (ValueError, OverflowError):
        return str(serial)
    if abs(frac) < 1e-9:
        return dt.strftime("%Y-%m-%d")
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _sheet_targets(zf: zipfile.ZipFile) -> list[tuple[str, str]]:
    """返回 [(工作表名, zip 内路径), ...]."""
    wb = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = {}
    rel_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    for rel in rel_root.findall(f"{NS_PKG_REL}Relationship"):
        rid, target = rel.get("Id"), rel.get("Target", "")
        if target.startswith("/"):
            rels[rid] = target.lstrip("/")
        else:
            rels[rid] = "xl/" + target.replace("../", "")
    out = []
    for sh in wb.findall(f"{NS_MAIN}sheets/{NS_MAIN}sheet"):
        rid = sh.get(f"{NS_REL}id")
        if rid in rels:
            out.append((sh.get("name", "Sheet"), rels[rid]))
    return out


def read_xlsx(path: Path, sheet: str | None = None) -> tuple[list[list[str]], str]:
    """零依赖读取 .xlsx/.xlsm 首张表或指定表，返回 (行矩阵, 描述)."""
    if not zipfile.is_zipfile(path):
        raise ValueError("不是有效的 .xlsx 文件（旧版 .xls 请先另存为 .xlsx）")
    with zipfile.ZipFile(path) as zf:
        targets = _sheet_targets(zf)
        if not targets:
            raise ValueError("工作簿中没有工作表")
        if sheet is None:
            name, target = targets[0]
        else:
            match = [(n, t) for n, t in targets if n == sheet]
            if not match and sheet.isdigit() and 1 <= int(sheet) <= len(targets):
                match = [targets[int(sheet) - 1]]
            if not match:
                raise ValueError(f"找不到工作表 {sheet!r}，可选：{[n for n, _ in targets]}")
            name, target = match[0]

        shared = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss.findall(f"{NS_MAIN}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{NS_MAIN}t")))

        date_styles = _date_style_ids(zf)
        root = ET.fromstring(zf.read(target))
        rows: dict[int, dict[int, str]] = {}
        for row in root.findall(f".//{NS_MAIN}sheetData/{NS_MAIN}row"):
            rnum = int(row.get("r") or 0)
            if rnum <= 0:
                continue
            cells: dict[int, str] = {}
            cnum = 0
            for c in row.findall(f"{NS_MAIN}c"):
                ref = c.get("r") or ""
                ci = _col_index(ref) if ref else cnum + 1
                cnum = ci
                ctype = c.get("t", "n")
                style = c.get("s")
                val = ""
                if ctype == "inlineStr":
                    is_el = c.find(f"{NS_MAIN}is")
                    val = "".join(t.text or "" for t in is_el.iter(f"{NS_MAIN}t")) if is_el is not None else ""
                else:
                    v_el = c.find(f"{NS_MAIN}v")
                    raw = v_el.text if v_el is not None and v_el.text is not None else ""
                    if ctype == "s":
                        try:
                            val = shared[int(raw)]
                        except (ValueError, IndexError):
                            val = raw
                    elif ctype == "b":
                        val = "TRUE" if raw == "1" else "FALSE"
                    elif ctype in ("str", "e", "d"):
                        val = raw
                    elif raw != "":
                        if style is not None and int(style) in date_styles and NUM_RE.match(raw):
                            val = _excel_serial_to_str(float(raw))
                        else:
                            val = raw
                if val != "":
                    cells[ci] = val
            if cells:
                rows[rnum] = cells

        if not rows:
            return [], f"xlsx:{name}"
        max_r, max_c = max(rows), max(max(c) for c in rows.values())
        matrix = [[rows.get(r, {}).get(c, "") for c in range(1, max_c + 1)]
                  for r in range(1, max_r + 1)]
        return matrix, f"xlsx:{name}"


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


def _check_rows(header: list[str], body: list[list[str]], issues: list[Issue]) -> None:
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


def _profile_columns(header: list[str], body: list[list[str]], issues: list[Issue]) -> list[dict]:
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
    return profiles


def analyze(path: Path, sheet: str | None = None) -> dict:
    """检查单个 CSV / Excel 文件，返回报告 dict."""
    ext = path.suffix.lower()
    if ext in EXCEL_EXTS:
        all_rows, meta = read_xlsx(path, sheet)
        encoding, bom, delimiter = meta, False, ""
        fmt = "xlsx"
    else:
        text, encoding, bom = read_text(path)
        delimiter = sniff_delimiter(text)
        reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
        all_rows = list(reader)
        fmt = "csv"

    issues: list[Issue] = []
    if not all_rows:
        issues.append(Issue("ERROR", "empty_file", "文件为空"))
        return _finish(path, encoding, bom, delimiter, [], 0, issues, fmt=fmt)

    header = all_rows[0]
    body = all_rows[1:]
    if len(header) == 0 or all(not c.strip() for c in header):
        issues.append(Issue("ERROR", "empty_header", "表头为空"))
        return _finish(path, encoding, bom, delimiter, header, len(body), issues, fmt=fmt)

    if bom:
        issues.append(Issue("INFO", "utf8_bom", "文件含 UTF-8 BOM，部分工具可能把首列名读成带 BOM 的字符串"))

    blank_cols = [i + 1 for i, c in enumerate(header) if not c.strip()]
    if blank_cols:
        issues.append(Issue("ERROR", "blank_header_col", f"{len(blank_cols)} 个空列名（第 {blank_cols[:8]} 列）"))
    dup_names = [name for name, n in Counter(c.strip() for c in header).items() if n > 1 and name]
    if dup_names:
        issues.append(Issue("ERROR", "duplicate_header", f"重复列名：{dup_names[:5]}"))
    padded = [c for c in header if c != c.strip() and c.strip()]
    if padded:
        issues.append(Issue("WARN", "header_whitespace", f"{len(padded)} 个列名含首尾空格，如 {padded[:3]!r}"))

    _check_rows(header, body, issues)
    profiles = _profile_columns(header, body, issues)
    return _finish(path, encoding, bom, delimiter, header, len(body), issues, profiles, fmt)


def _finish(path, encoding, bom, delimiter, header, row_count, issues, profiles=None, fmt="csv") -> dict:
    counts = Counter(i.level for i in issues)
    score = max(0, 100 - counts["ERROR"] * 10 - counts["WARN"] * 3 - counts["INFO"])
    return {
        "file": str(path), "version": VERSION, "format": fmt,
        "encoding": encoding, "bom": bom, "delimiter": delimiter,
        "columns": len(header), "rows": row_count,
        "score": score,
        "counts": {"ERROR": counts["ERROR"], "WARN": counts["WARN"], "INFO": counts["INFO"]},
        "issues": [i.to_dict() for i in issues],
        "profiles": profiles or [],
    }


def expand_paths(args: list[str]) -> list[Path]:
    """展开通配符与目录，返回去重后的文件路径列表。"""
    out: list[Path] = []
    seen: set[str] = set()
    for raw in args:
        p = Path(raw)
        if any(ch in raw for ch in "*?["):
            candidates = sorted(Path().glob(raw)) if not p.is_absolute() else sorted(p.parent.glob(p.name))
        elif p.is_dir():
            candidates = sorted(x for x in p.rglob("*") if x.is_file() and x.suffix.lower() in DATA_EXTS)
        else:
            candidates = [p]
        for c in candidates:
            key = str(c.resolve())
            if key not in seen:
                seen.add(key)
                out.append(c)
    return out


def analyze_many(paths: list[Path], sheet: str | None = None) -> dict:
    """批量体检，返回汇总报告（含每个文件的结果或错误）。"""
    files = []
    errors = []
    for p in paths:
        try:
            files.append(analyze(p, sheet))
        except Exception as e:  # noqa: BLE001 - 单文件失败不影响其余文件
            errors.append({"file": str(p), "error": str(e)})
    counts = Counter()
    for r in files:
        for k, v in r["counts"].items():
            counts[k] += v
    avg = round(sum(r["score"] for r in files) / len(files)) if files else 0
    return {
        "version": VERSION, "format": "batch",
        "summary": {
            "total": len(paths), "ok": len(files), "failed": len(errors),
            "rows": sum(r["rows"] for r in files),
            "avg_score": avg,
            "min_score": min((r["score"] for r in files), default=0),
            "counts": {"ERROR": counts["ERROR"], "WARN": counts["WARN"], "INFO": counts["INFO"]},
        },
        "files": files, "errors": errors,
    }


def render(report: dict) -> str:
    p = Path(report["file"])
    lines = [
        f"csvdoctor {VERSION} · {p.name}",
        "─" * 56,
        (f"格式 xlsx · 工作表 {report['encoding'].split(':', 1)[1]}"
         if report.get("format") == "xlsx"
         else f"格式 csv · {report['encoding']}{' (BOM)' if report['bom'] else ''}"
              f" · 分隔符 {report['delimiter']!r}")
        + f" · {report['columns']} 列 · {report['rows']} 行",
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


def render_batch(batch: dict) -> str:
    s = batch["summary"]
    lines = [
        f"csvdoctor {VERSION} · 批量体检（{s['total']} 个文件）",
        "─" * 76,
        f"成功 {s['ok']} · 失败 {s['failed']} · 总行数 {s['rows']} · "
        f"平均分 {s['avg_score']} · 最低分 {s['min_score']} · "
        f"ERROR {s['counts']['ERROR']} / WARN {s['counts']['WARN']} / INFO {s['counts']['INFO']}",
        "",
        f"  {'健康分':>6}  {'ERROR':>5} {'WARN':>5} {'INFO':>5}  {'行':>7} {'列':>4}  文件",
    ]
    for r in batch["files"]:
        lines.append(f"  {r['score']:>6}  {r['counts']['ERROR']:>5} {r['counts']['WARN']:>5} "
                     f"{r['counts']['INFO']:>5}  {r['rows']:>7} {r['columns']:>4}  {r['file']}")
    for e in batch["errors"]:
        lines.append(f"  {'FAIL':>6}  {e['file']} — {e['error']}")
    for r in batch["files"]:
        if r["issues"]:
            lines += ["", f"■ {Path(r['file']).name}（{len(r['issues'])} 项）"]
            lines += [f"  [{i['level']:5}] {i['code']}: {i['message']}" for i in r["issues"]]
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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="csvdoctor", description="零依赖 CSV / Excel 数据体检 CLI")
    ap.add_argument("files", nargs="*", help="待检查的 CSV / XLSX 文件、目录或通配符（支持多个）")
    ap.add_argument("--sheet", help="Excel 工作表名或序号（默认第一张表）")
    ap.add_argument("--json", metavar="OUT", help="输出 JSON 报告到文件（'-' 表示 stdout）")
    ap.add_argument("--fail-on", choices=("error", "warn", "never"), default="error",
                    help="达到该级别时返回退出码 1（默认 error）")
    ap.add_argument("--demo", action="store_true", help="用内置脏数据演示")
    ap.add_argument("--version", action="version", version=f"csvdoctor {VERSION}")
    args = ap.parse_args(argv)

    tmp = None
    if args.demo:
        import tempfile
        tmp = tempfile.NamedTemporaryFile("w", suffix=".csv", encoding="utf-8", delete=False, newline="")
        tmp.write(DEMO_CSV)
        tmp.close()
        paths = [Path(tmp.name)]
    elif args.files:
        paths = expand_paths(args.files)
        if not paths:
            print("未匹配到任何文件", file=sys.stderr)
            return 2
        missing = [p for p in paths if not p.is_file() and not any(ch in str(p) for ch in "*?[")]
        if missing:
            print(f"文件不存在: {missing[0]}", file=sys.stderr)
            return 2
    else:
        ap.error("需要指定文件或目录，或使用 --demo")
        return 2

    try:
        if len(paths) == 1:
            payload = analyze(paths[0], args.sheet)
            is_batch = False
        else:
            payload = analyze_many(paths, args.sheet)
            is_batch = True
    finally:
        if tmp:
            Path(tmp.name).unlink(missing_ok=True)

    if args.demo:
        if is_batch:
            payload["files"][0]["file"] = "<demo_dirty.csv>"
        else:
            payload["file"] = "<demo_dirty.csv>"

    if args.json:
        out = json.dumps(payload, ensure_ascii=False, indent=2)
        if args.json == "-":
            print(out)
        else:
            Path(args.json).write_text(out, encoding="utf-8")
    else:
        print(render_batch(payload) if is_batch else render(payload))

    if is_batch and not payload["files"]:
        return 2
    issues = ([i for r in payload["files"] for i in r["issues"]] if is_batch else payload["issues"])
    if args.fail_on != "never":
        threshold = LEVEL_ORDER[args.fail_on.upper()]
        if any(LEVEL_ORDER[i["level"]] >= threshold for i in issues):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
