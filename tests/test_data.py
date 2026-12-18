import numpy as np
import pandas as pd

from procaudit.data import (drop_cross_file_repeats, find_header, load_all, load_file,
                            match_columns, normalise_header, parse_amount, period_from_name)


def test_normalise_header():
    assert normalise_header("Amount (€) incl. VAT") == " amount € incl vat "


def test_amount_prefers_gross_and_skips_vat_amount():
    headers = ["PO No", "Supplier", "Net Amount", "VAT Amount", "Gross Amount"]
    m = match_columns(headers)
    assert m["amount"][0] == 4          # gross first
    assert 3 not in m["amount"]         # VAT amount never used as the order value
    assert m["supplier"] == [1]


def test_po_alias_does_not_match_purpose_or_postcode():
    m = match_columns(["Supplier", "Supplier Postcode", "Purpose", "Value"])
    assert m["description"] == [2]
    assert "po_number" not in m


def test_find_header_below_title_rows():
    raw = pd.DataFrame([["Purchase orders 2024", None], [None, None],
                        ["Supplier", "Value (€)"], ["A Ltd", 25000]])
    row, mapping = find_header(raw)
    assert row == 2 and mapping["supplier"] == [0]


def test_parse_amount():
    out = parse_amount(pd.Series(["€20,500.00", "(1,000)", "n/a", 30000, " 21 000 ", None]))
    expected = [20500.0, -1000.0, np.nan, 30000.0, 21000.0, np.nan]
    np.testing.assert_array_equal(out.to_numpy(), np.array(expected))


def test_period_from_name():
    assert period_from_name("Purchase Orders over €20,000 - Q1 2024") == (2024, 1)
    assert period_from_name("2024 Q4 Purchase Orders") == (2024, 4)
    assert period_from_name("Report of POs in excess of €20,000, Q3 2023") == (2023, 3)
    assert period_from_name("Purchase Orders for €20,000 or above, Quarter 2, 2025") == (2025, 2)
    assert period_from_name("Purchase Orders in excess of €20k 1st Quarter 2020") == (2020, 1)
    assert period_from_name("Payments to Suppliers 1 July - 30 September 2018") == (2018, 3)
    assert period_from_name("Purchase Orders issued over €20,000 in value - 2023") == (2023, None)
    assert period_from_name("Payments YTD 30 June 2018") == (2018, None)


def test_load_file_excel_with_title_rows(raw_folder):
    df, rep = load_file(raw_folder / "Dept A" / "PO over 20k 2024.xlsx", "Dept A")
    assert rep["status"] == "ok"
    assert len(df) == 9                      # total line dropped
    assert rep["dropped_totals"] == 1
    assert df["amount"].iloc[1] == 37500.5   # gross column, not VAT
    assert df["quarter"].tolist() == [1, 1, 1, 2, 2, 3, 4, 4, 4]


def test_load_file_csv_quarter_from_name(raw_folder):
    df, rep = load_file(raw_folder / "Dept B" / "Purchase Orders Quarter 1, 2024.csv", "Dept B")
    assert len(df) == 2 and rep["dropped_non_positive"] == 1
    assert set(df["quarter"]) == {1} and set(df["year"]) == {2024}


def test_cross_file_repeats_only_across_files():
    df = pd.DataFrame({"department": "D", "supplier_raw": "A", "amount": 25000.0,
                       "description": "x", "po_number": "", "po_date": pd.NaT,
                       "source_file": ["f1", "f1", "f2"]})
    df["year"], df["quarter"] = 2024, 1
    kept, dropped = drop_cross_file_repeats(df)
    assert dropped == 1 and len(kept) == 2   # the in-file repeat stays


def test_same_order_in_another_quarter_is_not_a_repeat():
    df = pd.DataFrame({"department": "D", "supplier_raw": "A", "amount": 25000.0,
                       "description": "x", "po_number": "", "po_date": pd.NaT, "year": 2024,
                       "quarter": [1, 2], "source_file": ["q1", "q2"]})
    kept, dropped = drop_cross_file_repeats(df)
    assert dropped == 0


def test_year_to_date_copy_dropped_in_favour_of_quarterly_file():
    df = pd.DataFrame({"department": "D", "supplier_raw": "A", "amount": 25000.0,
                       "description": "x", "po_number": "", "po_date": pd.NaT, "year": 2024,
                       "quarter": [1, None], "source_file": ["q1", "ytd"]})
    df["quarter"] = df["quarter"].astype("Int64")
    kept, dropped = drop_cross_file_repeats(df)
    assert dropped == 1 and kept["source_file"].tolist() == ["q1"]


def test_load_all(raw_folder):
    orders, report = load_all(raw_folder)
    assert len(orders) == 13
    assert orders["po_id"].tolist() == list(range(1, 14))
    assert set(orders["department"]) == {"Dept A", "Dept B"}
