"""Tests for the 1.2.0 additions: documented vs conditional summaries, pack split, evidence, transparency."""
from __future__ import annotations

import csv
import hashlib
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SUMMARY_SCENARIOS = ["1h_30min", "5h_60min", "20h_60min", "20h_400min", "50h_60min", "100h_60min", "300h_60min"]


def rows(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_documented_summaries_contain_only_fully_documented_estimates():
    for name in ("summary_documented_no_commitment.csv", "summary_documented_any_billing.csv"):
        for row in rows(f"results/{name}"):
            for scenario in SUMMARY_SCENARIOS:
                assert row[f"{scenario}_status"] in ("", "estimate"), (name, row["provider"], scenario)
    doc = {r["provider"]: r for r in rows("results/summary_documented_no_commitment.csv")}
    # TurboScribe's only priced plans publish no fair-use cap: never shown as a documented cost.
    assert doc["TurboScribe"]["20h_60min"] == "conditional only"
    # LongScribe does not publish its per-file limits either, so it has no fully documented cost.
    assert doc["LongScribe"]["20h_60min"] == "conditional only"


def test_documented_share_matches_status_counts():
    results = rows("results/scenario_results.csv")
    documented = sum(r["status"] == "estimate" for r in results)
    assert (documented, len(results)) == (309, 4368)
    page = (ROOT / "report" / "index.html").read_text(encoding="utf-8")
    assert "309 (7.1%) are fully documented" in page
    assert 'id="table-no-commitment-documented"' in page and 'id="table-no-commitment"' in page


def test_pack_split_separates_purchase_from_minutes_used():
    split = {(r["scenario"], r["provider"], r["plan"], r["billing"]): r for r in rows("results/pack_cost_split.csv")}
    r = split[("100h_60min", "LongScribe", "Free + one-time top-up", "usage")]
    assert (r["purchase_this_month_usd"], r["consumed_value_usd"], r["unused_pack_minutes"],
            r["unused_minutes_validity"]) == ("10.00", "5.00", "5000", "no expiry")
    # More than 3 files but within 1,000 minutes: the pack is bought only to lift the recording cap.
    r = split[("5h_15min", "LongScribe", "Free + one-time top-up", "usage")]
    assert (r["purchase_this_month_usd"], r["consumed_value_usd"], r["pack_minutes_used"]) == ("10.00", "0.00", "0")
    assert split[("100h_60min", "UniScribe", "Basic", "monthly")]["unused_minutes_validity"] == "90 days"
    for r in split.values():
        assert Decimal(r["consumed_value_usd"]) <= Decimal(r["purchase_this_month_usd"])


def test_every_price_field_is_accounted_for_in_the_evidence():
    checks = rows("evidence/price_checks.csv")
    allowed = {"found", "found_in_rendered_page", "derived_upfront_div_12", "derived_12x_printed_monthly_equivalent"}
    assert {c["result"] for c in checks} <= allowed
    priced = sum(1 for p in rows("data/plans.csv") for f in ("monthly_usd", "upfront_usd")
                 if p[f] and Decimal(p[f]) > 0)
    assert len(checks) == priced == 159
    manifest = rows("evidence/capture_manifest.csv")
    assert len(manifest) == 28 and all(len(m["raw_sha256"]) == 64 for m in manifest)


def test_offline_recheck_reproduces_the_price_checks():
    if not (ROOT / "evidence-local").exists():
        pytest.skip("local source copies are not distributed")
    before = hashlib.sha256((ROOT / "evidence" / "price_checks.csv").read_bytes()).hexdigest()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "capture_evidence.py"), "--offline"], check=True,
                   capture_output=True)
    assert hashlib.sha256((ROOT / "evidence" / "price_checks.csv").read_bytes()).hexdigest() == before


def test_transparency_table_rebuilds_and_applies_the_same_rule_to_longscribe():
    path = ROOT / "results" / "pricing_transparency.csv"
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "transparency.py")], check=True, capture_output=True)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    table = {r["provider"]: r for r in rows("results/pricing_transparency.csv")}
    assert len(table) == 22
    # LongScribe's 2 GiB paid upload limit is only in code, so only the two Free rows count.
    assert table["LongScribe"]["per_file_size_published"] == "2/7"
    assert table["LongScribe"]["per_file_duration_published"] == "0/7"
