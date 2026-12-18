"""Give every supplier one ID, even when its name is spelt differently.

The same company appears as 'ABC Ltd', 'A.B.C. Limited' and 'abc ltd.' across files and
departments. Without fixing this, supplier totals are split and the duplicate and
concentration checks miss cases. Two steps:

1. Normalise: lower case, remove accents and punctuation, '&' -> 'and', drop legal
   suffixes such as Ltd, Limited, DAC, Teoranta.
2. Fuzzy-match the normalised names (rapidfuzz token_sort_ratio) and join names that
   score at or above config.FUZZY_THRESHOLD into one group.
"""
import re
import unicodedata

import pandas as pd
from rapidfuzz import fuzz, process

from procaudit import config


def normalise_name(name):
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    words = [w for w in s.split() if w not in config.LEGAL_SUFFIXES]
    # Joined initials: 'a b c' -> 'abc', so 'A.B.C. Ltd' matches 'ABC Ltd'.
    joined, run = [], []
    for w in words + [None]:
        if w is not None and len(w) == 1:
            run.append(w)
            continue
        if run:
            joined.append("".join(run))
            run = []
        if w is not None:
            joined.append(w)
    return " ".join(joined)


class _UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def group_names(norm_names, threshold=None):
    """Map each distinct normalised name to a group number."""
    threshold = config.FUZZY_THRESHOLD if threshold is None else threshold
    names = sorted(set(n for n in norm_names if n))
    uf = _UnionFind(len(names))
    # Only compare names that share their first two characters. This keeps the run fast
    # and avoids joining unrelated short names.
    blocks = {}
    for i, n in enumerate(names):
        blocks.setdefault(n[:2], []).append(i)
    for idx in blocks.values():
        if len(idx) < 2:
            continue
        block = [names[i] for i in idx]
        scores = process.cdist(block, block, scorer=fuzz.token_sort_ratio,
                               score_cutoff=threshold)
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                if scores[a, b] >= threshold:
                    uf.union(idx[a], idx[b])
    return {n: uf.find(i) for i, n in enumerate(names)}


def assign_suppliers(orders):
    """Add supplier_norm, supplier_id and supplier (the display name) to orders.

    Returns (orders, supplier_table). The display name of a group is its most common
    original spelling.
    """
    df = orders.copy()
    df["supplier_norm"] = df["supplier_raw"].map(normalise_name)
    # Withheld names: one group per order. Other names that clean to nothing keep their
    # published text as the key. These keys start with "#" (normalise_name never produces
    # it) and are given their own groups here, outside fuzzy matching.
    withheld = df["supplier_raw"].astype(str).str.strip().isin(config.WITHHELD_SUPPLIER_MARKERS)
    df.loc[withheld, "supplier_norm"] = "#withheld " + df.loc[withheld, "po_id"].astype(str)
    empty = df["supplier_norm"].fillna("").eq("") & ~withheld
    df.loc[empty, "supplier_norm"] = "#" + df.loc[empty, "supplier_raw"].astype(str)
    special = df["supplier_norm"].str.startswith("#")
    groups = group_names(df.loc[~special, "supplier_norm"])
    start = max(groups.values(), default=-1) + 1
    for i, key in enumerate(sorted(set(df.loc[special, "supplier_norm"]))):
        groups[key] = start + i
    df["group"] = df["supplier_norm"].map(groups)

    display = (df.groupby(["group", "supplier_raw"]).agg(n=("po_id", "size"), v=("amount", "sum"))
                 .reset_index().sort_values(["group", "n", "v", "supplier_raw"],
                                            ascending=[True, False, False, True])
                 .drop_duplicates("group").set_index("group")["supplier_raw"])
    # Stable IDs: numbered by display name.
    ids = {g: i for i, g in enumerate(display.sort_values().index, start=1)}
    df["supplier_id"] = df["group"].map(ids)
    df["supplier"] = df["group"].map(display)
    df.loc[withheld, "supplier"] = config.WITHHELD_SUPPLIER_LABEL
    df = df.drop(columns="group")

    table = (df.groupby(["supplier_id", "supplier"])
               .agg(spellings=("supplier_raw", "nunique"), orders=("po_id", "size"),
                    total_value=("amount", "sum"), departments=("department", "nunique"))
               .reset_index().sort_values("total_value", ascending=False))
    variants = (df.groupby("supplier_id")["supplier_raw"]
                  .apply(lambda s: " | ".join(sorted(s.unique()))))
    table["all_spellings"] = table["supplier_id"].map(variants)
    return df, table.reset_index(drop=True)
