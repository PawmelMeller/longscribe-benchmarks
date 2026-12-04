"""The 2026-12-05 audit tables rebuild byte-identically from released files. Run: python -m pytest -q tests"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit-2026-12-05"


def run(script: str, *args: str, out: Path) -> bytes:
    subprocess.run([sys.executable, str(AUDIT / "scripts" / script), *[str(ROOT / a) for a in args], str(out)],
                   check=True, cwd=ROOT)
    return out.read_bytes()


def test_capability_matrix_rebuilds(tmp_path):
    built = run("youtube_capability_matrix.py", "youtube-tools/results-v1.0.0/run_matrix.csv",
                "youtube-tools/results-v1.0.0/rescore.json", "youtube-tools/tools_manifest.csv",
                "youtube-tools/dataset_manifest.csv", "youtube-tools/realworld_set.csv",
                out=tmp_path / "capability-matrix.csv")
    assert built == (AUDIT / "results/capability-matrix.csv").read_bytes()


def test_leave_one_cluster_out_rebuilds(tmp_path):
    built = run("public30_leave_one_cluster_out.py", "public30/v1.0.0/reanalysis.json",
                "public30/v1.0.0/speaker_clusters.json", out=tmp_path / "leave-one-cluster-out.csv")
    assert built == (AUDIT / "results/leave-one-cluster-out.csv").read_bytes()


def test_cer_file_keeps_published_wer():
    import csv
    import json

    published = {}
    for r in json.loads((ROOT / "free-tools" / "analysis-v1.1.0" / "rescore.json").read_text(encoding="utf-8"))["rows"]:
        published[r["run"]] = r["scores"]["N1"]["wer"] if r.get("scores") else None
    rows = list(csv.DictReader((AUDIT / "results/free_tools_cer_2026-12.csv").open(encoding="utf-8", newline="")))
    scored = [r for r in rows if r["cer_N1"]]
    assert len(rows) == 63 and len(scored) == 58
    for r in scored:
        assert abs(float(r["wer_N1"]) - published[r["run"]]) < 1e-6, r["run"]
