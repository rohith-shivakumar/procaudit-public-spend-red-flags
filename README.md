# Public spend red flags: audit analytics on Irish purchase orders

This project takes the purchase orders that Irish Government departments publish, cleans and combines them into one dataset, and runs six audit checks in SQL to find orders worth a closer look: possible duplicates, dominant suppliers, year-end spending spikes, round amounts, vague descriptions and unusually large orders. Every order gets a simple risk score (the number of checks it meets), and the highest-scoring orders become a short review list with a findings memo and a Power BI dashboard.

This is the kind of work an internal audit or risk team does before an audit: use all the data to decide where to look, instead of picking a random sample.

## Problem

A department may place hundreds of large orders a year. An auditor cannot check them all. The question is: **which orders should be checked first, and why?**

The checks here are simple, explainable rules. A flag does not mean anything is wrong. It means "there is a reason to look at this order". An order that meets several checks goes to the top of the list.

## Data

Irish Government departments publish details of every purchase order of €20,000 or more, quarterly in arrears, on gov.ie. This project uses the files from four departments for 2023-2024. The exact pages and files are listed in [`DATA_SOURCES.md`](DATA_SOURCES.md). The data is not stored in this repo.

The files are messy, which is part of the work:

- every department uses its own layout and column names ("Supplier Name", "Vendor", "Payee"; "Amount (€) incl. VAT", "Value", "Total");
- many sheets have title rows above the real header;
- files come as Excel, CSV, ODS and sometimes PDF;
- some files have order dates, others only say the quarter in the file name;
- the same supplier is spelt in different ways ("ABC Ltd", "A.B.C. Limited", "abc ltd.").

Limits of the data:

- Only orders of €20,000 or more are published, so splitting orders to stay under an approval limit cannot be tested.
- Some orders may be withheld under Freedom of Information rules.
- A purchase order is a commitment to buy, not a payment.

## The checks

Each check is one SQL file in [`sql/flags/`](sql/flags). All thresholds live in [`src/procaudit/config.py`](src/procaudit/config.py).

| Check | Rule | Why an auditor cares |
|---|---|---|
| Possible duplicate | Same department, same supplier, same amount, same quarter | The same invoice may have been ordered or paid twice |
| Dominant supplier | One supplier gets ≥ 25 % of a department's yearly spend (departments with ≥ 10 orders that year) | Dependence on one supplier; was the contract competitively tendered? |
| Year-end spike | Q4 order in a year where Q4 spend ≥ 1.5 × the Q1-Q3 average | "Use it or lose it" budget spending at year end |
| Round amount | Exact multiple of €5,000 | Real invoices rarely land on round numbers; may be an estimate |
| Vague description | Empty, or only "services", "consultancy", "goods" ... | Nobody can tell what was bought |
| Large order | Top 5 % of order values in that department | The biggest orders carry the most money at risk |

There are also insight queries in [`sql/insights/`](sql/insights): spend by department and quarter, top suppliers, supplier concentration, Q4 ratio per department, and suppliers used by three or more departments (candidates for a shared contract, which is a savings point rather than a risk).

A Benford's Law first-digit test is included as an exploratory extra. Because the €20,000 cut-off removes most amounts starting with 1, it is reported as a comparison only, not as evidence.

## Approach

1. **Load** ([`data.py`](src/procaudit/data.py)). Find the header row in every sheet, match column names to a standard set using a list of aliases, parse amounts such as "€20,500.00", take the year and quarter from the order date or the file name, and drop total lines, blank rows and credit notes. If the same order appears in two files of one department (for example a year-to-date file and a quarterly file), it is kept once. Every file gets a line in `reports/load_report.csv` saying what was kept and dropped.
2. **Match suppliers** ([`suppliers.py`](src/procaudit/suppliers.py)). Normalise names (lower case, no punctuation or accents, no "Ltd" / "Limited" / "DAC" / "Teoranta"), then fuzzy-match them with rapidfuzz so spelling variants share one supplier ID. All groups are written to `reports/supplier_groups.csv` for checking.
3. **SQL** ([`checks.py`](src/procaudit/checks.py)). Load the clean table into SQLite and run the six flag queries and the insight queries.
4. **Score.** Risk score = number of checks met (0-6). Sort by score, then value, and take the top 20 for review.
5. **Report.** Results tables, figures, a draft findings memo and flat files for Power BI.

Tests in [`tests/`](tests) cover the loader on messy files, supplier matching, every SQL check on small hand-made examples, and a full end-to-end run.

## Results

All numbers are in [`reports/results.md`](reports/results.md), the review list is [`reports/review_top20.csv`](reports/review_top20.csv), and the draft memo is [`reports/findings_memo.md`](reports/findings_memo.md).

![Orders flagged by each check](reports/figures/flags_by_check.png)

![Spend per quarter by department](reports/figures/spend_by_quarter.png)

![Top suppliers](reports/figures/top_suppliers.png)

## Power BI dashboard

Three pages built from `reports/powerbi/`: overview, orders for review, and suppliers. The layout and DAX measures are in [`powerbi/DASHBOARD_SPEC.md`](powerbi/DASHBOARD_SPEC.md).

## Limitations

- Only published orders of €20,000 or more are in scope.
- The rules are simple and will flag legitimate orders, such as fixed quarterly payments (duplicates) or a long-term framework supplier (dominant supplier). That is expected: they decide where to look, not what is wrong.
- Fuzzy name matching can join two different suppliers with very similar names, or miss a heavily abbreviated variant. The supplier groups file is there to check this.
- Thresholds (25 %, 1.5 ×, €5,000, top 5 %) are judgement calls. They are in one config file so they are easy to change.

## Project structure

```
data/raw/<Department>/     downloaded files (not in repo)
sql/schema.sql             table definition
sql/flags/                 one query per red-flag check
sql/insights/              summary queries
src/procaudit/             loader, supplier matching, checks, Benford, plots, reports
scripts/run_all.py         runs the whole pipeline
notebooks/01_explore.ipynb data exploration
tests/                     pytest suite
reports/                   results, review list, memo, figures, Power BI files
powerbi/                   dashboard spec (and the .pbix)
```

## How to run

Python 3.11.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows: .venv\Scripts\python.exe -m pip ...
.venv/bin/pip install -e .
```

Download the files listed in `DATA_SOURCES.md` into `data/raw/<Department>/`, then:

```bash
python -m procaudit.data      # check every file loads and see what was kept
python -m pytest -q tests
python scripts/run_all.py     # under a minute
```

## Licence

Code: MIT. Data: published by Irish Government departments on gov.ie.
