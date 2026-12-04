"""Robustness of the cheapest-plan results (added in 1.4.0, post-hoc).

1.3.0 changed one assumption at a time on the seven summary workloads. This script:

1. Combined grid: every combination of size assumption (64 / 128 / 192 kbit/s), upload schedule
   (even / all files on one day), evidence rule (conditional † allowed / documented only) and
   product set (all / without LongScribe) = 24 variants, on all 42 workloads, with and without
   annual billing. For each workload it records the cheapest paid plan (cost above $0) in every
   variant and how often the baseline's cheapest paid plan stays cheapest.
2. LongScribe public-only: the five LongScribe limit values known only from its code (the 2 GiB
   paid upload cap on four rows, the 1,000-minute High Accuracy pack) are treated as unpublished,
   exactly like any other vendor's unprinted limit; every changed result is listed.
3. Tax: hypothetical rates of 0, 19, 23 and 27% added (a) to every price and (b) only to the two
   products whose page states that prices exclude tax (ElevenLabs, Transcribethis.io), the
   bound when every other price already includes tax. Rates are illustrative, not anyone's
   actual tax.

Outputs: results/robustness_grid.csv, results/robustness_stability.csv,
results/longscribe_public_only.csv, results/tax_variants.csv.
"""
from __future__ import annotations

import csv
import itertools
from decimal import Decimal
from pathlib import Path

import build
from sensitivity import run

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OVERVIEW: list[dict] = []  # results/robustness_overview.csv: one headline measure per row


def note(measure: str, value: int, of: int | str = "") -> None:
    OVERVIEW.append(dict(measure=measure, value=value, of=of))
    print(f"{measure}: {value}" + (f" of {of}" if of != "" else ""))
BITRATES = {"64": Decimal("0.48"), "128": Decimal("0.96"), "192": Decimal("1.44")}
SCOPES = {"no_commitment": False, "any_billing": True}
TAX_EXCLUSIVE = ("ElevenLabs", "Transcribethis.io")  # evidence/tax_statements.csv
TAX_RATES = ("0", "19", "23", "27")


def cheapest_paid(rows: list[dict], scenario: str, allow_annual: bool, statuses: tuple,
                  drop: str | None = None, price: callable = None) -> tuple:
    best = None
    for r in rows:
        if (r["scenario"] != scenario or r["status"] not in statuses or r["provider"] == drop
                or (not allow_annual and r["billing"] not in build.NO_COMMITMENT)):
            continue
        cost = Decimal(r["modeled_monthly_usd"])
        if price:
            cost = price(r, cost)
        if cost == 0:
            continue
        k = (cost, r["status"] != "estimate", r["provider"], r["plan"], r["billing"])
        if best is None or k < best[0]:
            best = (k, r)
    if best is None:
        return "", "", "", ""
    (cost, *_), r = best
    return r["provider"], f"{r['plan']} ({r['billing']})", str(build.money(cost)), r["status"]


def grid() -> None:
    runs = {(b, d): run(mb, one_day=d) for (b, mb), d in itertools.product(BITRATES.items(), (False, True))}
    scenarios = [s["scenario"] for s in build.build_scenarios()]
    rows = []
    for (b, day), evidence, products in itertools.product(runs, ("conditional_allowed", "documented_only"),
                                                          ("all", "without_longscribe")):
        statuses = build.NUMERIC if evidence == "conditional_allowed" else ("estimate",)
        drop = "LongScribe" if products == "without_longscribe" else None
        for scenario in scenarios:
            for scope, annual in SCOPES.items():
                provider, plan, cost, status = cheapest_paid(runs[(b, day)], scenario, annual, statuses, drop)
                rows.append(dict(bitrate_kbits=b, schedule="one_day" if day else "even", evidence=evidence,
                                 products=products, scenario=scenario, scope=scope, cheapest_paid_provider=provider,
                                 cheapest_paid_plan=plan, cheapest_paid_monthly_usd=cost, cheapest_paid_status=status))
    build.write_csv(RESULTS / "robustness_grid.csv", rows)
    stability = []
    for scenario in scenarios:
        for scope in SCOPES:
            for evidence in ("conditional_allowed", "documented_only"):
                for products in ("all", "without_longscribe"):
                    sub = [r for r in rows if r["scenario"] == scenario and r["scope"] == scope
                           and r["evidence"] == evidence and r["products"] == products]
                    ref = next(r for r in sub if r["bitrate_kbits"] == "128" and r["schedule"] == "even")
                    same = sum(1 for r in sub if (r["cheapest_paid_provider"], r["cheapest_paid_plan"])
                               == (ref["cheapest_paid_provider"], ref["cheapest_paid_plan"]))
                    stability.append(dict(
                        scenario=scenario, scope=scope, evidence=evidence, products=products,
                        cheapest_paid_at_128k_even=f"{ref['cheapest_paid_provider']} {ref['cheapest_paid_plan']}".strip(),
                        monthly_usd=ref["cheapest_paid_monthly_usd"], status=ref["cheapest_paid_status"],
                        size_schedule_variants=len(sub), same_plan=same,
                        distinct_cheapest_providers="; ".join(sorted({r["cheapest_paid_provider"] for r in sub
                                                                      if r["cheapest_paid_provider"]}))))
    build.write_csv(RESULTS / "robustness_stability.csv", stability)
    for evidence in ("conditional_allowed", "documented_only"):
        for products in ("all", "without_longscribe"):
            sel = [s for s in stability if s["evidence"] == evidence and s["products"] == products]
            note(f"stable_{evidence}_{products}", sum(s["same_plan"] == s["size_schedule_variants"] for s in sel), len(sel))
    for products in ("all", "without_longscribe"):
        agree = ls_pick = 0
        for scenario in scenarios:
            for scope in SCOPES:
                pick = {s["evidence"]: s["cheapest_paid_at_128k_even"] for s in stability
                        if s["scenario"] == scenario and s["scope"] == scope and s["products"] == products}
                agree += pick["conditional_allowed"] == pick["documented_only"]
                ls_pick += (pick["conditional_allowed"] != pick["documented_only"]
                            and pick["conditional_allowed"].startswith("LongScribe"))
        note(f"evidence_rules_agree_{products}", agree, len(scenarios) * len(SCOPES))
        if products == "all":
            note("evidence_rules_disagree_conditional_pick_is_longscribe", ls_pick,
                 len(scenarios) * len(SCOPES) - agree)


def longscribe_public_only() -> None:
    saved = build.PLANS
    baseline = run(build.MB_PER_MINUTE, one_day=False)
    plans = []
    for p in saved:
        q = dict(p)
        if p["provider"] == "LongScribe" and p["evidence"] == "own_code_and_production":
            if p["plan"] in ("Premium", "Premium Pro", "Premium (Accurate mode)", "Premium Pro (Accurate mode)"):
                q["max_file_mb"] = None
            if p["plan"] == "High Accuracy":
                q["overage_block_minutes"] = None
                q["overage_block_usd"] = None
        plans.append(q)
    build.PLANS = plans
    try:
        public = run(build.MB_PER_MINUTE, one_day=False)
    finally:
        build.PLANS = saved
    base = {(r["scenario"], r["provider"], r["plan"], r["billing"]): r for r in baseline}
    out = []
    for r in public:
        b = base[(r["scenario"], r["provider"], r["plan"], r["billing"])]
        if (b["status"], b["modeled_monthly_usd"]) != (r["status"], r["modeled_monthly_usd"]):
            out.append(dict(scenario=r["scenario"], provider=r["provider"], plan=r["plan"], billing=r["billing"],
                            baseline_status=b["status"], baseline_usd=b["modeled_monthly_usd"] or "",
                            public_only_status=r["status"], public_only_usd=r["modeled_monthly_usd"] or ""))
    build.write_csv(RESULTS / "longscribe_public_only.csv", out,
                    ["scenario", "provider", "plan", "billing", "baseline_status", "baseline_usd",
                     "public_only_status", "public_only_usd"])
    providers = sorted({p["provider"] for p in saved}, key=str.lower)
    changed_cells = 0
    for annual in SCOPES.values():
        for statuses in (build.NUMERIC, ("estimate",)):
            a = build.build_summary(baseline, providers, annual, statuses)
            b = build.build_summary(public, providers, annual, statuses)
            changed_cells += sum(1 for x, y in zip(a, b) for s in build.SUMMARY_SCENARIOS
                                 if (x[s], x[f"{s}_plan"]) != (y[s], y[f"{s}_plan"]))
    note("longscribe_public_only_results_changed", len(out), len(public))
    note("longscribe_public_only_standard_results_changed",
         sum(1 for r in out if "Accurate" not in r["plan"] and r["plan"] != "High Accuracy"))
    note("longscribe_public_only_summary_cells_changed", changed_cells)


def tax_variants() -> None:
    baseline = run(build.MB_PER_MINUTE, one_day=False)
    out = []
    for rate, applies in itertools.product(TAX_RATES, ("all_products", "only_stated_exclusive")):
        factor = 1 + Decimal(rate) / 100

        def price(r: dict, cost: Decimal) -> Decimal:
            if applies == "all_products" or r["provider"] in TAX_EXCLUSIVE:
                return cost * factor
            return cost

        for s in build.SUMMARY_SCENARIOS:
            for scope, annual in SCOPES.items():
                base = cheapest_paid(baseline, s, annual, build.NUMERIC)
                var = cheapest_paid(baseline, s, annual, build.NUMERIC, price=price)
                out.append(dict(tax_rate_percent=rate, applied_to=applies, scenario=s, scope=scope,
                                cheapest_paid_provider=var[0], cheapest_paid_plan=var[1],
                                cheapest_paid_monthly_usd=var[2],
                                same_plan_as_untaxed="yes" if var[:2] == base[:2] else "no"))
    build.write_csv(RESULTS / "tax_variants.csv", out)
    for applies in ("all_products", "only_stated_exclusive"):
        sel = [r for r in out if r["applied_to"] == applies]
        note(f"tax_{applies}_cheapest_paid_changed", sum(r["same_plan_as_untaxed"] == "no" for r in sel), len(sel))


if __name__ == "__main__":
    grid()
    longscribe_public_only()
    tax_variants()
    build.write_csv(RESULTS / "robustness_overview.csv", OVERVIEW, ["measure", "value", "of"])
