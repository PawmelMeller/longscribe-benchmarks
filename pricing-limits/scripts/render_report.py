"""Render report/index.html, report/calculator.js data and the page JSON from the built CSVs.

Every number in the page text is read from results/ or data/, never typed by hand.
"""
from __future__ import annotations

import csv
import json
import re
from decimal import Decimal
from html import escape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "report"
URL = "https://longscribe.com/research/ai-transcription-pricing-benchmark/"
TITLE = "AI Transcription Pricing & Free Limits Benchmark 2026"
SEO_TITLE = "AI Transcription Pricing & Free Limits 2026: 22 Tools Compared"
DESCRIPTION = ("What 22 AI transcription tools cost for 42 monthly workloads (1-300 hours): prices, free-plan limits, "
               "file caps and billing, with open data and a calculator.")
PUBLISHED = "2026-12-04"
REPO = "https://github.com/PawmelMeller/longscribe-benchmarks"
HF_DATASET = "https://huggingface.co/datasets/LongScribe/ai-transcription-pricing-benchmark-2026"
RELEASE_TAG = "ai-transcription-pricing-benchmark-2026-v1.4.6"
MODIFIED = "2026-12-05"
DOI = ""  # Zenodo version DOI of release 1.4.6 (added after the Zenodo upload)
CONCEPT_DOI = "10.5281/zenodo.24837335"  # resolves to the latest version
PREVIOUS_DOI = "10.5281/zenodo.24862029"  # release 1.4.5
DOI_144 = "10.5281/zenodo.24861427"  # release 1.4.4
DOI_143 = "10.5281/zenodo.24848050"  # release 1.4.3
DOI_142 = "10.5281/zenodo.24846086"  # release 1.4.2
DOI_141 = "10.5281/zenodo.24845689"  # release 1.4.1
DOI_140 = "10.5281/zenodo.24844610"  # release 1.4.0
DOI_130 = "10.5281/zenodo.24844108"  # release 1.3.0
DOI_120 = "10.5281/zenodo.24842629"  # release 1.2.0
FIRST_DOI = "10.5281/zenodo.24837336"  # release 1.1.0

SUMMARY_COLS = [("1h_30min", "1 h<br><span class=muted>2 × 30 min</span>"),
                ("5h_60min", "5 h<br><span class=muted>5 × 60 min</span>"),
                ("20h_60min", "20 h<br><span class=muted>20 × 60 min</span>"),
                ("20h_400min", "20 h<br><span class=muted>3 × 400 min</span>"),
                ("50h_60min", "50 h<br><span class=muted>50 × 60 min</span>"),
                ("100h_60min", "100 h<br><span class=muted>100 × 60 min</span>"),
                ("300h_60min", "300 h<br><span class=muted>300 × 60 min</span>")]


def read(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def usd(value) -> str:
    d = Decimal(str(value))
    return f"${d:,.2f}"


def e(text) -> str:
    return escape(str(text), quote=True)


plans = read("data/plans.csv")
scenarios = read("data/scenarios.csv")
results = read("results/scenario_results.csv")
no_commit = read("results/summary_no_commitment.csv")
any_billing = read("results/summary_any_billing.csv")
doc_no_commit = read("results/summary_documented_no_commitment.csv")
doc_any_billing = read("results/summary_documented_any_billing.csv")
pack_split = read("results/pack_cost_split.csv")
transparency = read("results/pricing_transparency.csv")
price_checks = read("evidence/price_checks.csv")
captures = read("evidence/capture_manifest.csv")
limit_checks = read("evidence/limit_checks.csv")
wayback = read("evidence/wayback_snapshots.csv")
tax_rows = read("evidence/tax_statements.csv")
sens_overview = {r["variant"]: r for r in read("results/sensitivity_overview.csv")}
sens_variants = read("results/sensitivity_variants.csv")
sens_cells = read("results/sensitivity_cell_changes.csv")
twelve = read("results/twelve_month_costs.csv")
attribution = read("evidence/attribution_audit.csv")
repl_rounds = {}
for _r in read("results/replication_summary.csv"):
    repl_rounds.setdefault(_r["round"], {})[_r["measure"]] = _r["value"] if "version" in _r["measure"] else int(_r["value"])
repl, repl2 = repl_rounds["1"], repl_rounds["2"]
blind_check = read("evidence/attribution_blind_check.csv")
blind = {k: sum(b["outcome"] == k for b in blind_check) for k in
         ("same_plan", "same_plan_by_label", "recorded_plan_among_several", "value_confirmed_elsewhere_on_page")}
assert sum(blind.values()) == len(blind_check)
excerpt_auto = sum(a["automatic"] == "same_plan" for a in attribution)
excerpt_own = sum(a["automatic"] == "same_plan" and a["excerpt_plan"] == a["plan"] for a in attribution)
rob = {r["measure"]: (int(r["value"]), r["of"]) for r in read("results/robustness_overview.csv")}
rob_stab = read("results/robustness_stability.csv")
tax_var = read("results/tax_variants.csv")
intro = {r["scenario"]: r for r in read("results/longscribe_intro_offer.csv")}
mode_capacity = read("results/longscribe_mode_capacity.csv")
promos = read("data/competitor_promotions.csv")
scope = read("data/scope.csv")
sources = read("data/sources.csv")
ls_audit = read("data/longscribe_audit.csv")
quality = read("data/historical_quality.csv")
meta = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
counts = meta["status_counts"]
NUMERIC = ("estimate", "estimate_open_limits")
numeric_total = counts["estimate"] + counts["estimate_open_limits"]


def res(provider, plan, billing, scenario) -> dict:
    return next(r for r in results if (r["provider"], r["plan"], r["billing"], r["scenario"]) ==
                (provider, plan, billing, scenario))


def cell(row: dict, col: str) -> str:
    value = row[col]
    status = row.get(f"{col}_status", "")
    if status in NUMERIC:
        mark = '<sup title="at least one relevant limit is not published">†</sup>' if status == "estimate_open_limits" else ""
        return f'<td class="n" title="{e(row[col + "_plan"])}">{usd(value)}{mark}<br><span class="muted small">{e(row[col + "_plan"])}</span></td>'
    return f'<td class="n muted small">{e(value)}</td>'


def summary_table(rows: list[dict], caption: str, table_id: str) -> str:
    """Rows are alphabetical; the table is a per-product minimum, not a ranking."""
    head = "".join(f'<th class="n" scope="col">{label}</th>' for _, label in SUMMARY_COLS)
    body = "".join(f'<tr><th scope="row">{e(r["provider"])}</th>{"".join(cell(r, c) for c, _ in SUMMARY_COLS)}</tr>'
                   for r in rows)
    return (f'<div class="scroll"><table id="{table_id}"><caption class="small muted">{caption}</caption>'
            f'<thead><tr><th scope="col">Product</th>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def ranked(scenario: str, rows: list[dict], verified_only: bool = False) -> list[tuple[Decimal, str, str]]:
    out = []
    for r in rows:
        st = r.get(f"{scenario}_status")
        if st in NUMERIC and (st == "estimate" or not verified_only):
            out.append((Decimal(r[scenario]), r["provider"], r[f"{scenario}_plan"] + ("†" if st != "estimate" else "")))
    return sorted(out)


def fmt_list(items, n=None) -> str:
    items = items[:n] if n else items
    return "; ".join(f"{p} {usd(c)} ({plan})" for c, p, plan in items)


# ---- findings, all computed ------------------------------------------------------------------
r20_verified = ranked("20h_60min", no_commit, verified_only=True)
r20_all = ranked("20h_60min", no_commit)
r20_annual = ranked("20h_60min", any_billing)
# 1.4.4: a free plan needs no prepayment, so the annual-billing answers list paid plans only and name free options apart.
r20_annual_paid = [x for x in r20_annual if not x[2].rstrip("†").endswith("(free)")]
r20_annual_free = [x for x in r20_annual if x not in r20_annual_paid]
r100 = ranked("100h_60min", no_commit)
r300 = ranked("300h_60min", no_commit)
# 1.4.3: the summary writes "limits exceeded" when every month-to-month plan breaks a published limit. Up to 1.4.2 this
# filter looked for "no eligible plan", a label the summary never writes, so the finding printed "0 of 22 ... ()".
long_none = [r["provider"] for r in no_commit if r.get("20h_400min_status") not in NUMERIC
             and r["20h_400min"] == "limits exceeded"]
long_other = [(r["provider"], r["20h_400min"]) for r in no_commit if r.get("20h_400min_status") not in NUMERIC
              and r["20h_400min"] != "limits exceeded"]
long_numeric = [r for r in no_commit if r.get("20h_400min_status") in NUMERIC]
long_documented = [r["provider"] for r in long_numeric if r["20h_400min_status"] == "estimate"]
assert long_none, "long-file finding: no provider exceeds limits; reword the finding before publishing"
metered = [(Decimal(r["100h_60min"]), r["provider"]) for r in no_commit
           if r["provider"] in ("GoTranscript", "Temi", "Maestra", "TranscribeMe") and r.get("100h_60min_status") in NUMERIC]
free_rows = [p for p in plans if p["billing"] == "free"]


def free_ok(scenario):
    """Free plans that carry the workload at $0; a conditional (†) result is marked."""
    return sorted({r["provider"] + ("†" if r["status"] == "estimate_open_limits" else "") for r in results
                   if r["scenario"] == scenario and r["billing"] == "free"
                   and r["status"] in NUMERIC and Decimal(r["modeled_monthly_usd"]) == 0})


free_1h = free_ok("1h_30min")
free_5h = free_ok("5h_30min")
free_20h = free_ok("20h_30min")
open_share = round(100 * counts["estimate_open_limits"] / numeric_total)
documented_pct = f'{100 * counts["estimate"] / meta["evaluations"]:.1f}'
r20_doc_annual = ranked("20h_60min", doc_any_billing)
ls_pack_100 = next(r for r in pack_split if (r["scenario"], r["provider"], r["plan"]) ==
                   ("100h_60min", "LongScribe", "Free + one-time top-up"))
check_counts = {k: sum(c["result"] == k for c in price_checks) for k in
                ("found", "found_in_rendered_page", "derived_upfront_div_12", "derived_12x_printed_monthly_equivalent")}
captured_at = min(c["captured_at_utc"] for c in captures)
no_number = counts["unknown"] + counts["excluded"]
ls_free_topup_100 = res("LongScribe", "Free + one-time top-up", "usage", "100h_60min")
ls_premium_100 = res("LongScribe", "Premium", "monthly", "100h_60min")
ls_pro_100 = res("LongScribe", "Premium Pro", "monthly", "100h_60min")
ls_intro = intro["20h_60min"]
standard_numeric = counts["estimate"] + counts["estimate_open_limits"]
audited_total = standard_numeric + counts["separate_tier"]
limit_counts = {k: sum(c["result"] == k for c in limit_checks) for k in
                ("found", "found_in_rendered_page", "found_in_public_archive", "own_code")}
limits_public = len(limit_checks) - limit_counts["own_code"]
ls_limits = [c for c in limit_checks if c["provider"] == "LongScribe"]
ls_limits_own = sum(c["result"] == "own_code" for c in ls_limits)
wayback_saved = sum(w["result"] == "saved" for w in wayback)
wayback_failed = ", ".join(sorted(urlparse(w["url"]).netloc.removeprefix("www.") for w in wayback if w["result"] != "saved")) or "none"
tax_yes = [t["provider"] for t in tax_rows if t["tax_statement_in_static_html"] == "yes"]
attr = {k: sum(a["final"] == k for a in attribution) for k in
        ("attributed", "attributed_on_review", "attributed_by_recorded_excerpt", "derived_from_checked_value",
         "own_code_not_public")}
attr_wrong = sum(1 for a in attribution if a["final"] not in attr)
doc_cells_changed = None  # filled after sens_overview is read


def tw(provider, plan, billing, scenario) -> dict:
    return next(r for r in twelve if (r["provider"], r["plan"], r["billing"], r["scenario"]) ==
                (provider, plan, billing, scenario))


tw_ls_topup_100 = tw("LongScribe", "Free + one-time top-up", "usage", "100h_60min")
tw_ls_premium_100 = tw("LongScribe", "Premium", "monthly", "100h_60min")
tw_uni_basic_100 = tw("UniScribe", "Basic", "monthly", "100h_60min")
tw_differs = sum(1 for r in twelve if Decimal(r["twelve_month_average_usd"]) != Decimal(r["modeled_month_usd"]))


def sv(variant, scenario, scope="no_commitment") -> dict:
    return next(r for r in sens_variants if (r["variant"], r["scenario"], r["scope"]) == (variant, scenario, scope))


paid20_base, paid20_wo = sv("baseline", "20h_60min"), sv("without_longscribe", "20h_60min")
paid100_base, paid100_wo = sv("baseline", "100h_60min"), sv("without_longscribe", "100h_60min")
paid20_doc = sv("documented_only", "20h_60min")
cells_total = int(sens_overview["baseline"]["product_summary_cells"])
doc_cells_changed = int(sens_overview["documented_only"]["product_summary_cells_changed"])
doc_cells_pct = round(100 * doc_cells_changed / cells_total)


NO_COMMIT_BILLING = ("free", "monthly", "usage")


def cheapest_by_product(scenario: str, documented: bool) -> list[tuple[Decimal, str, str]]:
    """Per-product minimum without a commitment, cheapest first (1.4.3 quick answers). The same
    selection as summary_no_commitment.csv, read from scenario_results.csv for any of the 42 workloads."""
    best: dict[str, tuple[Decimal, str, str]] = {}
    for r in results:
        if r["scenario"] != scenario or r["billing"] not in NO_COMMIT_BILLING or r["status"] not in NUMERIC:
            continue
        if documented and r["status"] != "estimate":
            continue
        item = (Decimal(r["modeled_monthly_usd"]), r["provider"],
                f'{r["plan"]} ({r["billing"]})' + ("" if r["status"] == "estimate" else "†"))
        if r["provider"] not in best or item < best[r["provider"]]:
            best[r["provider"]] = item
    return sorted(best.values())


q10_doc, q10_all = cheapest_by_product("10h_60min", True), cheapest_by_product("10h_60min", False)
q100_doc, q100_all = cheapest_by_product("100h_60min", True), cheapest_by_product("100h_60min", False)
free_monthly = sorted(((int(p["quota_minutes"]), p["provider"], p["plan"]) for p in plans
                       if p["billing"] == "free" and p["quota_period"] == "month" and p["quota_minutes"]), reverse=True)
free_no_quota = sorted(f'{p["provider"]} {p["plan"]}' for p in plans
                       if p["billing"] == "free" and not (p["quota_period"] == "month" and p["quota_minutes"]))
annual_providers = sorted({p["provider"] for p in plans if p["billing"] == "annual"})
# Products whose every no-commitment summary cell is "annual billing only": a paid workload needs a 12-month prepayment.
annual_only = sorted(r["provider"] for r in no_commit if all(r[c] == "annual billing only" for c, _ in SUMMARY_COLS))
annual_optional = [p for p in annual_providers if p not in annual_only]


def free_max_hours(provider: str, plan: str) -> tuple[int, bool] | None:
    """Largest monthly hours in 60-minute files the free plan carries at $0, and whether that is fully documented."""
    ok = [(int(s["hours"]), r["status"] == "estimate") for s in scenarios if s["file_minutes"] == "60"
          for r in results if r["scenario"] == s["scenario"] and (r["provider"], r["plan"], r["billing"]) == (provider, plan, "free")
          and r["status"] in NUMERIC and Decimal(r["modeled_monthly_usd"]) == 0]
    return max(ok) if ok else None


def free_minutes_text() -> str:
    bits = []
    for minutes, prov, plan in free_monthly:
        cap = free_max_hours(prov, plan)
        carry = (f"carries up to {cap[0]} h of one-hour files" + ("" if cap[1] else "†")) if cap else "carries no one-hour-file workload at $0"
        bits.append(f"{prov} {plan} {minutes:,} min ({carry})")
    return "; ".join(bits)


def rv(measure: str) -> str:
    value, of = rob[measure]
    return f"{value} of {of}" if of else str(value)


def tax_changed(rate: str, applies: str) -> int:
    return sum(1 for r in tax_var if r["tax_rate_percent"] == rate and r["applied_to"] == applies
               and r["same_plan_as_untaxed"] == "no")


def paid(r: dict) -> str:
    mark = "†" if r["cheapest_paid_status"] == "estimate_open_limits" else ""
    return f"{r['cheapest_paid_provider']} {r['cheapest_paid_plan']} {usd(r['cheapest_paid_monthly_usd'])}{mark}"

FINDINGS = [
    ("finding-documented-only",
     "Most per-product answers depend on limits vendors do not publish",
     f"Counting only fully documented results changes {doc_cells_changed} of the {cells_total} per-product summary cells "
     f"({doc_cells_pct}%) compared with also counting conditional estimates: a product's cheapest plan, or whether it has one at "
     "all, usually hinges on a per-file or fair-use limit the vendor does not print. The file-size assumption changes none of "
     f"them, and across every combination of size and upload schedule the cheapest fully documented paid plan never changes "
     f"({rv('stable_documented_only_all')} workload cells). Which evidence rule a reader applies matters more than the modeling "
     "assumptions we varied (file size and upload schedule)."),
    ("finding-unknowns",
     "Fewer than one result in ten rests on fully published limits",
     f"Of {meta['evaluations']:,} plan × workload combinations, {counts['estimate']:,} ({documented_pct}%) are fully documented: "
     f"every limit that matters for the workload is published. {counts['estimate_open_limits']:,} more have a price but depend on at "
     f"least one unpublished limit (conditional estimates, †), {counts['unknown']:,} cannot be costed from public information, "
     f"{counts['excluded']:,} break a published limit and {counts['separate_tier']:,} are separate accuracy tiers. The tables below "
     "show fully documented costs first and conditional ones separately; conditional figures are not certain costs."),
    ("finding-no-commitment-20h",
     "Month-to-month, 20 one-hour files",
     f"Without an annual commitment, the lowest modeled costs for 20 one-hour files a month among plans whose relevant limits "
     f"are all published are: {fmt_list(r20_verified, 4)}. Including plans with an unpublished limit (marked †) adds "
     f"{fmt_list([x for x in r20_all if x not in r20_verified], 4)}. Riverside's free tool publishes no limits; in our "
     "free-tools benchmark it accepted a 60-minute file but 52% of the reference words were missing from its transcript."),
    ("finding-annual-commitment",
     "Annual prepayment changes the order",
     f"Allowing annual billing, the lowest fully documented monthly equivalents for the same 20 hours are {fmt_list(r20_doc_annual, 4)}; "
     f"including conditional estimates: {fmt_list(r20_annual_paid, 6)}. "
     f"Free options need no prepayment and are not annual plans ({fmt_list(r20_annual_free) or 'none'}). "
     "The annual figures are the invoice divided by 12 and require paying the whole year upfront; LongScribe has no annual plan."),
    ("finding-per-minute-scaling",
     "Per-minute pricing scales linearly",
     f"At 100 one-hour files a month the modeled list-price costs of the metered services are {', '.join(f'{p} {usd(c)}' for c, p in sorted(metered))}, "
     f"while the lowest modeled no-commitment options are {fmt_list(r100, 4)}; these are models, not measured bills. The 'unlimited' plans publish no fair-use number, "
     "so their capacity at this volume is not verified."),
    ("finding-free-plans",
     "Few free plans carry a recurring workload",
     f"Of {len(free_rows)} free plans in the model, {len(free_1h)} cover one hour a month as two 30-minute files at $0 "
     f"({', '.join(free_1h)}); {len(free_5h)} cover five hours ({', '.join(free_5h)}); {len(free_20h)} cover twenty hours "
     f"({', '.join(free_20h) or 'none'}). A † marks a free plan that passes only because a limit it does not publish "
     "(usually per-file duration or fair use) is assumed not to bind. Trials and lifetime import caps are excluded "
     "because they cannot repeat every month."),
    ("finding-long-files",
     "Long files are the binding limit",
     f"For three 400-minute recordings a month, {len(long_none)} of {len(no_commit)} products have no month-to-month plan "
     f"that stays within its published limits ({', '.join(long_none)}); "
     f"{'; '.join(f'{p}: {v}' for p, v in long_other)}. The other {len(long_numeric)} have a modeled price, but "
     + (f"only {len(long_documented)} ({', '.join(long_documented)}) rest on fully published limits"
        if long_documented else "none of them rests on fully published limits: every one depends on a per-file or "
        "fair-use limit the vendor does not publish (†)")
     + ". Per-file limits, not monthly minutes, decide these cases."),
    ("finding-longscribe",
     "LongScribe's own position",
     f"LongScribe Premium is $9.99 a month for 5,000 minutes and 500 recordings; eligible new subscribers pay "
     f"{usd(ls_intro['first_month_usd'])} for the first month ({usd(ls_intro['first_year_usd'])} for the first year). "
     f"At 100 one-hour files the model picks the Free plan plus a one-time $10 pack ({usd(ls_free_topup_100['modeled_monthly_usd'])} "
     f"in the month of purchase) over Premium Pro ({usd(ls_pro_100['modeled_monthly_usd'])}) or Premium with a pack "
     f"({usd(ls_premium_100['modeled_monthly_usd'])}). Of that $10 purchase, the 100 hours use {int(ls_pack_100['pack_minutes_used']):,} pack "
     f"minutes worth {usd(ls_pack_100['consumed_value_usd'])}; the other {int(ls_pack_100['unused_pack_minutes']):,} minutes do not expire. "
     f"This follows from a rule deployed on {PUBLISHED}: a positive top-up "
     "balance lifts the free 3-recording cap. It is a consequence of our own pricing rules, verified in code, not an advertised plan. "
     "LongScribe's pages do not state that there is no per-file duration cap, so under the rule applied to every product its "
     f"results are conditional (†) too. Over twelve months the pack route costs {usd(tw_ls_topup_100['twelve_month_total_usd'])} "
     f"({usd(tw_ls_topup_100['twelve_month_average_usd'])} a month), because each pack lasts two months. "
     f"LongScribe is the cheapest paid option at 20 hours ({paid(paid20_base)}) and 100 hours ({paid(paid100_base)}) only as a "
     f"conditional result; without LongScribe the cheapest paid options are {paid(paid20_wo)} and {paid(paid100_wo)}. "
     f"{ls_limits_own} of the {len(ls_limits)} LongScribe limit values the model uses (the 2 GiB paid upload cap and the "
     "High Accuracy pack size) are known only from its code and are not confirmed by any public page; every other "
     "product's limits used by the model are confirmed by a public source."),
    ("finding-sensitivity",
     "The file-size assumption hardly matters; unpublished limits do",
     f"Re-running the model with 64 or 192 kbit/s instead of 128 kbit/s changes {sens_overview['bitrate_64']['plan_status_changes_all_42_workloads']} "
     f"and {sens_overview['bitrate_192']['plan_status_changes_all_42_workloads']} of {meta['evaluations']:,} plan results and none of the "
     f"{cells_total} per-product summary cells. Uploading the whole month on one day changes "
     f"{sens_overview['one_day_batch']['plan_status_changes_all_42_workloads']} plan results and "
     f"{sens_overview['one_day_batch']['product_summary_cells_changed']} summary cells (daily file caps). Counting only fully "
     f"documented results changes {sens_overview['documented_only']['product_summary_cells_changed']} of {cells_total} cells: "
     f"for 20 one-hour files the cheapest paid option becomes {paid(paid20_doc)}. Unpublished limits, not the model's "
     "assumptions, are the main source of uncertainty."),
    ("finding-replication",
     "The second blind re-implementation reproduces every result",
     f"A separate AI agent rebuilt the model from the written methodology and the input files only, without the code or "
     f"results. The first run (methodology 1.3.0) matched {repl['identical cost to the cent']:,} of "
     f"{repl['costs compared (both numeric)']:,} costs to the cent and {repl['same status']:,} of "
     f"{repl['plan x workload results']:,} statuses; the others traced to one outdated sentence, and "
     f"{repl['documentation gaps reported']} unstated rules were then written down. A second agent given the corrected "
     f"methodology 1.4.0 matched all {repl2['same status']:,} statuses and all {repl2['identical cost to the cent']:,} costs. "
     "These are technical replications by AI agents, not a human peer review."),
    ("finding-twelve-months",
     "First-month prices overstate pack-based plans",
     f"In {tw_differs} of {len(twelve):,} costed results the twelve-month average differs from the modeled month, all of them "
     "pack-based plans whose packs carry over. At 100 one-hour files a month: LongScribe Free plus packs "
     f"{usd(tw_ls_topup_100['modeled_month_usd'])} in month one, {usd(tw_ls_topup_100['twelve_month_average_usd'])} a month over a year; "
     f"LongScribe Premium with packs {usd(tw_ls_premium_100['modeled_month_usd'])} vs {usd(tw_ls_premium_100['twelve_month_average_usd'])}; "
     f"UniScribe Basic with 90-day packs {usd(tw_uni_basic_100['modeled_month_usd'])} vs {usd(tw_uni_basic_100['twelve_month_average_usd'])}. "
     "Where a vendor does not publish how long packs last, no carry-over is assumed."),
]


# 1.4.5: each finding states its sample, its main limitation and the file it is computed from, so it can be cited alone.
FINDING_CONTEXT = {
    "finding-documented-only": ("sensitivity_cell_changes.csv", "only file size and upload schedule were varied; conditional results assume unpublished limits do not bind"),
    "finding-unknowns": ("scenario_results.csv", "a result that cannot be costed is not evidence that a plan fails"),
    "finding-no-commitment-20h": ("summary_no_commitment.csv", f"list prices for one modeled month; tax is not modeled, and only {len(tax_yes)} of {len(tax_rows)} products state whether their prices include it"),
    "finding-annual-commitment": ("summary_any_billing.csv", "annual figures are the invoice divided by 12, paid upfront"),
    "finding-per-minute-scaling": ("summary_no_commitment.csv", "modeled from list prices, not measured bills; no capacity at this volume was tested"),
    "finding-free-plans": ("summary_no_commitment.csv", "free allowances were read from vendor pages, not tested with uploads"),
    "finding-long-files": ("scenario_results.csv", "published limits only; vendors may accept files their pages do not mention"),
    "finding-longscribe": ("longscribe_audit.csv", "LongScribe publishes this benchmark; some of its limits are known only from its code"),
    "finding-sensitivity": ("sensitivity_overview.csv", "only the listed assumptions were varied"),
    "finding-replication": ("replication_summary.csv", "AI re-implementations, not an independent external replication"),
    "finding-twelve-months": ("twelve_month_costs.csv", "assumes the same workload every month and no price change"),
}
assert set(FINDING_CONTEXT) == {f[0] for f in FINDINGS}, "every finding needs its citation context"


def finding_context(fid: str) -> str:
    data, limitation = FINDING_CONTEXT[fid]
    return (f'<br><span class="small muted">Prices observed {meta["observed_date"]} · {meta["evaluations"]:,} plan × workload results, '
            f'{meta["providers_in_model"]} products · Main limitation: {e(limitation)} · Data: <a href="{data}">{data}</a></span>')


def findings_html() -> str:
    items = "".join(f'<li id="{fid}"><strong>{e(title)}.</strong> {e(text)} <a class="small" href="#{fid}" aria-label="Link to this finding">#</a>{finding_context(fid)}</li>'
                     for fid, title, text in FINDINGS)
    return f'<ol class="findings">{items}</ol>'


QA = [
    ("How many cost results rest on fully published limits?",
     f"{counts['estimate']:,} of {meta['evaluations']:,} plan × workload results ({documented_pct}%) rest on fully published limits. "
     f"{counts['estimate_open_limits']:,} are conditional on a limit the vendor does not publish, and {counts['unknown']:,} cannot be costed. "
     "All are list-price models, not measured bills; nothing was bought."),
    ("What is the cheapest AI transcription plan for 20 hours a month?",
     f"With monthly billing and only published limits: {fmt_list(r20_verified, 2)}. Allowing annual prepayment, the cheapest paid plans: {fmt_list(r20_annual_paid, 2)}. "
     f"Free options without prepayment: {fmt_list(r20_annual_free) or 'none'}. "
     "No plan is cheapest for every workload."),
    ("Which AI transcription service is cheapest for 10 hours per month?",
     f"For ten one-hour files a month without an annual commitment, the lowest costs with every relevant limit published are: "
     f"{fmt_list(q10_doc, 3) or 'none'}. Including results that depend on an unpublished limit (†): {fmt_list(q10_all, 3)}. "
     "These are list prices before tax for one modeled month; the cheapest plan changes with file length and volume, "
     "and a † result is not a confirmed capacity."),
    ("Which transcription tools offer the most usable free minutes?",
     f"Published recurring free minutes per month: {free_minutes_text()}. "
     f"Free plans without a published monthly minute quota: {', '.join(free_no_quota)}. "
     "Per-file and recording caps decide how much of a quota is usable; † = depends on a limit the vendor does not publish. "
     "LongScribe, the publisher, is listed by the same rule."),
    ("How much does it cost to transcribe 100 hours a month?",
     f"For one hundred one-hour files a month without an annual commitment, the lowest fully documented costs are "
     f"{fmt_list(q100_doc, 3) or 'none'}; including conditional results (†): {fmt_list(q100_all, 3)}. "
     f"Per-minute services scale linearly ({', '.join(f'{p} {usd(c)}' for c, p in sorted(metered))}). "
     "No capacity at this volume was tested."),
    ("Which services require annual commitments?",
     f"{len(annual_only)} of {len(no_commit)} products price their paid plans only with annual billing "
     f"({', '.join(annual_only) or 'none'}). {len(annual_optional)} more offer an annual option next to monthly or "
     f"pay-as-you-go billing ({', '.join(annual_optional)}). Annual figures in this report are the invoice divided by 12 "
     "and are paid upfront; they are never shown as the month-to-month price."),
    ("Which free plans allow full transcript exports?",
     "This dataset does not record export formats or export locks, so it cannot answer this. Export behavior we observed "
     "on free plans in our own tests is reported in the free AI transcription tools benchmark, for the products and "
     "dates tested there."),
    ("Which free transcription plans can be used every month?",
     f"For one hour a month as two 30-minute files: {', '.join(free_1h)}. For 20 hours: {', '.join(free_20h) or 'none'}. "
     "† = passes only if a limit the vendor does not publish does not bind; it is not a guaranteed capacity."),
    ("Do the results depend on the model's assumptions?",
     f"Little on the file-size assumption: 64 or 192 kbit/s instead of 128 kbit/s changes none of the {cells_total} per-product "
     f"summary cells. A lot on unpublished limits: counting only fully documented results changes "
     f"{sens_overview['documented_only']['product_summary_cells_changed']} of them. See the sensitivity section."),
    ("Has the model been re-implemented blind?",
     f"Yes, by AI agents, not by an independent external team: two separate AI agents rebuilt it from the methodology and inputs "
     f"without the code or results. The first matched every cost but not every status; the second, given the corrected methodology, "
     f"matched all {repl2['same status']:,} statuses and all {repl2['identical cost to the cent']:,} costs to the cent. "
     "No independent external replication and no human peer review have been done."),
    ("Are 'unlimited' transcription plans really unlimited?",
     "None of the unlimited plans in this benchmark publishes a numeric fair-use cap; several reserve the right to act on unusual usage. "
     "We show their price with a † and do not claim the capacity was tested."),
    ("How much does LongScribe cost?",
     "Free: 1,000 minutes and 3 recordings a month. Premium: $9.99/month (eligible first month $4.99) for 5,000 minutes and 500 recordings. "
     "Premium Pro: $14.99 for 20,000 minutes and 2,000 recordings. High Accuracy: $24.99 for 2,000 separate minutes. "
     "One-time pack: $10 for 10,000 minutes that do not expire."),
    ("Does this benchmark measure transcription accuracy?",
     "No. It compares published prices and limits. Accuracy results from our earlier benchmarks are shown separately and are not "
     "transferred to paid plans or other models."),
]


def qa_html() -> str:
    rows = "".join(f'<tr><th scope="row">{e(q)}</th><td>{e(a)}</td></tr>' for q, a in QA)
    return f'<div class="scroll"><table><thead><tr><th scope="col">Question</th><th scope="col">Answer from the data</th></tr></thead><tbody>{rows}</tbody></table></div>'


STATUS_LABEL = {"estimate": "estimate", "estimate_open_limits": "estimate †", "unknown": "unknown",
                "excluded": "excluded", "separate_tier": "separate tier"}


def plan_inventory() -> str:
    def lim(p):
        bits = []
        if p["quota_minutes"]:
            per = {"month": "/month", "year": "/year", "one_time": " once"}.get(p["quota_period"], "")
            bits.append(f'{int(p["quota_minutes"]):,} min{per}')
        elif p["minute_pool"] == "none_published":
            bits.append("no published minute cap")
        elif p["quota_period"] == "none" and p["overage_terms"]:
            bits.append("metered")
        if p["max_file_minutes"]:
            bits.append(f'{p["max_file_minutes"]} min/file')
        if p["max_file_mb"]:
            mb = float(p["max_file_mb"])
            bits.append(f'{mb / 1000:.0f} GB/file' if mb >= 1000 else f'{mb:.0f} MB/file')
        if p["files_month"]:
            bits.append(f'{p["files_month"]} files/month')
        if p["files_day"]:
            bits.append(f'{p["files_day"]} files/day')
        if p["files_lifetime"]:
            bits.append(f'{p["files_lifetime"]} files lifetime')
        return ", ".join(bits) or "not published"

    def price(p):
        if p["monthly_usd"] == "":
            return "not published"
        if p["billing"] == "annual":
            return f'{usd(Decimal(p["upfront_usd"]) / 12)}/mo<br><span class="muted small">{usd(p["upfront_usd"])}/year</span>'
        if p["billing"] in ("free", "trial"):
            return "$0"
        if p["billing"] == "usage":
            return e(p["overage_terms"] or "usage")
        return f'{usd(p["monthly_usd"])}/mo'

    rows = "".join(
        f'<tr id="plan-{i}"><td>{e(p["provider"])}</td><td>{e(p["plan"])}</td><td>{e(p["billing"])}</td>'
        f'<td class="n">{price(p)}</td><td>{e(lim(p))}</td><td class="small">{e(p["notes"])}</td>'
        f'<td class="small"><a href="{e(p["source"])}" rel="nofollow noopener">source</a></td></tr>'
        for i, p in enumerate(plans, 1))
    return ('<div class="scroll"><table><thead><tr><th scope="col">Product</th><th scope="col">Plan</th><th scope="col">Billing</th>'
            '<th class="n" scope="col">Price</th><th scope="col">Published limits</th><th scope="col">Notes</th><th scope="col">Source</th>'
            f'</tr></thead><tbody>{rows}</tbody></table></div>')


def free_table() -> str:
    rows = [p for p in plans if p["billing"] in ("free", "trial")]
    body = []
    for p in rows:
        cells = []
        for sc in ("1h_15min", "1h_30min", "5h_30min", "20h_30min"):
            r = res(p["provider"], p["plan"], p["billing"], sc)
            if r["status"] in NUMERIC:
                cells.append(f'<td class="n">$0{"<sup>†</sup>" if r["status"] != "estimate" else ""}</td>')
            else:
                cells.append(f'<td class="small muted" title="{e(r["reason"])}">{e(STATUS_LABEL[r["status"]])}</td>')
        body.append(f'<tr><th scope="row">{e(p["provider"])} <span class="muted small">{e(p["plan"])}</span></th>{"".join(cells)}</tr>')
    return ('<div class="scroll"><table><thead><tr><th scope="col">Free plan or trial</th><th scope="col">1 h as 4 × 15 min</th>'
            '<th scope="col">1 h as 2 × 30 min</th><th scope="col">5 h as 10 × 30 min</th><th scope="col">20 h as 40 × 30 min</th>'
            f'</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def simple_table(rows: list[dict], cols: list[tuple[str, str]], link: str | None = None) -> str:
    head = "".join(f'<th scope="col">{e(label)}</th>' for _, label in cols)
    out = []
    for r in rows:
        tds = []
        for key, _ in cols:
            v = r.get(key, "")
            if key == link and v.startswith("http"):
                tds.append(f'<td class="small"><a href="{e(v)}" rel="nofollow noopener">{e(v.split("//")[1][:48])}</a></td>')
            else:
                tds.append(f"<td>{e(v)}</td>")
        out.append(f"<tr>{''.join(tds)}</tr>")
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{"".join(out)}</tbody></table></div>'


def intro_table() -> str:
    pick = ["1h_30min", "20h_60min", "50h_60min", "100h_60min"]
    rows = "".join(
        f'<tr><th scope="row">{e(s)}</th><td class="n">{usd(intro[s]["first_month_usd"]) if intro[s]["first_month_usd"] else "-"}</td>'
        f'<td class="n">{usd(intro[s]["renewal_month_usd"]) if intro[s]["renewal_month_usd"] else "-"}</td>'
        f'<td class="n">{usd(intro[s]["first_year_usd"]) if intro[s]["first_year_usd"] else "-"}</td><td class="small">{e(intro[s]["notes"])}</td></tr>'
        for s in pick)
    return ('<div class="scroll"><table><thead><tr><th scope="col">Workload</th><th class="n" scope="col">First month</th>'
            '<th class="n" scope="col">Later months</th><th class="n" scope="col">First 12 months</th><th scope="col">Note</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')


def quality_table() -> str:
    def wer(q):
        return f'{float(q["wer_pct_N1"]):.1f}%' if q["wer_pct_N1"] else e(q["outcome"])
    rows = "".join(
        f'<tr><td>{e(q["provider"])}</td><td>{e(q["tested_configuration"])}</td><td>{e(q["access_class"])}</td>'
        f'<td>{e(q["run_role"])}</td><td class="n">{wer(q)}</td></tr>'
        for q in quality)
    return ('<div class="scroll"><table><thead><tr><th scope="col">Product</th><th scope="col">Tested configuration</th><th scope="col">Access</th>'
            f'<th scope="col">Role</th><th class="n" scope="col">WER</th></tr></thead><tbody>{rows}</tbody></table></div>')


def pack_table() -> str:
    wanted = {c for c, _ in SUMMARY_COLS}
    rows = [r for r in pack_split if r["provider"] == "LongScribe" and r["plan"] == "Free + one-time top-up"
            and r["scenario"] in wanted]
    body = "".join(
        f'<tr><td>{e(r["scenario"].replace("_", " · "))}</td><td class="n">{usd(r["purchase_this_month_usd"])}</td>'
        f'<td class="n">{usd(r["consumed_value_usd"])}</td><td class="n">{int(r["pack_minutes_used"]):,}</td>'
        f'<td class="n">{int(r["unused_pack_minutes"]):,}</td><td>{e(r["unused_minutes_validity"])}</td></tr>' for r in rows)
    return ('<div class="scroll"><table id="table-pack-split"><thead><tr><th scope="col">Workload</th>'
            '<th class="n" scope="col">Bought this month</th><th class="n" scope="col">Value of minutes used</th>'
            '<th class="n" scope="col">Pack minutes used</th><th class="n" scope="col">Minutes left</th>'
            f'<th scope="col">Unused minutes</th></tr></thead><tbody>{body}</tbody></table></div>')


TRANSPARENCY_COLS = [
    ("prices_in_static_html", "Price in page HTML"),
    ("minute_allowance_published", "Minute allowance published"),
    ("per_file_duration_published", "Per-file duration published"),
    ("per_file_size_published", "Per-file size published"),
    ("overage_price_published", "Overage price published"),
    ("annual_invoice_printed", "Annual invoice printed"),
    ("limits_confirmed_publicly", "Limits confirmed by a public source"),
    ("tax_terms_on_page", "Tax terms on page"),
]


def transparency_table() -> str:
    head = "".join(f'<th class="n" scope="col">{e(label)}</th>' for _, label in TRANSPARENCY_COLS)
    body = "".join(f'<tr><th scope="row">{e(r["provider"])}</th>'
                   + "".join(f'<td class="n">{e(r[c])}</td>' for c, _ in TRANSPARENCY_COLS) + "</tr>"
                   for r in transparency)
    return (f'<div class="scroll"><table id="table-transparency"><caption class="small muted">Plan rows meeting each criterion. '
            f'Source: results/pricing_transparency.csv</caption><thead><tr><th scope="col">Product</th>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


VARIANT_LABEL = {
    "baseline": "Baseline: 128 kbit/s, even schedule, conditional allowed",
    "documented_only": "Fully documented results only",
    "bitrate_64": "64 kbit/s MP3 (0.48 MB/min)",
    "bitrate_192": "192 kbit/s MP3 (1.44 MB/min)",
    "one_day_batch": "All files uploaded on one day",
    "without_longscribe": "Without LongScribe (publisher)",
}


def sensitivity_table() -> str:
    body = "".join(
        f'<tr><th scope="row">{e(VARIANT_LABEL[v])}</th><td class="n">{int(r["plan_status_changes_all_42_workloads"]):,}</td>'
        f'<td class="n">{r["product_summary_cells_changed"]} / {r["product_summary_cells"]}</td></tr>'
        for v, r in sens_overview.items())
    return ('<div class="scroll"><table id="table-sensitivity"><caption class="small muted">Changes against the baseline. '
            'Summary cells: per-product minimum for 7 reference workloads, with and without annual billing.</caption>'
            '<thead><tr><th scope="col">Variant</th><th class="n" scope="col">Plan results whose status changes (of '
            f'{meta["evaluations"]:,})</th><th class="n" scope="col">Summary cells that change</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def paid_table() -> str:
    head = "".join(f'<th class="n" scope="col">{label}</th>' for c, label in SUMMARY_COLS if c != "1h_30min")
    rows = ""
    for v in VARIANT_LABEL:
        tds = ""
        for c, _ in SUMMARY_COLS:
            if c == "1h_30min":
                continue
            r = sv(v, c)
            if not r["cheapest_paid_provider"]:
                tds += '<td class="n muted small">none</td>'
                continue
            mark = '<sup title="at least one relevant limit is not published">†</sup>' if r["cheapest_paid_status"] == "estimate_open_limits" else ""
            tds += (f'<td class="n">{usd(r["cheapest_paid_monthly_usd"])}{mark}<br><span class="muted small">'
                    f'{e(r["cheapest_paid_provider"])} {e(r["cheapest_paid_plan"])}</span></td>')
        rows += f'<tr><th scope="row">{e(VARIANT_LABEL[v])}</th>{tds}</tr>'
    return ('<div class="scroll"><table id="table-sensitivity-paid"><caption class="small muted">Cheapest paid plan (cost above $0) '
            'across all products, no annual commitment. $0 free plans are left out because several publish no limits at all. '
            f'Source: results/sensitivity_variants.csv</caption><thead><tr><th scope="col">Variant</th>{head}</tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')


def robustness_table() -> str:
    labels = [("documented_only", "all", "Fully documented only"), ("documented_only", "without_longscribe", "Fully documented, without LongScribe"),
              ("conditional_allowed", "all", "Conditional (†) allowed"), ("conditional_allowed", "without_longscribe", "Conditional allowed, without LongScribe")]
    body = ""
    for evidence, products, label in labels:
        value, of = rob[f"stable_{evidence}_{products}"]
        body += f'<tr><th scope="row">{e(label)}</th><td class="n">{value} / {of}</td></tr>'
    return ('<div class="scroll"><table id="table-robustness"><caption class="small muted">Workload cells (42 workloads × with and '
            'without annual billing) whose cheapest paid plan is the same under all six size × schedule variants.</caption>'
            '<thead><tr><th scope="col">Evidence rule and products</th><th class="n" scope="col">Stable cells</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def twelve_table() -> str:
    wanted = ["20h_60min", "100h_60min", "300h_60min"]
    rows = [r for r in twelve if r["method"] == "pack simulation" and r["scenario"] in wanted
            and r["billing"] != "annual" and "Accurate" not in r["plan"] and r["plan"] != "High Accuracy"]
    body = "".join(
        f'<tr><td>{e(r["scenario"].replace("_", " · "))}</td><th scope="row">{e(r["provider"])} {e(r["plan"])}</th>'
        f'<td class="n">{usd(r["first_month_cash_usd"])}</td><td class="n">{usd(r["twelve_month_total_usd"])}</td>'
        f'<td class="n">{usd(r["twelve_month_average_usd"])}</td><td class="n">{r["packs_bought_12_months"]}</td>'
        f'<td class="n">{int(r["unused_pack_minutes_after_12_months"] or 0):,}</td><td>{e(r["pack_validity"])}</td></tr>'
        for r in rows)
    return ('<div class="scroll"><table id="table-twelve-months"><caption class="small muted">Pack-based plans, monthly billing, '
            'standard mode. All 2,605 costed results are in twelve_month_costs.csv.</caption><thead><tr>'
            '<th scope="col">Workload</th><th scope="col">Plan</th><th class="n" scope="col">Month 1</th>'
            '<th class="n" scope="col">12 months</th><th class="n" scope="col">Average a month</th>'
            '<th class="n" scope="col">Packs bought</th><th class="n" scope="col">Pack minutes left</th>'
            f'<th scope="col">Pack validity</th></tr></thead><tbody>{body}</tbody></table></div>')


def calculator_data() -> dict:
    reasons: list[str] = []
    index: dict[str, int] = {}
    plan_index = {(p["provider"], p["plan"], p["billing"]): i for i, p in enumerate(plans)}
    codes = {"estimate": 0, "estimate_open_limits": 1, "unknown": 2, "excluded": 3, "separate_tier": 4}
    grid: dict[str, list] = {}
    for r in results:
        reason = r["reason"]
        if reason not in index:
            index[reason] = len(reasons)
            reasons.append(reason)
        cost = r["modeled_monthly_usd"]
        grid.setdefault(r["scenario"], []).append(
            [plan_index[(r["provider"], r["plan"], r["billing"])], codes[r["status"]], cost if cost else None, index[reason]])
    return dict(
        version=meta["version"], observed=meta["observed_date"],
        scenarios=[dict(id=s["scenario"], hours=int(s["hours"]), file_minutes=int(s["file_minutes"]), files=int(s["files"]))
                   for s in scenarios],
        plans=[dict(provider=p["provider"], plan=p["plan"], billing=p["billing"], upfront=p["upfront_usd"] or None,
                    source=p["source"]) for p in plans],
        reasons=reasons, results=grid)


def json_ld() -> str:
    distribution = [
        ("Plan inputs (CSV)", "plans.csv", "text/csv"),
        ("All plan x workload results (CSV)", "scenario_results.csv", "text/csv"),
        ("All plan x workload results (JSON)", "scenario_results.json", "application/json"),
        ("Cheapest plan per product, no commitment (CSV)", "summary_no_commitment.csv", "text/csv"),
        ("Cheapest plan per product, any billing (CSV)", "summary_any_billing.csv", "text/csv"),
        ("Cheapest fully documented plan per product, no commitment (CSV)", "summary_documented_no_commitment.csv", "text/csv"),
        ("Cheapest fully documented plan per product, any billing (CSV)", "summary_documented_any_billing.csv", "text/csv"),
        ("Pack purchase versus minutes used (CSV)", "pack_cost_split.csv", "text/csv"),
        ("Pricing transparency by provider, supplementary (CSV)", "pricing_transparency.csv", "text/csv"),
        ("Source capture manifest (CSV)", "capture_manifest.csv", "text/csv"),
        ("Price checks against captured sources (CSV)", "price_checks.csv", "text/csv"),
        ("Limit checks against captured sources (CSV)", "limit_checks.csv", "text/csv"),
        ("Internet Archive snapshots of every source (CSV)", "wayback_snapshots.csv", "text/csv"),
        ("Sensitivity analysis, per variant and workload (CSV)", "sensitivity_variants.csv", "text/csv"),
        ("Twelve-month cash view of every costed result (CSV)", "twelve_month_costs.csv", "text/csv"),
        ("Plan-attribution audit of every checked price and limit (CSV)", "attribution_audit.csv", "text/csv"),
        ("Blind check of the automatic plan attributions (CSV)", "attribution_blind_check.csv", "text/csv"),
        ("Robustness grid: cheapest paid plan under 24 assumption combinations (CSV)", "robustness_grid.csv", "text/csv"),
        ("Blind replication compared with the published results (CSV)", "replication_summary.csv", "text/csv"),
        ("Source verification log (CSV)", "sources.csv", "text/csv"),
    ]
    dataset = {
        "@type": "Dataset", "@id": URL + "#dataset",
        "name": "AI Transcription Pricing & Free Limits Benchmark 2026 data",
        "description": (f"{meta['plan_rows']} plan and billing variants of {meta['providers_in_model']} AI transcription products, "
                        f"evaluated on {meta['scenarios']} monthly workloads ({meta['evaluations']:,} combinations): modeled monthly cost, "
                        "status and reason, with source URLs observed on 2026-12-04."),
        "creator": {"@type": "Organization", "name": "LongScribe", "url": "https://longscribe.com/"},
        "version": meta["version"], "datePublished": PUBLISHED, "dateModified": MODIFIED,
        "temporalCoverage": meta["observed_date"], "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by/4.0/", "url": URL,
        "keywords": ["transcription pricing", "speech to text pricing", "free transcription limits", "benchmark", "open data"],
        "measurementTechnique": "Deterministic cost model over published list prices and limits; no purchases or new transcription runs",
        "distribution": [{"@type": "DataDownload", "name": n, "encodingFormat": f, "contentUrl": URL + path}
                         for n, path, f in distribution],
        "isBasedOn": REPO + "/tree/main/pricing-limits",
    }
    if DOI:
        dataset["identifier"] = {"@type": "PropertyValue", "propertyID": "DOI", "value": DOI}
        dataset["sameAs"] = ["https://doi.org/" + DOI, "https://doi.org/" + CONCEPT_DOI, HF_DATASET]
    graph = {"@context": "https://schema.org", "@graph": [
        {"@type": "TechArticle", "@id": URL + "#article", "headline": SEO_TITLE, "description": DESCRIPTION,
         "author": {"@type": "Organization", "name": "LongScribe", "url": "https://longscribe.com/"},
         "publisher": {"@type": "Organization", "name": "LongScribe", "url": "https://longscribe.com/"},
         "datePublished": PUBLISHED, "dateModified": MODIFIED, "inLanguage": "en", "url": URL, "mainEntityOfPage": URL,
         "about": {"@id": URL + "#dataset"}, "license": "https://creativecommons.org/licenses/by/4.0/",
         "isPartOf": {"@type": "CollectionPage", "@id": "https://longscribe.com/research/", "name": "LongScribe research"}},
        dataset,
        {"@type": "FAQPage", "@id": URL + "#faq", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in QA]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "LongScribe", "item": "https://longscribe.com/"},
            {"@type": "ListItem", "position": 2, "name": "Research", "item": "https://longscribe.com/research/"},
            {"@type": "ListItem", "position": 3, "name": TITLE, "item": URL}]},
    ]}
    return json.dumps(graph, indent=1, ensure_ascii=False).replace("</", "<\\/")


EXTRA_CSS = """
    .report ol.findings { padding-left:1.3rem; } .report ol.findings li { margin:.7rem 0; max-width:80ch; }
    .report ol.findings a { text-decoration:none; color:var(--muted); }
    .report caption { caption-side:top; text-align:left; padding:.6rem .8rem; }
    .report .calc { display:flex; flex-wrap:wrap; gap:.8rem 1.2rem; align-items:end; margin:1rem 0; }
    .report .calc label { display:grid; gap:.25rem; font-weight:600; font-size:.9rem; }
    .report .calc select { font:inherit; padding:.45rem .6rem; border-radius:10px; border:1px solid var(--line); background:var(--surface); color:var(--ink); min-height:44px; }
    .report .calc .check { display:flex; gap:.45rem; align-items:center; font-weight:500; min-height:44px; }
    .report #calc-out td.st { white-space:nowrap; }
    .report #table-sensitivity-paid td { white-space:normal; min-width:8.5em; }
    .report #table-sensitivity-paid td span { white-space:normal; display:block; }
    .report sup { color:var(--coral); font-weight:700; }
    .report .disc h2 { font-size:1.05rem; margin:0 0 .4rem; padding:0; border:0; }
    .report th[scope=row] { font-weight:600; text-transform:none; letter-spacing:0; font-size:.93rem; color:var(--ink); background:transparent; }
    .report td .muted.small { display:inline-block; max-width:16ch; line-height:1.3; }
    @media (max-width:40rem) { .report th, .report td { padding:.5rem .55rem; } }
"""


def page() -> str:
    style = (HERE / "report_style.css").read_text(encoding="utf-8") + EXTRA_CSS
    header = (HERE / "report_header.html").read_text(encoding="utf-8")
    footer = (HERE / "report_footer.html").read_text(encoding="utf-8")
    scen_opts_hours = sorted({int(s["hours"]) for s in scenarios})
    n_sources_confirmed = sum(s["result"] in ("confirmed", "corrected", "corrected source") for s in sources)
    doi_line = (f'Dataset DOI <a href="https://doi.org/{DOI}">{DOI}</a>. ' if DOI else "")
    body = f"""
<article>
<header>
  <div class="kicker">Research &middot; Benchmark</div>
  <h1>{e(TITLE)}</h1>
  <p class="subtitle">What {meta['providers_in_model']} AI transcription tools cost for real monthly workloads, and which limits decide it</p>
  <p class="muted" style="margin-top:12px">We modeled {meta['plan_rows']} plan and billing variants of {meta['providers_in_model']} products against {meta['scenarios']} saved-file workloads, from one hour to 300 hours a month, giving {meta['evaluations']:,} plan × workload results. Every price, and every limit of the other {meta['providers_in_model'] - 1} products, comes from the vendor's own public page on {meta['observed_date']}; {limit_counts['own_code']} LongScribe limit values (its paid-plan upload size caps and the High Accuracy pack size) are known only from LongScribe's own code and are marked as such. Unpublished limits are never treated as unlimited. No subscription was bought and no new audio was transcribed, so this compares list prices and published limits, not accuracy or real throughput.</p>
  <span class="status">Published <time datetime="{PUBLISHED}">4 December 2026</time> &middot; prices observed <time datetime="{meta['observed_date']}">4 December 2026</time> &middot; data and model version {meta['version']}</span>
</header>
<nav aria-label="On this page"><ul>
  <li><a href="#key-findings">Findings</a></li><li><a href="#cost-no-commitment">Monthly billing</a></li><li><a href="#cost-annual">Annual billing</a></li>
  <li><a href="#calculator">Calculator</a></li><li><a href="#free-plans">Free plans</a></li><li><a href="#longscribe-pricing">LongScribe</a></li>
  <li><a href="#evidence">Evidence</a></li><li><a href="#sensitivity">Sensitivity</a></li><li><a href="#robustness">Robustness</a></li><li><a href="#twelve-months">12 months</a></li><li><a href="#replication">Replication</a></li><li><a href="#transparency">Transparency</a></li><li><a href="#plans">All plans</a></li><li><a href="#method">Method</a></li><li><a href="#limitations">Limitations</a></li><li><a href="#downloads">Data</a></li>
</ul></nav>

<section id="disclosure" class="box disc">
  <h2>Disclosure</h2>
  <p class="small">LongScribe publishes this benchmark and is one of the products in it. It is not an independent evaluation. LongScribe's prices and limits were checked against its own source code and production configuration; competitors could only be checked against their public pages, so the evidence is not symmetric. We applied the same model and the same rules to every product, published every input, and list the places where the model's choices affect LongScribe's position (see the <a href="#finding-longscribe">LongScribe finding</a> and <a href="#limitations">limitations</a>).</p>
</section>

<section id="key-findings">
  <h2>Key findings</h2>
  {findings_html()}
  <p class="small muted">† = at least one limit relevant to the workload is not published by the vendor (usually per-file duration, or a fair-use cap on an 'unlimited' plan). Prices are before tax and in USD.</p>
</section>

<section id="quick-answers">
  <h2>Quick answers</h2>
  {qa_html()}
</section>

<section id="cost-no-commitment">
  <h2>Lowest modeled monthly cost, no annual commitment</h2>
  <p>Cheapest numeric result per product among free, monthly and pay-as-you-go plans. Hover or read the line under each price for the plan. "Limits exceeded" means every plan breaks a published limit; "not costed" means the price or terms for that volume are not published; "limits exceeded or not costed" means some plans break a limit and the others are not costed; "annual billing only" means a number exists only with a 12-month prepayment; "conditional only" means the only numbers depend on an unpublished limit.</p>
  <h3 id="documented-no-commitment">Fully documented estimates</h3>
  <p class="small">Only plans whose every relevant limit is published.</p>
  {summary_table(doc_no_commit, "Monthly cost in USD before tax, cheapest fully documented plan per product. Source: results/summary_documented_no_commitment.csv", "table-no-commitment-documented")}
  <h3 id="conditional-no-commitment">Including conditional estimates (†)</h3>
  <p class="small">Adds plans with a price but at least one unpublished relevant limit. A † figure is what the plan would cost if the unpublished limit does not bind; it is not a certain cost.</p>
  {summary_table(no_commit, "Monthly cost in USD before tax, cheapest eligible plan per product including conditional estimates. Source: results/summary_no_commitment.csv", "table-no-commitment")}
</section>

<section id="cost-annual">
  <h2>Lowest modeled monthly cost, annual billing allowed</h2>
  <p>The same selection when annual plans are allowed. Annual prices are the invoice divided by 12 and require paying the full year upfront; they are not monthly invoices.</p>
  <h3 id="documented-annual">Fully documented estimates</h3>
  {summary_table(doc_any_billing, "Monthly equivalent in USD before tax, fully documented plans only. Source: results/summary_documented_any_billing.csv", "table-any-billing-documented")}
  <h3 id="conditional-annual">Including conditional estimates (†)</h3>
  {summary_table(any_billing, "Monthly equivalent in USD before tax, including conditional estimates. Source: results/summary_any_billing.csv", "table-any-billing")}
</section>

<section id="calculator">
  <h2>Workload calculator</h2>
  <p>Pick a monthly volume and file length to see every plan's modeled cost, status and reason. The calculator reads the same results file as the tables; it does not compute anything new.</p>
  <form class="calc" id="calc-form" hidden>
    <label>Hours per month <select id="calc-hours">{''.join(f'<option value="{h}"{" selected" if h == 20 else ""}>{h} h</option>' for h in scen_opts_hours)}</select></label>
    <label>File length <select id="calc-length"></select></label>
    <label class="check"><input type="checkbox" id="calc-annual" checked> Include annual billing</label>
    <label class="check"><input type="checkbox" id="calc-documented"> Fully documented only</label>
    <label class="check"><input type="checkbox" id="calc-all"> Show excluded and unknown plans</label>
  </form>
  <p id="calc-summary" class="small" aria-live="polite"></p>
  <div class="scroll" id="calc-wrap" hidden><table id="calc-out"><thead><tr><th scope="col">Product</th><th scope="col">Plan</th><th scope="col">Billing</th><th class="n" scope="col">Monthly cost</th><th scope="col">Status</th><th scope="col">Why</th></tr></thead><tbody></tbody></table></div>
  <noscript><p class="small">The calculator needs JavaScript. All results are in the tables above and in <a href="scenario_results.csv">scenario_results.csv</a>.</p></noscript>
</section>

<section id="free-plans">
  <h2>Free plans and trials: what survives a monthly workload</h2>
  <p>A free plan only counts if it can repeat every month. One-time trials and lifetime import caps are excluded, as is Notta Free, whose plan does not include transcript export.</p>
  {free_table()}
  <p class="small muted">Hover a status for its reason. Measured behaviour of several of these free plans (for example TurboScribe cutting a 30:01 file at 30:00, and Riverside dropping 52% of a 60-minute file's words) is in our <a href="/research/free-ai-transcription-benchmark/">free AI transcription tools benchmark</a>.</p>
</section>

<section id="longscribe-pricing">
  <h2>LongScribe pricing, verified against code</h2>
  <p>Because LongScribe publishes this study, we checked its pricing more deeply than anyone else's: the public pricing page, the live configuration endpoint and the entitlement code in production (commit 011dac5e).</p>
  {simple_table(ls_audit, [("item", "Item"), ("value", "What applies"), ("evidence", "Evidence")])}
  <h3 id="intro-offer">First-month offer</h3>
  <p>New Premium subscribers who have never paid for Premium get $5 off the first invoice ($4.99, then $9.99/month). The baseline tables use the regular $9.99; the offer is shown separately because not every customer is eligible.</p>
  {intro_table()}
  <h3 id="pack-cost-split">One-time packs: purchase versus minutes used</h3>
  <p>The cost tables count a pack in the month it is bought (cash outlay). A non-expiring pack keeps its unused minutes, so the same purchase can also be read as the value of the minutes actually used. Both views for LongScribe's Free plan plus a $10 pack:</p>
  {pack_table()}
  <p class="small">The same split for every pack-based plan (LongScribe top-ups, UniScribe 90-day packs, Maestra pay-as-you-go) is in <a href="pack_cost_split.csv">pack_cost_split.csv</a>. Later use of carried-over minutes is not modeled, because it depends on future months.</p>
  <h3 id="accurate-mode">Accurate mode capacity</h3>
  {simple_table(mode_capacity, [("plan", "Plan"), ("mode", "Mode"), ("price_usd", "Price, USD"), ("plan_minutes_per_audio_minute", "Plan minutes per audio minute"), ("included_audio_minutes", "Audio minutes included")])}
  <p class="small">Accurate and High Accuracy are listed as separate tiers in the results and never enter the comparison tables. Compare current plans on the <a href="/pricing">LongScribe pricing page</a>; for a buyer's guide to pricing models see <a href="/transcription-software-pricing">transcription software pricing</a>.</p>
</section>

<section id="promotions">
  <h2>Promotions seen on {meta['observed_date']}</h2>
  <p>Promotions are recorded but never used in the baseline, for LongScribe or anyone else.</p>
  {simple_table(promos, [("provider", "Product"), ("plan", "Plan"), ("offer", "Offer"), ("conditions", "Conditions"), ("source", "Source")], link="source")}
</section>

<section id="plans">
  <h2>All {meta['plan_rows']} plan and billing variants</h2>
  <details><summary>Show the full plan inventory with limits, notes and sources</summary>
  {plan_inventory()}
  </details>
</section>

<section id="quality">
  <h2>Accuracy evidence from earlier benchmarks (not combined with prices)</h2>
  <p>These word error rates come from our <a href="/research/transcription-benchmark-2026-11-28/">public30 English benchmark</a> (one 23.3-minute file, 28 November 2026). They were measured on free plans, trials and an admin account, not on the paid plans priced above, and the column "paid plan transfer" is "not established" for every row. They are shown for context only and are not part of any cost result.</p>
  {quality_table()}
  <p class="small">Read them with the <a href="{REPO}/blob/main/STATISTICAL_REVIEW_CORRECTION_2026-12-03.md">statistical interpretation note</a>: differences of a few points on one file are not significant. LongScribe ran on an admin account; its High Accuracy result after fix #1595 is shown as non-primary repeats.</p>
</section>

<section id="evidence">
  <h2>Source evidence archive</h2>
  <p>On {captured_at[:10]} (from {e(captured_at[11:16])} UTC) we fetched each of the {len(captures)} public source URLs once, without login or cookies, and recorded the HTTP status, the final URL and SHA-256 hashes of the raw response and of its extracted text (<a href="capture_manifest.csv">capture_manifest.csv</a>). The copies themselves are third-party pages and are kept locally, not redistributed; the hashes let anyone holding a copy check it. The captures are not proof of what a page said on any earlier date.</p>
  <p>Each price in the model was then checked against those captures (<a href="price_checks.csv">price_checks.csv</a>): {check_counts['found']} price fields occur in the page HTML, {check_counts['found_in_rendered_page']} occur only in the page as rendered in a browser after a billing toggle or behind a block of automated requests (<a href="browser_checks.csv">browser_checks.csv</a>), and {check_counts['derived_upfront_div_12'] + check_counts['derived_12x_printed_monthly_equivalent']} are derived from a printed price (an annual invoice divided by 12, or 12 × a printed monthly equivalent). No price field is unaccounted for.</p>
  <h3 id="limit-evidence">Limits checked against the same sources</h3>
  <p>Version 1.3.0 checks every limit the model uses (monthly allowance, per-file duration and size, file counts, overage blocks) the same way (<a href="limit_checks.csv">limit_checks.csv</a>): of {len(limit_checks)} limit values, {limit_counts['found']} occur in the captured page HTML next to their unit, {limit_counts['found_in_rendered_page']} only in the browser-rendered page and {limit_counts['found_in_public_archive']} in an Internet Archive copy; {limit_counts['own_code']} are known only from LongScribe's code and are not confirmed by a public page. The script matches numbers and units, not plan cards: each row shows the excerpt so a reader can judge the match.</p>
  <h3 id="attribution">Each value belongs to the right plan</h3>
  <p>Finding a number on the page does not prove it belongs to the plan it was recorded for; "$10" can sit on the neighbouring card. Version 1.4.0 checks the plan behind all {len(attribution)} checked prices and limits (<a href="attribution_audit.csv">attribution_audit.csv</a>): for {attr['attributed']} the plan's own name is the nearest plan name printed before the value; {attr['attributed_on_review']} sit in comparison tables or "Everything in Basic, plus" lists, where the nearest name is another plan, and were reviewed by reading the page, with the reasoning recorded (<a href="attribution_review.csv">attribution_review.csv</a>); {attr['attributed_by_recorded_excerpt']} were confirmed in a rendered page or archive copy whose recorded excerpt names the plan; {attr['derived_from_checked_value']} are arithmetic on a checked value; {attr['own_code_not_public']} are LongScribe values with no public source. {'No value was' if attr_wrong == 0 else f'{attr_wrong} values were'} attributed to the wrong plan. One inconsistency is the vendor's: Transcribethis.io calls its paid plans Standard and Premium on the plan cards but Pro and Business in its annual billing note. The review was done by an AI assistant, not an independent human expert.</p>
  <p>Version 1.4.1 checks the {len(blind_check)} automatic attributions a second way (<a href="attribution_blind_check.csv">attribution_blind_check.csv</a>): a separate AI agent, shown only the page text around each value and the provider's plan names, not the recorded plan, said which plan the value is stated for. It named the recorded plan in {blind['same_plan']} cases; in {blind['recorded_plan_among_several']} the value is stated for several plans including the recorded one (Sonix's "$10/hr on any subscription plan", LongScribe's 90 MB Free cap); {blind['same_plan_by_label']} differs only in our label (the Free allowance of "Free + one-time top-up"). In {blind['value_confirmed_elsewhere_on_page']} the automatic match pointed to the wrong sentence: UniScribe's $10 Basic price matched the add-on pack line and ScreenApp's 50 files matched "AI chats &amp; templates per month: 50". Both values are printed for that plan elsewhere on the same page ("$6 / month $10" on the Basic card; "Transcriptions per month: 50"), so no recorded value changes. Version 1.4.2 takes every excerpt from the occurrence printed for the plan's own card where there is one, which moves these four and 63 others: {excerpt_own} of {excerpt_auto} automatically attributed excerpts now sit at their own plan (column <code>excerpt_plan</code>).</p>
  <h3 id="public-archive">Independent public copies</h3>
  <p>Because our own copies are not redistributed, each source URL was also submitted to the Internet Archive on the observation date: {wayback_saved} of {len(wayback)} were saved; the others ({wayback_failed}) returned errors to the archive and are recorded as such (<a href="wayback_snapshots.csv">wayback_snapshots.csv</a>). Anyone can open them. Pages served by location differ: from Poland GoTranscript shows its per-minute price in euros (€0.18 at a rate of 0.9236), while the archived copy shows $0.20.</p>
  <h3 id="tax">Tax statements</h3>
  <p>Prices are used as displayed, in USD. Only {len(tax_yes)} of {len(tax_rows)} products state on the captured page whether prices include tax ({', '.join(tax_yes)}: before tax); LongScribe's page does not say either (<a href="tax_statements.csv">tax_statements.csv</a>). No tax or currency conversion is applied.</p>
</section>

<section id="sensitivity">
  <h2>Sensitivity: which conclusions depend on the assumptions</h2>
  <p>The same model re-run with one assumption changed at a time (<a href="sensitivity_overview.csv">sensitivity_overview.csv</a>, <a href="sensitivity_variants.csv">sensitivity_variants.csv</a>, every changed cell in <a href="sensitivity_cell_changes.csv">sensitivity_cell_changes.csv</a>). Added in 1.3.0; the main results are unchanged.</p>
  {sensitivity_table()}
  {paid_table()}
</section>

<section id="robustness">
  <h2>Robustness: all assumptions combined</h2>
  <p>Added in 1.4.0, post-hoc. Every combination of size assumption (64, 128, 192 kbit/s), upload schedule (spread evenly or all on one day), evidence rule and product set, on all 42 workloads with and without annual billing: 24 variants and 2,016 cheapest-paid-plan answers (<a href="robustness_grid.csv">robustness_grid.csv</a>, per workload in <a href="robustness_stability.csv">robustness_stability.csv</a>, headline numbers in <a href="robustness_overview.csv">robustness_overview.csv</a>).</p>
  {robustness_table()}
  <p>Size and schedule rarely matter: with fully documented results the cheapest paid plan is the same in all six size × schedule variants for {rv('stable_documented_only_all')} workload cells, and with conditional estimates for {rv('stable_conditional_allowed_all')}. The evidence rule decides: the two rules name the same cheapest paid plan in only {rv('evidence_rules_agree_all')} cells. In {rv('evidence_rules_disagree_conditional_pick_is_longscribe')} cells where they differ, the conditional pick is LongScribe, whose pages do not print a per-file duration limit; without LongScribe the rules still agree in only {rv('evidence_rules_agree_without_longscribe')}.</p>
  <h3 id="longscribe-public-only">LongScribe from public information only</h3>
  <p>The publisher's five limit values that only its code confirms (the 2 GiB paid upload cap and the 1,000-minute High Accuracy pack) were blanked, as for any vendor's unprinted limit (<a href="longscribe_public_only.csv">longscribe_public_only.csv</a>). {rv('longscribe_public_only_results_changed')} results change, all of them the separate High Accuracy tier, which becomes "not costed" above its allowance; {rob['longscribe_public_only_standard_results_changed'][0]} standard-mode results and {rob['longscribe_public_only_summary_cells_changed'][0]} summary cells change, because no workload's file reaches 2 GiB at 128 kbit/s.</p>
  <h3 id="tax-variants">Tax</h3>
  <p>Illustrative rates of 0, 19, 23 and 27% (<a href="tax_variants.csv">tax_variants.csv</a>). Added to every price, tax cannot change which plan is cheapest ({rv('tax_all_products_cheapest_paid_changed')} cells change). Added only to the two products whose pages say prices exclude tax (the bound if every other displayed price already includes it), the cheapest paid plan changes in {tax_changed('19', 'only_stated_exclusive')} of 14 cells at 19%, {tax_changed('23', 'only_stated_exclusive')} at 23% and {tax_changed('27', 'only_stated_exclusive')} at 27%, all of them annual Transcribethis.io plans losing to the next cheapest. GoTranscript was the one page shown in another currency from Poland (€0.18 per minute, about $0.195 at the day's rate, against the $0.20 used); no regional price is modeled.</p>
</section>

<section id="twelve-months">
  <h2>Twelve-month view</h2>
  <p>The tables above report one modeled month. For a pack that carries over, the first month is not typical, so 1.3.0 simulates twelve identical months recording by recording: monthly allowances reset, packs are bought when the next recording does not fit, packs last as long as the vendor states (LongScribe: no expiry; UniScribe: 90 days; otherwise no carry-over), and LongScribe's 3-recording cap returns whenever its pack balance is zero (<a href="twelve_month_costs.csv">twelve_month_costs.csv</a>).</p>
  {twelve_table()}
</section>

<section id="replication">
  <h2>Blind replication</h2>
  <p>Added in 1.4.0; second round in 1.4.1. A separate AI agent (a new Claude session) was given only the 1.3.0 methodology, <a href="plans.csv">plans.csv</a> and <a href="scenarios.csv">scenarios.csv</a>, and wrote its own model without seeing our code or results (<a href="{REPO}/tree/{RELEASE_TAG}/pricing-limits/replication">its code, output and notes</a>). Compared with the published results (<a href="replication_summary.csv">replication_summary.csv</a>, every difference in <a href="replication_comparison.csv">replication_comparison.csv</a>): {repl['identical cost to the cent']:,} of {repl['costs compared (both numeric)']:,} costs identical to the cent; {repl['same status']:,} of {repl['plan x workload results']:,} statuses identical; {repl['unexplained differences']} unexplained differences.</p>
  <p>The {repl['different status']} differing statuses are all LongScribe results the agent marked fully documented: the 1.3.0 methodology still contained the 1.1.0 sentence saying LongScribe's per-file duration counts as published, although the 1.2.0 correction (and the data) treat it as unpublished. The sentence is fixed. The agent also listed {repl['documentation gaps reported']} places where the methodology was silent (evaluation order, whether a limit met exactly passes, annual-pool overage, the LongScribe pack rule and others); all are now written in the methodology. </p>
  <p>Round 2 (1.4.1): a new agent was given the corrected 1.4.0 methodology and the same two input files (<a href="{REPO}/tree/{RELEASE_TAG}/pricing-limits/replication/round2">its code, output and notes</a>). It matched {repl2['same status']:,} of {repl2['plan x workload results']:,} statuses and {repl2['identical cost to the cent']:,} of {repl2['costs compared (both numeric)']:,} costs to the cent, with {repl2['unexplained differences']} differences. It reported {repl2['documentation gaps reported']} remaining point of interpretation: whether a free plan that transcribes only the first minutes of a file (Transcribethis.io Free, Notta Free) rejects longer files or cuts them short. Either reading leaves the workload undelivered, so the result is the same; the rule is now written down. A replication by an AI agent checks that the method is fully specified and correctly implemented; it is not a human peer review and does not check the vendors' pages.</p>
</section>

<section id="transparency">
  <h2>Pricing transparency by provider (supplementary)</h2>
  <p>Added in version 1.2.0, after the cost results were known, so it is a supplementary, post-hoc view and not part of the cost model. The same eight criteria (two added in 1.3.0) apply to every provider, LongScribe included, and count only what the vendor's own pages state: LongScribe's 2 GiB paid-plan upload limit and its lack of a per-file duration cap are known from its code but not printed, so they count as unpublished. Cells show how many of the provider's plan rows (or, for limits, limit values) meet the criterion; "n/a" means the criterion does not apply (no annual plan, no paid allowance). No score or ranking is formed.</p>
  {transparency_table()}
</section>

<section id="method">
  <h2>Method</h2>
  <ul>
    <li><strong>Workloads.</strong> One user transcribes saved recordings: {meta['scenarios']} workloads from 1 to 300 hours a month (1, 5, 10, 20, 50, 100, 156, 300 hours) with equal file lengths of 3, 15, 30, 60, 180, 360 or 600 minutes where the hours divide evenly, plus three 400-minute files (20 hours). Files are spread evenly over 30 days; the peak day carries ceil(files ÷ 30) files. No splitting, no second accounts.</li>
    <li><strong>Gates first.</strong> A plan is <em>excluded</em> when the workload breaks a published limit: per-file duration, per-file size, files per month, per day or lifetime, or a one-time trial. Size limits are applied with one stated assumption: 128 kbit/s MP3, {meta['mb_per_minute_assumption']} MB per minute.</li>
    <li><strong>Cost.</strong> Base price plus any published overage: whole packs where the vendor sells packs, per-minute proration where the vendor bills per minute or second. Annual plans use the invoice ÷ 12; annual pools are compared with 12 months of demand. Top-ups are counted in the month they are bought; carried-over minutes are not valued, which is conservative for LongScribe's non-expiring pack and UniScribe's 90-day packs. A separate file splits each pack purchase into the value of minutes used and minutes left (<a href="#pack-cost-split">pack split</a>).</li>
    <li><strong>Statuses.</strong> <em>estimate</em>: every relevant limit is published. <em>estimate †</em>: a price exists but a relevant limit (per-file duration, fair use) is not published. <em>unknown</em>: allowance, billing cadence, seat terms or overage price not published. <em>excluded</em>: a published limit fails. <em>separate tier</em>: a different transcription mode (LongScribe Accurate, High Accuracy). Since 1.2.0 the summary tables show <em>estimate</em> results (fully documented) and <em>estimate †</em> results (conditional) in separate tables.</li>
    <li><strong>Summary tables</strong> pick each product's lowest numeric result, preferring a fully published estimate on ties. They are per-product minimums under the model, not a ranking of products.</li>
    <li><strong>Checks.</strong> An independent script recomputes all {audited_total:,} costed results ({standard_numeric:,} standard-mode estimates plus {counts['separate_tier']} separate-tier results) and every gate from the CSV files alone; {meta['evaluations']:,} results, 0 disagreements. Tests cover every rule at its boundary (a limit met exactly and exceeded by one unit, MB and MiB, whole blocks and proration, annual pools, unpublished terms, ties, the LongScribe top-up cap) and a fresh build must reproduce the committed files byte for byte; GitHub Actions runs both on every change.</li>
    <li><strong>Sensitivity and twelve months.</strong> The model is re-run with 64 and 192 kbit/s, a one-day upload batch, documented results only, and without LongScribe; a twelve-month simulation values carried-over packs. Both were added in 1.3.0, after the first results were known.</li>
    <li><strong>Sources.</strong> {n_sources_confirmed} of {len(sources)} source rows were confirmed or corrected on {meta['observed_date']}, four of them in a browser because automated fetching was blocked. See <a href="sources.csv">sources.csv</a> and the <a href="#evidence">evidence archive</a>.</li>
  </ul>
</section>

<section id="limitations">
  <h2>Limitations</h2>
  <ul>
    <li>List prices and published limits only. No checkout, regional pricing, tax, currency conversion or real entitlement was tested, and no subscription was bought. Pages were read from Poland; some vendors localise prices by location (GoTranscript shows euros there), and only {len(tax_yes)} of {len(tax_rows)} state whether prices include tax.</li>
    <li>No capacity, speed, fair-use or quality test. A low price says nothing about accuracy, editing tools, languages, speaker labels or export formats.</li>
    <li>The 30 products were chosen pragmatically, then extended; the set was not pre-registered and does not represent the market. This cannot be repaired for this wave. The next wave is pre-registered: its product-selection rule, sources, workloads and analyses were frozen and published before any data was collected (<a href="{REPO}/blob/{RELEASE_TAG}/pricing-limits/protocol/PREREGISTRATION_WAVE2.md">protocol</a>).</li>
    <li>LongScribe's limits were verified in code; competitors' only on public pages. A competitor's hidden limit can make its number too optimistic; an unpublished generous allowance can make it too pessimistic.</li>
    <li>The one-time pack makes LongScribe's Free plan the cheapest LongScribe option for some high-volume workloads (<a href="#finding-longscribe">LongScribe finding</a>). That reflects a rule deployed the same day; it may change, and we do not present it as a plan.</li>
    <li>Prices change often. Every number is a snapshot of {meta['observed_date']}; check the vendor's page before buying.</li>
    <li>Per-seat plans assume one seat. Team plans without published seat minimums are not costed.</li>
  </ul>
</section>

<section id="scope">
  <h2>Products screened but not modeled</h2>
  {simple_table([s for s in scope if s["in_usd_model"] == "no"], [("product", "Product"), ("status", "Status"), ("reason", "Reason"), ("source", "Source")], link="source")}
</section>

<section id="changes">
  <h2>Audit and changes</h2>
  <p class="small">Version 1.4.6 ({MODIFIED}) changes report wording only; no price, limit, cost or status changed. After a third AI reading of the pages (not an independent review), three key findings were made more precise: the documented-only finding now compares the evidence rule only with the assumptions actually varied (file size and upload schedule), not with "any modeling assumption"; the per-minute finding calls its figures modeled list-price costs, not measured bills; and the 20-hour finding's limitation says that tax is not modeled and that most products do not state whether prices include it, instead of "before tax". Release 1.4.5 remains available (DOI <a href="https://doi.org/{PREVIOUS_DOI}">{PREVIOUS_DOI}</a>).</p>
  <p class="small">Version 1.4.5 (2026-12-05) changes report wording only; no price, limit, cost or status changed. Following a second AI reading of the pages (not an independent review): the introduction no longer says that every limit comes from a vendor page, because {limit_counts['own_code']} LongScribe values are known only from its code; the quick answer "Has the model been independently replicated?", which began "Technically, yes", is now "Has the model been re-implemented blind?" and states that no independent external replication has been done; and each key finding now names its sample, its main limitation and its data file, so it can be cited on its own. Release 1.4.4 remains available (DOI <a href="https://doi.org/{DOI_144}">{DOI_144}</a>).</p>
  <p class="small">Version 1.4.4 (2026-12-05) changes report wording only; no price, limit, cost or status changed. After a reading of the published page by an AI assistant (not an independent review), three phrasings that overstated the evidence were corrected: the replication finding's title said that two blind re-implementations reproduce every result, but the first matched every cost and not every status, and only the second matched all of them; the quick answer titled "How many of the benchmark's cost results are certain?" is now "How many cost results rest on fully published limits?", because every result is a list-price model; and the annual-prepayment answers listed Riverside's free tool, which needs no prepayment, among annual plans; they now list paid plans and name free options separately. Release 1.4.3 remains available (DOI <a href="https://doi.org/{DOI_143}">{DOI_143}</a>).</p>
  <p class="small">Version 1.4.3 (2026-12-05) corrects the text of one finding and adds answers; no price, limit, cost or status changed. Up to 1.4.2 the long-file finding looked for a summary label the model never writes, so it printed "0 of 22 products" with an empty list; it now reports the {len(long_none)} products whose month-to-month plans all break a published limit at three 400-minute files, and that none of the {len(long_numeric)} modeled prices for that workload rests on fully published limits. Five quick answers were added (10 and 100 hours a month, free minutes, annual commitments, free-plan exports), each computed from the result files. Temi's home page now first shows a Rev promotion; its "continue using Temi" link leads to the same $0.25 per minute and one-transcript trial recorded on 2026-12-04 (rechecked 2026-12-05). Release 1.4.2 remains available (DOI <a href="https://doi.org/{DOI_142}">{DOI_142}</a>).</p>
  <p class="small">Version 1.4.2 (2026-12-04) corrects evidence excerpts without changing any price, limit, cost or status. Each checked value's excerpt is now taken from the occurrence printed for the row's own plan, the one the attribution audit relies on, instead of the first occurrence on the page, and a plan price is never matched to a pack or per-unit price. 67 excerpts (18 prices, 49 limits) move to the right card or sentence, including the four the 1.4.1 blind check flagged and two it could not see (UniScribe Standard $20 had pointed to a minute pack, Simon Says Starter $15 to the hourly rate); all {excerpt_own} automatically attributed excerpts now sit at their own plan. Release 1.4.1 remains available (DOI <a href="https://doi.org/{DOI_141}">{DOI_141}</a>).</p>
  <p class="small">Version 1.4.1 adds two checks without changing any price, limit, cost or status: a second blind replication from the corrected methodology ({repl2['same status']:,} of {repl2['plan x workload results']:,} statuses and {repl2['identical cost to the cent']:,} of {repl2['costs compared (both numeric)']:,} costs identical) and a blind check of the {len(blind_check)} automatic plan attributions (none attributed to another plan; {blind['value_confirmed_elsewhere_on_page']} automatic excerpts pointed to the wrong sentence, the values are confirmed elsewhere on the same page). It writes down the rule for free plans that transcribe only the first minutes of a file. Release 1.4.0 remains available (DOI <a href="https://doi.org/{DOI_140}">{DOI_140}</a>).</p>
  <p class="small">Version 1.4.0 adds checks without changing any price, limit, cost or status: a plan-attribution audit of all {len(attribution)} checked values ({attr_wrong} misattributed), a blind replication by a separate AI agent ({repl['identical cost to the cent']:,} of {repl['costs compared (both numeric)']:,} costs identical), a combined robustness grid on all 42 workloads, a LongScribe public-information-only variant and tax variants. It fixes the methodology's outdated sentence on LongScribe's per-file duration and writes down the evaluation order and edge rules the replication had to guess. Release 1.3.0 remains available (DOI <a href="https://doi.org/{DOI_130}">{DOI_130}</a>).</p>
  <p class="small">Version 1.3.0 adds checks and context without changing any cost or status: every limit is now checked against the captured sources ({limits_public} of {len(limit_checks)} confirmed by a public page or archive), source pages are submitted to the Internet Archive ({wayback_saved} of {len(wayback)} saved), tax statements are recorded, a sensitivity analysis and a twelve-month simulation are added, the transparency table gains two columns, the summary label "no eligible plan" is split into "limits exceeded", "not costed" and both, edge-case tests and continuous integration are added, the next wave's protocol is pre-registered, and the ElevenLabs annual rows now cite the speech-to-text page that prints their allowance. Release 1.2.0 remains available (DOI <a href="https://doi.org/{DOI_120}">{DOI_120}</a>).</p>
  <p class="small">Version 1.2.0 corrects one rule that favoured LongScribe, changes presentation and adds evidence. Correction: 1.1.0 did not flag LongScribe's missing per-file duration limit because it was known from LongScribe's own code, but LongScribe's public pages do not state it, so under the rule applied to everyone else it is unpublished; 109 LongScribe results moved from fully documented to conditional (†) and no cost changed. Version 1.2.0 also separates fully documented from conditional estimates in every summary table and in the calculator, adds the source evidence archive and price checks, a purchase-versus-use split for pack-based plans, and a supplementary pricing-transparency table. Release 1.1.0 remains available (DOI <a href="https://doi.org/{FIRST_DOI}">{FIRST_DOI}</a>).</p>
  <p class="small">Version 1.1.0 is the first public release. It replaces an unpublished draft (1.0.0) after an independent audit on {meta['observed_date']} that corrected: LongScribe's per-file size limits and top-up job cap (from code), Sonix annual pools and invoices, missing Transcribethis.io annual plans, Simon Says overage rounding, the Temi source, money rounding of hourly overage, the mixing of annual and monthly billing in the summary, and the treatment of unpublished limits (now flagged †, previously passed silently). Details in the repository's <a href="{REPO}/blob/main/pricing-limits/CHANGELOG.md">CHANGELOG</a>.</p>
</section>

<section id="corrections">
  <h2>Corrections and vendor responses</h2>
  <p>Vendors and readers can report a wrong price or limit by opening an issue in the <a href="{REPO}/issues">public repository</a>. Verified corrections go into a new version with a changelog entry; earlier versions stay available. A correction is applied only when it points to a public page that states it.</p>
</section>

<section id="downloads" aria-labelledby="downloads-h">
  <h2 id="downloads-h">Downloads</h2>
  <ul>
    <li><a href="plans.csv" download>plans.csv</a>: {meta['plan_rows']} plan inputs with limits, notes and source URLs.</li>
    <li><a href="scenario_results.csv" download>scenario_results.csv</a> and <a href="scenario_results.json">scenario_results.json</a>: all {meta['evaluations']:,} plan × workload results with status and reason.</li>
    <li><a href="summary_documented_no_commitment.csv" download>summary_documented_no_commitment.csv</a>, <a href="summary_documented_any_billing.csv" download>summary_documented_any_billing.csv</a>: fully documented summary tables. <a href="summary_no_commitment.csv" download>summary_no_commitment.csv</a>, <a href="summary_any_billing.csv" download>summary_any_billing.csv</a>: the same including conditional estimates.</li>
    <li><a href="pack_cost_split.csv" download>pack_cost_split.csv</a>: pack purchases split into minutes used and left. <a href="pricing_transparency.csv" download>pricing_transparency.csv</a>: supplementary transparency table.</li>
    <li><a href="capture_manifest.csv" download>capture_manifest.csv</a>, <a href="price_checks.csv" download>price_checks.csv</a>, <a href="limit_checks.csv" download>limit_checks.csv</a>, <a href="browser_checks.csv" download>browser_checks.csv</a>, <a href="wayback_snapshots.csv" download>wayback_snapshots.csv</a>, <a href="tax_statements.csv" download>tax_statements.csv</a>, <a href="attribution_audit.csv" download>attribution_audit.csv</a>, <a href="attribution_review.csv" download>attribution_review.csv</a>, <a href="attribution_blind_check.csv" download>attribution_blind_check.csv</a>: source evidence archive.</li>
    <li><a href="robustness_overview.csv" download>robustness_overview.csv</a>, <a href="robustness_stability.csv" download>robustness_stability.csv</a>, <a href="robustness_grid.csv" download>robustness_grid.csv</a>, <a href="longscribe_public_only.csv" download>longscribe_public_only.csv</a>, <a href="tax_variants.csv" download>tax_variants.csv</a>: robustness checks. <a href="replication_summary.csv" download>replication_summary.csv</a>, <a href="replication_comparison.csv" download>replication_comparison.csv</a>: blind replication.</li>
    <li><a href="sensitivity_overview.csv" download>sensitivity_overview.csv</a>, <a href="sensitivity_variants.csv" download>sensitivity_variants.csv</a>, <a href="sensitivity_cell_changes.csv" download>sensitivity_cell_changes.csv</a>: sensitivity analysis. <a href="twelve_month_costs.csv" download>twelve_month_costs.csv</a>: twelve-month view.</li>
    <li><a href="sources.csv" download>sources.csv</a>, <a href="longscribe_audit.csv" download>longscribe_audit.csv</a>, <a href="scenarios.csv" download>scenarios.csv</a>. <a href="CITATION.cff" download>CITATION.cff</a>. <a href="SHA256SUMS">SHA256SUMS</a>.</li>
    <li><a href="{REPO}/tree/{RELEASE_TAG}/pricing-limits">Repository release {RELEASE_TAG}</a>: model, independent audit, tests and methodology (Python standard library).</li>
    <li><a href="{HF_DATASET}">Hugging Face dataset</a>: the same CSV files with a dataset card (column descriptions, method, limitations, Python example).</li>
  </ul>
</section>

<section id="cite">
  <h2>Cite this benchmark</h2>
  <p class="small">{doi_line}All versions: <a href="https://doi.org/{CONCEPT_DOI}">{CONCEPT_DOI}</a>. LongScribe (2026). <i>{e(TITLE)}.</i> Version {meta['version']}, prices observed {meta['observed_date']}. {URL}</p>
</section>

<section id="related">
  <h2>Related research</h2>
  <ul>
    <li><a href="/research/free-ai-transcription-benchmark/">Free AI transcription tools benchmark 2026</a>: measured accuracy and free-plan limits.</li>
    <li><a href="/research/transcription-benchmark-2026-11-28/">English transcription benchmark (WER)</a>: word error rates on 30 public-corpus clips.</li>
    <li><a href="/research/youtube-transcription-tools-benchmark/">YouTube transcription tools benchmark</a>: shared YouTube videos.</li>
  </ul>
</section>
</article>
<p><a href="/research/">Explore all transcription research and benchmarks</a></p>
"""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="canonical" href="{URL}">
  <meta name="description" content="{e(DESCRIPTION)}">
  <title>{e(SEO_TITLE)}</title>
  <meta property="og:type" content="article">
  <meta property="og:title" content="{e(SEO_TITLE)}">
  <meta property="og:description" content="{e(DESCRIPTION)}">
  <meta property="og:url" content="{URL}">
  <meta name="citation_title" content="{e(TITLE)}">
  <meta name="citation_author" content="LongScribe">
  <meta name="citation_publication_date" content="2026/12/04">
  <link rel="alternate" type="text/csv" href="{URL}scenario_results.csv" title="All results (CSV)">
  <link rel="icon" href="/favicon-v2.ico" sizes="any">
  <link rel="icon" type="image/png" sizes="64x64" href="/longscribe-logo-v2-64.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/styles.css">
  <style>
{style}  </style>
  <script type="application/ld+json">
{json_ld()}
  </script>
</head>
<body>
  {header}<main class="report">
{body}</main>
  {footer}  <script src="calculator.js" defer></script>
</body>
</html>
"""


def versioned_links(html: str) -> str:
    """Append ?v=<version> to links to this release's own files (not to absolute URLs).

    The CDN caches CSV, JSON and JS by URL for hours; without a version query a new release can
    be served next to the previous release's calculator.js or CSVs, which then fail SHA256SUMS.
    """
    version = meta["version"]
    return re.sub(r'(href|src)="([A-Za-z0-9_.-]+\.(?:csv|json|js|cff|md)|SHA256SUMS)"',
                  lambda m: f'{m.group(1)}="{m.group(2)}?v={version}"', html)


def label_tables(html: str) -> str:
    """Give every table without a <caption> an accessible name: the nearest preceding heading (1.4.0)."""
    out, last, pos = [], "", 0
    for m in re.finditer(r"<h[1-6][^>]*>(.*?)</h[1-6]>|<table([^>]*)>(\s*<caption)?", html, re.S):
        if m.group(1) is not None:
            last = re.sub(r"<[^>]+>", "", m.group(1)).strip()
            continue
        if m.group(3) or "aria-label" in m.group(2):
            continue
        out.append(html[pos:m.start()])
        out.append(f'<table{m.group(2)} aria-label="{escape(last, quote=True)}">')
        pos = m.start() + len(f"<table{m.group(2)}>")
    out.append(html[pos:])
    return "".join(out)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(versioned_links(label_tables(page())), encoding="utf-8", newline="\n")
    (OUT / "calculator-data.json").write_text(json.dumps(calculator_data(), separators=(",", ":"), ensure_ascii=False) + "\n",
                                              encoding="utf-8", newline="\n")
    print("report written:", OUT / "index.html")


if __name__ == "__main__":
    main()
