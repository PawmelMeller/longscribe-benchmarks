"""Post-hoc sensitivity of public30 paired WER to deleting one attributed cluster.

This uses released per-clip error attribution from the original global alignment.
It does not re-align transcripts, estimate independent uploads, or establish significance.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def leave_one_out(errors_a, errors_b, words):
    if not (len(errors_a) == len(errors_b) == len(words)) or len(words) < 2:
        raise ValueError("equal-length vectors with at least two clusters required")
    if any(n <= 0 for n in words):
        raise ValueError("every cluster must have positive reference words")
    total_n = sum(words)
    diff = sum(errors_a) - sum(errors_b)
    omissions = [(diff - (a - b)) / (total_n - n) for a, b, n in zip(errors_a, errors_b, words)]
    return {"point": diff / total_n, "omissions": omissions, "min": min(omissions), "max": max(omissions)}


def build(data, cluster_data):
    groups = cluster_data["clusters"]
    cid = {clip: i for i, group in enumerate(groups) for clip in group}
    if len(cid) != sum(map(len, groups)):
        raise ValueError("a clip appears in multiple clusters")
    runs = {}
    for run in data["results"]:
        n1 = (run.get("normalizations") or {}).get("N1")
        if not n1:
            continue
        errors, words = [0] * len(groups), [0] * len(groups)
        seen = set()
        for clip in n1["per_clip"]:
            clip_id = clip["clip_id"]
            if clip_id in seen or clip_id not in cid:
                raise ValueError("duplicate or unmatched clip")
            seen.add(clip_id)
            i = cid[clip_id]
            errors[i] += clip["S"] + clip["D"] + clip["I"]
            words[i] += clip["N"]
        if len(seen) != len(cid) or sum(errors) != n1["errors"] or sum(words) != n1["N"]:
            raise ValueError("clip attribution does not reconcile with global totals")
        runs[run["run"]] = (errors, words)
    out = []
    for pair in data["paired_differences"]:
        a, b = pair["a"], pair["b"]
        ea, wa = runs[a]
        eb, wb = runs[b]
        if wa != wb:
            raise ValueError("paired runs have different reference-word denominators")
        value = leave_one_out(ea, eb, wa)
        out.append({"a": a, "b": b, "clusters": len(groups), "reference_words": sum(wa),
                    "point_difference": value["point"], "minimum_difference": value["min"],
                    "maximum_difference": value["max"]})
    return out


def main(argv):
    data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    clusters = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    rows = build(data, clusters)
    with Path(argv[3]).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} paired comparisons; {len(clusters['clusters'])} clusters")


if __name__ == "__main__":
    main(sys.argv)
