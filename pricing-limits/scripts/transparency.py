"""Post-hoc pricing-transparency table: which conditions each provider publishes.

Added in 1.2.0 after the 1.1.0 results were known, so it is supplementary, not part of the
pre-set cost model. Every criterion is applied the same way to every provider, LongScribe
included, and only counts what the vendor's own pages state: facts LongScribe knows from its own
code but does not print on its pricing page count as unpublished. No score or ranking is formed.

Inputs: data/plans.csv, evidence/price_checks.csv, evidence/limit_checks.csv and
evidence/tax_statements.csv (1.3.0). Output: results/pricing_transparency.csv.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRINTED = {"found", "found_in_rendered_page", "derived_upfront_div_12"}


def share(rows: list[dict], test) -> str:
    relevant = [r for r in rows if test(r) is not None]
    if not relevant:
        return "n/a"
    return f"{sum(bool(test(r)) for r in relevant)}/{len(relevant)}"


def size_published(p: dict) -> bool:
    # LongScribe's 2 GiB paid-plan limit is known from its own code, not printed on its pages;
    # the 90 MB Free limit has been printed on /pricing since 2026-12-04.
    if p["provider"] == "LongScribe":
        return p["plan"].startswith("Free")
    return p["max_file_mb"] != ""


def main() -> None:
    with (ROOT / "data" / "plans.csv").open(encoding="utf-8") as handle:
        plans = [r for r in csv.DictReader(handle) if r["billing"] != "unresolved"]
    with (ROOT / "evidence" / "price_checks.csv").open(encoding="utf-8") as handle:
        checks = list(csv.DictReader(handle))
    with (ROOT / "evidence" / "limit_checks.csv").open(encoding="utf-8") as handle:
        limit_checks = list(csv.DictReader(handle))
    with (ROOT / "evidence" / "tax_statements.csv").open(encoding="utf-8") as handle:
        tax = {r["provider"]: r["tax_statement_in_static_html"] for r in csv.DictReader(handle)}
    out = []
    for provider in sorted({p["provider"] for p in plans}, key=str.lower):
        rows = [p for p in plans if p["provider"] == provider]
        prices = [c for c in checks if c["provider"] == provider]
        annual = [c for c in prices if c["billing"] == "annual" and c["field"] == "upfront_usd"]
        paid_with_pool = [p for p in rows if p["billing"] not in {"free", "usage", "trial"}
                          and p["quota_minutes"] not in {"", "0"}]
        out.append(dict(
            provider=provider,
            plan_rows=len(rows),
            prices_in_static_html=share(prices, lambda c: c["result"] in {"found", "derived_upfront_div_12",
                                                                          "derived_12x_printed_monthly_equivalent"}),
            minute_allowance_published=share(rows, lambda p: None if p["quota_period"] == "one_time"
                                             else p["minute_pool"] != "none_published" and p["quota_period"] != "unpublished"),
            per_file_duration_published=share(rows, lambda p: p["max_file_minutes"] != ""),
            per_file_size_published=share(rows, size_published),
            overage_price_published=share(paid_with_pool, lambda p: p["overage_block_minutes"] != ""),
            annual_invoice_printed=share(annual, lambda c: c["result"] in PRINTED),
            # 1.3.0: limits the model uses that a public source confirms (own_code does not count).
            limits_confirmed_publicly=share([c for c in limit_checks if c["provider"] == provider],
                                            lambda c: c["result"] != "own_code"),
            tax_terms_on_page=tax.get(provider, "no_capture"),
        ))
    with (ROOT / "results" / "pricing_transparency.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(out[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    print(f"pricing_transparency.csv: {len(out)} providers")


if __name__ == "__main__":
    main()
