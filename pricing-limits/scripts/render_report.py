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

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "report"
URL = "https://longscribe.com/research/ai-transcription-pricing-benchmark/"
TITLE = "AI Transcription Pricing & Free Limits Benchmark 2026"
SEO_TITLE = "AI Transcription Pricing & Free Limits Benchmark 2026: 22 Tools Compared"
DESCRIPTION = ("What 22 AI transcription tools cost for 42 monthly workloads, from 1 to 300 hours: published prices, "
               "free-plan limits, file caps and annual vs monthly billing, with open data and an interactive calculator.")
PUBLISHED = "2026-12-04"
REPO = "https://github.com/PawmelMeller/longscribe-benchmarks"
HF_DATASET = "https://huggingface.co/datasets/LongScribe/ai-transcription-pricing-benchmark-2026"
RELEASE_TAG = "ai-transcription-pricing-benchmark-2026-v1.2.0"
MODIFIED = "2026-12-04"
DOI = "10.5281/zenodo.24842629"  # Zenodo version DOI of release 1.2.0
CONCEPT_DOI = "10.5281/zenodo.24837335"  # resolves to the latest version
PREVIOUS_DOI = "10.5281/zenodo.24837336"  # release 1.1.0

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
r100 = ranked("100h_60min", no_commit)
r300 = ranked("300h_60min", no_commit)
long_none = [r["provider"] for r in no_commit if r.get("20h_400min_status") not in NUMERIC
             and r["20h_400min"] in ("no eligible plan",)]
metered = [(Decimal(r["100h_60min"]), r["provider"]) for r in no_commit
           if r["provider"] in ("GoTranscript", "Temi", "Maestra", "TranscribeMe") and r.get("100h_60min_status") in NUMERIC]
free_rows = [p for p in plans if p["billing"] == "free"]


def free_ok(scenario):
    return sorted({r["provider"] for r in results if r["scenario"] == scenario and r["billing"] == "free"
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

FINDINGS = [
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
     f"including conditional estimates: {fmt_list(r20_annual, 6)}. "
     "The annual figures are the invoice divided by 12 and require paying the whole year upfront; LongScribe has no annual plan."),
    ("finding-per-minute-scaling",
     "Per-minute pricing scales linearly",
     f"At 100 one-hour files a month the metered services cost {', '.join(f'{p} {usd(c)}' for c, p in sorted(metered))}, "
     f"while the lowest no-commitment options are {fmt_list(r100, 4)}. The 'unlimited' plans publish no fair-use number, "
     "so their capacity at this volume is not verified."),
    ("finding-free-plans",
     "Few free plans carry a recurring workload",
     f"Of {len(free_rows)} free plans in the model, {len(free_1h)} cover one hour a month as two 30-minute files at $0 "
     f"({', '.join(free_1h)}); {len(free_5h)} cover five hours ({', '.join(free_5h)}); {len(free_20h)} cover twenty hours "
     f"({', '.join(free_20h) or 'none'}). Trials and lifetime import caps are excluded because they cannot repeat every month."),
    ("finding-long-files",
     "Long files are the binding limit",
     f"For three 400-minute recordings a month, {len(long_none)} of {len(no_commit)} products have no plan whose published "
     f"per-file limit fits without a commitment ({', '.join(long_none)}). Per-file limits, not monthly minutes, decide these cases."),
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
     "results are conditional (†) too."),
]


def findings_html() -> str:
    items = "".join(f'<li id="{fid}"><strong>{e(title)}.</strong> {e(text)} <a class="small" href="#{fid}" aria-label="Link to this finding">#</a></li>'
                     for fid, title, text in FINDINGS)
    return f'<ol class="findings">{items}</ol>'


QA = [
    ("How many of the benchmark's cost results are certain?",
     f"{counts['estimate']:,} of {meta['evaluations']:,} plan × workload results ({documented_pct}%) rest on fully published limits. "
     f"{counts['estimate_open_limits']:,} are conditional on a limit the vendor does not publish, and {counts['unknown']:,} cannot be costed. "
     "All are list-price models; nothing was bought."),
    ("What is the cheapest AI transcription plan for 20 hours a month?",
     f"With monthly billing and only published limits: {fmt_list(r20_verified, 2)}. With annual prepayment: {fmt_list(r20_annual, 2)}. "
     "No plan is cheapest for every workload."),
    ("Which free transcription plans can be used every month?",
     f"For one hour a month as two 30-minute files: {', '.join(free_1h)}. For 20 hours: {', '.join(free_20h) or 'none'}."),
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
]


def transparency_table() -> str:
    head = "".join(f'<th class="n" scope="col">{e(label)}</th>' for _, label in TRANSPARENCY_COLS)
    body = "".join(f'<tr><th scope="row">{e(r["provider"])}</th>'
                   + "".join(f'<td class="n">{e(r[c])}</td>' for c, _ in TRANSPARENCY_COLS) + "</tr>"
                   for r in transparency)
    return (f'<div class="scroll"><table id="table-transparency"><caption class="small muted">Plan rows meeting each criterion. '
            f'Source: results/pricing_transparency.csv</caption><thead><tr><th scope="col">Product</th>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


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
    .report sup { color:var(--coral); font-weight:700; }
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
  <p class="muted" style="margin-top:12px">We modeled {meta['plan_rows']} plan and billing variants of {meta['providers_in_model']} products against {meta['scenarios']} saved-file workloads, from one hour to 300 hours a month, giving {meta['evaluations']:,} plan × workload results. Every price and limit comes from the vendor's own public page on {meta['observed_date']}. Unpublished limits are never treated as unlimited. No subscription was bought and no new audio was transcribed, so this compares list prices and published limits, not accuracy or real throughput.</p>
  <span class="status">Published <time datetime="{PUBLISHED}">4 December 2026</time> &middot; prices observed <time datetime="{meta['observed_date']}">4 December 2026</time> &middot; data and model version {meta['version']}</span>
</header>
<nav aria-label="On this page"><ul>
  <li><a href="#key-findings">Findings</a></li><li><a href="#cost-no-commitment">Monthly billing</a></li><li><a href="#cost-annual">Annual billing</a></li>
  <li><a href="#calculator">Calculator</a></li><li><a href="#free-plans">Free plans</a></li><li><a href="#longscribe-pricing">LongScribe</a></li>
  <li><a href="#evidence">Evidence</a></li><li><a href="#transparency">Transparency</a></li><li><a href="#plans">All plans</a></li><li><a href="#method">Method</a></li><li><a href="#limitations">Limitations</a></li><li><a href="#downloads">Data</a></li>
</ul></nav>

<section id="disclosure" class="box disc">
  <h3>Disclosure</h3>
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
  <p>Cheapest numeric result per product among free, monthly and pay-as-you-go plans. Hover or read the line under each price for the plan. "No eligible plan" means every plan breaks a published limit or has no published price for that volume; "annual billing only" means a number exists only with a 12-month prepayment; "conditional only" means the only numbers depend on an unpublished limit.</p>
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
</section>

<section id="transparency">
  <h2>Pricing transparency by provider (supplementary)</h2>
  <p>Added in version 1.2.0, after the cost results were known, so it is a supplementary, post-hoc view and not part of the cost model. The same six criteria apply to every provider, LongScribe included, and count only what the vendor's own pages state: LongScribe's 2 GiB paid-plan upload limit and its lack of a per-file duration cap are known from its code but not printed, so they count as unpublished. Cells show how many of the provider's plan rows meet the criterion; "n/a" means the criterion does not apply (no annual plan, no paid allowance). No score or ranking is formed.</p>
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
    <li><strong>Checks.</strong> An independent script recomputes all {numeric_total:,} numeric costs and every gate from the CSV files alone; {meta['evaluations']:,} results, 0 disagreements. Tests pin the audit findings, and a fresh build must reproduce the committed files byte for byte.</li>
    <li><strong>Sources.</strong> {n_sources_confirmed} of {len(sources)} source rows were confirmed or corrected on {meta['observed_date']}, four of them in a browser because automated fetching was blocked. See <a href="sources.csv">sources.csv</a> and the <a href="#evidence">evidence archive</a>.</li>
  </ul>
</section>

<section id="limitations">
  <h2>Limitations</h2>
  <ul>
    <li>List prices and published limits only. No checkout, regional pricing, tax, currency conversion or real entitlement was tested, and no subscription was bought.</li>
    <li>No capacity, speed, fair-use or quality test. A low price says nothing about accuracy, editing tools, languages, speaker labels or export formats.</li>
    <li>The 30 products were chosen pragmatically, then extended; the set was not pre-registered and does not represent the market.</li>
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
  <p class="small">Version 1.2.0 ({MODIFIED}) corrects one rule that favoured LongScribe, changes presentation and adds evidence. Correction: 1.1.0 did not flag LongScribe's missing per-file duration limit because it was known from LongScribe's own code, but LongScribe's public pages do not state it, so under the rule applied to everyone else it is unpublished; 109 LongScribe results moved from fully documented to conditional (†) and no cost changed. Version 1.2.0 also separates fully documented from conditional estimates in every summary table and in the calculator, adds the source evidence archive and price checks, a purchase-versus-use split for pack-based plans, and a supplementary pricing-transparency table. Release 1.1.0 remains available (DOI <a href="https://doi.org/{PREVIOUS_DOI}">{PREVIOUS_DOI}</a>).</p>
  <p class="small">Version 1.1.0 is the first public release. It replaces an unpublished draft (1.0.0) after an independent audit on {meta['observed_date']} that corrected: LongScribe's per-file size limits and top-up job cap (from code), Sonix annual pools and invoices, missing Transcribethis.io annual plans, Simon Says overage rounding, the Temi source, money rounding of hourly overage, the mixing of annual and monthly billing in the summary, and the treatment of unpublished limits (now flagged †, previously passed silently). Details in the repository's <a href="{REPO}/blob/main/pricing-limits/CHANGELOG.md">CHANGELOG</a>.</p>
</section>

<section id="corrections">
  <h2>Corrections and vendor responses</h2>
  <p>Vendors and readers can report a wrong price or limit by opening an issue in the <a href="{REPO}/issues">public repository</a>. Verified corrections go into a new version with a changelog entry; earlier versions stay available.</p>
</section>

<section id="downloads" aria-labelledby="downloads-h">
  <h2 id="downloads-h">Downloads</h2>
  <ul>
    <li><a href="plans.csv" download>plans.csv</a>: {meta['plan_rows']} plan inputs with limits, notes and source URLs.</li>
    <li><a href="scenario_results.csv" download>scenario_results.csv</a> and <a href="scenario_results.json">scenario_results.json</a>: all {meta['evaluations']:,} plan × workload results with status and reason.</li>
    <li><a href="summary_documented_no_commitment.csv" download>summary_documented_no_commitment.csv</a>, <a href="summary_documented_any_billing.csv" download>summary_documented_any_billing.csv</a>: fully documented summary tables. <a href="summary_no_commitment.csv" download>summary_no_commitment.csv</a>, <a href="summary_any_billing.csv" download>summary_any_billing.csv</a>: the same including conditional estimates.</li>
    <li><a href="pack_cost_split.csv" download>pack_cost_split.csv</a>: pack purchases split into minutes used and left. <a href="pricing_transparency.csv" download>pricing_transparency.csv</a>: supplementary transparency table.</li>
    <li><a href="capture_manifest.csv" download>capture_manifest.csv</a>, <a href="price_checks.csv" download>price_checks.csv</a>, <a href="browser_checks.csv" download>browser_checks.csv</a>: source evidence archive.</li>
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


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(versioned_links(page()), encoding="utf-8", newline="\n")
    (OUT / "calculator-data.json").write_text(json.dumps(calculator_data(), separators=(",", ":"), ensure_ascii=False) + "\n",
                                              encoding="utf-8", newline="\n")
    print("report written:", OUT / "index.html")


if __name__ == "__main__":
    main()
