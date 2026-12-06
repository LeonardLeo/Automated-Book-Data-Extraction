import csv
import tempfile
import unittest
from pathlib import Path

from snapshot_audit import FIELDS, audit


class SnapshotAuditTests(unittest.TestCase):
    def test_valid_and_duplicate_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            record = ["Example", "Two", "45.17", "abc", "In stock", "19",
                      "Travel", "https://books.toscrape.com/catalogue/example/index.html"]
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(FIELDS)
                writer.writerows([record, record])
            result = audit(path)
            self.assertEqual(result["rows"], 2)
            self.assertEqual(result["unique_upcs"], 1)
            self.assertEqual(result["issues"], {"duplicate_upc": 1})
            self.assertEqual(result["mean_price_gbp"], "45.17")
            self.assertFalse(result["matches_original_snapshot"])

    def test_rating_formats(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(FIELDS)
                for i, rating in enumerate(["Two", "2", "6"]):
                    writer.writerow(["Example", rating, "45.17", str(i),
                                     "True", "19", "Travel",
                                     "https://books.toscrape.com/example"])
            result = audit(path)
            self.assertEqual(result["ratings"], {"2": 2})
            self.assertEqual(result["issues"], {"invalid_rating": 1})

    def test_availability_and_encoding(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(FIELDS)
                writer.writerow(["Noahâ€ book", "3", "12.50", "abc",
                                 "False", "7", "Travel",
                                 "https://books.toscrape.com/example"])
            result = audit(path)
            self.assertEqual(result["issues"], {"inconsistent_availability": 1})
            self.assertEqual(result["warnings"], {"possible_title_encoding_error": 1})
            self.assertEqual(result["min_price_gbp"], "12.50")

    def test_short_row(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            path.write_text(",".join(FIELDS) + "\nBook,Two\n", encoding="utf-8")
            self.assertEqual(audit(path)["issues"], {"malformed_row": 1})

    def test_bad_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            path.write_text("wrong,header\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                audit(path)


if __name__ == "__main__":
    unittest.main()
