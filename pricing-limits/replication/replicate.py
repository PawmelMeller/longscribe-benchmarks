"""Blind replication of the pricing benchmark cost model (METHODOLOGY.md v1.3.0).

Reads ../inputs/plans.csv and ../inputs/scenarios.csv, writes replication_results.csv.
Standard library only; Decimal for money. See replication_notes.md for every interpretation.
"""
import csv
import math
import os
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
# The replication ran on a folder holding METHODOLOGY.md 1.3.0 and these two input files only.
INPUTS = os.path.join(HERE, "..", "data")
OUT = os.path.join(HERE, "replication_results.csv")

MB_PER_MIN = Decimal("0.96")  # 128 kbit/s MP3 (Model step 1)
CENT = Decimal("0.01")


def dec(s):
    s = (s or "").strip()
    return Decimal(s) if s else None


def intval(s):
    s = (s or "").strip()
    return int(Decimal(s)) if s else None


def ceil_div(a, b):
    return -(-a // b)


def is_longscribe_separate_tier(p):
    return p["provider"] == "LongScribe" and (
        "Accurate mode" in p["plan"] or p["plan"] == "High Accuracy"
    )


def evaluate(p, s):
    """Return (status, Decimal cost or None)."""
    F = int(s["file_minutes"])
    N = int(s["files"])
    D = int(s["peak_files_day"])
    M = int(s["minutes"])
    billing = p["billing"]
    notes = p["notes"]

    # ---- 1. Gates -> excluded -------------------------------------------------
    if billing == "trial" or p["quota_period"] == "one_time":
        return "excluded", None
    if billing == "free" and "export is a paid feature" in notes:
        return "excluded", None
    max_min = intval(p["max_file_minutes"])
    if max_min is not None and F > max_min:
        return "excluded", None
    max_mb = dec(p["max_file_mb"])
    if max_mb is not None and Decimal(F) * MB_PER_MIN > max_mb:
        return "excluded", None
    for col, demand in (("files_month", N), ("files_day", D)):
        lim = intval(p[col])
        if lim is not None and demand > lim:
            return "excluded", None
    # A lifetime file cap cannot carry a recurring monthly workload: by month
    # ceil((cap + 1) / N) it is broken, whatever N is (see notes).
    if intval(p["files_lifetime"]) is not None:
        return "excluded", None

    # ---- 6. Separate tiers (after gates) --------------------------------------
    if is_longscribe_separate_tier(p):
        # Priced like the standard plans (Model 6): monthly base + whole packs.
        # Accurate mode consumes 3 plan minutes per audio minute (plan notes).
        factor = 3 if "Accurate mode" in p["plan"] else 1
        excess = max(0, factor * M - int(p["quota_minutes"]))
        packs = ceil_div(excess, int(p["overage_block_minutes"]))
        cost = dec(p["monthly_usd"]) + Decimal(packs) * dec(p["overage_block_usd"])
        return "separate_tier", cost.quantize(CENT, rounding=ROUND_HALF_UP)

    # ---- 2. Unpublished terms -> unknown -------------------------------------
    if billing == "unresolved":
        return "unknown", None
    if p["quota_period"] == "unpublished":
        return "unknown", None
    if p["per_user"] == "True" and "minimum seat" in notes.lower():
        return "unknown", None

    quota = intval(p["quota_minutes"])
    period = p["quota_period"]
    block_min = intval(p["overage_block_minutes"])
    block_usd = dec(p["overage_block_usd"])
    rounding = p["overage_rounding"]

    # Base price
    if billing == "annual":
        base = dec(p["upfront_usd"]) / Decimal(int(p["commitment_months"]))
    else:
        base = dec(p["monthly_usd"]) or Decimal(0)

    # Demand vs pool
    if period == "year":
        demand, pool, months = 12 * M, quota, 12
    elif period == "month":
        demand, pool, months = M, quota, 1
    elif period == "none":
        demand, pool, months = M, (quota if quota is not None else None), 1
    else:
        raise ValueError(period)

    overage = Decimal(0)
    if pool is not None:
        excess = max(0, demand - pool)
        if excess > 0:
            if block_min is None:
                if billing == "free":
                    return "excluded", None  # free plan whose allowance is exceeded
                return "unknown", None  # price of extra minutes not published
            if rounding == "whole_block":
                overage = Decimal(ceil_div(excess, block_min)) * block_usd
            elif rounding == "prorated":
                overage = Decimal(excess) * block_usd / Decimal(block_min)
            else:
                raise ValueError(rounding)
        # LongScribe Free + one-time top-up: the 3-recording cap is lifted only
        # while the top-up balance is positive (plan notes; Twelve-month view).
        if (p["provider"] == "LongScribe" and p["plan"] == "Free + one-time top-up"
                and N > 3 and overage == 0):
            overage = block_usd  # one pack, bought to lift the cap
    overage = overage / Decimal(months)

    cost = (base + overage).quantize(CENT, rounding=ROUND_HALF_UP)

    # ---- 5. Flags --------------------------------------------------------------
    open_limits = False
    if p["max_file_minutes"].strip() == "" and p["provider"] != "LongScribe":
        open_limits = True
    if p["minute_pool"] == "none_published":
        open_limits = True
    return ("estimate_open_limits" if open_limits else "estimate"), cost


def main():
    with open(os.path.join(INPUTS, "plans.csv"), newline="", encoding="utf-8") as f:
        plans = list(csv.DictReader(f))
    with open(os.path.join(INPUTS, "scenarios.csv"), newline="", encoding="utf-8") as f:
        scenarios = list(csv.DictReader(f))
    rows = []
    for s in scenarios:
        for p in plans:
            status, cost = evaluate(p, s)
            rows.append({
                "scenario": s["scenario"], "provider": p["provider"], "plan": p["plan"],
                "billing": p["billing"], "status": status,
                "modeled_monthly_usd": f"{cost:.2f}" if cost is not None else "",
            })
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=["scenario", "provider", "plan", "billing",
                                          "status", "modeled_monthly_usd"])
        w.writeheader()
        w.writerows(rows)
    c = Counter(r["status"] for r in rows)
    print(len(rows), dict(c))


if __name__ == "__main__":
    main()
