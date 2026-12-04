"""Checks added in 1.4.0: plan attribution, blind replication, robustness, page checks."""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))


def rows(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_attribution_covers_every_checked_value_and_none_is_misattributed():
    audit = rows("evidence/attribution_audit.csv")
    assert len(audit) == len(rows("evidence/price_checks.csv")) + len(rows("evidence/limit_checks.csv")) == 384
    allowed = {"attributed", "attributed_on_review", "attributed_by_recorded_excerpt",
               "derived_from_checked_value", "own_code_not_public"}
    assert {a["final"] for a in audit} <= allowed
    # Every automatic flag has a written review with reasoning, and nothing else is reviewed.
    review = {(r["provider"], r["plan"], r["billing"], r["field"]): r for r in rows("evidence/attribution_review.csv")}
    flagged = {(a["provider"], a["plan"], a["billing"], a["field"]) for a in audit
               if a["automatic"] in ("other_plan_nearer", "no_plan_name_nearby")}
    assert flagged == set(review)
    assert all(r["note"] and r["reviewer"] for r in review.values())
    # Only LongScribe values lack a public source.
    assert {a["provider"] for a in audit if a["final"] == "own_code_not_public"} == {"LongScribe"}


def test_blind_replication_matches_every_cost_and_explains_every_difference():
    summary = {r["measure"]: r["value"] for r in rows("results/replication_summary.csv") if r["round"] == "1"}
    summary = {k: v if "version" in k else int(v) for k, v in summary.items()}
    assert summary["costs compared (both numeric)"] == summary["identical cost to the cent"] == 2605
    assert summary["unexplained differences"] == 0
    diffs = [d for d in rows("results/replication_comparison.csv") if d["round"] == "1"]
    assert len(diffs) == summary["different status"] == 109
    assert all(d["provider"] == "LongScribe" and d["explanation"].startswith("G1:") for d in diffs)


def test_replication_script_reproduces_its_committed_output(tmp_path):
    out = subprocess.run([sys.executable, str(ROOT / "replication" / "replicate.py")], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "4368" in out.stdout


def test_methodology_no_longer_says_longscribe_duration_is_published():
    text = (ROOT / "METHODOLOGY.md").read_text(encoding="utf-8")
    assert "known from code (no cap beyond the minute budget)" not in text
    assert "every numeric result\n   of LongScribe's standard plans is †" in text


def test_robustness_overview_is_consistent_with_its_tables():
    overview = {r["measure"]: (int(r["value"]), r["of"]) for r in rows("results/robustness_overview.csv")}
    stab = rows("results/robustness_stability.csv")
    for evidence in ("conditional_allowed", "documented_only"):
        for products in ("all", "without_longscribe"):
            sel = [s for s in stab if s["evidence"] == evidence and s["products"] == products]
            assert len(sel) == 84
            assert overview[f"stable_{evidence}_{products}"][0] == sum(
                s["same_plan"] == s["size_schedule_variants"] for s in sel)
    assert len(rows("results/robustness_grid.csv")) == 24 * 84
    # Uniform tax never changes which plan is cheapest.
    assert all(r["same_plan_as_untaxed"] == "yes" for r in rows("results/tax_variants.csv")
               if r["applied_to"] == "all_products")
    # Blanking LongScribe's code-only limits touches only its separate High Accuracy tier.
    assert {r["plan"] for r in rows("results/longscribe_public_only.csv")} == {"High Accuracy"}


def test_page_checks_pass():
    checks = rows("results/page_checks.csv")
    assert checks and not [c for c in checks if c["result"] == "fail"]
