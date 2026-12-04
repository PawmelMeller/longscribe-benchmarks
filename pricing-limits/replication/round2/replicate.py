"""Blind replication of the pricing benchmark cost model (METHODOLOGY.md 1.4.0).

Standard library only; Decimal for money; one half-up rounding to cents at the end.
"""
import csv
import os
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "..", "..", "data")
OUT = os.path.join(HERE, "replication_results.csv")

MB_PER_MINUTE = Decimal("0.96")  # 128 kbit/s MP3 (Model 1)
CENT = Decimal("0.01")

# Plans named explicitly in the methodology (G7, G10, Model 6).
NO_EXPORT = {("Notta", "Free")}
SEATS_UNPUBLISHED = {("Transkriptor", "Team"), ("Notta", "Business")}
ACCURATE = {("LongScribe", "Premium (Accurate mode)"), ("LongScribe", "Premium Pro (Accurate mode)")}
HIGH_ACCURACY = {("LongScribe", "High Accuracy")}
FREE_TOPUP = ("LongScribe", "Free + one-time top-up")


def d(value):
    value = (value or "").strip()
    return Decimal(value) if value != "" else None


def ceil_div(a, b):
    return (a / b).to_integral_value(rounding=ROUND_CEILING)


def overage_cost(plan, excess):
    """Cost of `excess` minutes beyond the pool; None if no overage price is published."""
    if excess <= 0:
        return Decimal(0)
    block = d(plan["overage_block_minutes"])
    price = d(plan["overage_block_usd"])
    if block is None or price is None:
        return None
    if plan["overage_rounding"] == "whole_block":
        return ceil_div(excess, block) * price
    return excess * price / block  # prorated


def base_monthly(plan):
    months = int(plan["commitment_months"] or 0)
    upfront = d(plan["upfront_usd"])
    if months > 1 and upfront is not None:
        return upfront / Decimal(months)  # annual base = invoice / commitment months (G11)
    return d(plan["monthly_usd"]) or Decimal(0)


def gate(plan, sc):
    """True when the workload breaks a published limit (strictly above it, G13)."""
    key = (plan["provider"], plan["plan"])
    if key in NO_EXPORT:
        return True
    if plan["quota_period"] == "one_time" or plan["billing"] == "trial":
        return True  # one-time trial cannot sustain a recurring workload (G2, G8)
    if d(plan["files_lifetime"]) is not None:
        return True  # lifetime file cap (G2, G8)
    fm = sc["file_minutes"]
    mx = d(plan["max_file_minutes"])
    if mx is not None and fm > mx:
        return True
    mb = d(plan["max_file_mb"])
    if mb is not None and fm * MB_PER_MINUTE > mb:
        return True
    fmon = d(plan["files_month"])
    if fmon is not None and sc["files"] > fmon:
        return True
    fday = d(plan["files_day"])
    if fday is not None and sc["peak_files_day"] > fday:
        return True
    # A free plan whose allowance is exceeded is excluded (Model 2, G5).
    if plan["billing"] == "free":
        q = d(plan["quota_minutes"])
        if q is not None and plan["quota_period"] == "month" and sc["minutes"] > q:
            return True
    return False


def separate_tier_cost(plan, sc):
    key = (plan["provider"], plan["plan"])
    minutes = sc["minutes"]
    if key in ACCURATE:
        minutes = minutes * 3  # 3 plan minutes per audio minute, packs included (G15)
    excess = max(Decimal(0), minutes - d(plan["quota_minutes"]))
    return base_monthly(plan) + overage_cost(plan, excess)


def is_unknown(plan, sc):
    key = (plan["provider"], plan["plan"])
    if key in SEATS_UNPUBLISHED:
        return True
    if plan["billing"] == "unresolved" or plan["quota_period"] == "unpublished":
        return True
    if d(plan["monthly_usd"]) is None and d(plan["upfront_usd"]) is None:
        return True
    return False


def cost(plan, sc):
    """Monthly cost, or None if the plan is over its pool with no overage price (G5)."""
    key = (plan["provider"], plan["plan"])
    minutes = sc["minutes"]
    if key == FREE_TOPUP:  # G3
        quota = d(plan["quota_minutes"])
        if sc["files"] > 3 or minutes > quota:
            packs = max(Decimal(1), ceil_div(max(Decimal(0), minutes - quota), d(plan["overage_block_minutes"])))
            return packs * d(plan["overage_block_usd"])
        return Decimal(0)
    base = base_monthly(plan)
    q = d(plan["quota_minutes"])
    period = plan["quota_period"]
    if period == "year":  # annual pool vs 12 months of demand (G4)
        excess = max(Decimal(0), minutes * 12 - q)
        ov = overage_cost(plan, excess)
        if ov is None:
            return None
        return (d(plan["upfront_usd"]) + ov) / Decimal(12)
    if period == "month":
        excess = max(Decimal(0), minutes - q)
    elif q is not None:  # quota_period none with an explicit 0 pool: pay per use
        excess = max(Decimal(0), minutes - q)
    else:  # no pool (unlimited / bounded by file limits)
        excess = Decimal(0)
    ov = overage_cost(plan, excess)
    if ov is None:
        return None
    return base + ov


def open_limits(plan):
    return plan["max_file_minutes"].strip() == "" or plan["minute_pool"] == "none_published"


def evaluate(plan, sc):
    key = (plan["provider"], plan["plan"])
    if gate(plan, sc):
        return "excluded", None
    if key in ACCURATE or key in HIGH_ACCURACY:
        return "separate_tier", separate_tier_cost(plan, sc)
    if is_unknown(plan, sc):
        return "unknown", None
    c = cost(plan, sc)
    if c is None:
        # free plans over allowance are already excluded by the gate
        return "unknown", None
    return ("estimate_open_limits" if open_limits(plan) else "estimate"), c


def main():
    with open(os.path.join(INPUTS, "plans.csv"), newline="", encoding="utf-8") as f:
        plans = list(csv.DictReader(f))
    with open(os.path.join(INPUTS, "scenarios.csv"), newline="", encoding="utf-8") as f:
        scenarios = []
        for r in csv.DictReader(f):
            scenarios.append({
                "scenario": r["scenario"],
                "minutes": Decimal(r["minutes"]),
                "file_minutes": Decimal(r["file_minutes"]),
                "files": Decimal(r["files"]),
                "peak_files_day": Decimal(r["peak_files_day"]),
            })
    rows = []
    for sc in scenarios:
        for p in plans:
            status, c = evaluate(p, sc)
            value = "" if c is None else str(c.quantize(CENT, rounding=ROUND_HALF_UP))
            rows.append([sc["scenario"], p["provider"], p["plan"], p["billing"], status, value])
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["scenario", "provider", "plan", "billing", "status", "modeled_monthly_usd"])
        w.writerows(rows)
    print(len(rows), "rows")
    counts = {}
    for r in rows:
        counts[r[4]] = counts.get(r[4], 0) + 1
    for k in sorted(counts):
        print(k, counts[k])


if __name__ == "__main__":
    main()
