from procaudit import checks
from tests.conftest import make_orders


def flagged(rows, tmp_path, name):
    orders = make_orders(rows)
    con = checks.build_database(orders, tmp_path / "t.db")
    f = checks.run_flags(con)
    con.close()
    return sorted(f.loc[f[name] == 1, "po_id"].tolist())


def test_possible_duplicate_same_quarter_only(tmp_path):
    rows = [("D", 2024, 1, "A", "x", 21345.67),
            ("D", 2024, 1, "A", "y", 21345.67),   # pair with 1
            ("D", 2024, 3, "A", "z", 21345.67),   # same amount, other quarter
            ("E", 2024, 1, "A", "x", 21345.67),   # other department
            ("D", 2024, 1, "B", "x", 21345.67)]   # other supplier
    assert flagged(rows, tmp_path, "possible_duplicate") == [1, 2]


def test_round_amount(tmp_path):
    rows = [("D", 2024, 1, "A", "x", 25000.0), ("D", 2024, 1, "A", "x", 25000.01),
            ("D", 2024, 1, "A", "x", 22000.0), ("D", 2024, 1, "A", "x", 100000.0)]
    assert flagged(rows, tmp_path, "round_amount") == [1, 4]


def test_vague_description(tmp_path):
    rows = [("D", 2024, 1, "A", "Services", 21000), ("D", 2024, 1, "A", " consultancy. ", 21000),
            ("D", 2024, 1, "A", "", 21000), ("D", 2024, 1, "A", "Translation of reports", 21000)]
    assert flagged(rows, tmp_path, "vague_description") == [1, 2, 3]


def test_year_end_spike(tmp_path):
    rows = [("D", 2024, 1, "A", "x", 30000), ("D", 2024, 2, "A", "x", 30000),
            ("D", 2024, 3, "A", "x", 30000), ("D", 2024, 4, "A", "x", 50000),
            ("E", 2024, 1, "A", "x", 30000), ("E", 2024, 2, "A", "x", 30000),
            ("E", 2024, 3, "A", "x", 30000), ("E", 2024, 4, "A", "x", 40000)]
    assert flagged(rows, tmp_path, "year_end_spike") == [4]   # 50k >= 1.5 x 30k; 40k is not


def test_dominant_supplier(tmp_path):
    rows = [("D", 2024, 1, "Big", "x", 100000)] + \
           [("D", 2024, 1, f"S{i}", "x", 20000) for i in range(10)]
    assert flagged(rows, tmp_path, "dominant_supplier") == [1]   # 100k of 300k = 33 %


def test_large_order(tmp_path):
    rows = [("D", 2024, 1, f"S{i}", "x", 20000 + i * 100) for i in range(40)]
    assert flagged(rows, tmp_path, "large_order") == [39, 40]    # top 5 % of 40 orders


def test_score_and_review_list(tmp_path):
    orders = make_orders([("D", 2024, 1, "A", "Services", 25000.0),
                          ("D", 2024, 1, "A", "Services", 25000.0),
                          ("D", 2024, 1, "B", "Translation", 21345.67)])
    con = checks.build_database(orders, tmp_path / "t.db")
    scored = checks.score(orders, checks.run_flags(con))
    con.close()
    assert scored["risk_score"].tolist()[:2] == [3, 3]   # duplicate + round + vague
    assert "possible duplicate" in scored.loc[0, "reasons"]
    review = checks.review_list(scored)
    assert review["po_id"].tolist() == [1, 2]
