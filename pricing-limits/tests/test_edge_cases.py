"""Edge cases of every business rule in the cost model (added in 1.3.0).

Each test builds a synthetic plan, so the rules are checked independently of the vendor data:
limits at exactly the boundary and one unit over, MB vs MiB, whole blocks vs proration,
annual pools, unpublished terms, ties, the LongScribe top-up job cap, and the consistency of
the 12-month simulation and the sensitivity re-runs with the main results.
"""
from __future__ import annotations

import csv
import math
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
import twelve_months  # noqa: E402


def plan(**overrides) -> dict:
    p = dict(provider="Example", plan="Paid", billing="monthly", commitment_months=1, monthly_usd=10.0,
             upfront_usd=10.0, quota_minutes=600, quota_period="month", quota_kind="transcription",
             max_file_minutes=60, max_file_mb=None, files_month=None, files_day=None, files_lifetime=None,
             overage_block_minutes=None, overage_block_usd=None, overage_rounding=None, overage_terms="",
             minute_pool="published", per_user=False, evidence="vendor_page")
    p.update(overrides)
    return p


def scenario(file_minutes: int, files: int, peak: int | None = None) -> dict:
    return dict(scenario="x", hours=file_minutes * files / 60, minutes=file_minutes * files,
                file_minutes=file_minutes, files=files, peak_files_day=peak if peak is not None else math.ceil(files / 30))


def status(p, s):
    return build.evaluate(p, s)["status"]


def test_per_file_duration_boundary():
    assert status(plan(max_file_minutes=60), scenario(60, 10)) == "estimate"
    assert status(plan(max_file_minutes=60), scenario(61, 1)) == "excluded"


def test_per_file_size_boundary_uses_the_size_assumption():
    mb = float(Decimal(60) * build.MB_PER_MINUTE)  # 57.6 MB for a 60-minute file
    assert status(plan(max_file_mb=mb), scenario(60, 10)) == "estimate"
    assert status(plan(max_file_mb=mb - 0.01), scenario(60, 10)) == "excluded"
    assert build.kbits(build.MB_PER_MINUTE) == 128


def test_mib_limits_are_converted_to_decimal_megabytes():
    longscribe_free = next(p for p in build.PLANS if p["provider"] == "LongScribe" and p["plan"] == "Free")
    assert Decimal(str(longscribe_free["max_file_mb"])).quantize(Decimal("0.0001")) == Decimal("94.3718")  # 90 MiB


def test_file_count_boundaries():
    assert status(plan(files_month=10), scenario(30, 10)) == "estimate"
    assert status(plan(files_month=10), scenario(30, 11)) == "excluded"
    assert status(plan(files_day=1), scenario(30, 10, peak=1)) == "estimate"
    assert status(plan(files_day=1), scenario(30, 10, peak=2)) == "excluded"
    assert status(plan(files_lifetime=100), scenario(1, 1)) == "excluded"


def test_whole_block_overage_rounds_up_per_block():
    p = plan(quota_minutes=600, overage_block_minutes=100, overage_block_usd=5.0, overage_rounding="whole_block")
    assert build.evaluate(p, scenario(60, 10))["cost"] == Decimal("10.00")       # exactly the allowance
    assert build.evaluate(p, scenario(1, 601))["cost"] == Decimal("15.00")       # 1 minute over: one block
    assert build.evaluate(p, scenario(1, 700))["cost"] == Decimal("15.00")       # exactly one block over
    assert build.evaluate(p, scenario(1, 701))["cost"] == Decimal("20.00")       # one minute into the next


def test_prorated_overage_is_exact():
    p = plan(quota_minutes=600, overage_block_minutes=60, overage_block_usd=6.0, overage_rounding="prorated")
    assert build.evaluate(p, scenario(1, 610))["cost"] == Decimal("11.00")       # 10 min x $0.10


def test_annual_pool_is_spread_over_twelve_months():
    p = plan(billing="annual", monthly_usd=8.0, upfront_usd=96.0, quota_minutes=7200, quota_period="year",
             overage_block_minutes=1, overage_block_usd=0.1, overage_rounding="prorated")
    assert build.evaluate(p, scenario(60, 10))["cost"] == Decimal("8.00")        # 600/month x 12 = the pool
    assert build.evaluate(p, scenario(60, 11))["cost"] == Decimal("14.00")       # 720 x 12 over, x $0.10 / 12


def test_unpublished_terms_are_never_treated_as_unlimited():
    assert status(plan(quota_minutes=600), scenario(60, 11)) == "unknown"        # no overage price
    assert status(plan(billing="free", monthly_usd=0.0, quota_minutes=600), scenario(60, 11)) == "excluded"
    assert status(plan(quota_period="unpublished"), scenario(1, 1)) == "unknown"
    assert status(plan(max_file_minutes=None), scenario(60, 1)) == "estimate_open_limits"
    assert status(plan(minute_pool="none_published", quota_minutes=None), scenario(60, 1)) == "estimate_open_limits"


def test_ties_prefer_documented_then_monthly():
    rows = [dict(provider="A", scenario="s", plan="x", billing="annual", status="estimate", modeled_monthly_usd="5.00"),
            dict(provider="A", scenario="s", plan="y", billing="monthly", status="estimate_open_limits",
                 modeled_monthly_usd="5.00"),
            dict(provider="A", scenario="s", plan="z", billing="monthly", status="estimate", modeled_monthly_usd="5.00")]
    assert build.cheapest(rows, "A", "s", allow_annual=True)["plan"] == "z"
    assert build.cheapest(rows, "A", "s", allow_annual=True, statuses=("estimate",))["plan"] == "z"


def test_summary_labels_separate_broken_limits_from_unpublished_terms():
    rows = [dict(provider="A", scenario=s, plan="p", billing="monthly", status="excluded", modeled_monthly_usd=None)
            for s in build.SUMMARY_SCENARIOS]
    rows += [dict(provider="B", scenario=s, plan="p", billing="monthly", status="unknown", modeled_monthly_usd=None)
             for s in build.SUMMARY_SCENARIOS]
    rows += [dict(provider="C", scenario=s, plan=n, billing="monthly", status=st, modeled_monthly_usd=None)
             for s in build.SUMMARY_SCENARIOS for n, st in (("p", "excluded"), ("q", "unknown"))]
    summary = {r["provider"]: r for r in build.build_summary(rows, ["A", "B", "C"], allow_annual=False)}
    assert summary["A"]["20h_60min"] == "limits exceeded"
    assert summary["B"]["20h_60min"] == "not costed"
    assert summary["C"]["20h_60min"] == "limits exceeded or not costed"


def ls_topup() -> dict:
    return next(dict(p) for p in build.PLANS if p["provider"] == "LongScribe" and p["plan"] == "Free + one-time top-up")


def test_longscribe_topup_job_cap():
    p = ls_topup()
    assert build.evaluate(p, scenario(30, 3))["cost"] == Decimal("0")            # 3 recordings: no pack
    assert build.evaluate(p, scenario(30, 4))["cost"] == Decimal("10.00")        # the 4th needs a positive balance
    assert build.evaluate(p, scenario(60, 100))["cost"] == Decimal("10.00")      # 6,000 min: one pack


def test_twelve_month_simulation_of_the_topup():
    s = scenario(60, 100)
    sim = twelve_months.simulate_packs(ls_topup(), s)
    # 5,000 pack minutes a month: a $10 pack every second month.
    assert (sim["first"], sim["total"], sim["packs"], sim["left"]) == (Decimal("10.0"), Decimal("60.0"), 6, 0)
    s = scenario(3, 20)  # 60 minutes in 20 recordings: one pack, never spent, kept
    sim = twelve_months.simulate_packs(ls_topup(), s)
    assert (sim["total"], sim["left"]) == (Decimal("10.0"), 10000)


def test_simulation_without_carry_over_matches_the_monthly_model():
    """With carry-over disabled the simulation must reproduce 12 x the modeled month exactly."""
    plans = [dict(p) for p in build.PLANS if p["overage_rounding"] == "whole_block" and p["overage_block_minutes"]
             and p["billing"] == "monthly"]
    checked = 0
    for p in plans:
        for s in build.build_scenarios():
            e = build.evaluate(p, s)
            if e["cost"] is None:
                continue
            sim = twelve_months.simulate_packs(p, s, carry=False)
            assert build.money(sim["total"]) == build.money(e["cost"] * 12), (p["plan"], s["scenario"])
            checked += 1
    assert checked > 100


def test_twelve_month_file_matches_the_main_results():
    with (ROOT / "results" / "twelve_month_costs.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with (ROOT / "results" / "scenario_results.csv").open(encoding="utf-8") as handle:
        costed = [r for r in csv.DictReader(handle) if r["status"] in twelve_months.COSTED]
    assert len(rows) == len(costed) == 2605
    for r in rows:
        assert Decimal(r["first_month_cash_usd"]) <= Decimal(r["twelve_month_total_usd"]) or r["billing"] == "annual"
        if r["method"] == "12 x modeled month":
            assert Decimal(r["twelve_month_average_usd"]) == Decimal(r["modeled_month_usd"])


def test_sensitivity_baseline_reproduces_the_main_results():
    import sensitivity
    rows = sensitivity.run(build.MB_PER_MINUTE, one_day=False)
    with (ROOT / "results" / "scenario_results.csv").open(encoding="utf-8") as handle:
        main = list(csv.DictReader(handle))
    assert [(r["status"], r["modeled_monthly_usd"] or "") for r in rows] == \
           [(r["status"], r["modeled_monthly_usd"]) for r in main]
    assert build.MB_PER_MINUTE == Decimal("0.96")  # restored after the run


@pytest.mark.parametrize("field", ["quota_minutes", "max_file_minutes", "files_month", "overage_block_usd"])
def test_every_limit_used_by_the_model_has_an_evidence_row(field):
    with (ROOT / "evidence" / "limit_checks.csv").open(encoding="utf-8") as handle:
        checks = {(r["provider"], r["plan"], r["billing"], r["field"]): r["result"] for r in csv.DictReader(handle)}
    with (ROOT / "data" / "plans.csv").open(encoding="utf-8") as handle:
        for p in csv.DictReader(handle):
            if p[field] not in ("", "0", "0.0"):
                assert (p["provider"], p["plan"], p["billing"], field) in checks
    assert set(checks.values()) <= {"found", "found_in_rendered_page", "found_in_public_archive", "own_code"}
