import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_all  # noqa: E402


def test_end_to_end(raw_folder, tmp_path):
    reports = tmp_path / "reports"
    scored = run_all.main(raw_dir=raw_folder, reports_dir=reports, db_path=tmp_path / "p.db")
    assert len(scored) == 13
    # Acme's spelling variants across both departments become one supplier.
    assert scored.loc[scored["supplier_raw"].str.lower().str.startswith("acme"),
                      "supplier_id"].nunique() == 1
    for f in ["results.md", "findings_memo.md", "review_top20.csv", "flag_summary.csv",
              "load_report.csv", "supplier_groups.csv", "powerbi/orders_scored.csv",
              "figures/flags_by_check.png", "figures/benford.png"]:
        assert (reports / f).exists(), f
