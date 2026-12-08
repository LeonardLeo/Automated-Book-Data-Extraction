# Automated Book Data Extraction

The catalogue at [Books to Scrape](https://books.toscrape.com/) contains a thousand books spread across fifty pages. The individual book pages contain information that is not always available in the listing, including full titles, product identifiers and stock quantities. I use Python to collect those records, check them and turn them into a searchable catalogue.

![Catalogue explorer with filters, book register and category counts](docs/screenshots/catalogue-desktop.jpg)

## Explore the catalogue

Download or clone this repository and open `workbench/index.html` in your browser. The two historical exports are included as validated browser data, so you do not need an internet connection or a Python installation to explore them.

Search by title or UPC, filter by category, rating, price or availability, and sort by price, title or stock. Selecting a book opens its recorded details and source link. CSV and JSON downloads contain all matching records, not just the current page. The register displays eight records at a time on desktop and five on narrow screens.

[Mobile catalogue](docs/screenshots/catalogue-mobile.jpg) | [Mobile search results](docs/screenshots/filtered-mobile.jpg)

## Collecting records

The collector follows actual pagination links and records distinct book URLs in a SQLite checkpoint. It then requests individual detail pages, saving each completed record in a transaction. If a request fails after retries, the checkpoint remains available. Restarting with the same checkpoint resumes unfinished work instead of starting again.

Requests are sequential, with a minimum one-second delay, a 20-second timeout and bounded retries for connection failures, timeouts and selected transient HTTP responses. Rate-limit instructions are respected within the configured retry window; long or unrecognised Retry-After values stop the run. External links and redirects are rejected. Pagination loops, duplicate UPCs and malformed records stop the collection.

The final CSV is first written to a temporary file and audited. It is published only when the expected number of records has been reached and structural checks pass. The output filename must be new.

| Field | Description |
| --- | --- |
| Title | Full title from the detail page |
| Rating | Integer from one to five |
| Price | Displayed price in pounds |
| UPC | Unique product identifier |
| Availability | Boolean stock status |
| Quantity_Available | Recorded stock quantity |
| Category | Source category label |
| More_Info | Detail page URL |

## Comparing snapshots

![Snapshot comparison showing matched records, category counts and field-level changes](docs/screenshots/snapshots-desktop.jpg)

The original February 2024 files contain identical bytes. Their filenames suggest two dates, but both have the same Git blob identifier, `a175e7e3ba74149407d9ce378c5dc3acda02be49`.

| Check | Result |
| --- | ---: |
| Records in each export | 1,000 |
| Unique UPCs in each export | 1,000 |
| Matched and unchanged records | 1,000 |
| Added, removed or changed records | 0 |
| Category labels | 50 |
| Mean recorded price | £35.07 |
| Structural issues | 0 |
| Possible title encoding errors | 9 |

The comparison joins records by UPC, rather than by row order. Rating words and numerical ratings are normalised to the same values; prices are represented in pennies. The workbench compares titles, ratings, prices, stock quantities, categories and detail URLs. Additions and removals are counted separately from changed matched records. It also compares category counts and can export the change register as JSON.

The two historical files provide no evidence of price or stock changes. A separate artificial fixture in the tests exercises additions, removals and a price change, without presenting those changes as real observations.

## Data quality

![Source checks for the two historical exports](docs/screenshots/quality-desktop.jpg)

The audit checks the CSV schema, required fields, unique identifiers, ratings, prices, quantities, stock consistency and source links. Both original exports pass those structural checks. Nine titles contain possible encoding errors, which are flagged in the register rather than silently repaired. The original title strings remain in the data and downloads.

The five largest source categories are Default (152), Nonfiction (110), Sequential Art (75), Add a comment (67) and Fiction (65). These labels are retained as published by the practice website. Its prices and ratings are artificial; this is an extraction and data quality exercise rather than an analysis of actual retail demand.

## Run the collector

Python 3.11 is used in the automated tests.

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_catalogue test_snapshot_audit test_workbench
python resumable_catalogue.py --checkpoint results/collection.db --output results/books-new.csv --expected-count 1000
```

If interrupted, repeat the last command with the same checkpoint and output path. Use a separate checkpoint for each new collection, and run only one collector process per checkpoint. Progress is printed as JSON counts of discovered and completed pages and books. Optional arguments control the page limit, request delay and retry count.

A resumed collection may combine observations made at different times. It is not an instantaneous inventory snapshot. The previous one-pass collector remains available in `catalogue.py`.

To audit a saved export:

```bash
python snapshot_audit.py results/books-new.csv --expected-count 1000
```

To compare the first historical file with a newly collected export:

```bash
python catalogue_workbench.py generated_data/scraped_books_data_2024-02-11.csv results/books-new.csv
```

Open `results/workbench/index.html` to inspect the generated comparison. You can also pass the two original CSV files to reproduce the included offline report. The workbench rejects structurally invalid snapshots and retains the source hash and audit metadata.

## Project files

| File | Purpose |
| --- | --- |
| `resumable_catalogue.py` | Checkpointed collector and audited publication |
| `catalogue.py` | HTML parser and original one-pass collection |
| `snapshot_audit.py` | Validation and source summaries |
| `catalogue_workbench.py` | Normalisation, comparison and offline report generation |
| `workbench/` | Interactive catalogue and recorded historical data |
| `test_workbench.py` | Recovery, retry and comparison regression tests |
| `browser_review.py` | Browser interaction checks and screenshot generation |
| `generated_data/` | Original February 2024 exports |
| `section_solutions/` | Earlier scraper and notebook |

The [previous live verification](https://github.com/LeonardLeo/Automated-Book-Data-Extraction/actions/runs/47638508278) collected 1,000 distinct books on 6 December 2026 with the one-pass collector. The resumable collector's recovery and retry paths are tested using artificial HTML and controlled request failures; a fresh full live collection is not part of the offline workbench verification.

The scraper is specific to Books to Scrape. It does not schedule recurring collections, and a changed site structure may require updates to the parser.
