"""Figures for the README and the findings memo (static PNGs)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

# Categorical colours, always assigned in this order (department 1 = blue, ...).
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
NEUTRAL = "#8c8c8c"

FLAG_LABELS = {"possible_duplicate": "Possible duplicate", "dominant_supplier": "Dominant supplier",
               "year_end_spike": "Year-end spike", "round_amount": "Round amount",
               "vague_description": "Vague description", "large_order": "Large order"}


def _style(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=TEXT_2, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.title.set_color(TEXT)


def _eur_m(x, _pos=None):
    return f"€{x / 1e6:.1f}m"


def spend_by_quarter(spend, path):
    """One line per department: spend per quarter. Ends are labelled with the name."""
    df = spend.copy()
    df["label"] = df["year"].astype(int).astype(str) + " Q" + df["quarter"].astype(int).astype(str)
    order = sorted(df["label"].unique())
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=150)
    depts = sorted(df["department"].unique())
    for i, dept in enumerate(depts):
        g = df[df["department"] == dept].set_index("label").reindex(order)
        x = range(len(order))
        color = SERIES[i % len(SERIES)] if i < len(SERIES) else NEUTRAL
        ax.plot(x, g["spend"], color=color, linewidth=2, marker="o", markersize=4, label=dept)
    ax.set_xticks(range(len(order)), order, rotation=45, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(_eur_m))
    ax.set_title("Published purchase-order spend per quarter", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=8, labelcolor=TEXT_2, loc="upper center",
              bbox_to_anchor=(0.5, -0.22), ncol=min(len(depts), 4))
    _style(ax)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def flags_by_check(summary, path):
    """Horizontal bars: how many orders each check flagged, value labelled at the bar end."""
    df = summary.sort_values("orders")
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    y = range(len(df))
    ax.barh(y, df["orders"], height=0.55, color=SERIES[0])
    ax.set_yticks(y, [FLAG_LABELS[c] for c in df["check"]], fontsize=9, color=TEXT)
    for yi, (n, pct, v) in enumerate(zip(df["orders"], df["pct_orders"], df["value"])):
        ax.text(n, yi, f"  {n:,} orders ({pct:.1f} %), €{v / 1e6:.1f}m", va="center",
                fontsize=8, color=TEXT_2)
    ax.set_xlim(0, max(df["orders"].max(), 1) * 1.6)
    ax.set_title("Orders flagged by each check (one order can have several flags)",
                 loc="left", fontsize=11)
    _style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def top_suppliers(top, path, n=10):
    df = top.head(n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    y = range(len(df))
    ax.barh(y, df["spend"], height=0.55, color=SERIES[0])
    labels = [s if len(s) <= 38 else s[:36] + "…" for s in df["supplier"]]
    ax.set_yticks(y, labels, fontsize=8, color=TEXT)
    for yi, (v, pct) in enumerate(zip(df["spend"], df["pct_of_all_spend"])):
        ax.text(v, yi, f"  €{v / 1e6:.1f}m ({pct:.1f} %)", va="center", fontsize=8, color=TEXT_2)
    ax.set_xlim(0, df["spend"].max() * 1.35)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(_eur_m))
    ax.set_title(f"Top {n} suppliers by published spend", loc="left", fontsize=11)
    _style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def benford(table, mad_value, label, path):
    """Observed first-digit shares (bars) against Benford's expected shares (grey line)."""
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    ax.bar(table["digit"], table["observed"] * 100, width=0.6, color=SERIES[0], label="Observed")
    ax.plot(table["digit"], table["expected"] * 100, color=NEUTRAL, linewidth=2, marker="o",
            markersize=5, label="Benford expected")
    ax.set_xticks(table["digit"])
    ax.set_xlabel("First digit of the order amount", color=TEXT_2, fontsize=9)
    ax.set_ylabel("% of orders", color=TEXT_2, fontsize=9)
    ax.set_title(f"First-digit test, all orders (MAD {mad_value:.3f}: {label})\n"
                 "Exploratory only: the €20,000 publication cut-off distorts the digits",
                 loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8, labelcolor=TEXT_2)
    _style(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
