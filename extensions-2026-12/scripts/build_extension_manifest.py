#!/usr/bin/env python3
"""Addendum R-6: deterministic FLEURS extension sentences for the free-tools 2026-12 wave.

Rule (frozen in PROTOCOL_EXTENSIONS_2026-12.md, section 8, before any wave run): rank the FLEURS test utterances
whose sentence id was not used in Test A (any language) or Test C by sha256("free-tools-2026-12-ext|" + id), ties
broken by file name, and take the first utterance of each of the first 11 distinct sentence ids per language.
The output manifest has the same shape as test_a_manifest.json, so build_test_a_audio.py builds the audio.

Usage: build_extension_manifest.py FLEURS_DIR TEST_A_MANIFEST TEST_C_MANIFEST OUT.json
FLEURS_DIR holds <config>/test.tsv (google/fleurs revision 70bb2e84b976b7e960aa89f1c648e09c59f894dd).
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

SEED = "free-tools-2026-12-ext"
PER_LANGUAGE = 11
REVISION = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
CONFIGS = {"en": "en_us", "es": "es_419", "pl": "pl_pl"}


def key(row: dict) -> tuple[str, str]:
    return hashlib.sha256(f"{SEED}|{row['id']}".encode()).hexdigest(), row["file_name"]


def main(argv: list[str]) -> int:
    fleurs, man_a, man_c, out = Path(argv[1]), Path(argv[2]), Path(argv[3]), Path(argv[4])
    a = json.loads(man_a.read_text(encoding="utf-8"))
    c = json.loads(man_c.read_text(encoding="utf-8"))
    used = {u["id"] for lang in a["languages"].values() for u in lang["utterances"]}
    used |= {u["id"] for f in c["files"].values() for u in f["utterances"]}
    result = {"manifest_version": "free-tools-2026-12-extension-1", "seed": SEED, "rule": __doc__.split("\n\n")[1],
              "fleurs_revision": REVISION, "excluded_sentence_ids": len(used), "normalization": a["normalization"],
              "languages": {}}
    for lang, cfg in CONFIGS.items():
        tsv = fleurs / cfg / "test.tsv"
        rows = [dict(zip(("id", "file_name", "raw_transcription", "transcription", "phonemes", "num_samples",
                          "gender"), r)) for r in csv.reader(tsv.open(encoding="utf-8"), delimiter="\t",
                                                             quoting=csv.QUOTE_NONE)]
        picked, seen = [], set()
        for r in sorted((r for r in rows if r["id"] not in used), key=key):
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            picked.append({"id": r["id"], "file_name": r["file_name"], "raw_transcription": r["raw_transcription"],
                           "num_samples": int(r["num_samples"]), "gender": r["gender"]})
            if len(picked) == PER_LANGUAGE:
                break
        if len(picked) < PER_LANGUAGE:
            raise SystemExit(f"{lang}: only {len(picked)} unused sentences")
        result["languages"][lang] = {
            "fleurs_config": cfg, "split": "test",
            "tsv_sha256": hashlib.sha256(tsv.read_bytes()).hexdigest(),
            "speech_seconds": round(sum(u["num_samples"] for u in picked) / 16000, 2), "gap_seconds": 1.0,
            "reference_text": " ".join(u["raw_transcription"] for u in picked), "utterances": picked}
        print(lang, len(rows), "rows;", len(picked), "picked;", result["languages"][lang]["speech_seconds"], "s")
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
