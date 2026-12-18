"""End-to-end pipeline: raw files -> clean table -> supplier matching -> SQLite ->
SQL red-flag checks -> risk score -> reports, figures and Power BI exports.

Usage:
    python scripts/run_all.py                 # uses data/raw/
    python scripts/run_all.py --raw <folder>  # any folder laid out as <folder>/<Department>/<files>

Takes well under a minute.
"""
import argparse
from pathlib import Path

from procaudit import benford, checks, config, data, plots, report, suppliers


def main(raw_dir=None, reports_dir=None, db_path=None):
    reports_dir = Path(reports_dir or config.REPORTS_DIR)
    figures = reports_dir / "figures"
    powerbi = reports_dir / "powerbi"
    insights_dir = reports_dir / "insights"
    for d in (figures, powerbi, insights_dir, config.PROCESSED_DIR):
        d.mkdir(parents=True, exist_ok=True)

    print("1/5 loading files")
    orders, load_report = data.load_all(raw_dir)
    load_report.to_csv(reports_dir / "load_report.csv", index=False)
    print(data.summary(orders, load_report))

    print("2/5 matching supplier names")
    orders, supplier_table = suppliers.assign_suppliers(orders)
    supplier_table.to_csv(reports_dir / "supplier_groups.csv", index=False)
    orders.to_csv(config.PROCESSED_DIR / "purchase_orders.csv", index=False)

    print("3/5 building SQLite database and running SQL checks")
    con = checks.build_database(orders, db_path)
    flags = checks.run_flags(con)
    insights = checks.run_insights(con)
    con.close()
    for name, df in insights.items():
        df.to_csv(insights_dir / f"{name}.csv", index=False)

    print("4/5 scoring")
    scored = checks.score(orders, flags)
    summary = checks.flag_summary(scored)
    dist = checks.score_distribution(scored)
    review = checks.review_list(scored)
    summary.to_csv(reports_dir / "flag_summary.csv", index=False)
    dist.to_csv(reports_dir / "score_distribution.csv", index=False)
    review.to_csv(reports_dir / "review_top20.csv", index=False)

    btable = benford.benford_table(scored["amount"])
    bmad = benford.mad(btable)
    bdept = benford.by_department(scored)
    btable.to_csv(reports_dir / "benford.csv", index=False)
    bdept.to_csv(reports_dir / "benford_by_department.csv", index=False)
    benf = {"mad": bmad, "label": benford.conformity(bmad), "by_dept": bdept}

    # Flat files for the Power BI dashboard (see powerbi/DASHBOARD_SPEC.md).
    keep = ["po_id", "department", "year", "quarter", "po_date", "supplier_id", "supplier",
            "supplier_raw", "description", "amount", "risk_score", "reasons", *config.FLAGS]
    scored[keep].to_csv(powerbi / "orders_scored.csv", index=False)
    flags_long = scored.melt(id_vars=["po_id"], value_vars=list(config.FLAGS),
                             var_name="check", value_name="flagged")
    flags_long[flags_long["flagged"] == 1].drop(columns="flagged").to_csv(
        powerbi / "order_flags.csv", index=False)
    summary.to_csv(powerbi / "flag_summary.csv", index=False)
    supplier_table.to_csv(powerbi / "suppliers.csv", index=False)

    print("5/5 writing reports and figures")
    plots.spend_by_quarter(insights["spend_by_department_quarter"], figures / "spend_by_quarter.png")
    plots.flags_by_check(summary, figures / "flags_by_check.png")
    plots.top_suppliers(insights["top_suppliers"], figures / "top_suppliers.png")
    plots.benford(btable, bmad, benf["label"], figures / "benford.png")
    report.write_results(reports_dir / "results.md", scored, load_report, supplier_table,
                         summary, dist, review, insights, benf)
    report.write_memo(reports_dir / "findings_memo.md", scored, summary, review, insights)

    flagged = (scored["risk_score"] > 0).sum()
    print(f"done: {len(scored):,} orders, {flagged:,} with at least one flag. "
          f"See {reports_dir / 'results.md'}")
    return scored


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=None, help="raw data folder (default data/raw)")
    args = ap.parse_args()
    main(raw_dir=args.raw)
