#!/usr/bin/env python3
"""Build the frozen final results table (results/final_results.csv and .json).

Single source for the report: every WER, deletion share and ranking flag shown on
the page must come from these files. Inputs are the per-run scores already in
results/completeness_all.csv; this script only adds labels, it does not rescore.

Rules (PROTOCOL.md, DEVIATIONS.md D-011, D-018, D-019, D-020, D-021):
- incomplete: more than 20% of reference words deleted (D-019); excluded from the
  ranking of complete results but kept in the tables.
- not eligible for the free-plan ranking: LongScribe runs on the administrator
  account (publisher result, D-011), the ElevenLabs public demo, post-fix and
  post-hoc runs (D-018, D-020).
- existing (not fresh) accounts are ranked but labeled.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "completeness_all.csv"
OUT_CSV = ROOT / "results" / "final_results.csv"
OUT_JSON = ROOT / "results" / "final_results.json"

EXISTING_ACCOUNT = ("turboscribe", "clipchamp")
NOT_ELIGIBLE = {
    "longscribe-admin": "publisher result, administrator account (D-011)",
    "elevenlabs-demo": "public demo, not a free plan",
}


def product_id(product: str) -> str:
    base = product.split("/")[0]
    for key in ("longscribe-admin", "elevenlabs-demo", "fasterwhisper", "whispercpp",
                "whisperweb", "buzz-controlled", "buzz-primary", "buzz", "clipchamp",
                "riverside", "turboscribe"):
        if base.startswith(key):
            return key
    return base


def label(row: dict) -> dict:
    prod = row["product"]
    pid = product_id(prod)
    reasons = []
    for key, why in NOT_ELIGIBLE.items():
        if pid.startswith(key):
            reasons.append(why)
    if "postfix" in prod:
        reasons.append("run after a product fix (D-018)")
    if row["test"] == "C-30m01s":
        reasons.append("limit-behaviour test; same speech as the 29:59 file")
    incomplete = row["incomplete"] == "yes"
    out = {
        "test": row["test"],
        "product": prod,
        "product_id": pid,
        "ref_words": int(row["ref_words"]),
        "S": int(row["S"]), "D": int(row["D"]), "I": int(row["I"]),
        "wer_pct": float(row["wer_pct"]),
        "deletion_rate": float(row["deletion_rate"]),
        "completeness": "incomplete" if incomplete else "complete",
        "existing_account": pid in EXISTING_ACCOUNT,
        "eligible_for_free_ranking": not reasons,
        "ranked_in_complete_results": (not reasons) and not incomplete,
        "exclusion_reasons": reasons + (["incomplete (>20% reference words deleted, D-019)"] if incomplete else []),
    }
    return out


def main() -> int:
    rows = [label(r) for r in csv.DictReader(SRC.open(encoding="utf-8"))]
    # rank within each test among ranked rows, by WER
    for test in sorted({r["test"] for r in rows}):
        ranked = sorted((r for r in rows if r["test"] == test and r["ranked_in_complete_results"]),
                        key=lambda r: r["wer_pct"])
        for i, r in enumerate(ranked, 1):
            r["rank"] = i
    for r in rows:
        r.setdefault("rank", None)
    rows.sort(key=lambda r: (r["test"], r["rank"] is None, r["rank"] or 0, r["wer_pct"]))
    fields = list(rows[0].keys())
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({**r, "exclusion_reasons": "; ".join(r["exclusion_reasons"])})
    OUT_JSON.write_text(json.dumps({"source": "results/completeness_all.csv",
                                    "frozen": True, "rows": rows}, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} rows -> {OUT_CSV.name}, {OUT_JSON.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
