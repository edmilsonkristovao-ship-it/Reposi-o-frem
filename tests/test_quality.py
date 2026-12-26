import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from rigor.contracts import validate_contract
from rigor.excel import profile_xlsx

class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.csv = self.root / "sample.csv"
        self.contract = {"allow_extra_columns": False, "columns": {
            "ID": {"type": "integer", "required": True},
            "Date": {"type": "date", "required": True},
            "Amount": {"type": "decimal"}, "Flag": {"type": "boolean"}}}
    def check(self, data, **kwargs):
        self.csv.write_text(data, encoding="utf-8")
        return validate_contract(self.csv, self.contract, **kwargs)
    def test_valid(self):
        result = self.check("ID,Date,Amount,Flag\n1,2026-01-01,2.4,true\n")
        self.assertTrue(result["passed"])
        self.assertEqual(result["valid_rows"], 1)
    def test_required(self):
        self.assertEqual(self.check("ID,Date,Amount,Flag\n,2026-01-01,,yes\n")["issues"], {"required_value":1})
    def test_invalid_types(self):
        self.assertEqual(self.check("ID,Date,Amount,Flag\na,2026-02-31,nan,maybe\n")["issues"], {"invalid_type":4})
    def test_schema(self):
        self.assertEqual(self.check("ID,Date,Extra,Flag\n1,2026-01-01,x,true\n")["issues"], {"missing_column":1,"extra_column":1})
    def test_blank_and_malformed(self):
        result = self.check("ID,Date,Amount,Flag\n,,,\n1\n")
        self.assertEqual(result["blank_rows"],1)
        self.assertEqual(result["issues"],{"malformed_row":1})
    def test_privacy_and_limits(self):
        result = self.check("ID,Date,Amount,Flag\nSECRET,invalid,nan,x\n", max_examples=1)
        self.assertEqual(len(result["examples"]),1)
        self.assertNotIn("SECRET",json.dumps(result))
    def test_reject_bad_contract(self):
        self.contract["columns"]["ID"]["type"] = "magic"
        with self.assertRaises(ValueError): self.check("ID\n1\n")
    def test_source_unchanged(self):
        data = "ID,Date,Amount,Flag\n1,2026-01-01,,true\n"
        self.check(data)
        self.assertEqual(self.csv.read_text(), data)

class ExcelTests(unittest.TestCase):
    def test_xlsx_profile(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("openpyxl extra not installed")
        with TemporaryDirectory() as temp:
            path = Path(temp) / "data.xlsx"
            book = Workbook()
            sheet = book.active
            sheet.append(["Name", "Value"])
            sheet.append(["Alpha", 2])
            sheet.append(["Beta", None])
            empty = book.create_sheet("Empty")
            book.save(path)
            book.close()
            before = path.read_bytes()
            report = profile_xlsx(path)["sheets"]
            self.assertEqual(report["Sheet"]["rows"], 2)
            self.assertEqual(report["Sheet"]["missing_by_column"]["value"], 1)
            self.assertTrue(report["Empty"]["empty_header"])
            self.assertEqual(path.read_bytes(), before)
    def test_reject_other_extension(self):
        with self.assertRaises(ValueError): profile_xlsx("old.xls")

if __name__ == "__main__":
    unittest.main()
