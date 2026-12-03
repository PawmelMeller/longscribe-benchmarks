#!/usr/bin/env python3
"""Robustness check of every paired comparison: paired sign-flip permutation test on cluster-level error differences.

Added after the 2026-12 re-analysis as a review of the percentile cluster bootstrap, which is known to be too narrow
when the number of independent units is small. Both products in a pair are scored against the same references, so
the WER difference is sum_c (e_a,c - e_b,c) / N. Under H0 (no systematic difference) the sign of each cluster's
difference is exchangeable. Exact enumeration up to 20 clusters, otherwise 200,000 Monte Carlo sign vectors.

A pair "survives" when its two-sided p-value is below 0.05 / m (Bonferroni over the m pairs of its comparison set)
AND it was already distinguishable under rule 1.6. Survival is a robustness label, not a new decision rule; the
smallest attainable p-value with k clusters is 2 / 2**k, which is reported so readers can see when no result could
have survived.

Usage: python permutation_check.py RESULTS_DIR OUT.json
"""
from __future__ import annotations

import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

SEED = 20261204
MC = 200_000


def perm_p(d: np.ndarray) -> float:
    k = len(d)
    obs = abs(d.sum())
    if k <= 20:
        signs = np.array(list(itertools.product((1, -1), repeat=k)), dtype=np.int8)
    else:
        rng = np.random.default_rng(SEED)
        signs = rng.choice(np.array([1, -1], dtype=np.int8), size=(MC, k))
    stats = np.abs(signs @ d)
    return float(np.mean(stats >= obs - 1e-9))


def check(set_name: str, units: dict[str, np.ndarray], pairs: list[dict]) -> list[dict]:
    m = len(pairs)
    out = []
    for q in pairs:
        d = units[q["a"]] - units[q["b"]]
        k = len(d)
        p = perm_p(d)
        out.append({"set": set_name, "a": q["a"], "b": q["b"], "clusters": k, "p_perm": p,
                    "min_attainable_p": 2 / 2 ** k, "bonferroni_alpha": 0.05 / m,
                    "distinguishable_rule_1_6": q["distinguishable_rule_1_6"],
                    "survives_permutation": bool(q["distinguishable_rule_1_6"] and p < 0.05 / m)})
    return out


def public30(res: Path) -> list[dict]:
    d = json.loads((res / "public30_reanalysis_2026-12.json").read_text(encoding="utf-8"))
    cl = json.loads((res.parent / "public30_speaker_clusters.json").read_text(encoding="utf-8"))
    cid = {c: i for i, comp in enumerate(cl["clusters"]) for c in comp}
    units = {}
    for r in d["results"]:
        n = (r.get("normalizations") or {}).get("N1")
        if not n:
            continue
        e = np.zeros(len(cl["clusters"]))
        for c in n["per_clip"]:
            e[cid[c["clip_id"]]] += c["S"] + c["D"] + c["I"]
        assert e.sum() == n["errors"], r["run"]
        units[r["run"]] = e
    return check("public30 first runs", units, d["paired_differences"])


def free_tools(res: Path) -> list[dict]:
    d = json.loads((res / "free_tools_rescore_2026-12.json").read_text(encoding="utf-8"))
    out = []
    groups = defaultdict(list)
    for q in d["paired_differences"]:
        groups[(q["test"], q["lang"])].append(q)
    for (test, lang), pairs in groups.items():
        units = {}
        for r in d["rows"]:
            if r["test"] != test or r.get("lang") != lang or not r.get("scores"):
                continue
            parts = r["run"].split("/")
            key = f"{parts[1]}/{parts[2]}" if test == "A" else parts[1]
            units[key] = np.array(r["scores"]["N1"]["unit_errors"], dtype=float)
        out += check(f"free-tools Test {test} {lang}", units, pairs)
    return out


def youtube(res: Path) -> list[dict]:
    d = json.loads((res / "youtube_rescore_2026-12.json").read_text(encoding="utf-8"))
    out = []
    for name, c in d["comparisons"].items():
        units = {}
        for p, v in c["products"].items():
            rows = {s["video_id"]: s for s in d["scored"] if s["product_key"] == p and s["video_id"] in c["videos"]
                    and s.get("complete") and s["provenance"] != "ambiguous_source"}
            e = np.array([rows[vid]["N1"]["errors"] for vid in c["videos"]], dtype=float)
            assert e.sum() == v["errors"], (name, p, e.sum(), v["errors"])
            units[p] = e
        # videos inside one comparison set are independent clusters (clarification C-2) when their count matches
        assert c["independent_clusters"] == len(c["videos"]), name
        out += check(f"youtube {name}", units, c["pairs"])
    return out


def main(argv: list[str]) -> int:
    res, out_path = Path(argv[1]), Path(argv[2])
    rows = public30(res) + free_tools(res) + youtube(res)
    out_path.write_text(json.dumps({"method": __doc__.split("\n\n")[1], "seed": SEED, "monte_carlo": MC,
                                    "pairs": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
    by = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        b = by[r["set"]]
        b[0] += 1
        b[1] += r["distinguishable_rule_1_6"]
        b[2] += r["survives_permutation"]
    for s, (n, dist, surv) in by.items():
        k = next(r["clusters"] for r in rows if r["set"] == s)
        print(f"{s:28s} pairs={n:2d} rule1.6={dist:2d} survive={surv:2d} clusters={k} "
              f"min_p={2 / 2 ** k:.2g} alpha={0.05 / n:.2g}")
    for r in rows:
        if r["distinguishable_rule_1_6"] and not r["survives_permutation"]:
            print("  not robust:", r["set"], r["a"], "vs", r["b"], f"p={r['p_perm']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
