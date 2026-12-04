"""Checks added in 1.4.1: second blind replication and blind check of the automatic plan attributions."""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_second_replication_matches_every_status_and_cost():
    summary = {r["measure"]: r["value"] for r in rows("results/replication_summary.csv") if r["round"] == "2"}
    assert summary["methodology version given"] == "1.4.0"
    assert summary["same status"] == summary["plan x workload results"] == "4368"
    assert summary["identical cost to the cent"] == summary["costs compared (both numeric)"] == "2605"
    assert summary["unexplained differences"] == "0"
    assert not [d for d in rows("results/replication_comparison.csv") if d["round"] == "2"]


def test_second_replication_script_reproduces_its_committed_output(tmp_path):
    out = subprocess.run([sys.executable, str(ROOT / "replication" / "round2" / "replicate.py")],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "4368 rows" in out.stdout


def test_blind_attribution_check_covers_every_automatic_attribution():
    audit = {(a["provider"], a["plan"], a["billing"], a["field"]) for a in rows("evidence/attribution_audit.csv")
             if a["final"] == "attributed"}
    check = rows("evidence/attribution_blind_check.csv")
    assert len(check) == len(audit) == 287
    assert {(c["provider"], c["plan"], c["billing"], c["field"]) for c in check} == audit
    allowed = {"same_plan", "same_plan_by_label", "recorded_plan_among_several", "value_confirmed_elsewhere_on_page"}
    assert {c["outcome"] for c in check} <= allowed
    for c in check:
        if c["outcome"] == "same_plan":
            assert c["blind_plans"] == c["plan"]
        elif c["outcome"] == "recorded_plan_among_several":
            assert c["plan"] in c["blind_plans"].split("; ")
        else:
            assert c["resolution"], c


def test_methodology_states_first_minutes_rule():
    assert "First-minutes-only free plans" in (ROOT / "METHODOLOGY.md").read_text(encoding="utf-8")
