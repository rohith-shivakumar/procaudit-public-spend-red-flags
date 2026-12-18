import pandas as pd

from procaudit.suppliers import assign_suppliers, group_names, normalise_name


def test_normalise_name():
    assert normalise_name("A.B.C. Ltd.") == normalise_name("ABC Limited") == "abc"
    assert normalise_name("Ó Briain & Sons Teoranta") == "o briain and sons"
    assert normalise_name("The Print Shop DAC") == "print shop"


def test_group_names_joins_variants_and_keeps_different_names_apart():
    names = ["acme consulting", "acme consultng", "acme consulting services",
             "dublin bus", "dublin port"]
    g = group_names(names)
    assert g["acme consulting"] == g["acme consultng"]
    assert g["dublin bus"] != g["dublin port"]


def test_assign_suppliers_display_name_is_most_common_spelling():
    orders = pd.DataFrame({"po_id": [1, 2, 3, 4],
                           "supplier_raw": ["Acme Ltd", "Acme Ltd", "ACME Limited", "Zeta"],
                           "amount": [1.0, 1.0, 1.0, 1.0], "department": "D"})
    out, table = assign_suppliers(orders)
    assert out["supplier_id"].nunique() == 2
    assert set(out.loc[out["supplier_raw"] != "Zeta", "supplier"]) == {"Acme Ltd"}
    assert table.loc[table["supplier"] == "Acme Ltd", "spellings"].item() == 2


def test_withheld_supplier_gets_label_and_one_group_per_order():
    # po_ids close together, so the keys would look alike to a fuzzy matcher
    orders = pd.DataFrame({"po_id": [17942, 17943, 3, 4],
                           "supplier_raw": ["*", " * ", "Acme Ltd", "-"],
                           "amount": [1.0, 1.0, 1.0, 1.0], "department": "D"})
    out, table = assign_suppliers(orders)
    assert out["supplier_id"].notna().all()
    held = out[out["po_id"].isin([17942, 17943])]
    assert set(held["supplier"]) == {"Supplier withheld (security)"}
    assert set(held["supplier_raw"]) == {"*", " * "}     # published value kept
    assert held["supplier_id"].nunique() == 2              # not treated as one supplier
    assert out.loc[out["po_id"] == 4, "supplier"].item() == "-"
