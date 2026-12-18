"""Load the published purchase-order files into one clean table.

Each department publishes its own files with its own layout: different column names,
title rows above the header, several sheets, sometimes PDF instead of Excel. This module
finds the header row in every sheet, maps the columns to one standard set, parses the
amounts and works out the year and quarter of every order.

Run `python -m procaudit.data` to load everything in data/raw/ and print a summary.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

from procaudit import config

STANDARD_COLUMNS = ["po_id", "department", "source_file", "po_number", "po_date", "year",
                    "quarter", "quarter_index", "supplier_raw", "description", "amount"]
MAPPED_ORDER = ["amount", "supplier", "description", "po_date", "po_number"]


# ---------------------------------------------------------------- column matching

def normalise_header(text):
    """'Amount (€) incl. VAT' -> ' amount € incl vat ' (padded so whole-word checks work)."""
    text = str(text).lower().replace("\n", " ")
    text = re.sub(r"[^a-z0-9€]+", " ", text)
    return f" {' '.join(text.split())} "


def _alias_rank(header, aliases):
    """Position of the first alias found in the header as whole words, or None."""
    for rank, alias in enumerate(aliases):
        if normalise_header(alias) in header or (alias == "€" and "€" in header):
            return rank
    return None


def match_columns(headers):
    """Map standard column names to positions in `headers`. Returns {std_name: [positions]}.

    Amount gets a ranked list of candidates (best first) because the first match is not
    always numeric; every other column gets its single best match.
    """
    norm = [normalise_header(h) for h in headers]
    taken = set()
    mapping = {}
    for std in MAPPED_ORDER:
        aliases = config.COLUMN_ALIASES[std]
        candidates = []
        for pos, h in enumerate(norm):
            if pos in taken or not h.strip():
                continue
            if std == "amount" and _alias_rank(h, config.AMOUNT_EXCLUDE) is not None:
                continue
            rank = _alias_rank(h, aliases)
            if rank is not None:
                candidates.append((rank, pos))
        if not candidates:
            continue
        candidates.sort()
        if std == "amount":
            mapping[std] = [pos for _, pos in candidates]
            taken.add(candidates[0][1])
        else:
            mapping[std] = [candidates[0][1]]
            taken.add(candidates[0][1])
    return mapping


def find_header(raw):
    """Find the header row in a sheet read with header=None. Returns (row, mapping) or None."""
    for row in range(min(config.HEADER_SEARCH_ROWS, len(raw))):
        mapping = match_columns(raw.iloc[row].tolist())
        if all(c in mapping for c in config.REQUIRED_COLUMNS):
            return row, mapping
    return None


# ---------------------------------------------------------------- value parsing

def parse_amount(values):
    """'€20,500.00' -> 20500.0, '(1,000)' -> -1000.0, text -> NaN. Numbers pass through."""
    def one(v):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return np.nan
        if isinstance(v, (int, float, np.integer, np.floating)):
            return float(v)
        s = str(v).strip()
        negative = s.startswith("(") and s.endswith(")")
        s = re.sub(r"[€,\s()]|eur", "", s, flags=re.IGNORECASE)
        try:
            out = float(s)
        except ValueError:
            return np.nan
        return -out if negative else out
    return pd.Series([one(v) for v in values], index=getattr(values, "index", None), dtype=float)


MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}


def period_from_name(name):
    """Year and quarter written in a file name. Returns (year, quarter); either may be None.

    Handles 'Q1 2024', '2024 Q4', '2024-Q2', 'Quarter 3, 2025', '1st Quarter 2020' and
    month ranges such as '1 July - 30 September 2018'.
    """
    s = str(name).lower().replace("_", " ")
    years = re.findall(r"(?<!\d)(20\d{2})(?!\d)", s)
    year = int(years[-1]) if years else None
    patterns = [r"(?<![a-z])q\s*-?\s*([1-4])(?!\d)", r"quarter\s*([1-4])(?!\d)",
                r"(?<!\d)([1-4])(?:st|nd|rd|th)?\s+quarter"]
    for pat in patterns:
        m = re.search(pat, s)
        if m:
            return year, int(m.group(1))
    months = [MONTHS[w] for w in re.findall(r"[a-z]+", s) if w in MONTHS]
    if "ytd" not in s and months:
        return year, (months[0] - 1) // 3 + 1
    return year, None


# ---------------------------------------------------------------- reading files

def read_tables(path):
    """All raw tables in a file (one per sheet, or all PDF tables stacked), header=None."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in (".xlsx", ".xls", ".ods"):
        engine = {".xlsx": "openpyxl", ".xls": "xlrd", ".ods": "odf"}[ext]
        sheets = pd.read_excel(path, sheet_name=None, header=None, engine=engine)
        return list(sheets.values())
    if ext == ".csv":
        for enc in ("utf-8-sig", "cp1252", "latin-1"):
            try:
                return [pd.read_csv(path, header=None, dtype=str, encoding=enc,
                                    skip_blank_lines=False, on_bad_lines="skip")]
            except UnicodeDecodeError:
                continue
    if ext == ".pdf":
        import pdfplumber
        rows = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                for table in page.extract_tables():
                    rows.extend(table)
        if not rows:
            return []
        width = max(len(r) for r in rows)
        return [pd.DataFrame([list(r) + [None] * (width - len(r)) for r in rows])]
    return []


def _clean_text(series):
    out = series.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
    return out.fillna("")


def load_file(path, department):
    """Read one file into the standard columns. Returns (orders, report_row)."""
    path = Path(path)
    report = {"department": department, "file": path.name, "status": "ok", "sheets_used": 0,
              "rows_read": 0, "rows_kept": 0, "dropped_no_amount": 0, "dropped_no_supplier": 0,
              "dropped_totals": 0, "dropped_non_positive": 0, "columns_found": ""}
    try:
        tables = read_tables(path)
    except Exception as exc:          # a broken file should not stop the whole run
        report["status"] = f"could not read: {exc.__class__.__name__}"
        return pd.DataFrame(columns=STANDARD_COLUMNS), report

    name_year, name_quarter = period_from_name(path.stem)
    parts, found = [], set()
    for raw in tables:
        hit = find_header(raw)
        if hit is None:
            continue
        row, mapping = hit
        body = raw.iloc[row + 1:].reset_index(drop=True)

        # Use the first amount candidate that is mostly numeric.
        amount = None
        for pos in mapping["amount"]:
            parsed = parse_amount(body.iloc[:, pos])
            if parsed.notna().mean() >= 0.5:
                amount = parsed
                break
        if amount is None:
            continue

        out = pd.DataFrame({"amount": amount})
        for std in ["supplier", "description", "po_number"]:
            out[std if std != "supplier" else "supplier_raw"] = (
                _clean_text(body.iloc[:, mapping[std][0]]) if std in mapping else "")
        out["po_date"] = (pd.to_datetime(body.iloc[:, mapping["po_date"][0]], errors="coerce",
                                         dayfirst=True, format="mixed")
                          if "po_date" in mapping else pd.NaT)
        found.update(mapping)
        report["sheets_used"] += 1
        report["rows_read"] += len(out)

        # Drop blank lines, total lines and credit notes.
        empty = out["amount"].isna() & (out["supplier_raw"] == "")
        out = out[~empty]
        no_amount = out["amount"].isna()
        no_supplier = out["supplier_raw"] == ""
        totals = out["supplier_raw"].str.lower().str.contains(r"\btotal\b", regex=True)
        report["dropped_no_amount"] += int(no_amount.sum())
        report["dropped_no_supplier"] += int((no_supplier & ~no_amount).sum())
        report["dropped_totals"] += int((totals & ~no_amount & ~no_supplier).sum())
        out = out[~no_amount & ~no_supplier & ~totals]
        non_pos = out["amount"] <= 0
        report["dropped_non_positive"] += int(non_pos.sum())
        parts.append(out[~non_pos])

    if not parts:
        report["status"] = "no header found" if tables else "no tables"
        return pd.DataFrame(columns=STANDARD_COLUMNS), report

    df = pd.concat(parts, ignore_index=True)
    df["po_date"] = pd.to_datetime(df["po_date"], errors="coerce")
    df.loc[(df["po_date"].dt.year < 2000) | (df["po_date"].dt.year > 2035), "po_date"] = pd.NaT

    # Period: the order date if there is one, otherwise the file name.
    df["year"] = df["po_date"].dt.year.astype("Int64")
    df["quarter"] = df["po_date"].dt.quarter.astype("Int64")
    if name_year is not None:
        df["year"] = df["year"].fillna(name_year)
    if name_quarter is not None:
        df["quarter"] = df["quarter"].fillna(name_quarter)
    df["quarter_index"] = df["year"] * 4 + df["quarter"] - 1

    df["department"] = department
    df["source_file"] = path.name
    df["po_id"] = None
    report["rows_kept"] = len(df)
    report["columns_found"] = ",".join(c for c in MAPPED_ORDER if c in found)
    return df[STANDARD_COLUMNS], report


def drop_cross_file_repeats(df):
    """Some departments publish a year-to-date file and quarterly files covering the same
    orders. A row that appears identically in two files of one department is kept only
    from the first file. Repeats inside one file are kept: those are what the duplicate
    check is for. The same order in two different quarters is a new order, not a repeat.

    Two passes:
    1. same order, same year and quarter, in two files -> keep the first file's copy;
    2. an order from a file with no quarter (a year-to-date or annual file) that also
       appears with a known quarter in another file -> keep the quarterly copy.
    """
    base = ["department", "supplier_raw", "amount", "description", "po_number", "po_date", "year"]

    def keys(cols):
        return df[cols].astype("string").fillna("").agg("|".join, axis=1)

    k1 = keys(base + ["quarter"])
    first_file = df.groupby(k1)["source_file"].transform("min")
    keep = df["source_file"] == first_file

    k2 = keys(base)
    known = df["quarter"].notna() & keep
    files_with_quarter = df[known].groupby(k2[known])["source_file"].agg(set)
    no_q = df["quarter"].isna() & keep
    for i in df.index[no_q]:
        other = files_with_quarter.get(k2[i], set()) - {df.at[i, "source_file"]}
        if other:
            keep[i] = False
    return df[keep].reset_index(drop=True), int((~keep).sum())


def load_all(raw_dir=None):
    """Load every file under raw_dir/<Department>/. Returns (orders, load_report)."""
    raw_dir = Path(raw_dir or config.RAW_DIR)
    frames, reports = [], []
    for dept_dir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        for path in sorted(dept_dir.rglob("*")):
            if path.suffix.lower() in config.FILE_TYPES and not path.name.startswith("~$"):
                df, rep = load_file(path, dept_dir.name)
                frames.append(df)
                reports.append(rep)
    report = pd.DataFrame(reports)
    if not frames or all(f.empty for f in frames):
        raise ValueError(f"no purchase orders found under {raw_dir}")
    orders = pd.concat([f for f in frames if not f.empty], ignore_index=True)
    orders, repeats = drop_cross_file_repeats(orders)
    orders = orders.sort_values(["department", "quarter_index", "source_file"],
                                kind="stable").reset_index(drop=True)
    orders["po_id"] = np.arange(1, len(orders) + 1)
    report.attrs["cross_file_repeats"] = repeats
    return orders, report


def summary(orders, report):
    lines = [f"files read: {len(report)}, usable: {(report['status'] == 'ok').sum()}",
             f"orders kept: {len(orders):,}, total value EUR {orders['amount'].sum():,.0f}",
             f"rows dropped as repeats across files: {report.attrs.get('cross_file_repeats', 0)}",
             f"orders without a quarter: {orders['quarter'].isna().sum()}"]
    bad = report[report["status"] != "ok"]
    if len(bad):
        lines.append("files NOT used:")
        lines += [f"  {r.department}/{r.file}: {r.status}" for r in bad.itertuples()]
    by_dept = orders.groupby("department").agg(orders=("po_id", "size"), value=("amount", "sum"),
                                               first=("quarter_index", "min"),
                                               last=("quarter_index", "max"))
    for col in ("first", "last"):
        by_dept[col] = by_dept[col].map(lambda q: "-" if pd.isna(q) else f"{int(q) // 4} Q{int(q) % 4 + 1}")
    by_dept["value"] = by_dept["value"].map(lambda v: f"EUR {v:,.0f}")
    lines.append(by_dept.to_string())
    return "\n".join(lines)


if __name__ == "__main__":
    o, r = load_all()
    print(r.drop(columns=["status"]).to_string(index=False))
    print()
    print(summary(o, r))
