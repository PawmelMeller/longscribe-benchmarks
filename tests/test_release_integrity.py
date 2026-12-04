"""Integrity tests for the 2026-12 release folders. Run: python -m pytest -q tests"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RELEASES = [ROOT / "public30" / "v1.0.0", ROOT / "free-tools" / "analysis-v1.1.0",
            ROOT / "youtube-tools" / "results-v1.0.0", ROOT / "extensions-2026-12",
            ROOT / "audit-2026-12-05"]


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("folder", RELEASES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_sha256sums(folder: Path):
    lines = (folder / "SHA256SUMS").read_text(encoding="utf-8").split("\n")
    listed = {}
    for line in filter(None, lines):
        digest, name = line.split("  ", 1)
        listed[name] = digest
    on_disk = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
    assert set(listed) == on_disk
    for name, digest in listed.items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest, name


@pytest.mark.parametrize("folder", RELEASES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_personal_data_or_secrets(folder: Path):
    pat = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}|hf_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|"
                     r"sk-[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]{20,}")
    for p in folder.rglob("*"):
        if p.is_file() and p.suffix in {".csv", ".json", ".md", ".txt", ".py", ".log"}:
            hits = pat.findall(p.read_text(encoding="utf-8", errors="ignore"))
            hits = [h for h in hits if not h.endswith("@anthropic.com")]
            assert not hits, f"{p}: {hits[:3]}"


def test_public30_reproduces_historical_global_wer():
    hist = {Path(r["run_dir"]).name: r for r in
            json.loads((ROOT / "results.public30.json").read_text(encoding="utf-8"))["results"]}
    for r in rows(ROOT / "public30" / "v1.0.0" / "runs.csv"):
        h = hist[r["run"]]
        assert h["outcome"] == r["outcome"]
        if r["outcome"] == "completed":
            g = h["global"]
            assert abs(float(r["wer_N1"]) - g["wer"]) < 1e-6
            assert (int(r["S"]), int(r["D"]), int(r["I"]), int(r["N"])) == (g["S"], g["D"], g["I"], g["N"])


def test_public30_per_corpus_sums_to_global():
    runs = {r["run"]: r for r in rows(ROOT / "public30" / "v1.0.0" / "runs.csv")}
    by = {}
    for g in rows(ROOT / "public30" / "v1.0.0" / "per_corpus.csv"):
        t = by.setdefault(g["run"], [0, 0, 0, 0, 0])
        for i, k in enumerate(("S", "D", "I", "N", "clusters")):
            t[i] += int(g[k])
    for run, (s, d, i, n, clusters) in by.items():
        r = runs[run]
        assert (s, d, i, n) == (int(r["S"]), int(r["D"]), int(r["I"]), int(r["N"]))
        assert clusters == 22


def _excl(lo, hi):
    return not (float(lo) <= 0 <= float(hi))


def test_public30_rule_1_6_consistent():
    for p in rows(ROOT / "public30" / "v1.0.0" / "paired_differences.csv"):
        allx = all(_excl(p[f"{m}_low"], p[f"{m}_high"]) for m in ("ci95_cluster", "ci95_stratified", "ci95_clip",
                                                                   "ci_bonferroni"))
        signs = {(float(p[k]) > 0) - (float(p[k]) < 0) for k in ("diff_N1", "diff_N2", "diff_N3")}
        assert (p["distinguishable_rule_1_6"] == "True") == (allx and len(signs) == 1)


def test_free_tools_reproduces_published():
    n = 0
    for r in rows(ROOT / "free-tools" / "analysis-v1.1.0" / "rescored_runs.csv"):
        if r.get("wer_N0"):
            assert r["published_wer"], r["run"]
            assert abs(float(r["published_wer"]) - float(r["wer_N0"])) <= 0.0005 + 1e-9, r["run"]
            n += 1
    assert n == 58


def test_youtube_matrix_and_comparisons():
    base = ROOT / "youtube-tools" / "results-v1.0.0"
    matrix = rows(base / "run_matrix.csv")
    assert len(matrix) == 598
    data = json.loads((base / "rescore.json").read_text(encoding="utf-8"))
    assert data["run_records"] == 598
    counts = {}
    for m in matrix:
        counts[f"{m['product_key']}|{m['outcome']}"] = counts.get(f"{m['product_key']}|{m['outcome']}", 0) + 1
    assert counts == data["outcome_counts"]
    scored = {(r["product_key"], r["video_id"]): r for r in rows(base / "scored_runs.csv")
              if r["provenance"] == "audio_no_caption_track" and r["complete"] == "True"}
    for c in rows(base / "comparisons.csv"):
        vids = c["videos"].split()
        e = sum(int(scored[(c["product_key"], v)]["S_N1"]) + int(scored[(c["product_key"], v)]["D_N1"]) +
                int(scored[(c["product_key"], v)]["I_N1"]) for v in vids)
        n = sum(int(scored[(c["product_key"], v)]["N_N1"]) for v in vids)
        assert e == int(c["errors_N1"]) and n == int(c["N_N1"])
        assert abs(e / n - float(c["micro_wer_N1"])) < 1e-6
    for p in rows(base / "paired_differences.csv"):
        if p["interval_interpretable"] == "False":
            assert p["distinguishable_rule_1_6"] == "False"
    cutoff = rows(base / "study_cutoff_2026-12-02.csv")
    assert len(cutoff) == 28


def test_youtube_published_aggregates():
    """Numbers printed on the report (study cutoff 2026-12-02) equal the N0 re-scoring."""
    comp = {(c["set"], c["product_key"]): c for c in rows(ROOT / "youtube-tools" / "results-v1.0.0" / "comparisons.csv")}
    published = {("core3_c01_c03", "longscribe"): 0.0457, ("core3_c01_c03", "turboscribe"): 0.0446,
                 ("core3_c01_c03", "recall"): 0.0580, ("core3_c01_c03", "whispercpp"): 0.0574,
                 ("six_c01_c04_c08_c09", "turboscribe"): 0.0480, ("six_c01_c04_c08_c09", "recall"): 0.0591,
                 ("six_c01_c04_c08_c09", "whispercpp"): 0.0631}
    for k, v in published.items():
        assert round(float(comp[k]["micro_wer_N0"]), 4) == v, k
