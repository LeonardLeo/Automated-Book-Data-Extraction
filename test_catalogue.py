"""Offline regression tests using small, explicitly artificial HTML fixtures."""
import unittest
from catalogue import ROOT, collect, local_url, parse_book

BOOK = """<ul class="breadcrumb"><li>Home</li><li>Travel</li><li>Book</li></ul>
<div class="product_main"><h1>Example book</h1><p class="star-rating Three"></p>
<p class="price_color">£12.50</p></div><table class="table-striped">
<tr><th>UPC</th><td>abc123</td></tr>
<tr><th>Availability</th><td>In stock (7 available)</td></tr></table>"""
LIST = '<article class="product_pod"><h3><a href="book/index.html">Book</a></h3></article>'


class CatalogueTests(unittest.TestCase):
    def test_fields(self):
        row = parse_book(BOOK, ROOT + "book/index.html")
        self.assertEqual(row["Title"], "Example book")
        self.assertEqual(row["Rating"], 3)
        self.assertEqual(row["Price"], "12.50")
        self.assertEqual(row["Quantity_Available"], 7)
        self.assertEqual(row["Category"], "Travel")
        self.assertTrue(row["Availability"])

    def test_out_of_stock(self):
        row = parse_book(BOOK.replace("In stock (7 available)", "Out of stock"), ROOT)
        self.assertFalse(row["Availability"])
        self.assertEqual(row["Quantity_Available"], 0)

    def test_invalid_price(self):
        with self.assertRaises(ValueError):
            parse_book(BOOK.replace("£12.50", "unknown"), ROOT)

    def test_external_links(self):
        for href in ("https://example.org/book", "http://books.toscrape.com/book"):
            with self.subTest(href=href), self.assertRaises(ValueError):
                local_url(ROOT, href)

    def test_pagination_and_deduplication(self):
        pages = {ROOT: LIST + '<li class="next"><a href="page2.html">Next</a></li>',
                 ROOT + "page2.html": LIST, ROOT + "book/index.html": BOOK}
        calls = []
        def fetch(url):
            calls.append(url)
            return pages[url]
        self.assertEqual(len(collect(fetch)), 1)
        self.assertEqual(calls.count(ROOT + "book/index.html"), 1)

    def test_loop(self):
        with self.assertRaises(ValueError):
            collect(lambda url: LIST + '<li class="next"><a href="/">Next</a></li>'
                    if url == ROOT else BOOK)

    def test_duplicate_upc(self):
        listing = LIST + LIST.replace("book/index.html", "other/index.html")
        with self.assertRaisesRegex(ValueError, "Duplicate UPC"):
            collect(lambda url: listing if url == ROOT else BOOK)


if __name__ == "__main__":
    unittest.main()
