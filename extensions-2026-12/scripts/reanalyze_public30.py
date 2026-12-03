#!/usr/bin/env python3
"""public30 re-analysis under PROTOCOL_EXTENSIONS_2026-12.md section 2.

Inputs (all paths explicit, no dependency on the LongScribe application repository):
  --manifest  dataset_manifest.public30.json
  --refs      directory holding the 30 reference .txt files named as in the manifest
  --runs      directory with <run>/run.json and the export named in run.json
  --clusters  public30_speaker_clusters.json (frozen cluster list)
Output: JSON with per-run results, paired differences and sensitivity analyses.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wer_tools as wt  # noqa: E402

DRAWS = 10_000
SEED = 20261203
CLIP_DRAWS = 2_000
CLIP_SEED = 20261128

# Section 2.4: first-run complete configurations compared pairwise. Access class per configuration.
FIRST_RUNS = {
    "descript": "free", "longscribe-standard": "admin_diagnostic", "longscribe-accurate": "admin_diagnostic",
    "longscribe-high-accuracy": "admin_diagnostic", "rev": "free", "sonix": "existing_trial",
    "turboscribe": "free",
}
OTHER_CLASS = {
    "longscribe-high-accuracy-rerun-after-fix": "admin_diagnostic",
    "longscribe-high-accuracy-repeat-1": "admin_diagnostic", "longscribe-high-accuracy-repeat-2": "admin_diagnostic",
    "longscribe-high-accuracy-repeat-3": "admin_diagnostic", "longscribe-high-accuracy-repeat-4": "admin_diagnostic",
    "otter-pro-trial-new-account": "existing_trial",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--refs", type=Path, required=True)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--clusters", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    man = json.loads(a.manifest.read_text(encoding="utf-8"))
    clips = man["clips"]
    raw_refs = []
    for c in clips:
        p = a.refs / Path(c["reference_file"]).name
        if sha(p) != c["reference_sha256"]:
            raise SystemExit(f"reference hash mismatch: {p.name}")
        raw_refs.append(p.read_text(encoding="utf-8").strip())

    cl = json.loads(a.clusters.read_text(encoding="utf-8"))
    cid_of = {}
    for i, comp in enumerate(cl["clusters"]):
        for clip_id in comp:
            cid_of[clip_id] = i
    cluster_of_clip = [cid_of[c["clip_id"]] for c in clips]
    groups = [c["group"] for c in clips]
    clusters = sorted(set(cluster_of_clip))
    stratum = []
    for k in clusters:
        g = {groups[i] for i, c in enumerate(cluster_of_clip) if c == k}
        assert len(g) == 1, "cluster spans corpus groups"
        stratum.append(sorted(set(groups)).index(g.pop()))

    idx_c, _ = wt.cluster_draws(cluster_of_clip, DRAWS, SEED)
    idx_s, _ = wt.cluster_draws(cluster_of_clip, DRAWS, SEED, strata=stratum)
    rng = np.random.default_rng(CLIP_SEED)
    idx_clip = rng.integers(0, len(clips), size=(CLIP_DRAWS, len(clips)))

    results, draws = [], {}
    for d in sorted(p for p in a.runs.iterdir() if (p / "run.json").is_file()):
        meta = json.loads((d / "run.json").read_text(encoding="utf-8"))
        r = {"run": d.name, "product": meta.get("product"), "configuration": meta.get("configuration"),
             "outcome": meta["outcome"],
             "access_class": FIRST_RUNS.get(d.name) or OTHER_CLASS.get(d.name) or "free",
             "first_run_comparison_set": d.name in FIRST_RUNS}
        if meta["outcome"] != "completed":
            results.append(r)
            continue
        exp = d / meta["export_file"]
        r["export_sha256"] = sha(exp)
        text = wt.export_text(exp.read_text(encoding="utf-8-sig"), exp.suffix)
        r["normalizations"] = {}
        for name, f in wt.NORMALIZERS.items():
            ref_units = [f(t).split() for t in raw_refs]
            hyp = f(text)
            units, tot, _ = wt.attributed(ref_units, hyp)
            s = wt.summary(tot, len(hyp.split()))
            entry = {**s, "longest_insert_run": tot["longest_insert_run"]}
            if name == "N1":
                rep6 = wt.repeated_novel_ngrams(hyp.split(), [w for u in ref_units for w in u])
                entry["repeated_novel_6grams"] = rep6
                entry["repetition_flag"] = wt.repetition_flags(tot["longest_insert_run"], rep6)
                per = []
                for c, u in zip(clips, units):
                    e = u["S"] + u["D"] + u["I"]
                    per.append({"clip_id": c["clip_id"], "group": c["group"], **u, "wer": e / u["N"]})
                entry["per_clip"] = per
                entry["macro_wer_clips"] = float(np.mean([p["wer"] for p in per]))
                byg = {}
                for g in dict.fromkeys(groups):
                    rows = [p for p in per if p["group"] == g]
                    e = sum(p["S"] + p["D"] + p["I"] for p in rows)
                    n = sum(p["N"] for p in rows)
                    byg[g] = {"wer": e / n, "N": n, "S": sum(p["S"] for p in rows),
                              "D": sum(p["D"] for p in rows), "I": sum(p["I"] for p in rows),
                              "clips": len(rows),
                              "clusters": len({cluster_of_clip[i] for i in range(len(clips)) if groups[i] == g})}
                entry["per_group"] = byg
                entry["macro_wer_groups"] = float(np.mean([v["wer"] for v in byg.values()]))
                e_c, n_c = wt.cluster_totals(units, cluster_of_clip, clusters)
                dc = wt.boot_wer(e_c, n_c, idx_c)
                ds = wt.boot_wer(e_c, n_c, idx_s)
                e_k = np.array([u["S"] + u["D"] + u["I"] for u in units], float)
                n_k = np.array([u["N"] for u in units], float)
                dk = wt.boot_wer(e_k, n_k, idx_clip)
                entry["ci95_cluster"] = wt.pct_interval(dc)
                entry["ci95_cluster_stratified"] = wt.pct_interval(ds)
                entry["ci95_clip_aligned"] = wt.pct_interval(dk)
                draws[d.name] = {"cluster": dc, "strat": ds, "clip": dk}
                # Promo-stripped figure (secondary), N1 only.
                pats = meta.get("promo_strip_regexes")
                if pats:
                    stripped = text
                    for pat in pats:
                        stripped = re.sub(pat, " ", stripped, flags=re.I)
                    _, tot2, _ = wt.attributed(ref_units, f(stripped))
                    entry["without_promo"] = wt.summary(tot2, len(f(stripped).split()))
            r["normalizations"][name] = entry
        results.append(r)

    comp = [k for k in FIRST_RUNS if k in draws]
    m = len(list(combinations(comp, 2)))
    bonf = 1 - 0.05 / m if m else 0.95
    pairs = []
    for x, y in combinations(comp, 2):
        out = {"a": x, "b": y}
        rx = next(r for r in results if r["run"] == x)["normalizations"]
        ry = next(r for r in results if r["run"] == y)["normalizations"]
        out["wer_diff_point"] = rx["N1"]["wer"] - ry["N1"]["wer"]
        for key in ("cluster", "strat", "clip"):
            diff = draws[x][key] - draws[y][key]
            out[f"ci95_{key}"] = wt.pct_interval(diff)
        out["ci_bonferroni_cluster"] = wt.pct_interval(draws[x]["cluster"] - draws[y]["cluster"], bonf)
        out["point_diff_N2"] = rx["N2"]["wer"] - ry["N2"]["wer"]
        out["point_diff_N3"] = rx["N3"]["wer"] - ry["N3"]["wer"]
        excl = [not (lo <= 0 <= hi) for lo, hi in
                (out["ci95_cluster"], out["ci95_strat"], out["ci95_clip"], out["ci_bonferroni_cluster"])]
        same_sign = (np.sign(out["wer_diff_point"]) == np.sign(out["point_diff_N2"]) ==
                     np.sign(out["point_diff_N3"]))
        out["distinguishable_rule_1_6"] = bool(all(excl) and same_sign)
        out["excludes_zero_primary_only"] = excl[0]
        pairs.append(out)

    res = {
        "benchmark": "public30", "analysis": "extension_2026_12 (post-hoc relative to protocol v3.1)",
        "protocol": "PROTOCOL_EXTENSIONS_2026-12.md section 2",
        "manifest_sha256": sha(a.manifest), "clusters_sha256": sha(a.clusters),
        "units": {"clips": len(clips), "clusters": len(clusters), "corpus_groups": len(set(groups)),
                  "upload_files": 1, "run_directories": len(results)},
        "bootstrap": {"cluster_draws": DRAWS, "cluster_seed": SEED, "clip_draws": CLIP_DRAWS,
                      "clip_seed": CLIP_SEED, "statistic": "ratio of summed errors to summed reference words",
                      "interval": "percentile"},
        "bonferroni_level": bonf, "comparison_pairs": m,
        "libraries": {"jiwer": "3.1.0", "whisper-normalizer": "0.1.12", "numpy": np.__version__},
        "results": results, "paired_differences": pairs,
    }
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in results:
        n = r.get("normalizations", {})
        if n:
            x = n["N1"]
            print(f"{r['run']:42s} N1={x['wer']:.4f} N2={n['N2']['wer']:.4f} N3={n['N3']['wer']:.4f} "
                  f"clusterCI={x['ci95_cluster'][0]:.3f}-{x['ci95_cluster'][1]:.3f} "
                  f"D/N={x['deletion_share']:.3f} rep={x['repetition_flag']}")
        else:
            print(f"{r['run']:42s} {r['outcome']}")
    print("distinguishable pairs:", [(p["a"], p["b"]) for p in pairs if p["distinguishable_rule_1_6"]])
    print("primary-only excludes 0:", [(p["a"], p["b"]) for p in pairs if p["excludes_zero_primary_only"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
