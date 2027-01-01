#!/usr/bin/env python3
"""csvdoctor 单元测试（仅标准库）"""
import json
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
