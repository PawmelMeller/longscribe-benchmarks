"""Checks added in 1.4.6: findings do not claim more than the varied assumptions, call costs modeled, and do not
describe prices as before tax when most vendors do not say."""
import html
import re
from pathlib import Path

PAGE = html.unescape((Path(__file__).resolve().parents[1] / "report" / "index.html").read_text(encoding="utf-8"))
BODY = PAGE.split('id="changes"', 1)[0]


def finding(fid: str) -> str:
    return re.search(rf'<li id="{fid}">(.*?)</li>', BODY, re.S).group(1)


def test_documented_only_finding_is_limited_to_the_varied_assumptions():
    text = finding("finding-documented-only")
    assert "than any modeling assumption" not in text
    assert "assumptions we varied (file size and upload schedule)" in text


def test_per_minute_finding_calls_costs_modeled():
    text = finding("finding-per-minute-scaling")
    assert "the metered services cost" not in text
    assert "modeled list-price costs" in text and "not measured bills" in text


def test_twenty_hour_finding_does_not_claim_prices_before_tax():
    text = finding("finding-no-commitment-20h")
    assert "before tax" not in text
    assert "tax is not modeled" in text
