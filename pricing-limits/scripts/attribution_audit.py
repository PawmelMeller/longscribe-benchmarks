"""Plan-attribution audit of every checked price and limit (added in 1.4.0).

capture_evidence.py and check_limits.py confirm that a value is printed on the source page. They do
not confirm that it is printed for the right plan: "$10" may belong to a neighbouring plan card.
This script looks at every occurrence of each value on its captured page and finds the plan name
printed nearest before it (within 1,500 characters). Results:

- same_plan: at least one occurrence has the row's own plan name as the nearest plan name;
- other_plan_nearer / no_plan_name_nearby: no occurrence could be tied to the plan by position;
  these rows are reviewed by reading the page and the verdict is recorded in
  evidence/attribution_review.csv (reviewer, reasoning);
- not_text_checked: values confirmed only in a rendered page or an archive copy (the recorded
  excerpt names the plan), derived (12 x printed monthly equivalent, invoice / 12) or known only
  from LongScribe's code (nothing public to attribute).

The review was done by an AI assistant (Claude) reading the captured page text, not by an
independent human expert; that is stated in the output.

Output: evidence/attribution_audit.csv. Needs the local source copies (evidence-local/).
"""
from __future__ import annotations

import csv
import re
from decimal import Decimal
from pathlib import Path

from capture_evidence import is_pack_price, price_patterns
from check_limits import CONTEXT, load_texts, patterns
from plan_names import WINDOW, aliases, nearest_plan, provider_names  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
# Values not checked in the static HTML. Rendered-page and archive confirmations were recorded with
# an excerpt that names the plan (evidence/browser_checks.csv; reviewed in 1.4.0); derived values
# are arithmetic on a checked printed value; own_code values have no public source to attribute.
NOT_TEXT = {
    "found_in_rendered_page": "attributed_by_recorded_excerpt",
    "found_in_public_archive": "attributed_by_recorded_excerpt",
    "derived_12x_printed_monthly_equivalent": "derived_from_checked_value",
    "derived_upfront_div_12": "derived_from_checked_value",
    "own_code": "own_code_not_public",
}


def occurrences(text: str, row: dict, plan: dict) -> list[int]:
    field = row["field"]
    if field in ("monthly_usd", "upfront_usd"):
        pats = price_patterns(row["value_usd"])
        return [m.start() for p in pats for m in re.finditer(p, text) if not is_pack_price(text, m)]
    out = []
    for pat in patterns(field, row["value"], plan):
        for m in re.finditer(pat, text, re.I):
            window = text[max(0, m.start() - 60):m.end() + 60]
            if not CONTEXT[field] or pat.startswith("(?#exact)") or re.search(CONTEXT[field], window, re.I):
                out.append(m.start())
    return out


def excerpt_plan(text: str, excerpt: str, occ: list[int], plan_names: dict) -> list[str]:
    """The plan printed nearest before the value inside the recorded excerpt (1.4.2). The value sits
    about 45 characters into the excerpt, so the occurrence closest to that point is the matched one.
    Where the same excerpt text is printed several times (one card per plan), the copy printed for
    the given plans is reported: the recorded text is evidence for each copy."""
    found = []
    start = text.find(excerpt)
    while start >= 0 and excerpt:
        inside = [o for o in occ if start <= o < start + len(excerpt)]
        if inside:
            pos = min(inside, key=lambda o: abs(o - (start + 45)))
            found.append(nearest_plan(text, pos, plan_names) or "")
        start = text.find(excerpt, start + 1)
    return found


def main() -> None:
    texts = load_texts()
    plans = list(csv.DictReader((ROOT / "data" / "plans.csv").open(encoding="utf-8")))
    by_key = {(p["provider"], p["plan"], p["billing"]): p for p in plans}
    names = provider_names(plans)
    review_path = ROOT / "evidence" / "attribution_review.csv"
    review = {}
    if review_path.exists():
        review = {(r["provider"], r["plan"], r["billing"], r["field"]): r
                  for r in csv.DictReader(review_path.open(encoding="utf-8"))}
    rows = []
    sources = [("price", r) for r in csv.DictReader((ROOT / "evidence" / "price_checks.csv").open(encoding="utf-8"))]
    sources += [("limit", r) for r in csv.DictReader((ROOT / "evidence" / "limit_checks.csv").open(encoding="utf-8"))]
    for kind, r in sources:
        value = r.get("value_usd") or r.get("value")
        out = dict(kind=kind, provider=r["provider"], plan=r["plan"], billing=r["billing"], field=r["field"],
                   value=value, check_result=r["result"], automatic="", nearest_plan_name="", excerpt_plan="",
                   review_verdict="",
                   review_note="", final="")
        if r["result"] != "found":
            out["automatic"] = "not_text_checked"
            out["final"] = NOT_TEXT[r["result"]]
        else:
            text = texts[r["checked_url"]]
            p = by_key[(r["provider"], r["plan"], r["billing"])]
            occ = occurrences(text, r, p)
            near = [nearest_plan(text, pos, names[r["provider"]]) for pos in occ]
            copies = excerpt_plan(text, r["excerpt"], occ, names[r["provider"]])
            out["excerpt_plan"] = r["plan"] if r["plan"] in copies else (copies[0] if copies else "")
            if r["plan"] in near:
                out["automatic"], out["nearest_plan_name"] = "same_plan", r["plan"]
                out["final"] = "attributed"
            else:
                others = sorted({n for n in near if n})
                out["automatic"] = "other_plan_nearer" if others else "no_plan_name_nearby"
                out["nearest_plan_name"] = "; ".join(others)
                rv = review.get((r["provider"], r["plan"], r["billing"], r["field"]))
                if rv:
                    out["review_verdict"], out["review_note"] = rv["verdict"], rv["note"]
                    out["final"] = rv["verdict"]
                else:
                    out["final"] = "needs_review"
        rows.append(out)
    with (ROOT / "evidence" / "attribution_audit.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["final"]] = counts.get(r["final"], 0) + 1
    auto: dict[str, int] = {}
    for r in rows:
        auto[r["automatic"]] = auto.get(r["automatic"], 0) + 1
    print(f"attribution_audit.csv: {len(rows)} values; automatic {auto}; final {counts}")


if __name__ == "__main__":
    main()
