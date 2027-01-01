#!/usr/bin/env python3
"""csvdoctor 单元测试（仅标准库）"""
from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

import csvdoctor as cd


class CsvDoctorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text: str, name: str = "t.csv") -> Path:
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p

    def codes(self, path: Path) -> set[str]:
        return {i["code"] for i in cd.analyze(path)["issues"]}

    def test_clean_file(self):
        p = self.write("a,b\n1,2\n3,4\n")
        r = cd.analyze(p)
        self.assertEqual(r["score"], 100)
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["profiles"][0]["type"], "integer")

    def test_detects_core_issues(self):
        p = self.write(cd.DEMO_CSV)
        codes = self.codes(p)
        for expected in ("duplicate_rows", "column_count_mismatch", "negative_value",
                         "type_mixed", "date_not_monotonic", "high_missing", "cell_whitespace"):
            self.assertIn(expected, codes, f"missing {expected}")

    def test_utf8_bom_and_duplicate_header(self):
        p = self.dir / "bom.csv"
        p.write_bytes(b"\xef\xbb\xbf" + "a,a\n1,2\n".encode("utf-8"))
        codes = self.codes(p)
        self.assertIn("utf8_bom", codes)
        self.assertIn("duplicate_header", codes)

    def test_empty_and_blank_header(self):
        self.assertIn("empty_file", self.codes(self.write("")))
        self.assertIn("empty_header", self.codes(self.write(",\n1,2\n")))

    def test_iqr_outliers(self):
        rows = ["v"] + [str(x) for x in range(1, 20)] + ["9999"]
        p = self.write("\n".join(rows) + "\n")
        self.assertIn("outliers_iqr", self.codes(p))

    def test_render_and_json(self):
        r = cd.analyze(self.write(cd.DEMO_CSV))
        text = cd.render(r)
        self.assertIn("健康分", text)
        self.assertIn("列概览", text)
        self.assertEqual(json.loads(json.dumps(r, ensure_ascii=False))["rows"], 9)


def make_xlsx(path: Path, sheet_xml: str, name: str = "订单", shared: list[str] | None = None) -> Path:
    """构造最小合法 .xlsx 夹具（仅标准库）。"""
    shared = shared or []
    ss = ("<?xml version='1.0' encoding='UTF-8'?>"
          "<sst xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main' "
          f"count='{len(shared)}' uniqueCount='{len(shared)}'>"
          + "".join(f"<si><t>{s}</t></si>" for s in shared) + "</sst>")
    ct = ("<?xml version='1.0' encoding='UTF-8'?>"
          "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'>"
          "<Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/>"
          "<Default Extension='xml' ContentType='application/xml'/>"
          "<Override PartName='/xl/workbook.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'/>"
          "<Override PartName='/xl/worksheets/sheet1.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'/>"
          "<Override PartName='/xl/styles.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml'/>"
          "<Override PartName='/xl/sharedStrings.xml' ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml'/>"
          "</Types>")
    rels = ("<?xml version='1.0' encoding='UTF-8'?>"
            "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
            "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='xl/workbook.xml'/>"
            "</Relationships>")
    wb = ("<?xml version='1.0' encoding='UTF-8'?>"
          "<workbook xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main' "
          "xmlns:r='http://schemas.openxmlformats.org/officeDocument/2006/relationships'>"
          f"<sheets><sheet name='{name}' sheetId='1' r:id='rId1'/></sheets></workbook>")
    wb_rels = ("<?xml version='1.0' encoding='UTF-8'?>"
               "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'>"
               "<Relationship Id='rId1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet' Target='worksheets/sheet1.xml'/>"
               "<Relationship Id='rId2' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles' Target='styles.xml'/>"
               "<Relationship Id='rId3' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings' Target='sharedStrings.xml'/>"
               "</Relationships>")
    styles = ("<?xml version='1.0' encoding='UTF-8'?>"
              "<styleSheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>"
              "<numFmts count='1'><numFmt numFmtId='164' formatCode='yyyy-mm-dd'/></numFmts>"
              "<cellXfs count='2'><xf numFmtId='0'/><xf numFmtId='164'/></cellXfs></styleSheet>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", wb)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/styles.xml", styles)
        z.writestr("xl/sharedStrings.xml", ss)
        z.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return path


class ExcelAndBatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_xlsx_parse_types_and_dates(self):
        sheet = ("<?xml version='1.0' encoding='UTF-8'?>"
                 "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'><sheetData>"
                 "<row r='1'><c r='A1' t='s'><v>0</v></c><c r='B1' t='s'><v>1</v></c>"
                 "<c r='C1' t='inlineStr'><is><t>商品</t></is></c></row>"
                 "<row r='2'><c r='A2' s='1'><v>46387</v></c><c r='B2'><v>100</v></c>"
                 "<c r='C2' t='inlineStr'><is><t>椅子</t></is></c></row>"
                 "<row r='3'><c r='A3' s='1'><v>46386</v></c><c r='B3'><v>-5</v></c>"
                 "<c r='C3' t='inlineStr'><is><t>桌子</t></is></c></row>"
                 "<row r='4'><c r='A4' s='1'><v>46388</v></c><c r='B4'><v>abc</v></c>"
                 "<c r='C4' t='inlineStr'><is><t>杯子</t></is></c></row>"
                 "<row r='5'><c r='A5' s='1'><v>46389</v></c><c r='B5'><v>20</v></c>"
                 "<c r='C5' t='inlineStr'><is><t>台灯</t></is></c></row>"
                 "<row r='6'><c r='A6' s='1'><v>46390</v></c><c r='B6'><v>30</v></c>"
                 "<c r='C6' t='inlineStr'><is><t>毛巾</t></is></c></row>"
                 "</sheetData></worksheet>")
        p = make_xlsx(self.dir / "orders.xlsx", sheet, shared=["日期", "金额"])
        r = cd.analyze(p)
        self.assertEqual(r["format"], "xlsx")
        self.assertEqual(r["encoding"], "xlsx:订单")
        self.assertEqual((r["rows"], r["columns"]), (5, 3))
        types = {c["column"]: c["type"] for c in r["profiles"]}
        self.assertEqual(types["日期"], "date")
        self.assertEqual(types["金额"], "mixed_number")
        codes = {i["code"] for i in r["issues"]}
        for expected in ("date_not_monotonic", "negative_value", "type_mixed"):
            self.assertIn(expected, codes)
        self.assertIn("格式 xlsx · 工作表 订单", cd.render(r))

    def test_xlsx_sheet_selection_and_invalid(self):
        p = make_xlsx(self.dir / "s.xlsx",
                      "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>"
                      "<sheetData><row r='1'><c r='A1' t='inlineStr'><is><t>a</t></is></c></row>"
                      "<row r='2'><c r='A2'><v>1</v></c></row></sheetData></worksheet>")
        self.assertEqual(cd.analyze(p, "订单")["rows"], 1)
        self.assertEqual(cd.analyze(p, "1")["rows"], 1)
        with self.assertRaises(ValueError):
            cd.analyze(p, "不存在")
        bad = self.dir / "fake.xlsx"
        bad.write_text("not a zip", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "旧版 .xls"):
            cd.analyze(bad)

    def test_batch_analyze(self):
        (self.dir / "a.csv").write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
        (self.dir / "b.csv").write_text(cd.DEMO_CSV, encoding="utf-8")
        bad = self.dir / "c.xlsx"
        bad.write_text("broken", encoding="utf-8")
        batch = cd.analyze_many([self.dir / "a.csv", self.dir / "b.csv", bad])
        self.assertEqual(batch["format"], "batch")
        self.assertEqual((batch["summary"]["total"], batch["summary"]["ok"], batch["summary"]["failed"]), (3, 2, 1))
        self.assertEqual(batch["summary"]["counts"]["ERROR"], 1)
        self.assertEqual(len(batch["files"]), 2)
        self.assertEqual(len(batch["errors"]), 1)
        self.assertIn("批量体检", cd.render_batch(batch))

    def test_cli_multi_file_json_and_dir(self):
        (self.dir / "a.csv").write_text("a,b\n1,2\n", encoding="utf-8")
        (self.dir / "b.csv").write_text("a,b\n3,4\n", encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cd.main([str(self.dir / "a.csv"), str(self.dir / "b.csv"), "--json", "-", "--fail-on", "never"])
        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["format"], "batch")
        self.assertEqual(data["summary"]["ok"], 2)
        self.assertEqual(data["summary"]["rows"], 2)
        paths = cd.expand_paths([str(self.dir)])
        self.assertEqual(len(paths), 2)

    def test_cli_subprocess_multi_file(self):
        (self.dir / "a.csv").write_text("a,b\n1,2\n", encoding="utf-8")
        (self.dir / "b.csv").write_text("a,b\n3,4\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(Path(cd.__file__).resolve()), str(self.dir / "a.csv"), str(self.dir / "b.csv")],
            capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("批量体检（2 个文件）", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
