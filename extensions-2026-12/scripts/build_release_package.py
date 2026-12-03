#!/usr/bin/env python3
"""Write the 2026-12 release files (aggregates only, no audio, no transcripts) into the public repository.

Usage: python build_release_package.py --upgrade DIR --public-repo DIR
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def r6(x):
    return round(x, 6) if isinstance(x, float) else x


def public30_rows(d: dict) -> tuple[list[dict], list[dict], list[dict]]:
    runs, groups, pairs = [], [], []
    for r in d["results"]:
        base = {"run": r["run"], "product": r["product"], "configuration": r["configuration"], "outcome": r["outcome"],
                "access_class": r["access_class"], "first_run_comparison_set": r["first_run_comparison_set"]}
        n = r.get("normalizations")
        if not n:
            runs.append(base)
            continue
        x = n["N1"]
        row = {**base, "N": x["N"], "S": x["S"], "D": x["D"], "I": x["I"], "wer_N1": r6(x["wer"]),
               "wer_N2": r6(n["N2"]["wer"]), "wer_N3": r6(n["N3"]["wer"]), "macro_wer_clips": r6(x["macro_wer_clips"]),
               "macro_wer_groups": r6(x["macro_wer_groups"]), "deletion_share": r6(x["deletion_share"]),
               "insertion_share": r6(x["insertion_share"]), "word_count_ratio": r6(x["word_count_ratio"]),
               "ci95_cluster_low": r6(x["ci95_cluster"][0]), "ci95_cluster_high": r6(x["ci95_cluster"][1]),
               "ci95_stratified_low": r6(x["ci95_cluster_stratified"][0]),
               "ci95_stratified_high": r6(x["ci95_cluster_stratified"][1]),
               "ci95_clip_low": r6(x["ci95_clip_aligned"][0]), "ci95_clip_high": r6(x["ci95_clip_aligned"][1]),
               "longest_insert_run": x["longest_insert_run"], "repeated_novel_6grams": x["repeated_novel_6grams"],
               "repetition_flag": x["repetition_flag"],
               "wer_N1_without_promo": r6(x["without_promo"]["wer"]) if "without_promo" in x else ""}
        runs.append(row)
        for g, v in x["per_group"].items():
            groups.append({"run": r["run"], "corpus_group": g, "clips": v["clips"], "clusters": v["clusters"],
                           "N": v["N"], "S": v["S"], "D": v["D"], "I": v["I"], "wer_N1": r6(v["wer"])})
    for p in d["paired_differences"]:
        pairs.append({"a": p["a"], "b": p["b"], "diff_N1": r6(p["wer_diff_point"]),
                      "ci95_cluster_low": r6(p["ci95_cluster"][0]), "ci95_cluster_high": r6(p["ci95_cluster"][1]),
                      "ci95_stratified_low": r6(p["ci95_strat"][0]), "ci95_stratified_high": r6(p["ci95_strat"][1]),
                      "ci95_clip_low": r6(p["ci95_clip"][0]), "ci95_clip_high": r6(p["ci95_clip"][1]),
                      "ci_bonferroni_low": r6(p["ci_bonferroni_cluster"][0]),
                      "ci_bonferroni_high": r6(p["ci_bonferroni_cluster"][1]),
                      "diff_N2": r6(p["point_diff_N2"]), "diff_N3": r6(p["point_diff_N3"]),
                      "distinguishable_rule_1_6": p["distinguishable_rule_1_6"]})
    return runs, groups, pairs


def free_rows(d: dict) -> tuple[list[dict], list[dict]]:
    rows = []
    for r in d["rows"]:
        base = {"test": r["test"], "lang": r.get("lang"), "length": r.get("length", ""), "run": r["run"],
                "status": r["status"]}
        s = r.get("scores")
        if not s:
            rows.append(base)
            continue
        x = s["N1"]
        rows.append({**base, "published_wer": r.get("published_wer"), "wer_N0": r6(s["N0"]["wer"]),
                     "N_N1": x["N"], "S_N1": x["S"], "D_N1": x["D"], "I_N1": x["I"], "wer_N1": r6(x["wer"]),
                     "wer_N2": r6(s["N2"]["wer"]), "wer_N3": r6(s["N3"]["wer"]),
                     "ci95_low_N1": r6(x["ci95"][0]), "ci95_high_N1": r6(x["ci95"][1]),
                     "bootstrap_units": x["bootstrap_units"], "macro_wer_units": r6(x["macro_wer_units"]),
                     "deletion_share": r6(x["deletion_share"]), "word_count_ratio": r6(x["word_count_ratio"]),
                     "longest_insert_run": x["longest_insert_run"], "repeated_novel_6grams": x["repeated_novel_6grams"],
                     "repetition_flag": x["repetition_flag"],
                     "wer_N1_without_promo": r6(x["without_promo"]["wer"]) if "without_promo" in x else ""})
    pairs = [{"test": p["test"], "lang": p["lang"], "a": p["a"], "b": p["b"], "diff_N1": r6(p["diff_N1"]),
              "ci95_low": r6(p["ci95"][0]), "ci95_high": r6(p["ci95"][1]),
              "ci_bonferroni_low": r6(p["ci_bonferroni"][0]), "ci_bonferroni_high": r6(p["ci_bonferroni"][1]),
              "bootstrap_units": p["units"], "distinguishable_rule_1_6": p["distinguishable_rule_1_6"]}
             for p in d["paired_differences"]]
    return rows, pairs


def youtube_rows(d: dict) -> tuple[list[dict], list[dict], list[dict]]:
    scored = []
    for r in d["scored"]:
        x = r["N1"]
        scored.append({"product_key": r["product_key"], "video_id": r["video_id"], "attempt_dir": r["attempt_dir"],
                       "outcome": r["outcome"], "provenance": r["provenance"], "family": r["family"],
                       "account": r["account"], "complete": r["complete"], "time_coverage": r6(r["time_coverage"]),
                       "N_N1": x["N"], "S_N1": x["S"], "D_N1": x["D"], "I_N1": x["I"], "wer_N0": r6(r["N0"]["wer"]),
                       "wer_N1": r6(x["wer"]), "wer_N2": r6(r["N2"]["wer"]), "wer_N3": r6(r["N3"]["wer"]),
                       "deletion_share": r6(x["deletion_share"]), "word_count_ratio": r6(x["word_count_ratio"]),
                       "longest_insert_run": x["longest_insert_run"],
                       "repeated_novel_6grams": x["repeated_novel_6grams"], "repetition_flag": x["repetition_flag"]})
    comp, pairs = [], []
    for name, c in d["comparisons"].items():
        for p, v in c["products"].items():
            comp.append({"set": name, "videos": " ".join(c["videos"]), "independent_clusters": c["independent_clusters"],
                         "product_key": p, "N_N1": v["N"], "errors_N1": v["errors"], "S_N1": v["S"], "D_N1": v["D"],
                         "I_N1": v["I"], "micro_wer_N0": r6(v["micro_wer_N0"]), "micro_wer_N1": r6(v["micro_wer_N1"]),
                         "micro_wer_N2": r6(v["micro_wer_N2"]), "micro_wer_N3": r6(v["micro_wer_N3"]),
                         "macro_wer_N1": r6(v["macro_wer_N1"]), "ci95_cluster_low": r6(v["ci95_cluster"][0]),
                         "ci95_cluster_high": r6(v["ci95_cluster"][1])})
        for q in c["pairs"]:
            pairs.append({"set": name, "a": q["a"], "b": q["b"], "diff_N1": r6(q["diff_N1"]),
                          "ci95_low": r6(q["ci95_cluster"][0]), "ci95_high": r6(q["ci95_cluster"][1]),
                          "ci_bonferroni_low": r6(q["ci_bonferroni"][0]), "ci_bonferroni_high": r6(q["ci_bonferroni"][1]),
                          "interval_interpretable": q["interval_interpretable"],
                          "distinguishable_rule_1_6": q["distinguishable_rule_1_6"]})
    return scored, comp, pairs


def sha256sums(folder: Path) -> None:
    lines = []
    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(folder).as_posix()}")
    (folder / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upgrade", type=Path, required=True)
    ap.add_argument("--public-repo", type=Path, required=True)
    ap.add_argument("--sums-only", action="store_true", help="only rewrite SHA256SUMS (after editing docs)")
    a = ap.parse_args()
    up, pub = a.upgrade, a.public_repo
    folders = [pub / "public30" / "v1.0.0", pub / "free-tools" / "analysis-v1.1.0",
               pub / "youtube-tools" / "results-v1.0.0", pub / "extensions-2026-12"]
    if a.sums_only:
        for folder in folders:
            sha256sums(folder)
        return 0
    res = up / "results"

    ext = pub / "extensions-2026-12"
    ext.mkdir(exist_ok=True)
    for f in ("PROTOCOL_EXTENSIONS_2026-12.md", "CREDIT_INVENTORY.csv", "BENCHMARK_UPGRADE_PLAN.md",
              "EXTERNAL_REVIEW_PACKAGE.md"):
        shutil.copy2(up / f, ext / f)
    sdir = ext / "scripts"
    sdir.mkdir(exist_ok=True)
    for f in ("wer_tools.py", "reanalyze_public30.py", "reconstruct_public30.py", "rescore_free_tools.py",
              "rescore_youtube.py", "check_page_numbers.py", "build_release_package.py", "permutation_check.py"):
        shutil.copy2(up / "scripts" / f, sdir / f)

    p30 = pub / "public30" / "v1.0.0"
    p30.mkdir(parents=True, exist_ok=True)
    d = json.loads((res / "public30_reanalysis_2026-12.json").read_text(encoding="utf-8"))
    runs, groups, pairs = public30_rows(d)
    write_csv(p30 / "runs.csv", runs)
    write_csv(p30 / "per_corpus.csv", groups)
    write_csv(p30 / "paired_differences.csv", pairs)
    shutil.copy2(res / "public30_reanalysis_2026-12.json", p30 / "reanalysis.json")
    shutil.copy2(up / "public30_speaker_clusters.json", p30 / "speaker_clusters.json")
    cr = p30 / "clean-env-reproduction"
    cr.mkdir(exist_ok=True)
    for f in (res / "clean-env-reproduction").iterdir():
        shutil.copy2(f, cr / f.name)

    ft = pub / "free-tools" / "analysis-v1.1.0"
    ft.mkdir(parents=True, exist_ok=True)
    d = json.loads((res / "free_tools_rescore_2026-12.json").read_text(encoding="utf-8"))
    rows, fpairs = free_rows(d)
    write_csv(ft / "rescored_runs.csv", rows)
    write_csv(ft / "paired_differences.csv", fpairs)
    shutil.copy2(res / "free_tools_rescore_2026-12.json", ft / "rescore.json")

    yt = pub / "youtube-tools" / "results-v1.0.0"
    yt.mkdir(parents=True, exist_ok=True)
    d = json.loads((res / "youtube_rescore_2026-12.json").read_text(encoding="utf-8"))
    scored, comp, ypairs = youtube_rows(d)
    write_csv(yt / "scored_runs.csv", scored)
    write_csv(yt / "comparisons.csv", comp)
    write_csv(yt / "paired_differences.csv", ypairs)
    shutil.copy2(res / "youtube_matrix_2026-12.csv", yt / "run_matrix.csv")
    shutil.copy2(res / "youtube_rescore_2026-12.json", yt / "rescore.json")
    shutil.copy2(up.parent / "youtube-tools" / "study_cutoff_2026-12-02.csv", yt / "study_cutoff_2026-12-02.csv")
    perm = json.loads((res / "permutation_check_2026-12.json").read_text(encoding="utf-8"))
    for folder, prefix in ((p30, "public30"), (ft, "free-tools"), (yt, "youtube")):
        sub = dict(perm, pairs=[r for r in perm["pairs"] if r["set"].startswith(prefix)])
        (folder / "permutation_check.json").write_text(json.dumps(sub, indent=1) + chr(10), encoding="utf-8", newline=chr(10))
    for folder in (p30, ft, yt, ext):
        sha256sums(folder)
    print("written:", p30, ft, yt, ext)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
