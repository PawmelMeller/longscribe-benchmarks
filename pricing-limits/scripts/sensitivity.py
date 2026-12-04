"""Sensitivity of the summaries to the model's assumptions (added in 1.3.0).

The main results use one set of assumptions. This script re-runs the same model with each
assumption changed on its own and reports, for the seven summary workloads, which product and
plan is cheapest and how many plan results change status. Nothing here replaces the main
results; it shows which conclusions are stable.

Variants:
- baseline: 128 kbit/s MP3 (0.96 MB/min), files spread evenly over 30 days, conditional (†)
  estimates allowed, every product.
- documented_only: only fully documented estimates count (an unpublished limit blocks a plan).
- bitrate_64 / bitrate_192: per-file size computed at 64 or 192 kbit/s MP3.
- one_day_batch: all of the month's files uploaded on a single day (daily file caps bind).
- without_longscribe: the publisher's own product removed (conflict-of-interest check).

Outputs: results/sensitivity_variants.csv and results/sensitivity_stability.csv.
"""
from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import build

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
SCOPES = {"no_commitment": False, "any_billing": True}


def run(mb_per_minute: Decimal, one_day: bool) -> list[dict]:
    """The model's result rows under one size assumption and upload schedule."""
    saved = build.MB_PER_MINUTE
    build.MB_PER_MINUTE = mb_per_minute
    try:
        plans = [dict(p) for p in build.PLANS]
        rows = []
        for s in build.build_scenarios():
            if one_day:
                s = dict(s, peak_files_day=s["files"])
            for p in plans:
                e = build.evaluate(p, s)
                rows.append(dict(scenario=s["scenario"], provider=p["provider"], plan=p["plan"],
                                 billing=p["billing"], status=e["status"],
                                 modeled_monthly_usd=None if e["cost"] is None else str(e["cost"])))
        return rows
    finally:
        build.MB_PER_MINUTE = saved


def cheapest_overall(rows: list[dict], scenario: str, allow_annual: bool, statuses: tuple,
                     drop: str | None = None, paid_only: bool = False) -> tuple[str, str, str, str]:
    best = None
    for r in rows:
        if r["scenario"] != scenario or r["status"] not in statuses or r["provider"] == drop:
            continue
        if not allow_annual and r["billing"] not in build.NO_COMMITMENT:
            continue
        if paid_only and Decimal(r["modeled_monthly_usd"]) == 0:
            continue
        key = (Decimal(r["modeled_monthly_usd"]), r["status"] != "estimate", r["provider"], r["plan"])
        if best is None or key < best[0]:
            best = (key, r)
    if best is None:
        return "", "", "", ""
    r = best[1]
    return r["provider"], f"{r['plan']} ({r['billing']})", r["modeled_monthly_usd"], r["status"]


def product_cells(rows: list[dict], statuses: tuple, allow_annual: bool, providers: list[str]) -> dict:
    """Per-product minimum (the summary-table cell) for each summary workload."""
    summary = build.build_summary(rows, providers, allow_annual, statuses)
    return {(r["provider"], s): (r[s], r[f"{s}_plan"]) for r in summary for s in build.SUMMARY_SCENARIOS}


def main() -> None:
    baseline = run(build.MB_PER_MINUTE, one_day=False)
    providers = sorted({p["provider"] for p in build.PLANS}, key=str.lower)
    variants = {
        "baseline": (baseline, build.NUMERIC, None),
        "documented_only": (baseline, ("estimate",), None),
        "bitrate_64": (run(Decimal("0.48"), one_day=False), build.NUMERIC, None),
        "bitrate_192": (run(Decimal("1.44"), one_day=False), build.NUMERIC, None),
        "one_day_batch": (run(build.MB_PER_MINUTE, one_day=True), build.NUMERIC, None),
        "without_longscribe": (baseline, build.NUMERIC, "LongScribe"),
    }
    base_status = {(r["scenario"], r["provider"], r["plan"], r["billing"]): r["status"] for r in baseline}
    base_cells = {scope: product_cells(baseline, build.NUMERIC, annual, providers) for scope, annual in SCOPES.items()}
    out, cell_changes, overview = [], [], []
    for name, (rows, statuses, drop) in variants.items():
        changed = sum(1 for r in rows
                      if r["status"] != base_status[(r["scenario"], r["provider"], r["plan"], r["billing"])])
        n_cells = n_changed = 0
        for scope, annual in SCOPES.items():
            cells = product_cells(rows, statuses, annual, providers)
            for (provider, scenario), value in cells.items():
                if provider == drop:
                    continue
                n_cells += 1
                before = base_cells[scope][(provider, scenario)]
                if value != before:
                    n_changed += 1
                    cell_changes.append(dict(variant=name, scope=scope, scenario=scenario, provider=provider,
                                             baseline=f"{before[0]} {before[1]}".strip(),
                                             variant_value=f"{value[0]} {value[1]}".strip()))
            for scenario in build.SUMMARY_SCENARIOS:
                provider, plan, cost, status = cheapest_overall(rows, scenario, annual, statuses, drop)
                pprov, pplan, pcost, pstatus = cheapest_overall(rows, scenario, annual, statuses, drop, paid_only=True)
                numeric = sum(1 for r in rows if r["scenario"] == scenario and r["status"] in statuses
                              and r["provider"] != drop and (annual or r["billing"] in build.NO_COMMITMENT))
                out.append(dict(variant=name, scenario=scenario, scope=scope, cheapest_provider=provider,
                                cheapest_plan=plan, cheapest_monthly_usd=cost, cheapest_status=status,
                                cheapest_paid_provider=pprov, cheapest_paid_plan=pplan,
                                cheapest_paid_monthly_usd=pcost, cheapest_paid_status=pstatus,
                                numeric_plan_results=numeric))
        overview.append(dict(variant=name, plan_status_changes_all_42_workloads=changed,
                             product_summary_cells=n_cells, product_summary_cells_changed=n_changed))
    build.write_csv(RESULTS / "sensitivity_variants.csv", out)
    build.write_csv(RESULTS / "sensitivity_cell_changes.csv", cell_changes,
                    ["variant", "scope", "scenario", "provider", "baseline", "variant_value"])
    build.write_csv(RESULTS / "sensitivity_overview.csv", overview)
    for row in overview:
        print(row)


if __name__ == "__main__":
    main()
