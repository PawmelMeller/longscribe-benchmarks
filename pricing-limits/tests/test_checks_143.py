"""Checks added in 1.4.3: boundary cases one second over a limit, monotonic costs on the real results,
and findings that can no longer print an empty list (the 1.4.2 long-file finding printed "0 of 22 ... ()")."""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import defaultdict
from decimal import Decimal
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402

NUMERIC = {"estimate", "estimate_open_limits"}


def rows(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def plan(**overrides) -> dict:
    p = dict(provider="Example", plan="Paid", billing="monthly", commitment_months=1, monthly_usd=10.0,
             upfront_usd=10.0, quota_minutes=600, quota_period="month", quota_kind="transcription",
             max_file_minutes=60, max_file_mb=None, files_month=None, files_day=None, files_lifetime=None,
             overage_block_minutes=None, overage_block_usd=None, overage_rounding=None, overage_terms="",
             minute_pool="published", per_user=False, evidence="vendor_page")
    p.update(overrides)
    return p


def scenario(file_minutes, files: int) -> dict:
    return dict(scenario="x", hours=file_minutes * files / 60, minutes=file_minutes * files,
                file_minutes=file_minutes, files=files, peak_files_day=math.ceil(files / 30))


def test_one_second_over_the_per_file_limit_is_excluded():
    assert build.evaluate(plan(max_file_minutes=60), scenario(60, 1))["status"] == "estimate"
    assert build.evaluate(plan(max_file_minutes=60), scenario(60 + 1 / 60, 1))["status"] == "excluded"


def test_one_file_over_a_free_cap_is_excluded_and_never_unlimited():
    free = plan(billing="free", monthly_usd=0.0, upfront_usd=0.0, quota_minutes=1000, files_month=3)
    assert build.evaluate(free, scenario(30, 3))["status"] == "estimate"
    assert build.evaluate(free, scenario(30, 4))["status"] == "excluded"


def test_monthly_quota_resets_each_month():
    """A monthly allowance is not carried over: the same month-sized workload costs the same each month."""
    p = plan(quota_minutes=600, overage_block_minutes=60, overage_block_usd=6.0, overage_rounding="prorated")
    assert build.evaluate(p, scenario(60, 10))["cost"] == Decimal("10.00")
    assert build.evaluate(p, scenario(60, 11))["cost"] == Decimal("16.00")


def test_costs_never_fall_as_the_monthly_volume_grows():
    """For every plan and file length, a larger monthly volume never costs less and never becomes feasible
    after a smaller one was excluded by a published limit."""
    hours = {s["scenario"]: (int(s["file_minutes"]), float(s["hours"])) for s in rows("data/scenarios.csv")}
    series = defaultdict(list)
    for r in rows("results/scenario_results.csv"):
        fm, h = hours[r["scenario"]]
        series[(r["provider"], r["plan"], r["billing"], fm)].append((h, r["status"], r["modeled_monthly_usd"]))
    checked = 0
    for key, items in series.items():
        items.sort()
        last_cost, excluded_seen = None, False
        for h, st, cost in items:
            if st == "excluded":
                excluded_seen = True
            if st in NUMERIC:
                assert not excluded_seen, f"{key}: feasible at {h} h after a smaller volume was excluded"
                c = Decimal(cost)
                assert last_cost is None or c >= last_cost, f"{key}: cost falls at {h} h"
                last_cost = c
                checked += 1
    assert checked > 2000


def test_long_file_finding_names_the_products_whose_plans_all_break_a_limit():
    summary = rows("results/summary_no_commitment.csv")
    exceeded = sorted(r["provider"] for r in summary if r["20h_400min"] == "limits exceeded")
    assert exceeded
    text = unescape(re.sub(r"<[^>]+>", " ", (ROOT / "report/index.html").read_text(encoding="utf-8")))
    text = re.sub(r"\s+", " ", text)
    m = re.search(r"For three 400-minute recordings a month, (\d+) of (\d+) products .*?\(([^)]*)\)", text)
    assert m, "long-file finding missing"
    assert int(m.group(1)) == len(exceeded) and int(m.group(2)) == len(summary)
    assert sorted(x.strip() for x in m.group(3).split(",")) == exceeded


def test_findings_and_answers_never_print_empty_lists():
    text = (ROOT / "report/index.html").read_text(encoding="utf-8")
    findings = text.split('<ol class="findings">', 1)[1].split("</ol>", 1)[0]
    answers = text.split("<h2>Quick answers</h2>", 1)[1].split("</table>", 1)[0]
    for part in (findings, answers):
        body = unescape(re.sub(r"<[^>]+>", " ", part))
        assert not re.search(r"\(\s*\)|:\s*\.|\(\s*none\s*\)", body), body[:200]
        assert not re.search(r"\b0 of \d+ (products|free plans)", body)


def test_faq_structured_data_matches_the_quick_answer_table():
    html = (ROOT / "report/index.html").read_text(encoding="utf-8")
    blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
    graph = [n for b in blocks for n in (b.get("@graph") or [b])]
    faq = next(n for n in graph if n.get("@type") == "FAQPage")
    questions = [q["name"] for q in faq["mainEntity"]]
    section = html.split("<h2>Quick answers</h2>", 1)[1].split("</table>", 1)[0]
    table = [unescape(q) for q in re.findall(r'<th scope="row">(.*?)</th>', section)]
    assert questions == table
    for needed in ("cheapest for 10 hours per month", "most usable free minutes", "transcribe 100 hours",
                   "require annual commitments", "allow full transcript exports"):
        assert any(needed in q for q in questions), needed
