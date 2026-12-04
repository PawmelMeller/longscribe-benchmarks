"""Twelve-month cash view of every costed result (added in 1.3.0).

The main model reports one modeled month. For plans sold with packs that carry over, the first
month is not typical: a pack bought in month 1 can cover later months. This script simulates
twelve identical months recording by recording and reports first-month cash, the 12-month total,
the 12-month average and the pack balance left at the end.

Rules, applied to every product the same way:
- Monthly allowances reset each month and do not roll over (no product here publishes rollover).
- A recording is accepted only if the remaining monthly allowance plus the pack balance covers it;
  otherwise whole packs are bought at that moment. The monthly allowance is used before packs.
- Packs carry over only where the vendor states it: LongScribe ("does not expire"), UniScribe
  ("valid 90 days", modeled as the month of purchase plus two). Where validity is not published
  (Maestra, LongScribe High Accuracy packs) unused pack minutes are lost at the end of the month.
- LongScribe Free + top-up: the 3-recordings-a-month cap applies whenever the pack balance is
  zero, as in LongScribe's code (a positive balance lifts it).
- Plans without packs: 12 x the modeled month; annual plans pay the invoice in month 1.

Output: results/twelve_month_costs.csv.
"""
from __future__ import annotations

import csv
import math
from decimal import Decimal
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parents[1]
D = build.D
COSTED = ("estimate", "estimate_open_limits", "separate_tier")


def validity_months(p: dict) -> int | None:
    """Months a pack stays usable, counting the month of purchase; None = never expires;
    1 = lost at the end of the month (validity not published)."""
    terms = (p["overage_terms"] or "").lower()
    if "does not expire" in terms:
        return None
    if "valid 90 days" in terms:
        return 3
    return 1


def simulate_packs(p: dict, s: dict, carry: bool = True) -> dict:
    mult = build.ACCURATE_MULTIPLIER if "Accurate" in p["plan"] else 1
    per_file = s["file_minutes"] * mult
    block, price = p["overage_block_minutes"], D(p["overage_block_usd"])
    valid = validity_months(p) if carry else 1
    lots: list[list[int]] = []  # [minutes left, last usable month or 10**6]
    packs_by_month = []
    for month in range(1, 13):
        lots = [lot for lot in lots if lot[1] >= month and lot[0] > 0]
        allowance = p["quota_minutes"] or 0
        bought = 0
        for job in range(s["files"]):
            balance = sum(lot[0] for lot in lots)
            capped = (build.is_ls(p, "Free + one-time top-up") and balance <= 0 and job >= 3)
            need = max(0, per_file - allowance)
            if capped and need == 0:
                need = 1  # a positive balance is required to lift the 3-recording cap
            if balance < need:
                packs = math.ceil((need - balance) / block)
                bought += packs
                last = 10 ** 6 if valid is None else month + valid - 1
                lots.append([packs * block, last])
                lots.sort(key=lambda lot: lot[1])
            use_allowance = min(allowance, per_file)
            allowance -= use_allowance
            rest = per_file - use_allowance
            for lot in lots:
                take = min(lot[0], rest)
                lot[0] -= take
                rest -= take
        packs_by_month.append(bought)
        if valid == 1:
            lots = []
    base_month = D(p["monthly_usd"] or 0)
    first = (D(p["upfront_usd"]) if p["billing"] == "annual" else base_month) + packs_by_month[0] * price
    total = (D(p["upfront_usd"]) if p["billing"] == "annual" else base_month * 12) + sum(packs_by_month) * price
    left = sum(lot[0] for lot in lots if lot[1] > 12)
    return dict(first=first, total=total, packs=sum(packs_by_month), left=left)


def main() -> None:
    plans = {build.plan_key(p): p for p in (dict(p) for p in build.PLANS)}
    scenarios = {s["scenario"]: s for s in build.build_scenarios()}
    with (build.RESULTS / "scenario_results.csv").open(encoding="utf-8") as handle:
        results = [r for r in csv.DictReader(handle) if r["status"] in COSTED]
    out = []
    for r in results:
        p = plans[f"{r['provider']} | {r['plan']} | {r['billing']}"]
        s = scenarios[r["scenario"]]
        month = D(r["modeled_monthly_usd"])
        if p["overage_rounding"] == "whole_block" and p["overage_block_minutes"]:
            sim = simulate_packs(p, s)
            first, total, packs, left, method = sim["first"], sim["total"], sim["packs"], sim["left"], "pack simulation"
            validity = {None: "no expiry", 3: "90 days", 1: "not published (no carry-over assumed)"}[validity_months(p)]
        else:
            total = month * 12
            if p["billing"] == "annual":
                extra = month - D(p["upfront_usd"]) / 12
                first = D(p["upfront_usd"]) + (extra if p["quota_period"] != "year" else 0)
                method = "annual invoice in month 1"
            else:
                first = month
                method = "12 x modeled month"
            packs, left, validity = "", "", ""
        out.append(dict(scenario=r["scenario"], provider=r["provider"], plan=r["plan"], billing=r["billing"],
                        status=r["status"], modeled_month_usd=r["modeled_monthly_usd"],
                        first_month_cash_usd=build.money(first), twelve_month_total_usd=build.money(total),
                        twelve_month_average_usd=build.money(total / 12), packs_bought_12_months=packs,
                        unused_pack_minutes_after_12_months=left, pack_validity=validity, method=method))
    build.write_csv(build.RESULTS / "twelve_month_costs.csv", out)
    differs = sum(1 for r in out if Decimal(r["twelve_month_average_usd"]) != Decimal(r["modeled_month_usd"]))
    print(f"twelve_month_costs.csv: {len(out)} rows; average differs from the modeled month in {differs}")


if __name__ == "__main__":
    main()
