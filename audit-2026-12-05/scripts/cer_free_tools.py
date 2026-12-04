#!/usr/bin/env python3
"""Free AI Transcription Tools Benchmark: character error rate (post-hoc, added 2026-12-05).

Reads the same frozen exports of Tests A, B and C as rescore_free_tools.py (never module S, never wave R: only the
runs/, runs-testb/ and runs-testc/ trees are read) and reports CER next to the N1 word error rate.

Normalization is explicit: the reference and the export are normalized with N1 (Whisper basic/English normalizer,
as for WER) or N2 (minimal: lower case, punctuation removed), runs of whitespace collapse to one space, and CER is
the character-level Levenshtein distance (substitutions + deletions + insertions, spaces count as characters)
divided by the number of characters in the normalized reference (jiwer 3.1.0 `cer`). Sentence units are joined with
one space. CER is a sensitivity measure: it was not pre-registered and no ranking or decision rule uses it.

Usage: cer_free_tools.py --free-root <free-tools> --public30-root <public30> --out <csv>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import jiwer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# In the public repository the shared scorer lives in extensions-2026-12/scripts.
sys.path.append(str(HERE.parents[1] / "extensions-2026-12" / "scripts"))
import wer_tools as wt  # noqa: E402
from rescore_free_tools import read_run, status_of  # noqa: E402


def cer(ref: str, hyp: str) -> tuple[float, int, int]:
    """CER and its parts on already normalized, single-spaced strings."""
    ref, hyp = " ".join(ref.split()), " ".join(hyp.split())
    if not ref:
        raise ValueError("empty reference")
    out = jiwer.process_characters(ref, hyp)
    edits = out.substitutions + out.deletions + out.insertions
    return edits / len(ref), edits, len(ref)


def score(refs: list[str], text: str, lang: str) -> dict:
    row = {}
    for name in ("N1", "N2"):
        f = wt.NORMALIZERS[name]
        ref = " ".join(f(r, lang) for r in refs)
        hyp = f(text, lang)
        value, edits, chars = cer(ref, hyp)
        row[f"cer_{name}"] = round(value, 6)
        row[f"char_edits_{name}"] = edits
        row[f"ref_chars_{name}"] = chars
    units, tot, _ = wt.attributed([wt.n1(r, lang).split() for r in refs], wt.n1(text, lang))
    row["wer_N1"] = round((tot["S"] + tot["D"] + tot["I"]) / tot["N"], 6)
    return row


def collect(free_root: Path, public30_root: Path) -> list[dict]:
    rows = []

    def add(test, lang, run_json, refs, extra=None):
        meta, exp = read_run(run_json)
        row = {"test": test, "lang": lang, "run": run_json.relative_to(free_root).as_posix(), **(extra or {}),
               "status": status_of(meta)}
        if exp is not None and refs:
            text = wt.export_text(exp.read_text(encoding="utf-8-sig"), exp.suffix)
            row["export_sha256"] = hashlib.sha256(exp.read_bytes()).hexdigest()
            row.update(score(refs, text, lang))
        rows.append(row)

    man_a = json.loads((free_root / "test_a_manifest.json").read_text(encoding="utf-8"))
    for run_json in sorted(free_root.glob("runs/*/*/A-*/attempt-*/run.json")):
        lang = run_json.parts[-3].split("-")[1]
        add("A", lang, run_json, [u["raw_transcription"] for u in man_a["languages"][lang]["utterances"]])

    man_b = json.loads((public30_root / "dataset_manifest.public30.json").read_text(encoding="utf-8"))
    refs_b = [(public30_root / c["reference_file"]).read_text(encoding="utf-8").strip() for c in man_b["clips"]]
    for run_json in sorted(free_root.glob("runs-testb/*/run.json")):
        add("B", "en", run_json, refs_b)

    man_c = json.loads((free_root / "test-c" / "test_c_manifest.json").read_text(encoding="utf-8"))
    fmap = {"60m": "testc-60m00s", "29m59s": "testc-29m59s", "30m01s": "testc-30m01s"}
    for run_json in sorted(free_root.glob("runs-testc/*/*/run.json")) + sorted(free_root.glob("runs-testc/*/*/*/run.json")):
        length = run_json.relative_to(free_root).parts[2]
        key = next((v for k, v in fmap.items() if length.startswith(k)), None)
        refs = [u["raw_transcription"] for u in man_c["files"][key]["utterances"]] if key else []
        add("C", "en", run_json, refs, {"length": length})
    for r in rows:
        assert "module-s" not in r["run"] and "wave-2026-12" not in r["run"], r["run"]
    return rows


FIELDS = ["test", "lang", "length", "run", "status", "export_sha256", "wer_N1", "cer_N1", "char_edits_N1",
          "ref_chars_N1", "cer_N2", "char_edits_N2", "ref_chars_N2"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--free-root", type=Path, required=True)
    ap.add_argument("--public30-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rows = collect(a.free_root, a.public30_root)
    with a.out.open("w", encoding="utf-8", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    print(f"{len(rows)} runs, {sum('cer_N1' in r for r in rows)} with CER")
    return 0


if __name__ == "__main__":
    sys.exit(main())
