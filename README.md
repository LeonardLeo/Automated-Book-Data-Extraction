# Collecting book data with Python

A web scraping project that turns a book catalogue into a CSV file which can be opened in a spreadsheet, queried with Python or used for further data analysis.

![Historical catalogue summary showing record counts, ratings and categories](docs/catalogue-summary.svg)

## What this project is about

When information is published on a website, it is often easy to read one page at a time but difficult to work with all of it at once. Imagine wanting a list of every book in a catalogue, its price, the number of copies available and the category it belongs to. Copying those details manually would take time, especially when the catalogue contains a thousand books spread across fifty pages.

This project explores how Python can take care of that work. It uses [Books to Scrape](https://books.toscrape.com/), a demonstration website created for practising web scraping. The website looks like a bookshop, but its prices and ratings are randomly assigned. It is a useful place to learn how to collect and organise information without confusing the exercise with an analysis of an actual retailer.

The goal is to follow the catalogue from its first page to its last, visit each individual book, extract the information available there and save the results in a consistent format. Just as importantly, the project checks whether the resulting file can be trusted as a complete and usable record of what was collected.

## How the collection works

The starting point is the main catalogue page. Each page shows a group of books, but the information displayed there is limited. A title might be shortened to fit the page, for example, while the product identifier and stock quantity are only available on the individual book page.

Python's `requests` library retrieves the HTML, which is the document containing the structure and content of the webpage. Beautiful Soup then makes it possible to find particular elements within that document. The scraper reads the link for each book rather than relying on the displayed title, follows it to the detail page and extracts the full set of fields.

When it finishes a catalogue page, the program looks for the actual Next link. This is important because there is no need to guess the address of the following page or assume that the number of pages will always be the same.

A record of visited pages and book links prevents the scraper from repeatedly following the same link. The Universal Product Code, or UPC, provides a second check. If two different detail pages unexpectedly return the same product identifier, the program raises an error rather than silently saving both as separate books.

Requests are made one at a time, with a one-second delay and a timeout. The scraper stays within the intended HTTPS website and does not follow redirects. It stops on an unexpected HTTP response or malformed book record instead of continuing to create a file that appears complete when it is not.

## What is collected?

There are eight columns in the exported file. The historical snapshots use the same column names, so they can be analysed alongside newer exports after accounting for differences in how certain values are represented.

| Column | What it means |
| --- | --- |
| Title | The full book title from its detail page |
| Rating | A rating from one to five, stored numerically in new exports |
| Price | The displayed price in pounds, without the currency symbol |
| UPC | The product identifier assigned by the website |
| Availability | Whether the book is shown as being in stock |
| Quantity_Available | The number of copies shown as available |
| Category | The category displayed on the individual book page |
| More_Info | The direct address of the book's detail page |

For example, the original February 2024 export contains a record for *It's Only the Himalayas*, categorised as Travel, priced at £45.17, with a two-star rating and 19 copies recorded as available. That information is stored in a single row, which makes it much easier to filter or compare with other records.

Historical ratings are written as words such as Two and Five. The current scraper writes the numbers 2 and 5 instead. The audit accepts both forms and counts them together. The same principle applies to stock status, which was previously written as In stock and is now stored as a Boolean value (True or False).

The original CSV files are preserved without modification.

## Checking the data

Collecting information is only part of a data project. A program can run without crashing and still produce incorrect results. A missing page, repeated book or incorrectly interpreted stock quantity can make the output misleading.

The separate audit script reads the CSV from beginning to end. It checks the column names, missing titles, duplicate product identifiers, rating values, numerical prices, stock quantities and the addresses of detail pages. It also checks that a book marked as available has a positive stock quantity.

For historical files, it can verify their Git blob identifier. This identifier is calculated from the file's exact bytes, so it helps confirm that the audit is being run on the original snapshot rather than an altered copy. The optional expected count provides a separate completeness check.

Some historical titles contain unusual sequences of characters where apostrophes or other punctuation should appear. The audit reports possible encoding problems as warnings rather than guessing how every title should be corrected. The current scraper decodes webpage content explicitly as UTF-8 to reduce this risk in new exports.

## What the historical records show

The original exports are named for 11 February and 21 February 2024. Both have the same Git blob identifier, `a175e7e3ba74149407d9ce378c5dc3acda02be49`. In other words, the files contain identical bytes. They are therefore two copies of the same catalogue data, rather than evidence of two independently observed sets of prices or inventory changes.

The Python audit of the 11 February file verified 1,000 rows and 1,000 distinct product identifiers. The mean recorded price was £35.07. There were 50 category labels. Default was the largest category with 152 books, followed by Nonfiction with 110 and Sequential Art with 75.

Ratings were distributed as follows:

| Stars | Number of books |
| ---: | ---: |
| 1 | 226 |
| 2 | 196 |
| 3 | 203 |
| 4 | 179 |
| 5 | 196 |

These summaries demonstrate the kinds of calculations that become straightforward once web content has been converted into structured data. They do not establish which genres readers prefer or whether a particular rating affects sales. The website itself explains that its prices and ratings are artificial.

The [verified historical audit](https://github.com/LeonardLeo/BookScraper--Data-Extraction-from-books.toscrape.com/actions/runs/47635942162) contains the original Python results used in the chart above.

## Running the project

You will need Python 3.10 or newer and an internet connection to collect the live catalogue. You do not need internet access to run the tests or analyse the historical files once the dependencies have been installed.

Clone the repository and open a terminal in its root directory.

```bash
git clone https://github.com/LeonardLeo/BookScraper--Data-Extraction-from-books.toscrape.com.git
cd BookScraper--Data-Extraction-from-books.toscrape.com
python -m venv .venv
```

Activate the environment. On Windows PowerShell, run:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS, run:

```bash
source .venv/bin/activate
```

Then install the dependencies:

```bash
python -m pip install -r requirements.txt
```

### Start with the original data

This command reads the saved 2024 snapshot, verifies its original identifier and checks that it contains 1,000 records. It writes a JSON report to the results folder.

```bash
python snapshot_audit.py generated_data/scraped_books_data_2024-02-11.csv --expect-original --expected-count 1000
```

Open `results/snapshot_audit.json` to see the counts, price summary, category distribution, data quality issues and encoding warnings. A structural validation failure causes the command to return a nonzero exit status.

### Collect a new catalogue

```bash
python catalogue.py --expected-count 1000 --output results/books-new.csv
python snapshot_audit.py results/books-new.csv --expected-count 1000 --output results/books-new-audit.json
```

A complete collection takes time because the program visits each book separately and pauses between requests. The expected count of 1,000 reflects the practice catalogue used here. If the website changes, check its reported count before changing the argument.

The output must be a new filename. Existing exports are not overwritten. If the scraper stops because of a network error, the program does not write a partial CSV as though it were a complete collection.

The live collection is separate from the historical audit. On 6 December 2026, the [live verification run](https://github.com/LeonardLeo/BookScraper--Data-Extraction-from-books.toscrape.com/actions/runs/47638508278) collected 1,000 distinct books and passed the full CSV audit with no structural issues or encoding warnings. The recorded prices ranged from £10.00 to £59.99, with a mean of £35.07. The historical files had nine possible title encoding problems, while none were detected in the new export. This verifies the scraper against the live practice catalogue at the time of the run, not against all future versions of the website. The [historical verification](https://github.com/LeonardLeo/BookScraper--Data-Extraction-from-books.toscrape.com/actions/runs/47638651540) also passed all 12 automated tests and checked both original exports.

## How the files fit together

```text
catalogue.py              Collects the catalogue and writes a CSV
snapshot_audit.py         Validates and summarises a CSV
test_catalogue.py         Tests HTML parsing and catalogue traversal
test_snapshot_audit.py    Tests data validation
requirements.txt          Python dependencies
generated_data/           Original February 2024 exports
section_solutions/        Earlier scraper and exploratory notebook
docs/catalogue-summary.svg  Chart based on verified historical results
.github/workflows/        Automated historical and live checks
```

The collection and validation scripts are deliberately separate. You can use the audit to inspect a file you already have without making a single request to the website. You can also replace the network fetch function with small HTML examples when testing the parser, which makes it possible to test pagination and duplicate handling without needing a live server.

Run the offline tests with:

```bash
python -m unittest -v test_snapshot_audit test_catalogue
```

The tests use artificial HTML and CSV examples to check specific behaviours. Actual historical and live data are evaluated separately. The earlier notebook and scraper are retained for reference, while the two scripts at the repository root are the current recommended entry points.

## Things to keep in mind

The scraper is designed for the structure of one practice website. It is not a general tool for extracting data from any website, and it will need changes if the page layout or field names change. It also does not implement a recurring collection schedule. Each execution is a separate snapshot.

A catalogue retrieved at different times could have different stock levels or prices. A dated filename alone is not proof that the underlying information changed. Comparing product identifiers and the actual values in each snapshot would be necessary before making that claim.

The most useful part of this project is learning how to move from unstructured webpage content to a dataset that can be inspected and analysed, while keeping the collection process clear enough for someone else to understand and repeat.
