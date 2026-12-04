"""Independent recomputation of every numeric result from the published CSV files only.

It does not import build.py or plans.py. It re-derives, for every plan x workload pair,
whether a published limit is broken and, for every numeric estimate, the monthly cost,
and fails on any disagreement. It checks the arithmetic and the gates, not vendor claims.
"""
from __future__ import annotations

import csv
import sys
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def opt_int(value: str) -> int | None:
    return int(value) if value not in ("", None) else None


def main() -> int:
    plans = {(p["provider"], p["plan"], p["billing"]): p for p in read("data/plans.csv")}
    scenarios = {s["scenario"]: s for s in read("data/scenarios.csv")}
    results = read("results/scenario_results.csv")
    errors: list[str] = []
    seen = set()
    checked = 0
    for r in results:
        key = (r["provider"], r["plan"], r["billing"])
        pair = (r["scenario"], key)
        if pair in seen:
            errors.append(f"duplicate {pair}")
        seen.add(pair)
        p, s = plans[key], scenarios[r["scenario"]]
        minutes, files, length = int(s["minutes"]), int(s["files"]), int(s["file_minutes"])
        peak = -(-files // 30)
        if files * length != minutes or peak != int(s["peak_files_day"]):
            errors.append(f"bad scenario {s['scenario']}")
        broken = []
        if p["billing"] == "trial" or p["quota_period"] == "one_time" or p["files_lifetime"]:
            broken.append("trial/lifetime")
        cap = opt_int(p["max_file_minutes"])
        if cap is not None and length > cap:
            broken.append("file length")
        if p["max_file_mb"] and Decimal(length) * Decimal("0.96") > Decimal(p["max_file_mb"]):
            broken.append("file size")
        monthly_files = opt_int(p["files_month"])
        topup_free = key == ("LongScribe", "Free + one-time top-up", "usage")
        if monthly_files is not None and files > monthly_files and not topup_free:
            broken.append("files/month")
        daily = opt_int(p["files_day"])
        if daily is not None and peak > daily:
            broken.append("files/day")
        if key[:2] == ("Notta", "Free"):
            broken.append("no export")
        if broken and r["status"] != "excluded":
            errors.append(f"{pair}: expected excluded ({broken}), got {r['status']}")
            continue
        if not broken and r["status"] == "excluded" and r["reason"] != "monthly free allowance exceeded":
            errors.append(f"{pair}: excluded without a published gate: {r['reason']}")
        if r["status"] not in ("estimate", "estimate_open_limits", "separate_tier"):
            if r["modeled_monthly_usd"]:
                errors.append(f"{pair}: non-numeric status carries a cost")
            continue

        # Cost, recomputed.
        if p["billing"] == "annual":
            amount = Decimal(p["upfront_usd"]) / 12
        else:
            amount = Decimal(p["monthly_usd"])
        quota = opt_int(p["quota_minutes"])
        demand = minutes * (3 if "Accurate" in p["plan"] else 1)
        if topup_free:
            if files > 3 or minutes > quota:
                packs = max(1, int((Decimal(max(0, minutes - quota)) / 10000).to_integral_value(ROUND_CEILING)))
                amount = Decimal(10) * packs
            else:
                amount = Decimal(0)
        elif quota is not None:
            factor = 12 if p["quota_period"] == "year" else 1
            excess = max(0, demand * factor - quota)
            if excess:
                block, price = Decimal(p["overage_block_minutes"]), Decimal(p["overage_block_usd"])
                units = Decimal(excess) / block
                if p["overage_rounding"] != "prorated":
                    units = units.to_integral_value(ROUND_CEILING)
                amount += units * price / factor
        expected = amount.quantize(Decimal("0.01"), ROUND_HALF_UP)
        if Decimal(r["modeled_monthly_usd"]) != expected:
            errors.append(f"{pair}: model {r['modeled_monthly_usd']} != audit {expected}")
        checked += 1
    if len(seen) != len(plans) * len(scenarios):
        errors.append("results are not the full plan x workload grid")
    for e in errors[:40]:
        print("FAIL", e)
    print(f"audit: {len(seen)} plan x workload results, {checked} numeric costs recomputed, {len(errors)} disagreements")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
