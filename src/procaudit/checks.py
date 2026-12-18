"""Load orders into SQLite, run the SQL red-flag checks and score every order.

Each check is one file in sql/flags/ that returns the po_id of every order it flags.
The risk score of an order is simply the number of checks that flagged it, so it is
easy to explain: a score of 3 means three separate reasons to look at the order.
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

from procaudit import config

ORDER_COLUMNS = ["po_id", "department", "source_file", "po_number", "po_date", "year", "quarter",
                 "quarter_index", "supplier_raw", "supplier_id", "supplier", "description", "amount"]


def sql_params():
    """Named parameters used by the SQL files, taken from config."""
    return {
        "dup_gap": config.DUPLICATE_MAX_QUARTER_GAP,
        "dominant_share": config.DOMINANT_SUPPLIER_SHARE,
        "dominant_min_orders": config.DOMINANT_MIN_DEPT_ORDERS,
        "year_end_ratio": config.YEAR_END_RATIO,
        "round_multiple": config.ROUND_AMOUNT_MULTIPLE,
        "vague_json": json.dumps(config.VAGUE_DESCRIPTIONS),
        "large_pct_rank": config.LARGE_ORDER_PCT_RANK,
    }


def _bind(sql, params):
    """Only the parameters this query uses, so each query's inputs are explicit."""
    return {k: v for k, v in params.items() if f":{k}" in sql}


def build_database(orders, db_path=None):
    """Create the SQLite database from the cleaned orders. Returns an open connection."""
    db_path = Path(db_path or config.DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    df = orders[ORDER_COLUMNS].copy()
    df["po_date"] = pd.to_datetime(df["po_date"]).dt.strftime("%Y-%m-%d").fillna("")
    # Every column, not only the numeric ones: real files have blank descriptions and
    # order numbers, and sqlite3 cannot bind pandas' NA.
    df = df.astype("object").where(df.notna(), None)
    con.executemany(f"INSERT INTO orders ({', '.join(ORDER_COLUMNS)}) VALUES "
                    f"({', '.join('?' * len(ORDER_COLUMNS))})",
                    df.itertuples(index=False, name=None))
    con.commit()
    return con


def run_flags(con):
    """Run every sql/flags/*.sql. Returns a DataFrame: po_id + one 0/1 column per flag."""
    params = sql_params()
    ids = pd.read_sql_query("SELECT po_id FROM orders ORDER BY po_id", con)
    for name in config.FLAGS:
        sql = (config.SQL_DIR / "flags" / f"{name}.sql").read_text(encoding="utf-8")
        hit = pd.read_sql_query(sql, con, params=_bind(sql, params))["po_id"]
        ids[name] = ids["po_id"].isin(hit).astype(int)
    return ids


def run_insights(con):
    """Run every sql/insights/*.sql. Returns {file stem: DataFrame}."""
    params = sql_params()
    out = {}
    for path in sorted((config.SQL_DIR / "insights").glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        out[path.stem] = pd.read_sql_query(sql, con, params=_bind(sql, params))
    return out


def score(orders, flags):
    """Join flags onto orders, add risk_score and a plain-English list of reasons."""
    df = orders.merge(flags, on="po_id", how="left")
    names = list(config.FLAGS)
    df["risk_score"] = df[names].sum(axis=1)
    short = {"possible_duplicate": "possible duplicate", "dominant_supplier": "dominant supplier",
             "year_end_spike": "year-end spike", "round_amount": "round amount",
             "vague_description": "vague description", "large_order": "large order"}
    df["reasons"] = df[names].apply(
        lambda r: "; ".join(short[n] for n in names if r[n] == 1), axis=1)
    return df


def review_list(scored, n=None):
    """The orders an auditor should look at first: highest score, then highest value."""
    n = n or config.TOP_N_REVIEW
    cols = ["po_id", "department", "year", "quarter", "supplier", "description", "amount",
            "risk_score", "reasons", "source_file"]
    top = scored[scored["risk_score"] > 0].sort_values(["risk_score", "amount"],
                                                       ascending=[False, False])
    return top[cols].head(n).reset_index(drop=True)


def flag_summary(scored):
    """Orders and value caught by each check."""
    rows = []
    total_n, total_v = len(scored), scored["amount"].sum()
    for name, desc in config.FLAGS.items():
        hit = scored[scored[name] == 1]
        rows.append({"check": name, "rule": desc, "orders": len(hit),
                     "pct_orders": 100 * len(hit) / total_n,
                     "value": hit["amount"].sum(), "pct_value": 100 * hit["amount"].sum() / total_v})
    return pd.DataFrame(rows)


def score_distribution(scored):
    return (scored.groupby("risk_score").agg(orders=("po_id", "size"), value=("amount", "sum"))
                  .reset_index())
