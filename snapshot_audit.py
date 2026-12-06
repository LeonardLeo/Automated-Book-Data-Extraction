"""Validate and summarise a historical Books to Scrape CSV export."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ("Title", "Rating", "Price", "UPC", "Availability",
          "Quantity_Available", "Category", "More_Info")
SOURCE_BLOB = "a175e7e3ba74149407d9ce378c5dc3acda02be49"
RATINGS = dict(zip(("One", "Two", "Three", "Four", "Five"), range(1, 6)))
RATINGS.update({str(n): n for n in range(1, 6)})


def audit(path):
    raw = Path(path).read_bytes()
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    problems = Counter()
    warnings = Counter()
    categories = Counter()
    ratings = Counter()
    seen = set()
    prices = []
    total = 0
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"Unexpected columns: {reader.fieldnames}")
        for row in reader:
            total += 1
            if None in row or any(value is None for value in row.values()):
                problems["malformed_row"] += 1
                continue
            upc = (row["UPC"] or "").strip()
            if not upc:
                problems["missing_upc"] += 1
            elif upc in seen:
                problems["duplicate_upc"] += 1
            else:
                seen.add(upc)
            if not (row["Title"] or "").strip():
                problems["missing_title"] += 1
            if any(marker in row["Title"] for marker in ("â\u0080", "â€", "Ã", "\ufffd")):
                warnings["possible_title_encoding_error"] += 1
            rating = row["Rating"]
            if rating not in RATINGS:
                problems["invalid_rating"] += 1
            else:
                ratings[str(RATINGS[rating])] += 1
            try:
                price = Decimal(row["Price"])
                if not price.is_finite() or price < 0:
                    raise ValueError
                prices.append(price)
            except (InvalidOperation, TypeError, ValueError):
                problems["invalid_price"] += 1
            try:
                quantity = int(row["Quantity_Available"])
                if quantity < 0:
                    raise ValueError
                availability = row["Availability"].strip().lower()
                if availability not in ("in stock", "out of stock", "true", "false"):
                    problems["invalid_availability"] += 1
                elif (availability in ("in stock", "true")) != (quantity > 0):
                    problems["inconsistent_availability"] += 1
            except (TypeError, ValueError):
                problems["invalid_quantity"] += 1
            if not (row["Category"] or "").strip():
                problems["missing_category"] += 1
            else:
                categories[row["Category"]] += 1
            if not (row["More_Info"] or "").startswith("https://books.toscrape.com/"):
                problems["unexpected_detail_url"] += 1
    return {
        "git_blob": blob, "matches_original_snapshot": blob == SOURCE_BLOB,
        "rows": total, "unique_upcs": len(seen),
        "issues": dict(problems), "warnings": dict(warnings), "categories": dict(categories.most_common()),
        "ratings": dict(ratings),
        "min_price_gbp": str(min(prices)) if prices else None,
        "max_price_gbp": str(max(prices)) if prices else None,
        "mean_price_gbp": str(round(sum(prices) / len(prices), 2)) if prices else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results/snapshot_audit.json"))
    parser.add_argument("--expect-original", action="store_true")
    parser.add_argument("--expected-count", type=int)
    args = parser.parse_args()
    report = audit(args.csv_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["issues"]:
        raise SystemExit("Snapshot validation failed")
    if args.expect_original and not report["matches_original_snapshot"]:
        raise SystemExit("Original snapshot hash mismatch")
    if args.expected_count is not None and report["rows"] != args.expected_count:
        raise SystemExit("Unexpected record count")


if __name__ == "__main__":
    main()
