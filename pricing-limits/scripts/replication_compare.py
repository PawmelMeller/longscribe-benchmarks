"""Compare the blind replications with the published results (added in 1.4.0, round 2 in 1.4.1).

Each round was written by a separate AI agent (Claude, a fresh session) from METHODOLOGY.md, data/plans.csv
and data/scenarios.csv only, without the model code or any result:

- round 1 (replication/): from METHODOLOGY 1.3.0;
- round 2 (replication/round2/): from METHODOLOGY 1.4.0, after the round-1 gaps were written down.

Each round's code, output and list of documentation gaps are in its folder. These are technical replications
by AI agents, not independent human or peer reviews.

Outputs: results/replication_comparison.csv (one row per plan x workload that differs, with the documentation
gap that explains it) and results/replication_summary.csv (one row per round and measure).
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ROUNDS = {
    "1": dict(folder=ROOT / "replication", methodology="1.3.0"),
    "2": dict(folder=ROOT / "replication" / "round2", methodology="1.4.0"),
}

# Every class of disagreement and the documentation gap behind it (the round's replication_notes.md).
EXPLAINED = {
    ("1", "LongScribe", "estimate_open_limits", "estimate"):
        "G1: METHODOLOGY 1.3.0 step 5 still said LongScribe's per-file duration counts as published "
        "(1.1.0 rule); the 1.2.0 correction treats it as unpublished. Text fixed in 1.4.0; results unchanged.",
}


def key(r: dict) -> tuple:
    return r["scenario"], r["provider"], r["plan"], r["billing"]


def gaps(notes: list[str]) -> int:
    """Points the methodology left open: round 1 heads each '## G<n>'; round 2 numbers them under
    '## Remaining interpretation'."""
    headed = sum(1 for line in notes if line.startswith("## G"))
    if "## Remaining interpretation" not in notes:
        return headed
    section = notes[notes.index("## Remaining interpretation") + 1:]
    section = section[:next((i for i, line in enumerate(section) if line.startswith("## ")), len(section))]
    return headed + sum(1 for line in section if re.match(r"\d+\. ", line))


def compare(rnd: str, published: dict) -> tuple[list[dict], list[dict]]:
    folder = ROUNDS[rnd]["folder"]
    replica = {key(r): r for r in csv.DictReader((folder / "replication_results.csv").open(encoding="utf-8"))}
    assert set(published) == set(replica), f"round {rnd}: row sets differ"
    diffs, status_same, cost_compared, cost_same = [], 0, 0, 0
    for k, a in published.items():
        b = replica[k]
        row = dict(round=rnd, scenario=k[0], provider=k[1], plan=k[2], billing=k[3], published_status=a["status"],
                   replication_status=b["status"], published_usd=a["modeled_monthly_usd"],
                   replication_usd=b["modeled_monthly_usd"])
        if a["status"] != b["status"]:
            diffs.append(dict(row, explanation=EXPLAINED.get((rnd, a["provider"], a["status"], b["status"]),
                                                            "UNEXPLAINED")))
        else:
            status_same += 1
        if a["modeled_monthly_usd"] and b["modeled_monthly_usd"]:
            cost_compared += 1
            if Decimal(a["modeled_monthly_usd"]) == Decimal(b["modeled_monthly_usd"]):
                cost_same += 1
            else:
                diffs.append(dict(row, explanation="UNEXPLAINED cost difference"))
    notes = (folder / "replication_notes.md").read_text(encoding="utf-8").splitlines()
    summary = [
        ("methodology version given", ROUNDS[rnd]["methodology"]),
        ("plan x workload results", len(published)),
        ("same status", status_same),
        ("different status", len(published) - status_same),
        ("costs compared (both numeric)", cost_compared),
        ("identical cost to the cent", cost_same),
        ("unexplained differences", sum(d["explanation"].startswith("UNEXPLAINED") for d in diffs)),
        ("documentation gaps reported", gaps(notes)),
    ]
    return diffs, [dict(round=rnd, measure=m, value=v) for m, v in summary]


def main() -> None:
    published = {key(r): r for r in csv.DictReader((ROOT / "results" / "scenario_results.csv").open(encoding="utf-8"))}
    diffs, summary = [], []
    for rnd in ROUNDS:
        d, s = compare(rnd, published)
        diffs += d
        summary += s
    fields = ["round", "scenario", "provider", "plan", "billing", "published_status", "replication_status",
              "published_usd", "replication_usd", "explanation"]
    with (ROOT / "results" / "replication_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(diffs)
    with (ROOT / "results" / "replication_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["round", "measure", "value"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    for rnd in ROUNDS:
        print(rnd, {s["measure"]: s["value"] for s in summary if s["round"] == rnd},
              Counter(d["explanation"][:3] for d in diffs if d["round"] == rnd))


if __name__ == "__main__":
    main()
