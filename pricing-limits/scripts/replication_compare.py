"""Compare the blind replication (replication/) with the published results (added in 1.4.0).

The replication was written by a separate AI agent (Claude, a fresh session) from METHODOLOGY.md
1.3.0, data/plans.csv and data/scenarios.csv only, without the model code or any result. Its code,
output and its list of documentation gaps are in replication/. This is a technical replication by
an AI agent, not an independent human or peer review.

Outputs: results/replication_comparison.csv (one row per plan x workload that differs, with the
documentation gap that explains it) and results/replication_summary.csv.
"""
from __future__ import annotations

import csv
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Every class of disagreement and the documentation gap behind it (replication/replication_notes.md).
EXPLAINED = {
    ("LongScribe", "estimate_open_limits", "estimate"):
        "G1: METHODOLOGY 1.3.0 step 5 still said LongScribe's per-file duration counts as published "
        "(1.1.0 rule); the 1.2.0 correction treats it as unpublished. Text fixed in 1.4.0; results unchanged.",
}


def key(r: dict) -> tuple:
    return r["scenario"], r["provider"], r["plan"], r["billing"]


def main() -> None:
    published = {key(r): r for r in csv.DictReader((ROOT / "results" / "scenario_results.csv").open(encoding="utf-8"))}
    replica = {key(r): r for r in csv.DictReader((ROOT / "replication" / "replication_results.csv").open(encoding="utf-8"))}
    assert set(published) == set(replica), "row sets differ"
    diffs, status_same, cost_compared, cost_same = [], 0, 0, 0
    for k, a in published.items():
        b = replica[k]
        if a["status"] != b["status"]:
            cls = (a["provider"], a["status"], b["status"])
            diffs.append(dict(scenario=k[0], provider=k[1], plan=k[2], billing=k[3], published_status=a["status"],
                              replication_status=b["status"], published_usd=a["modeled_monthly_usd"],
                              replication_usd=b["modeled_monthly_usd"], explanation=EXPLAINED.get(cls, "UNEXPLAINED")))
        else:
            status_same += 1
        if a["modeled_monthly_usd"] and b["modeled_monthly_usd"]:
            cost_compared += 1
            if Decimal(a["modeled_monthly_usd"]) == Decimal(b["modeled_monthly_usd"]):
                cost_same += 1
            else:
                diffs.append(dict(scenario=k[0], provider=k[1], plan=k[2], billing=k[3], published_status=a["status"],
                                  replication_status=b["status"], published_usd=a["modeled_monthly_usd"],
                                  replication_usd=b["modeled_monthly_usd"], explanation="UNEXPLAINED cost difference"))
    fields = ["scenario", "provider", "plan", "billing", "published_status", "replication_status",
              "published_usd", "replication_usd", "explanation"]
    with (ROOT / "results" / "replication_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(diffs)
    unexplained = sum(d["explanation"].startswith("UNEXPLAINED") for d in diffs)
    summary = [
        dict(measure="plan x workload results", value=len(published)),
        dict(measure="same status", value=status_same),
        dict(measure="different status", value=len(published) - status_same),
        dict(measure="costs compared (both numeric)", value=cost_compared),
        dict(measure="identical cost to the cent", value=cost_same),
        dict(measure="unexplained differences", value=unexplained),
        dict(measure="documentation gaps reported", value=sum(1 for line in
             (ROOT / "replication" / "replication_notes.md").read_text(encoding="utf-8").splitlines()
             if line.startswith("## G"))),
    ]
    with (ROOT / "results" / "replication_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["measure", "value"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)
    print({s["measure"]: s["value"] for s in summary}, Counter(d["explanation"][:3] for d in diffs))


if __name__ == "__main__":
    main()
