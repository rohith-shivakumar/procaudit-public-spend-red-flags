"""Benford's Law first-digit test (exploratory only).

In many sets of real financial amounts, the leading digit is 1 about 30 % of the time and
9 under 5 % of the time: P(d) = log10(1 + 1/d). Made-up numbers often do not follow this.

Important limit for this data: only orders of EUR 20,000 or more are published. Every
amount between 20,000 and 99,999 starts with 2-9, so the cut-off itself pushes the
digits away from Benford. The result is shown as a comparison, not as evidence of
anything, and the differences between departments are more useful than the absolute fit.
"""
import numpy as np
import pandas as pd

DIGITS = np.arange(1, 10)
EXPECTED = np.log10(1 + 1 / DIGITS)

# Nigrini's mean absolute deviation bands for the first-digit test.
MAD_BANDS = [(0.006, "close conformity"), (0.012, "acceptable conformity"),
             (0.015, "marginal conformity"), (np.inf, "nonconformity")]


def first_digit(amounts):
    a = np.asarray(amounts, dtype=float)
    a = a[a > 0]
    return (a / 10 ** np.floor(np.log10(a))).astype(int)


def benford_table(amounts):
    """Observed vs expected first-digit shares."""
    d = first_digit(amounts)
    counts = np.array([(d == k).sum() for k in DIGITS])
    observed = counts / counts.sum() if counts.sum() else np.zeros(9)
    return pd.DataFrame({"digit": DIGITS, "count": counts, "observed": observed,
                         "expected": EXPECTED})


def mad(table):
    return float(np.mean(np.abs(table["observed"] - table["expected"])))


def conformity(mad_value):
    for limit, label in MAD_BANDS:
        if mad_value <= limit:
            return label
    return MAD_BANDS[-1][1]


def by_department(orders, min_orders=100):
    """MAD per department (departments with fewer orders are skipped: too few to judge)."""
    rows = []
    for dept, g in orders.groupby("department"):
        if len(g) < min_orders:
            continue
        m = mad(benford_table(g["amount"]))
        rows.append({"department": dept, "orders": len(g), "mad": m, "conformity": conformity(m)})
    return pd.DataFrame(rows, columns=["department", "orders", "mad", "conformity"])
