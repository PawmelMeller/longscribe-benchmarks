"""Wording checks added in 1.4.4: the report must not call modeled costs certain, must not credit the first blind
replication with every result, and must not list free plans as annual-prepayment options."""
import html
import re
from pathlib import Path

PAGE = html.unescape((Path(__file__).resolve().parents[1] / "report" / "index.html").read_text(encoding="utf-8"))


def test_no_certainty_claim_about_modeled_costs():
    old = "How many of the benchmark's cost results are certain?"
    assert f'"name": "{old}"' not in PAGE and f'<th scope="row">{old}</th>' not in PAGE
    assert "How many cost results rest on fully published limits?" in PAGE


def test_replication_title_credits_only_the_second_run():
    assert "Two blind re-implementations reproduce every result" not in PAGE
    assert "The second blind re-implementation reproduces every result" in PAGE


def test_annual_prepayment_lists_paid_plans_only():
    for m in re.finditer(r"Allowing annual prepayment, the cheapest paid plans: ([^.]*(?:\.\d\d[^.]*)*)\. Free options", PAGE):
        assert "(free)" not in m.group(1)
    assert "Free options without prepayment:" in PAGE
