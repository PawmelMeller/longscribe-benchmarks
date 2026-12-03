#!/usr/bin/env python3
"""Free AI Transcription Tools Benchmark: rescoring under PROTOCOL_EXTENSIONS_2026-12.md section 3.1.

Reads the stored exports of tests A, B and C, reproduces the published figures with the historical
normalizer (N0), and adds N1/N2/N3, S/D/I, deletion share, word-count ratio, repetition screen and
bootstrap intervals (Test A/C: sentence units; Test B: public30 speaker clusters).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wer_tools as wt  # noqa: E402

DRAWS = 10_000
SEED = 20261203


def load_n0(free_root: Path):
    sys.path.insert(0, str(free_root / "scripts"))
    import transcription_metrics as tm  # noqa: E402
    return lambda text, lang="en": " ".join(tm.normalize_text(text).split())


def read_run(run_json: Path) -> tuple[dict, Path | None]:
    meta = json.loads(run_json.read_text(encoding="utf-8"))
    art = meta.get("artifacts") or {}
    rel = art.get("raw_transcript_path") or meta.get("export_file")
    path = (run_json.parent / rel) if rel else None
    if path is None or not path.is_file():
        # Older run records name no artifact: fall back to the conventional export names.
        path = next((run_json.parent / n for n in ("export.srt", "export.txt", "transcript.txt")
                     if (run_json.parent / n).is_file()), None)
    return meta, path


def published_wer(run_json: Path, meta: dict):
    w = (meta.get("scoring") or {}).get("wer")
    if w is None and (run_json.parent / "score.json").is_file():
        w = json.loads((run_json.parent / "score.json").read_text(encoding="utf-8")).get("wer")
    return w


def status_of(meta: dict) -> str:
    o = meta.get("outcome")
    return o.get("status") if isinstance(o, dict) else str(o)


def promo_patterns(meta: dict) -> list[str]:
    return meta.get("promo_strip_regexes") or []


def score_units(ref_units_raw: list[str], text: str, lang: str, norms: dict, unit_cluster: list[int],
                idx_cache: dict, promo: list[str]) -> dict:
    out = {}
    for name, f in norms.items():
        ref_units = [f(t, lang).split() for t in ref_units_raw]
        hyp = f(text, lang)
        units, tot, _ = wt.attributed(ref_units, hyp)
        s = wt.summary(tot, len(hyp.split()))
        s["longest_insert_run"] = tot["longest_insert_run"]
        if name == "N1":
            rep6 = wt.repeated_novel_ngrams(hyp.split(), [w for u in ref_units for w in u])
            s["repeated_novel_6grams"] = rep6
            s["repetition_flag"] = wt.repetition_flags(tot["longest_insert_run"], rep6)
            key = (tuple(unit_cluster),)
            if key not in idx_cache:
                idx_cache[key] = wt.cluster_draws(unit_cluster, DRAWS, SEED)
            idx, clusters = idx_cache[key]
            e, n = wt.cluster_totals(units, unit_cluster, clusters)
            s["ci95"] = wt.pct_interval(wt.boot_wer(e, n, idx))
            s["_cluster_e"] = e.tolist()
            s["_cluster_n"] = n.tolist()
            s["bootstrap_units"] = len(clusters)
            s["macro_wer_units"] = float(np.mean([(u["S"] + u["D"] + u["I"]) / u["N"] for u in units if u["N"]]))
            if promo:
                stripped = text
                for p in promo:
                    stripped = re.sub(p, " ", stripped, flags=re.I)
                _, t2, _ = wt.attributed(ref_units, f(stripped, lang))
                s["without_promo"] = wt.summary(t2, len(f(stripped, lang).split()))
        out[name] = {k: (round(v, 6) if isinstance(v, float) else v) for k, v in s.items()}
    return out


# Ranked-eligible free products per test (primary variants as published; local tools are local_free).
PAIR_SETS = {
    ("A", "en"): ["clipchamp/primary", "turboscribe/primary", "fasterwhisper-xxl/controlled", "whisperweb/primary",
                  "buzz/primary", "whispercpp/controlled", "riverside/primary"],
    ("B", "en"): ["clipchamp", "turboscribe", "fasterwhisper-xxl", "buzz-primary", "buzz-controlled", "whisperweb",
                  "whispercpp", "riverside"],
}


def run_key(row: dict) -> str:
    parts = row["run"].split("/")
    return f"{parts[1]}/{parts[2]}" if row["test"] == "A" else parts[1]


def pairs_for(rows: list[dict], cache: dict) -> list[dict]:
    out = []
    for (test, lang), keys in PAIR_SETS.items():
        for language in (["en", "es", "pl"] if test == "A" else [lang]):
            sel = {run_key(r): r for r in rows if r["test"] == test and r.get("lang") == language and r.get("scores")
                   and run_key(r) in keys}
            names = [k for k in keys if k in sel]
            if not names:
                continue
            nclus = len(sel[names[0]]["scores"]["N1"]["_cluster_e"])
            idx, _ = cache[next(k for k in cache if len(set(k[0])) == nclus)]
            draws = {k: wt.boot_wer(np.array(sel[k]["scores"]["N1"]["_cluster_e"]),
                                    np.array(sel[k]["scores"]["N1"]["_cluster_n"]), idx) for k in names}
            m = len(names) * (len(names) - 1) // 2
            for i, x in enumerate(names):
                for y in names[i + 1:]:
                    d = draws[x] - draws[y]
                    ci, cib = wt.pct_interval(d), wt.pct_interval(d, 1 - 0.05 / m)
                    sx, sy = sel[x]["scores"], sel[y]["scores"]
                    signs = {np.sign(sx[nm]["wer"] - sy[nm]["wer"]) for nm in ("N1", "N2", "N3")}
                    out.append({"test": test, "lang": language, "a": x, "b": y,
                                "diff_N1": sx["N1"]["wer"] - sy["N1"]["wer"], "ci95": ci, "ci_bonferroni": cib,
                                "units": nclus,
                                "distinguishable_rule_1_6": bool(nclus >= 5 and not (ci[0] <= 0 <= ci[1])
                                                                 and not (cib[0] <= 0 <= cib[1]) and len(signs) == 1)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--free-root", type=Path, required=True, help="benchmarks/transcription/free-tools")
    ap.add_argument("--public30-root", type=Path, required=True, help="public30 folder with manifest and references")
    ap.add_argument("--clusters", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    root = a.free_root
    n0 = load_n0(root)
    whisper_n0 = wt.n1
    rows = []
    cache: dict = {}

    # Test A
    man_a = json.loads((root / "test_a_manifest.json").read_text(encoding="utf-8"))
    for run_json in sorted(root.glob("runs/*/*/A-*/attempt-*/run.json")):
        meta, exp = read_run(run_json)
        lang = run_json.parts[-3].split("-")[1]
        rel = run_json.relative_to(root).as_posix()
        row = {"test": "A", "lang": lang, "run": rel, "status": status_of(meta)}
        if exp is None:
            rows.append(row)
            continue
        refs = [u["raw_transcription"] for u in man_a["languages"][lang]["utterances"]]
        text = wt.export_text(exp.read_text(encoding="utf-8-sig"), exp.suffix)
        row["export_sha256"] = hashlib.sha256(exp.read_bytes()).hexdigest()
        norms = {"N0": n0, **wt.NORMALIZERS}
        row["scores"] = score_units(refs, text, lang, norms, list(range(len(refs))), cache, promo_patterns(meta))
        row["published_wer"] = published_wer(run_json, meta)
        rows.append(row)

    # Test B (public30 audio)
    p30 = a.public30_root
    man_b = json.loads((p30 / "dataset_manifest.public30.json").read_text(encoding="utf-8"))
    refs_b = [(p30 / c["reference_file"]).read_text(encoding="utf-8").strip() for c in man_b["clips"]]
    cl = json.loads(a.clusters.read_text(encoding="utf-8"))
    cid = {c: i for i, comp in enumerate(cl["clusters"]) for c in comp}
    clus_b = [cid[c["clip_id"]] for c in man_b["clips"]]
    for run_json in sorted(root.glob("runs-testb/*/run.json")):
        meta, exp = read_run(run_json)
        row = {"test": "B", "lang": "en", "run": run_json.relative_to(root).as_posix(), "status": status_of(meta)}
        if exp is None:
            rows.append(row)
            continue
        text = wt.export_text(exp.read_text(encoding="utf-8-sig"), exp.suffix)
        row["export_sha256"] = hashlib.sha256(exp.read_bytes()).hexdigest()
        norms = {"N0": whisper_n0, **wt.NORMALIZERS}
        row["scores"] = score_units(refs_b, text, "en", norms, clus_b, cache, promo_patterns(meta))
        row["published_wer"] = published_wer(run_json, meta)
        rows.append(row)

    # Test C
    man_c = json.loads((root / "test-c" / "test_c_manifest.json").read_text(encoding="utf-8"))
    fmap = {"60m": "testc-60m00s", "29m59s": "testc-29m59s", "30m01s": "testc-30m01s"}
    for run_json in sorted(root.glob("runs-testc/*/*/run.json")) + sorted(root.glob("runs-testc/*/*/*/run.json")):
        meta, exp = read_run(run_json)
        parts = run_json.relative_to(root).parts
        length = parts[2]
        key = next((v for k, v in fmap.items() if length.startswith(k)), None)
        row = {"test": "C", "lang": "en", "length": length, "run": run_json.relative_to(root).as_posix(),
               "status": status_of(meta)}
        if exp is None or key is None:
            rows.append(row)
            continue
        refs = [u["raw_transcription"] for u in man_c["files"][key]["utterances"]]
        text = wt.export_text(exp.read_text(encoding="utf-8-sig"), exp.suffix)
        row["export_sha256"] = hashlib.sha256(exp.read_bytes()).hexdigest()
        norms = {"N0": n0, **wt.NORMALIZERS}
        row["scores"] = score_units(refs, text, "en", norms, list(range(len(refs))), cache, promo_patterns(meta))
        row["published_wer"] = published_wer(run_json, meta)
        rows.append(row)

    pairs = pairs_for(rows, cache)
    for r in rows:
        for v in (r.get("scores") or {}).values():
            # Kept (renamed) so that permutation checks can be rerun from the published JSON.
            if "_cluster_e" in v:
                v["unit_errors"] = [int(x) for x in v.pop("_cluster_e")]
                v["unit_words"] = [int(x) for x in v.pop("_cluster_n")]
    a.out.write_text(json.dumps({"benchmark": "free-ai-transcription-benchmark-2026",
                                 "analysis": "extension_2026_12", "bootstrap": {"draws": DRAWS, "seed": SEED},
                                 "rows": rows, "paired_differences": pairs}, indent=1) + "\n",
                     encoding="utf-8", newline="\n")
    print("distinguishable:", [(q["test"], q["lang"], q["a"], q["b"]) for q in pairs
                               if q["distinguishable_rule_1_6"]])
    for r in rows:
        s = r.get("scores")
        if not s:
            print(f"{r['test']} {r.get('lang')} {r['run'][:60]:60s} {r['status']}")
            continue
        pub = r.get("published_wer")
        print(f"{r['test']} {r.get('lang')} {r['run'][:60]:60s} pub={pub} N0={s['N0']['wer']:.4f} "
              f"N1={s['N1']['wer']:.4f} N2={s['N2']['wer']:.4f} N3={s['N3']['wer']:.4f} "
              f"CI={s['N1']['ci95'][0]:.3f}-{s['N1']['ci95'][1]:.3f} D/N={s['N1']['deletion_share']:.3f} "
              f"rep={s['N1']['repetition_flag']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
