"""Build every data and result file of the pricing & free limits benchmark.

Standard library only. Run from any directory:  python pricing-limits/scripts/build.py
Money is computed with Decimal and rounded half-up to cents only at the end.
"""
from __future__ import annotations

import csv
import json
import math
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from plans import FIELDS, OBSERVED, PLANS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"
VERSION = "1.4.1"

# A file's size is not part of any workload description, but several plans cap
# size rather than duration. To apply those caps we assume one common format:
# 128 kbit/s MP3 = 0.96 MB per minute (decimal megabytes).
MB_PER_MINUTE = Decimal("0.96")
# scripts/sensitivity.py re-runs the model with 64 and 192 kbit/s (0.48 and 1.44 MB per minute).


def kbits(mb_per_minute: Decimal) -> int:
    return int(mb_per_minute * 1000 * 8 / 60)
ACCURATE_MULTIPLIER = 3
CENTS = Decimal("0.01")

STATUSES = ("estimate", "estimate_open_limits", "unknown", "excluded", "separate_tier")
NUMERIC = ("estimate", "estimate_open_limits")


def D(value) -> Decimal:
    return Decimal(str(value))


def money(value: Decimal) -> Decimal:
    return value.quantize(CENTS, rounding=ROUND_HALF_UP)


def build_scenarios() -> list[dict]:
    """30-day month, equal-length files spread evenly, one pass, no splitting."""
    out = []
    for hours in [1, 5, 10, 20, 50, 100, 156, 300]:
        for length in [3, 15, 30, 60, 180, 360, 600]:
            minutes = hours * 60
            if minutes % length:
                continue
            files = minutes // length
            out.append(dict(scenario=f"{hours}h_{length}min", hours=hours, minutes=minutes,
                            file_minutes=length, files=files, peak_files_day=math.ceil(files / 30)))
    # Three 400-minute files: tests per-file caps with few recordings.
    out.append(dict(scenario="20h_400min", hours=20, minutes=1200, file_minutes=400, files=3, peak_files_day=1))
    return out


def is_ls(p: dict, *plans: str) -> bool:
    return p["provider"] == "LongScribe" and (not plans or p["plan"] in plans)


def gate_violations(p: dict, s: dict) -> list[str]:
    """Published limits the workload breaks. Unpublished limits are never assumed to pass silently:
    they are reported by open_limits()."""
    out = []
    if p["billing"] == "trial" or p["quota_period"] == "one_time":
        out.append("one-time trial allowance cannot sustain a recurring monthly workload")
    if p["files_lifetime"] is not None:
        out.append(f"lifetime cap of {p['files_lifetime']} files cannot sustain a recurring workload")
    if p["max_file_minutes"] is not None and s["file_minutes"] > p["max_file_minutes"]:
        out.append(f"file longer than the {p['max_file_minutes']}-minute per-file limit")
    if p["max_file_mb"] is not None and D(s["file_minutes"]) * MB_PER_MINUTE > D(p["max_file_mb"]):
        out.append(f"file size at {kbits(MB_PER_MINUTE)} kbit/s MP3 ({D(s['file_minutes']) * MB_PER_MINUTE:.0f} MB) exceeds the "
                   f"{float(p['max_file_mb']):.0f} MB per-file limit")
    if p["files_month"] is not None and s["files"] > p["files_month"]:
        out.append(f"{s['files']} files exceed {p['files_month']} files/month")
    if p["files_day"] is not None and s["peak_files_day"] > p["files_day"]:
        out.append(f"{s['peak_files_day']} files on peak day exceed {p['files_day']} files/day")
    if p["provider"] == "Notta" and p["plan"] == "Free":
        out.append("transcript export is not included in the free plan")
    return out


def open_limits(p: dict) -> list[str]:
    """Limits that matter for the workload but are not published (or not verified)."""
    out = []
    # Applied to LongScribe too: its lack of a per-file duration cap is known from its own code but
    # is not stated on its public pages (1.2.0 correction; 1.1.0 exempted code-verified facts).
    if p["max_file_minutes"] is None:
        out.append("per-file duration limit not published")
    if p["minute_pool"] == "none_published":
        out.append("no published minute cap; fair use and throughput not verified")
    return out


def caveats(p: dict) -> list[str]:
    out = []
    if p["quota_kind"] == "media":
        out.append("media minutes shared with recording and editing")
    if p["quota_period"] == "year":
        out.append("annual allowance, usage assumed even across 12 months")
    if p["per_user"]:
        out.append("per-seat price, one seat")
    if p["billing"] == "annual":
        out.append(f"requires ${float(p['upfront_usd']):.2f} paid upfront for 12 months")
    if p["evidence"] == "vendor_page_derived":
        out.append("annual invoice derived from the displayed monthly equivalent")
    if p["provider"] == "ElevenLabs":
        out.append("allowance comes from shared credits; no other credit use assumed")
    if p["provider"] == "Riverside":
        out.append("one speaker label for multi-speaker audio")
    if p["provider"] == "TranscribeMe":
        out.append("no speaker identification; billing increment not published")
    if p["provider"] == "Transkriptor" and p["plan"].startswith("Bulk"):
        out.append("bulk offer eligibility not published")
    if p["overage_terms"] and p["provider"] == "UniScribe":
        out.append("overage packs valid 90 days")
    return out


def cost_with_allowance(p: dict, demand: int) -> tuple[Decimal | None, str]:
    """Monthly cost for `demand` billable minutes in a month (x12 for annual pools)."""
    # Annual plans: the monthly equivalent is the invoice / 12, never a rounded display figure.
    if p["billing"] == "annual" and p["upfront_usd"] is not None:
        base = D(p["upfront_usd"]) / 12
    else:
        base = D(p["monthly_usd"])
    q = p["quota_minutes"]
    if q is None:
        return base, ""
    year = p["quota_period"] == "year"
    total = demand * 12 if year else demand
    excess = max(0, total - q)
    if not excess:
        return base, ""
    if not p["overage_block_minutes"]:
        return None, "allowance exceeded and no overage price is published"
    if p["overage_rounding"] == "prorated":
        blocks = D(excess) / D(p["overage_block_minutes"])
        extra = blocks * D(p["overage_block_usd"])
    else:
        blocks = math.ceil(excess / p["overage_block_minutes"])
        extra = D(blocks) * D(p["overage_block_usd"])
    if year:
        extra = extra / 12
    if q == 0:
        note = ""
    elif p["overage_rounding"] == "prorated":
        note = f"includes {excess} min of metered overage"
    else:
        note = f"includes {blocks} extra block(s) of {p['overage_block_minutes']} min"
    return base + extra, note


def evaluate(p: dict, s: dict) -> dict:
    m = s["minutes"]
    violations = gate_violations(p, s)
    if is_ls(p, "Free + one-time top-up"):
        # Positive top-up balance removes the 3-recordings cap (PR 1675).
        violations = [v for v in violations if "files/month" not in v]
    if violations:
        return dict(status="excluded", cost=None, reason="; ".join(violations))
    if p["billing"] == "unresolved" or p["quota_period"] == "unpublished":
        return dict(status="unknown", cost=None, reason="billing cadence or allowance not published")
    if p["provider"] in ("Notta", "Transkriptor") and p["plan"] in ("Business", "Team"):
        return dict(status="unknown", cost=None, reason="minimum seats and team terms not published")

    notes = caveats(p)
    if is_ls(p, "Free + one-time top-up"):
        needs_pack = s["files"] > 3 or m > p["quota_minutes"]
        if not needs_pack:
            cost, extra = D(0), "workload fits the Free plan; no pack needed"
        else:
            packs = max(1, math.ceil(max(0, m - p["quota_minutes"]) / p["overage_block_minutes"]))
            cost = D(packs) * D(p["overage_block_usd"])
            extra = (f"{packs} pack(s) bought this month; unused minutes carry over but are not valued "
                     "(first-month cash outlay)")
        notes.append(extra)
    else:
        demand = m * ACCURATE_MULTIPLIER if "Accurate" in p["plan"] else m
        cost, extra = cost_with_allowance(p, demand)
        if cost is None:
            if p["billing"] == "free":
                return dict(status="excluded", cost=None, reason="monthly free allowance exceeded")
            return dict(status="unknown", cost=None, reason=extra)
        if extra:
            notes.append(extra)
        if is_ls(p) and "extra block" in extra:
            notes.append("top-up bought in the month of need; carried-over minutes not valued")

    if "Accurate" in p["plan"] or p["plan"] == "High Accuracy":
        notes.insert(0, "different transcription mode; not comparable with standard-mode plans")
        return dict(status="separate_tier", cost=money(cost), reason="; ".join(notes))
    unverified = open_limits(p)
    status = "estimate_open_limits" if unverified else "estimate"
    return dict(status=status, cost=money(cost), reason="; ".join(unverified + notes))


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("" if v is None else v) for k, v in row.items()})


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8", newline="\n")


def plan_key(p: dict) -> str:
    return f"{p['provider']} | {p['plan']} | {p['billing']}"


SUMMARY_SCENARIOS = ["1h_30min", "5h_60min", "20h_60min", "20h_400min", "50h_60min", "100h_60min", "300h_60min"]
NO_COMMITMENT = {"free", "monthly", "usage"}


def cheapest(results: list[dict], provider: str, scenario: str, allow_annual: bool,
             statuses: tuple = NUMERIC) -> dict | None:
    rows = [r for r in results if r["provider"] == provider and r["scenario"] == scenario
            and r["status"] in statuses and (allow_annual or r["billing"] in NO_COMMITMENT)]
    if not rows:
        return None
    rank = {"estimate": 0, "estimate_open_limits": 1}
    return min(rows, key=lambda r: (D(r["modeled_monthly_usd"]), rank[r["status"]], r["billing"] != "monthly"))


def build_summary(results: list[dict], providers: list[str], allow_annual: bool,
                  statuses: tuple = NUMERIC) -> list[dict]:
    """Cheapest eligible plan per provider and workload. With statuses=("estimate",) only
    fully documented estimates count; a provider whose only numeric results depend on an
    unpublished limit is then shown as "conditional only"."""
    out = []
    for provider in providers:
        row = {"provider": provider}
        for scenario in SUMMARY_SCENARIOS:
            best = cheapest(results, provider, scenario, allow_annual, statuses)
            if best is None:
                seen = {r["status"] for r in results if r["provider"] == provider and r["scenario"] == scenario}
                annual_only = cheapest(results, provider, scenario, True, statuses) is not None
                conditional = cheapest(results, provider, scenario, allow_annual) is not None
                # 1.3.0: "no eligible plan" is split, so a broken published limit is never
                # reported together with a price or term the vendor does not publish.
                if annual_only:
                    row[scenario] = "annual billing only"
                elif conditional:
                    row[scenario] = "conditional only"
                elif seen <= {"unknown", "separate_tier"}:
                    row[scenario] = "not costed"
                elif seen <= {"excluded", "separate_tier"}:
                    row[scenario] = "limits exceeded"
                else:
                    row[scenario] = "limits exceeded or not costed"
                row[f"{scenario}_plan"] = ""
                row[f"{scenario}_status"] = ""
            else:
                row[scenario] = best["modeled_monthly_usd"]
                row[f"{scenario}_plan"] = f"{best['plan']} ({best['billing']})"
                row[f"{scenario}_status"] = best["status"]
        out.append(row)
    return out


def pack_validity(p: dict) -> str:
    terms = (p["overage_terms"] or "").lower()
    if "does not expire" in terms:
        return "no expiry"
    if "valid 90 days" in terms:
        return "90 days"
    return "not published"


def pack_cost_split(plans: list[dict], scenarios: list[dict], results: list[dict]) -> list[dict]:
    """For plans sold in whole blocks (packs), separate this month's purchase from the value of
    the minutes actually used. The modeled cost elsewhere is the purchase (cash outlay); the
    consumed value prices only the used minutes at the pack's per-minute rate. Unused minutes
    carry over only where the vendor says so; their later use is not modeled."""
    by_key = {(r["scenario"], r["provider"], r["plan"], r["billing"]): r for r in results}
    out = []
    for p in plans:
        if p["overage_rounding"] != "whole_block" or not p["overage_block_minutes"]:
            continue
        for s in scenarios:
            r = by_key[(s["scenario"], p["provider"], p["plan"], p["billing"])]
            if r["modeled_monthly_usd"] is None:
                continue
            demand = s["minutes"] * (ACCURATE_MULTIPLIER if "Accurate" in p["plan"] else 1)
            total = demand * 12 if p["quota_period"] == "year" else demand
            excess = max(0, total - (p["quota_minutes"] or 0))
            block = p["overage_block_minutes"]
            if is_ls(p, "Free + one-time top-up") and s["files"] > 3:
                blocks = max(1, math.ceil(excess / block))  # a positive balance lifts the 3-recording cap
            elif excess:
                blocks = math.ceil(excess / block)
            else:
                continue
            per_minute = D(p["overage_block_usd"]) / D(block)
            purchase = D(r["modeled_monthly_usd"])
            unused_value = D(blocks * block - excess) * per_minute
            if p["quota_period"] == "year":
                unused_value = unused_value / 12
            out.append(dict(
                scenario=s["scenario"], provider=p["provider"], plan=p["plan"], billing=p["billing"],
                status=r["status"], purchase_this_month_usd=money(purchase),
                consumed_value_usd=money(purchase - unused_value), pack_minutes_bought=blocks * block,
                pack_minutes_used=excess, unused_pack_minutes=blocks * block - excess,
                unused_minutes_validity=pack_validity(p)))
    return out


def promotions(results: list[dict]) -> list[dict]:
    """LongScribe's first-month offer: $5 off the first Premium invoice, once per account."""
    first_discount = D("5.00")
    renewal = D("9.99")
    rows = []
    for r in results:
        if (r["provider"], r["plan"], r["billing"]) != ("LongScribe", "Premium", "monthly"):
            continue
        row = dict(scenario=r["scenario"], status=r["status"], first_month_usd="", renewal_month_usd="",
                   first_year_usd="", first_year_monthly_equivalent_usd="", notes="")
        if r["status"] in NUMERIC:
            month = D(r["modeled_monthly_usd"])
            row["first_month_usd"] = money(month - first_discount)
            row["renewal_month_usd"] = money(month)
            if month == renewal:
                year = renewal * 12 - first_discount
                row["first_year_usd"] = money(year)
                row["first_year_monthly_equivalent_usd"] = money(year / 12)
                row["notes"] = "eligible new Premium subscriber; workload within the 5,000-minute allowance"
            else:
                row["notes"] = ("first month includes a top-up; first-year total not computed because "
                                "carried-over top-up minutes would lower later months")
        else:
            row["notes"] = r["reason"]
        rows.append(row)
    return rows


COMPETITOR_PROMOTIONS = [
    dict(provider="ElevenLabs", plan="Starter", offer="first month $1, then $6/month", first_month_usd="1.00",
         renewal_month_usd="6.00", first_year_usd="67.00", modeled="no",
         conditions="'First-month offers ... can be used once'; banner says 'Ends December 15' (no year printed)",
         source="https://elevenlabs.io/pricing"),
    dict(provider="ElevenLabs", plan="Creator", offer="first month $11, then $22/month", first_month_usd="11.00",
         renewal_month_usd="22.00", first_year_usd="253.00", modeled="no",
         conditions="can be used once; end date for this tier not stated", source="https://elevenlabs.io/pricing"),
    dict(provider="Otter", plan="Pro / Business annual", offer="50% off annual plans (Cyber Monday banner)",
         first_month_usd="", renewal_month_usd="", first_year_usd="", modeled="no",
         conditions="no end date shown; a further $4.17 Pro annual line is limited to India-issued cards",
         source="https://otter.ai/pricing"),
    dict(provider="Notta", plan="Pro / Business", offer="'40% OFF' badges on plan cards", first_month_usd="",
         renewal_month_usd="", first_year_usd="", modeled="no",
         conditions="terms of the badge not stated next to it; list prices used", source="https://www.notta.ai/en/pricing"),
    dict(provider="Transcribethis.io", plan="Standard / Premium", offer="discounted paid trial $5.99 / $7.99",
         first_month_usd="", renewal_month_usd="", first_year_usd="", modeled="no",
         conditions="FAQ says it is offered only in some places in the app", source="https://transcribethis.io/pricing"),
]


def main() -> None:
    DATA.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    plans = [dict(p) for p in PLANS]
    keys = [plan_key(p) for p in plans]
    assert len(set(keys)) == len(keys), "duplicate plan rows"
    for p in plans:
        for f in ("monthly_usd", "upfront_usd", "overage_block_usd", "max_file_mb"):
            if p[f] is not None:
                p[f] = float(D(p[f]).quantize(Decimal("0.0001")))
    write_csv(DATA / "plans.csv", plans, FIELDS)
    write_json(DATA / "plans.json", plans)

    scenarios = build_scenarios()
    write_csv(DATA / "scenarios.csv", scenarios)

    results = []
    for s in scenarios:
        for p in plans:
            e = evaluate(p, s)
            results.append(dict(scenario=s["scenario"], provider=p["provider"], plan=p["plan"],
                                billing=p["billing"], status=e["status"],
                                modeled_monthly_usd=None if e["cost"] is None else str(e["cost"]),
                                upfront_usd=p["upfront_usd"] if e["cost"] is not None else None,
                                reason=e["reason"]))
    write_csv(RESULTS / "scenario_results.csv", results)
    write_json(RESULTS / "scenario_results.json", results)

    providers = sorted({p["provider"] for p in plans}, key=str.lower)
    write_csv(RESULTS / "summary_no_commitment.csv", build_summary(results, providers, allow_annual=False))
    write_csv(RESULTS / "summary_any_billing.csv", build_summary(results, providers, allow_annual=True))
    documented = ("estimate",)
    write_csv(RESULTS / "summary_documented_no_commitment.csv",
              build_summary(results, providers, allow_annual=False, statuses=documented))
    write_csv(RESULTS / "summary_documented_any_billing.csv",
              build_summary(results, providers, allow_annual=True, statuses=documented))
    write_csv(RESULTS / "pack_cost_split.csv", pack_cost_split(plans, scenarios, results))

    promo = promotions(results)
    write_csv(RESULTS / "longscribe_intro_offer.csv", promo)
    write_csv(DATA / "competitor_promotions.csv", COMPETITOR_PROMOTIONS)

    mode_rows = []
    for name, price, quota in [("Premium", "9.99", 5000), ("Premium Pro", "14.99", 20000)]:
        for mode, mult in [("Standard", 1), ("Accurate", ACCURATE_MULTIPLIER)]:
            mode_rows.append(dict(plan=name, mode=mode, price_usd=price, plan_minutes=quota,
                                  plan_minutes_per_audio_minute=mult, included_audio_minutes=quota // mult))
    write_csv(RESULTS / "longscribe_mode_capacity.csv", mode_rows)

    counts = {k: sum(r["status"] == k for r in results) for k in STATUSES}
    numeric_providers = sorted({r["provider"] for r in results if r["status"] in NUMERIC})
    meta = dict(
        version=VERSION, observed_date=OBSERVED, providers_in_model=len(providers),
        providers_with_numeric_estimate=len(numeric_providers), plan_rows=len(plans),
        scenarios=len(scenarios), evaluations=len(results), status_counts=counts,
        mb_per_minute_assumption=str(MB_PER_MINUTE),
    )
    write_json(RESULTS / "summary.json", meta)
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
