"""Regression tests for the pricing model. Run: python -m pytest -q pricing-limits/tests"""
from __future__ import annotations

import csv
import hashlib
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
from plans import PLANS  # noqa: E402

SCEN = {s["scenario"]: s for s in build.build_scenarios()}


def plan(provider, name, billing):
    return next(p for p in PLANS if (p["provider"], p["plan"], p["billing"]) == (provider, name, billing))


def ev(provider, name, billing, scenario):
    return build.evaluate(plan(provider, name, billing), SCEN[scenario])


def test_grid_is_complete_and_unique():
    keys = {(p["provider"], p["plan"], p["billing"]) for p in PLANS}
    assert len(keys) == len(PLANS) == 104
    assert len(SCEN) == 42
    assert len({p["provider"] for p in PLANS}) == 22


def test_unknown_limits_are_never_treated_as_unlimited():
    # No published per-file duration limit -> a price is shown but flagged.
    assert ev("Temi", "Pay As You Go", "usage", "1h_30min")["status"] == "estimate_open_limits"
    # Advertised unlimited without a fair-use number is flagged too.
    assert ev("TurboScribe", "Unlimited", "monthly", "300h_60min")["status"] == "estimate_open_limits"
    # Unpublished allowance -> no number at all.
    assert ev("Clipchamp", "Free autocaptions", "free", "1h_30min")["status"] == "unknown"
    assert ev("Maestra", "Lite", "unresolved", "1h_30min")["status"] == "unknown"


def test_trials_and_lifetime_caps_cannot_carry_recurring_work():
    assert ev("Sonix", "Free trial", "trial", "1h_30min")["status"] == "excluded"
    assert ev("Otter", "Basic", "free", "1h_30min")["status"] == "excluded"
    assert ev("ScreenApp", "Free", "trial", "1h_30min")["status"] == "excluded"
    assert ev("HappyScribe", "Free", "trial", "1h_3min")["status"] == "excluded"


def test_free_limits():
    assert ev("TurboScribe", "Free", "free", "1h_60min")["status"] == "excluded"  # 30-minute file cap
    assert ev("TurboScribe", "Free", "free", "20h_30min") == dict(status="estimate", cost=Decimal("0.00"), reason="")
    assert ev("Notta", "Free", "free", "1h_3min")["status"] == "excluded"  # no export
    assert ev("UniScribe", "Free", "free", "5h_30min")["status"] == "excluded"  # 120-minute allowance
    assert ev("Transcript LOL", "Free", "free", "1h_15min")["cost"] == Decimal("0.00")


def test_longscribe_entitlements_from_code():
    assert ev("LongScribe", "Free", "free", "5h_30min")["status"] == "excluded"  # 10 files > 3
    # 90 MB direct-upload cap: a 400-minute MP3 at 128 kbit/s is ~384 MB (3 files fit the job cap).
    assert "per-file limit" in ev("LongScribe", "Free", "free", "20h_400min")["reason"]
    assert ev("LongScribe", "Premium", "monthly", "100h_60min")["cost"] == Decimal("19.99")
    assert ev("LongScribe", "Premium", "monthly", "100h_3min")["status"] == "excluded"  # 2,000 files > 500
    assert ev("LongScribe", "Premium Pro", "monthly", "156h_60min")["cost"] == Decimal("14.99")
    assert ev("LongScribe", "Premium", "monthly", "20h_400min")["cost"] == Decimal("9.99")  # 2 GiB chunked upload
    # PR 1675: a positive top-up balance lifts the free 3-recordings cap.
    r = ev("LongScribe", "Free + one-time top-up", "usage", "20h_60min")
    assert (r["status"], r["cost"]) == ("estimate_open_limits", Decimal("10.00"))  # per-file duration cap not published
    assert ev("LongScribe", "Free + one-time top-up", "usage", "100h_60min")["cost"] == Decimal("10.00")
    assert ev("LongScribe", "Free + one-time top-up", "usage", "300h_60min")["cost"] == Decimal("20.00")
    assert ev("LongScribe", "Free + one-time top-up", "usage", "20h_400min")["status"] == "excluded"  # 90 MB
    # Accurate consumes 3 plan minutes per audio minute and is a separate tier.
    r = ev("LongScribe", "Premium (Accurate mode)", "monthly", "50h_60min")
    assert (r["status"], r["cost"]) == ("separate_tier", Decimal("19.99"))  # 9,000 > 5,000 -> one pack


def test_billing_cadence_and_pools():
    assert ev("TurboScribe", "Unlimited", "annual", "156h_60min")["cost"] == Decimal("10.00")
    assert ev("TurboScribe", "Unlimited", "monthly", "156h_60min")["cost"] == Decimal("20.00")
    # Sonix annual: hours apply to the whole year; $275 invoice.
    assert ev("Sonix", "Core", "annual", "1h_60min")["cost"] == Decimal("22.92")
    assert ev("Sonix", "Pro", "monthly", "50h_60min")["cost"] == Decimal("180.00")  # prorated, no float drift
    assert ev("Sonix", "Pay As You Go", "usage", "20h_60min")["cost"] == Decimal("200.00")
    assert ev("HappyScribe", "Basic", "monthly", "5h_30min")["cost"] == Decimal("53.00")
    assert ev("Simon Says", "Pro", "monthly", "20h_60min")["cost"] == Decimal("144.00")
    assert ev("Transcribe by Wreally", "Automatic", "annual", "1h_30min")["cost"] == Decimal("7.67")
    assert ev("Rev", "Essentials", "annual", "20h_60min")["cost"] == Decimal("25.49")
    assert ev("Transcribethis.io", "Standard", "annual", "20h_60min")["cost"] == Decimal("8.33")
    assert ev("ElevenLabs", "Starter", "monthly", "5h_30min")["status"] == "unknown"  # overage not modeled


def test_team_and_seat_plans_are_not_costed():
    assert ev("Transkriptor", "Team", "annual", "20h_60min")["status"] == "unknown"
    assert ev("Notta", "Business", "monthly", "20h_60min")["status"] == "unknown"


def test_published_files_match_a_fresh_build(tmp_path):
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted((ROOT / "results").glob("*")) + sorted((ROOT / "data").glob("*"))}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py")], check=True, capture_output=True)
    after = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before}
    assert before == after, "committed data/results differ from a fresh build"


def test_independent_audit_passes():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "audit_independent.py")],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout
    assert "0 disagreements" in out.stdout


def test_summary_marks_annual_only_and_flags():
    with (ROOT / "results" / "summary_no_commitment.csv").open(encoding="utf-8") as handle:
        rows = {r["provider"]: r for r in csv.DictReader(handle)}
    assert rows["Transcript LOL"]["20h_60min"] == "annual billing only"
    assert rows["TurboScribe"]["20h_60min_status"] == "estimate_open_limits"
    assert rows["LongScribe"]["20h_60min"] == "9.99"
