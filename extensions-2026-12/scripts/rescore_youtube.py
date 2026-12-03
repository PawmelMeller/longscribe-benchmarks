#!/usr/bin/env python3
"""YouTube Transcription Tools Benchmark: matrix rebuild and re-scoring (PROTOCOL_EXTENSIONS_2026-12.md section 4.1).

Outputs:
  youtube_matrix_2026-12.csv     one row per run record (product x video x attempt), outcome and provenance class
  youtube_rescore_2026-12.json   scored caption-free runs (N1/N2/N3, S/D/I), common-set comparisons with
                                 speaker-cluster bootstrap, coverage counts
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wer_tools as wt  # noqa: E402

DRAWS = 10_000
SEED = 20261203
MIN_CLUSTERS = 5  # clarification C-2: fewer independent units give degenerate bootstrap intervals
COMPLETE_MAX_DELETION_SHARE = 0.20  # protocol v1.0.0 completeness rule
COMPLETE_MIN_TIME_COVERAGE = 0.90

FAMILY = {"B": "caption_extractor", "A": "url_asr_or_hybrid", "C": "local_or_file_asr"}
HYBRID = {"longscribe", "youtubetranscript-dev", "getyoutubetranscript", "tubetranscript-io", "notegpt", "recall",
          "maestra"}  # caption track when present, audio otherwise (vendor descriptions in vendor_claims.csv)


def caption_empty(state) -> bool | None:
    if not isinstance(state, dict):
        return None
    return not state.get("manual") and not state.get("auto")


def provenance(run: dict, video_state: str) -> str:
    """Audio provenance class for a run on a video (section 4.1)."""
    before, after = caption_empty(run.get("caption_state_before")), caption_empty(run.get("caption_state_after"))
    if video_state != "none":
        return "captions_available"
    if before is None or after is None:
        return "source_unknown"
    if before and after and run.get("caption_state_stable", True):
        return "audio_no_caption_track"
    return "ambiguous_source"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True, help="benchmarks/transcription/youtube-tools")
    ap.add_argument("--refs", type=Path, required=True, help="folder with ytb26-*.ref.txt")
    ap.add_argument("--outdir", type=Path, required=True)
    a = ap.parse_args()
    root = a.root
    sys.path.insert(0, str(root / "scripts"))
    from transcription_metrics import normalize_text as asr_text_v1  # noqa: E402

    def n0(text, lang="en"):
        # Historical youtube-tools normalizer: Whisper English for en, asr-text-v1 otherwise.
        return wt.n1(text, "en") if lang == "en" else " ".join(asr_text_v1(text).split())
    videos = {v["video_id"]: v for v in json.loads((root / "dataset_manifest.json").read_text(encoding="utf-8"))["videos"]}
    tools = {r["product_key"]: r for r in csv.DictReader((root / "tools_manifest.csv").open(encoding="utf-8"))}

    # Speaker clusters over videos: LibriSpeech speaker = chapter prefix; FLEURS videos have no IDs (own cluster).
    spk = {vid: {c.split("-")[0] for c in (v.get("source", {}).get("chapters") or [])} for vid, v in videos.items()}
    parent = {vid: vid for vid in videos}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for x, y in combinations(videos, 2):
        if spk[x] & spk[y]:
            parent[find(x)] = find(y)
    cluster_of = {vid: find(vid) for vid in videos}

    matrix, scored = [], []
    for run_json in sorted(root.glob("runs/*/*/run.json")):
        run = json.loads(run_json.read_text(encoding="utf-8"))
        pk, vid = run.get("product_key"), run.get("video_id")
        cat = (tools.get(pk, {}).get("category_claimed") or "?")[:1]
        family = "hybrid_caption_then_asr" if pk in HYBRID else FAMILY.get(cat, "unknown")
        v = videos.get(vid)
        prov = provenance(run, v["caption_state"]) if v else "functional_only_no_reference"
        row = {"product_key": pk, "video_id": vid, "attempt_dir": run_json.parent.name,
               "is_retry": "retry" in run_json.parent.name, "family": family, "account": run.get("account"),
               "outcome": run.get("outcome"), "video_caption_state": v["caption_state"] if v else "public_video",
               "video_purpose": v["purpose"] if v else "functional", "provenance": prov,
               "timing_comparable": run.get("timing_comparable"), "processing_seconds": run.get("processing_seconds")}
        name = run.get("hypothesis_file") or run.get("raw_file")
        hyp_path = run_json.parent / name if name else None
        row["has_text"] = bool(hyp_path and hyp_path.is_file())
        matrix.append(row)
        if not (v and row["has_text"]):
            continue
        lang = v["language"]
        ref_raw = (a.refs / f"{vid}.ref.txt").read_text(encoding="utf-8")
        raw = hyp_path.read_text(encoding="utf-8-sig")
        text = wt.export_text(raw, hyp_path.suffix)
        cues = wt.parse_cues(raw) if hyp_path.suffix.lower() in {".srt", ".vtt"} else []
        time_cov = (cues[-1][0] / v["duration_s"]) if cues else None
        res = {"product_key": pk, "video_id": vid, "attempt_dir": row["attempt_dir"], "outcome": row["outcome"],
               "provenance": prov, "family": family, "account": row["account"], "time_coverage": time_cov}
        for nm, f in {"N0": n0, **wt.NORMALIZERS}.items():
            ref_w = f(ref_raw, lang).split()
            hyp = f(text, lang)
            _, tot, _ = wt.attributed([ref_w], hyp)
            s = wt.summary(tot, len(hyp.split()))
            if nm == "N1":
                rep6 = wt.repeated_novel_ngrams(hyp.split(), ref_w)
                s["longest_insert_run"] = tot["longest_insert_run"]
                s["repeated_novel_6grams"] = rep6
                s["repetition_flag"] = wt.repetition_flags(tot["longest_insert_run"], rep6)
            res[nm] = s
        res["complete"] = res["N1"]["deletion_share"] <= COMPLETE_MAX_DELETION_SHARE and (
            time_cov is None or time_cov >= COMPLETE_MIN_TIME_COVERAGE)
        scored.append(res)

    a.outdir.mkdir(parents=True, exist_ok=True)
    with (a.outdir / "youtube_matrix_2026-12.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(matrix[0]))
        w.writeheader()
        w.writerows(matrix)

    # Comparisons: first attempts (retries replace a technical failure only), caption-free, audio provenance,
    # complete, free/none accounts, on identical video sets.
    eligible = defaultdict(dict)
    for r in scored:
        if (r["provenance"] == "audio_no_caption_track" and r["complete"] and r["account"] in {"free", "none"}
                and videos[r["video_id"]]["purpose"] == "ranked"):
            eligible[r["product_key"]][r["video_id"]] = r
    sets = {
        "core3_c01_c03": ["ytb26-c01", "ytb26-c02", "ytb26-c03"],
        "six_c01_c04_c08_c09": ["ytb26-c01", "ytb26-c02", "ytb26-c03", "ytb26-c04", "ytb26-c08", "ytb26-c09"],
    }
    comparisons = {}
    for name, vids in sets.items():
        prods = sorted(p for p, by in eligible.items() if all(vd in by for vd in vids))
        local = {vd: vd for vd in vids}

        def lfind(x):
            while local[x] != x:
                x = local[x]
            return x
        for x, y in combinations(vids, 2):
            if spk[x] & spk[y]:
                local[lfind(x)] = lfind(y)
        set_cluster = {vd: lfind(vd) for vd in vids}
        clusters = sorted(set(set_cluster.values()))
        rng = np.random.default_rng(SEED)
        idx = rng.integers(0, len(clusters), size=(DRAWS, len(clusters)))
        draws, per = {}, {}
        for p in prods:
            e = np.zeros(len(clusters))
            n = np.zeros(len(clusters))
            for vd in vids:
                k = clusters.index(set_cluster[vd])
                x = eligible[p][vd]["N1"]
                e[k] += x["errors"]
                n[k] += x["N"]
            dr = wt.boot_wer(e, n, idx)
            draws[p] = dr
            tot = {nm: sum(eligible[p][vd][nm]["errors"] for vd in vids) / sum(eligible[p][vd][nm]["N"] for vd in vids)
                   for nm in ("N0", *wt.NORMALIZERS)}
            per[p] = {"micro_wer_N0": tot["N0"], "micro_wer_N1": tot["N1"], "micro_wer_N2": tot["N2"], "micro_wer_N3": tot["N3"],
                      "errors": int(e.sum()), "N": int(n.sum()),
                      "S": sum(eligible[p][vd]["N1"]["S"] for vd in vids),
                      "D": sum(eligible[p][vd]["N1"]["D"] for vd in vids),
                      "I": sum(eligible[p][vd]["N1"]["I"] for vd in vids),
                      "macro_wer_N1": float(np.mean([eligible[p][vd]["N1"]["wer"] for vd in vids])),
                      "ci95_cluster": wt.pct_interval(dr)}
        m = len(list(combinations(prods, 2)))
        pairs = []
        for x, y in combinations(prods, 2):
            d = draws[x] - draws[y]
            ci = wt.pct_interval(d)
            cib = wt.pct_interval(d, 1 - 0.05 / m) if m else ci
            same_sign = len({np.sign(per[x][k] - per[y][k]) for k in ("micro_wer_N1", "micro_wer_N2", "micro_wer_N3")}) == 1
            interpretable = len(clusters) >= MIN_CLUSTERS
            pairs.append({"a": x, "b": y, "diff_N1": per[x]["micro_wer_N1"] - per[y]["micro_wer_N1"],
                          "ci95_cluster": ci, "ci_bonferroni": cib, "interval_interpretable": interpretable,
                          "distinguishable_rule_1_6": bool(interpretable and not (ci[0] <= 0 <= ci[1])
                                                           and not (cib[0] <= 0 <= cib[1]) and same_sign)})
        comparisons[name] = {"videos": vids, "independent_clusters": len(clusters), "products": per,
                             "pairs": pairs, "bonferroni_pairs": m}

    outcome_counts = Counter((r["product_key"], r["outcome"]) for r in matrix)
    prov_counts = Counter(r["provenance"] for r in matrix)
    out = {"benchmark": "youtube-transcription-tools-benchmark-2026", "analysis": "extension_2026_12",
           "bootstrap": {"draws": DRAWS, "seed": SEED, "unit": "speaker-linked video clusters"},
           "video_clusters": {vd: cluster_of[vd] for vd in sorted(videos)},
           "run_records": len(matrix), "scored_runs": len(scored),
           "provenance_counts": dict(prov_counts),
           "outcome_counts": {f"{p}|{o}": c for (p, o), c in sorted(outcome_counts.items())},
           "comparisons": comparisons, "scored": scored}
    (a.outdir / "youtube_rescore_2026-12.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8",
                                                           newline="\n")
    print(len(matrix), "records;", len(scored), "scored;", dict(prov_counts))
    for name, c in comparisons.items():
        print(name, c["independent_clusters"], "clusters")
        for p, v in c["products"].items():
            print(f"  {p:22s} N0={v['micro_wer_N0']:.4f} N1={v['micro_wer_N1']:.4f} N2={v['micro_wer_N2']:.4f} N3={v['micro_wer_N3']:.4f} "
                  f"err={v['errors']} N={v['N']} CI={v['ci95_cluster'][0]:.4f}-{v['ci95_cluster'][1]:.4f}")
        print("  distinguishable:", [(q["a"], q["b"]) for q in c["pairs"] if q["distinguishable_rule_1_6"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
