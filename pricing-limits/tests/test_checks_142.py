"""Checks added in 1.4.2: recorded excerpts come from the occurrence printed for the row's own plan."""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from capture_evidence import is_pack_price, price_patterns  # noqa: E402
from plan_names import nearest_plan, pick  # noqa: E402


def rows(path: str) -> list[dict]:
    with (ROOT / path).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_every_automatically_attributed_excerpt_sits_at_its_own_plan():
    audit = rows("evidence/attribution_audit.csv")
    auto = [a for a in audit if a["automatic"] == "same_plan"]
    assert len(auto) == 287
    assert all(a["excerpt_plan"] == a["plan"] for a in auto)
    # Reviewed values are the ones whose nearest printed name is another plan; their excerpt may sit there too.
    assert {a["final"] for a in audit if a["check_result"] == "found" and a["excerpt_plan"] != a["plan"]} == {
        "attributed_on_review"}


def test_no_plan_price_excerpt_is_a_pack_or_per_unit_price():
    for r in rows("evidence/price_checks.csv"):
        if r["result"] != "found":
            continue
        text = r["excerpt"]
        matches = [m for p in price_patterns(r["value_usd"]) for m in re.finditer(p, text)]
        assert matches, r
        m = min(matches, key=lambda m: abs(m.start() - 45))
        assert not is_pack_price(text, m), (r["provider"], r["plan"], r["field"], text)


def test_pick_prefers_the_own_plan_and_falls_back_to_the_first_match():
    text = "Basic add-on $10/500 min. Pro card $10 per month. Basic card $10 per month."
    names = {"Basic": ["Basic"], "Pro": ["Pro"]}
    matches = list(re.finditer(r"\$10(?![\d.,])", text))
    assert nearest_plan(text, pick(text, matches, "Pro", names).start(), names) == "Pro"
    assert pick(text, matches, "Business", names) is matches[0]
    assert is_pack_price(text, matches[0]) and not is_pack_price(text, matches[1])
