"""Collect the practice catalogue once, following actual page links."""
import argparse
import csv
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

ROOT = "https://books.toscrape.com/"
FIELDS = ["Title", "Rating", "Price", "UPC", "Availability",
          "Quantity_Available", "Category", "More_Info"]
RATINGS = dict(zip(["One", "Two", "Three", "Four", "Five"], range(1, 6)))


def local_url(base, href):
    url = urljoin(base, href)
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != "books.toscrape.com":
        raise ValueError("Unexpected catalogue link: " + url)
    return url


def parse_book(html, url):
    soup = BeautifulSoup(html, "html.parser")
    product = soup.select_one(".product_main")
    if product is None:
        raise ValueError("Missing product details")
    info = {row.th.get_text(strip=True): row.td.get_text(strip=True)
            for row in soup.select("table.table-striped tr")}
    availability = info["Availability"]
    match = re.search(r"\((\d+) available\)", availability)
    quantity = int(match.group(1)) if match else 0
    if not match and availability.lower() != "out of stock":
        raise ValueError("Unknown availability: " + availability)
    rating = next(RATINGS[c] for c in product.select_one(".star-rating")["class"]
                  if c in RATINGS)
    price = product.select_one(".price_color").get_text(strip=True)
    if not re.fullmatch(r"£\d+\.\d{2}", price):
        raise ValueError("Unexpected price: " + price)
    return dict(zip(FIELDS, [
        product.h1.get_text(strip=True), rating, price[1:], info["UPC"],
        quantity > 0, quantity,
        soup.select(".breadcrumb li")[-2].get_text(strip=True), url]))


def collect(fetch, max_pages=50):
    page = ROOT
    seen_pages, seen_books, seen_upcs = set(), set(), set()
    rows = []
    while page:
        if page in seen_pages or len(seen_pages) >= max_pages:
            raise ValueError("Pagination loop or page limit reached")
        seen_pages.add(page)
        soup = BeautifulSoup(fetch(page), "html.parser")
        links = soup.select("article.product_pod h3 a")
        if not links:
            raise ValueError("No books on catalogue page")
        for link in links:
            url = local_url(page, link["href"])
            if url in seen_books:
                continue
            seen_books.add(url)
            row = parse_book(fetch(url), url)
            if row["UPC"] in seen_upcs:
                raise ValueError("Duplicate UPC: " + row["UPC"])
            seen_upcs.add(row["UPC"])
            rows.append(row)
        next_link = soup.select_one("li.next a")
        page = local_url(page, next_link["href"]) if next_link else None
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-count", type=int, help="Fail rather than save an incomplete catalogue")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new snapshot path")
    with requests.Session() as session:
        session.headers["User-Agent"] = "BookCatalogueLearningProject/1.0"
        def fetch(url):
            time.sleep(1)
            response = session.get(url, timeout=20, allow_redirects=False)
            if response.status_code != 200:
                raise RuntimeError(f"HTTP {response.status_code}: {url}")
            return response.content.decode("utf-8")
        rows = collect(fetch, max_pages=100)
    if args.expected_count is not None and len(rows) != args.expected_count:
        raise ValueError(f"Expected {args.expected_count} books, collected {len(rows)}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Collected {len(rows)} unique books into {args.output}")


if __name__ == "__main__":
    main()
