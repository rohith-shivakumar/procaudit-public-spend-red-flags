# Dev notes

Design decisions and why they were made. Data-specific fixes found during the first real run go at the bottom.

## Scope
- Four departments, 2023-2024. Two full years so a Q4 spike can be compared with the rest of the year, and four departments so suppliers shared across departments show up. More departments can be added by dropping files into a new folder under `data/raw/`; no code change needed unless the column names are new.
- Rule-based checks, not machine learning. There are no labels (nobody has marked which orders were wrong), and an auditor needs to explain every flag. "Same supplier, same amount, same quarter" is easy to defend; a model score is not.

## Loading
- Department folders, not a list of URLs in code. The folder name is the department label, so a renamed department does not break anything.
- Header detection: scan the first 25 rows of each sheet for a row that contains a supplier column and an amount column. Many gov.ie sheets have one to five title rows above the header.
- Column names are matched against alias lists in `config.py`, as whole words. Whole words matter: plain substring matching made "po" (PO number) match "Purpose" and "Postcode".
- Amount column priority: incl. VAT / gross / total value before plain "amount" or "value". Columns such as "VAT Amount" or "VAT Rate" are never used as the order value. If the first candidate is mostly not numeric, the next one is tried.
- Amounts like "€20,500.00", "21 000" and "(1,000.00)" are parsed. Zero and negative amounts (credit notes, corrections) are dropped and counted.
- Period: the order date if the file has one (read day-first, Irish format), otherwise the quarter in the file name ("Q1 2024", "Quarter 3, 2025", "1st Quarter 2020", "1 July - 30 September 2018"). A year-to-date or annual file without dates gets a year but no quarter.
- Cross-file repeats: a first version dropped rows that appeared in two files with the same supplier, amount and description. That wrongly removed a genuine repeat order in the next quarter (for example the same catering order in Q1 and Q2). Now the key includes year and quarter, and a row from a file with no quarter is only dropped if the same order appears with a known quarter in another file. Repeats inside one file are always kept: they are what the duplicate check looks for.
- A file that cannot be read or has no recognisable header is reported in `load_report.csv` and skipped; it does not stop the run.
- PDF tables are read with pdfplumber. This works for ruled tables; scanned PDFs will not load and are reported as "no tables".

## Supplier matching
- Normalise first (accents, punctuation, "&" to "and", legal suffixes, joined initials so "A.B.C." = "ABC"), then fuzzy match with `token_sort_ratio` at 93. Lower thresholds risk joining different firms with similar names: "abc consulting" and "abd consulting" score 92.9, just under the threshold, so going lower would join them. Check `supplier_groups.csv` after a real run.
- Only names sharing their first two characters are compared. It keeps the comparison fast and stops unrelated short names being joined.
- The display name of a group is its most common original spelling.

## Checks
- Duplicate window is the same quarter. A one-quarter window would flag every fixed quarterly payment (rent, licences) as a duplicate. It is a setting in config.py if a wider window is wanted.
- Year-end spike flags the Q4 orders of a department-year, and only tests years with orders in all of Q1-Q3, so a quarter with no published file does not create a false spike.
- Dominant supplier needs at least 10 orders in the department-year; otherwise a department with three orders always has a 33 % supplier.
- Large order uses PERCENT_RANK within each department, because "large" for one department is normal for another.
- Risk score is the count of flags. Weighting the checks was considered but every weight would be a guess; a count is transparent.
- Benford is kept out of the score. With a €20,000 floor, amounts from €10,000 to €19,999 are missing, so the first digit 1 is under-represented by construction.

## Testing
- Synthetic files in `tests/conftest.py` reproduce the messy cases: title rows, VAT columns, text amounts, a total line, a credit note, quarter only in the file name, and one supplier spelt four ways across two departments.
- Each SQL check has a small hand-made case where the expected flagged rows are known.

## Data fixes from the first real run
<!-- Header aliases added to config.py, files that would not load, anything surprising. -->
- Transport: supplier column is headed "SuppID(T)" and order number "OrderNo"; added `suppid` to supplier and `orderno` to po_number aliases.
- Children Q4 2024: supplier column is headed just "Name"; added `name` (last, lowest priority) to supplier aliases.
- Justice 2023 has an order with no description and some files have no order numbers; `checks.build_database` failed because sqlite3 cannot store pandas' NA. Fixed by converting missing values to NULL in every column, not only the numeric ones.
- Taoiseach Q4 2024 publishes one supplier as "*", withheld for security (footnote in the PDF). The name cleaned to nothing and got no supplier ID. Withheld names are now kept as published in `supplier_raw`, shown as "Supplier withheld (security)", and each such order is its own supplier group outside fuzzy matching, so the duplicate and dominant-supplier checks never treat two withheld orders as one company (`config.WITHHELD_SUPPLIER_MARKERS`).
- The same file has a second withheld order (ICT security services, EUR 32,917.88) that the PDF reader does not pick up; it is not in the data.
