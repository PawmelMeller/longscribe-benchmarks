"""Deterministic sample selection and scoring for the Free AI Transcription Tools Benchmark.

Draft protocol: ../PROTOCOL_DRAFT.md. No network access here: FLEURS metadata TSV files are passed in by path.
Scoring uses transcription_metrics.py in this folder (normalizer asr-text-v1: NFKC, casefold, punctuation
removal, diacritics kept). This is NOT the Whisper English normalizer used by public30, so Test A English WER is
not directly comparable with public30 WER.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from transcription_metrics import (  # noqa: E402  (verbatim copy of LongScribe benchmarking/transcription_metrics.py)
    NORMALIZATION_VERSION,
    character_error_stats,
    word_error_stats,
)

SAMPLE_RATE = 16000
FLEURS_COLUMNS = ("id", "file_name", "raw_transcription", "transcription", "phonemes", "num_samples", "gender")
LANGUAGES = {"en": "en_us", "es": "es_419", "pl": "pl_pl"}


def load_fleurs_tsv(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8", newline="") as handle:
        for record in csv.reader(handle, delimiter="\t"):
            if len(record) < len(FLEURS_COLUMNS):
                continue
            row = dict(zip(FLEURS_COLUMNS, record))
            row["num_samples"] = int(row["num_samples"])
            rows.append(row)
    return rows


def select_utterances(rows: list[dict], lang_config: str, seed: str, target_seconds: float = 120.0) -> list[dict]:
    """Whole utterances in sha256(seed|config|file_name) order, until at least target_seconds of speech.

    A sentence id is used once, so the same text is never repeated. Utterances are never cut.
    """
    ordered = sorted(rows, key=lambda r: sha256(f"{seed}|{lang_config}|{r['file_name']}".encode()).hexdigest())
    chosen: list[dict] = []
    seen_ids: set[str] = set()
    total = 0.0
    for row in ordered:
        if total >= target_seconds:
            break
        if row["id"] in seen_ids:
            continue
        seen_ids.add(row["id"])
        chosen.append(row)
        total += row["num_samples"] / SAMPLE_RATE
    if total < target_seconds:
        raise ValueError(f"{lang_config}: only {total:.1f}s of speech available, need {target_seconds}")
    return chosen


def build_manifest(tsv_by_lang: dict[str, Path], seed: str, target_seconds: float = 120.0) -> dict:
    languages = {}
    for lang, tsv_path in tsv_by_lang.items():
        config = LANGUAGES[lang]
        picked = select_utterances(load_fleurs_tsv(tsv_path), config, seed, target_seconds)
        languages[lang] = {
            "fleurs_config": config,
            "split": "test",
            "tsv_sha256": sha256(tsv_path.read_bytes()).hexdigest(),
            "speech_seconds": round(sum(r["num_samples"] for r in picked) / SAMPLE_RATE, 3),
            "gap_seconds": 1.0,
            "utterances": [
                {"id": r["id"], "file_name": r["file_name"], "raw_transcription": r["raw_transcription"]}
                for r in picked
            ],
            "reference_text": " ".join(r["raw_transcription"] for r in picked),
        }
    return {"manifest_version": "free-tools-test-a-draft-1", "seed": seed, "normalization": NORMALIZATION_VERSION,
            "languages": languages}


def score_pair(reference: str, hypothesis: str) -> dict:
    words = word_error_stats(reference, hypothesis)
    chars = character_error_stats(reference, hypothesis)
    return {"wer": words.as_dict(), "cer": chars.as_dict()}


def pooled_rate(stats: list[dict]) -> float:
    errors = sum(s["errors"] for s in stats)
    units = sum(s["reference_units"] for s in stats)
    return errors / units if units else float(errors)


def bootstrap_ci(stats: list[dict], iterations: int = 10000, seed: int = 1, level: float = 0.95) -> tuple[float, float]:
    """Percentile bootstrap over clips. Needs several clips; reflects clip sampling, not run-to-run variance."""
    if len(stats) < 2:
        raise ValueError("bootstrap needs at least 2 clips")
    rng = random.Random(seed)
    rates = []
    for _ in range(iterations):
        sample = [stats[rng.randrange(len(stats))] for _ in stats]
        rates.append(pooled_rate(sample))
    rates.sort()
    low = rates[int(((1 - level) / 2) * iterations)]
    high = rates[min(iterations - 1, int((1 - (1 - level) / 2) * iterations))]
    return low, high


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest", help="select Test A utterances from FLEURS test.tsv files")
    for lang in LANGUAGES:
        m.add_argument(f"--{lang}-tsv", type=Path, required=True)
    m.add_argument("--seed", default="free-tools-2026-11-29-seed42")
    m.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("score", help="score one transcript against one reference file")
    s.add_argument("reference", type=Path)
    s.add_argument("hypothesis", type=Path)
    args = parser.parse_args(argv)
    if args.cmd == "manifest":
        manifest = build_manifest({l: getattr(args, f"{l}_tsv") for l in LANGUAGES}, args.seed)
        args.out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        result = score_pair(args.reference.read_text(encoding="utf-8"), args.hypothesis.read_text(encoding="utf-8"))
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
