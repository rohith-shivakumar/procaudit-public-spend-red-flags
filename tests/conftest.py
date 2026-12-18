import pandas as pd
import pytest


def make_orders(rows):
    """rows: list of (department, year, quarter, supplier, description, amount)."""
    df = pd.DataFrame(rows, columns=["department", "year", "quarter", "supplier", "description",
                                     "amount"])
    df["po_id"] = range(1, len(df) + 1)
    df["source_file"] = "test.xlsx"
    df["po_number"] = ""
    df["po_date"] = pd.NaT
    df["year"] = df["year"].astype("Int64")
    df["quarter"] = df["quarter"].astype("Int64")
    df["quarter_index"] = df["year"] * 4 + df["quarter"] - 1
    df["supplier_raw"] = df["supplier"]
    df["supplier_id"] = df["supplier"].astype("category").cat.codes + 1
    return df


@pytest.fixture
def raw_folder(tmp_path):
    """A small raw-data folder with two departments in different, messy layouts."""
    raw = tmp_path / "raw"
    # Department A: Excel, title rows above the header, dates, gross and VAT columns.
    a = raw / "Dept A"
    a.mkdir(parents=True)
    rows = [["Department A - Purchase Orders over €20,000", None, None, None, None, None],
            ["Published quarterly in arrears", None, None, None, None, None],
            [None] * 6,
            ["PO Number", "PO Date", "Supplier Name", "Description", "VAT Amount",
             "Amount (€) incl. VAT"]]
    data = [
        ["1001", "15/01/2024", "Acme Consulting Ltd", "IT strategy review", 4600, 24600.0],
        ["1002", "20/02/2024", "ACME Consulting Limited", "IT strategy review phase 2", 7000, 37500.5],
        ["1003", "03/03/2024", "Beta Cleaning", "Office cleaning", 5000, 30000.0],
        ["1004", "10/05/2024", "Gamma Print", "Services", 4000, 21345.67],
        ["1005", "11/05/2024", "Gamma Print", "Leaflets", 4000, 21345.67],
        ["1006", "01/08/2024", "Delta Ltd", "Furniture", 9000, 48210.0],
        ["1007", "05/11/2024", "Acme Consulting Ltd.", "IT support", 8000, 99000.0],
        ["1008", "06/11/2024", "Epsilon Teoranta", "Translation", 3000, 26000.0],
        ["1009", "07/12/2024", "Acme Consulting Ltd", "Consultancy", 9000, 120000.0],
        [None, None, "Total", None, None, 427991.84],
    ]
    pd.DataFrame(rows + data).to_excel(a / "PO over 20k 2024.xlsx", header=False, index=False)
    # Department B: CSV per quarter, no dates (quarter from the file name), text amounts.
    b = raw / "Dept B"
    b.mkdir()
    pd.DataFrame({"Vendor": ["Acme Consulting Ltd", "Zeta Foods", "Zeta Foods"],
                  "Details": ["Strategy work", "Catering", "Catering"],
                  "Value": ["€25,000.00", "€ 22,100.10", "(1,000.00)"]}).to_csv(
        b / "Purchase Orders Quarter 1, 2024.csv", index=False)
    pd.DataFrame({"Vendor": ["Zeta Foods", "Acme Consulting Ltd"],
                  "Details": ["Catering", "Strategy work"],
                  "Value": ["22,100.10", "25,000"]}).to_csv(
        b / "Purchase Orders Q2 2024.csv", index=False)
    return raw
