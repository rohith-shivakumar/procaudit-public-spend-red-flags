from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"            # one sub-folder per department, files inside
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "procaudit.db"
SQL_DIR = ROOT / "sql"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
POWERBI_DIR = REPORTS_DIR / "powerbi"

# File types the loader reads. PDF tables are read on a best-effort basis.
FILE_TYPES = [".xlsx", ".xls", ".csv", ".ods", ".pdf"]

# Every department labels its columns differently. Each standard column has a list of
# header words. A header matches if it contains one of them as whole words
# (case-insensitive, punctuation ignored). Earlier words in a list win, so "gross"
# beats "amount" when a file has both.
# If a new file is not recognised, add its header text here.
COLUMN_ALIASES = {
    "amount": ["incl vat", "including vat", "inc vat", "gross", "total value", "total amount",
               "po value", "order value", "value", "amount", "total", "€", "eur", "cost"],
    "supplier": ["supplier name", "name of supplier", "supplier", "vendor", "payee",
                 "contractor", "company", "suppid", "name"],
    "description": ["description", "details", "purpose", "goods", "services", "item", "category"],
    "po_date": ["po date", "order date", "date raised", "date issued", "date"],
    "po_number": ["po number", "po no", "po ref", "order number", "order no", "orderno", "reference", "po"],
}
# Header words that must never be read as the amount column.
AMOUNT_EXCLUDE = ["vat amount", "vat value", "vat rate", "vat only", "rate", "number", "no", "ref", "date"]
# A header row must contain at least these standard columns.
REQUIRED_COLUMNS = ["supplier", "amount"]
HEADER_SEARCH_ROWS = 25       # look for the header in the first rows of each sheet

# Words removed when comparing supplier names ("ABC Ltd." and "ABC Limited" are the same).
LEGAL_SUFFIXES = ["limited", "ltd", "plc", "dac", "uc", "clg", "teoranta", "teo", "llc",
                  "inc", "gmbh", "bv", "sa", "the", "t a", "ta"]
FUZZY_THRESHOLD = 93          # rapidfuzz token_sort_ratio, 0-100. Higher = stricter.

# Supplier names a department chose not to publish. Taoiseach prints "*" with a footnote:
# "The identity of the suppliers for these services is being withheld in the interests of
# safeguarding the..." (security). The published value is kept in supplier_raw; the display
# name says why it is missing. Each such order is its own supplier group, because two
# withheld orders may be from different companies.
WITHHELD_SUPPLIER_MARKERS = ["*"]
WITHHELD_SUPPLIER_LABEL = "Supplier withheld (security)"

# Publication threshold. Orders below it are not in the data at all.
PUBLICATION_THRESHOLD = 20_000

# Red-flag rules (each one is a SQL file in sql/ that returns po_id).
ROUND_AMOUNT_MULTIPLE = 5_000         # exactly 25,000.00 / 50,000.00 ...
DOMINANT_SUPPLIER_SHARE = 0.25        # one supplier gets >= 25 % of a department's yearly spend
DOMINANT_MIN_DEPT_ORDERS = 10         # ...and the department placed at least this many orders that year
YEAR_END_RATIO = 1.5                  # Q4 spend >= 1.5 x the average of Q1-Q3 in the same year
LARGE_ORDER_PCT_RANK = 0.95           # top 5 % of order values within a department
DUPLICATE_MAX_QUARTER_GAP = 0         # same supplier + same amount within this many quarters (0 = same quarter)
VAGUE_DESCRIPTIONS = ["", "services", "service", "goods", "consultancy", "consultancy services",
                      "professional services", "various", "misc", "miscellaneous", "other",
                      "general", "supplies", "n/a", "na", "-"]

FLAGS = {
    "possible_duplicate": "Same supplier and same amount in the same department and quarter",
    "dominant_supplier": "Supplier received at least 25 % of the department's spend that year",
    "year_end_spike": "Q4 order in a department-year where Q4 spend was at least 1.5 x the Q1-Q3 average",
    "round_amount": "Amount is an exact multiple of EUR 5,000",
    "vague_description": "Description is missing or too generic to tell what was bought",
    "large_order": "Order value is in the top 5 % for that department",
}

TOP_N_REVIEW = 20
