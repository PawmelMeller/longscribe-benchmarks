#!/usr/bin/env python3
"""YouTube wave 2 feasibility audit: counts only, no selection (amendment 1, 2026-12-05).

Counts, after the exclusions of PROSPECTIVE_WAVE2_DESIGN.md section 2, how many LibriSpeech test speakers remain and
how many minutes each has, and how many FLEURS test sentence ids remain per language. It never ranks or hashes a
speaker or sentence, so it selects nothing. Standard library only.

Usage: wave2_feasibility.py --librispeech <dir with test-clean/ and test-other/> --fleurs <dir with xx/test.tsv>
       [--repo <longscribe-benchmarks checkout>]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path


def flac_seconds(path: Path) -> float:
    with path.open("rb") as handle:
        if handle.read(4) != b"fLaC":
            raise ValueError(f"not FLAC: {path}")
        handle.read(4)
        info = handle.read(34)
    value = int.from_bytes(info[10:18], "big")
    return (value & ((1 << 36) - 1)) / (value >> 44)


def librispeech_minutes(root: Path) -> dict[str, tuple[str, float]]:
    seconds, split_of = defaultdict(float), {}
    for split in ("test-clean", "test-other"):
        for flac in (root / split).rglob("*.flac"):
            speaker = flac.parts[-3]
            seconds[speaker] += flac_seconds(flac)
            split_of[speaker] = split
    return {s: (split_of[s], seconds[s] / 60) for s in seconds}


def used_librispeech_speakers(repo: Path) -> set[str]:
    used = set()
    with (repo / "youtube-tools/dataset_manifest.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["corpus"].startswith("LibriSpeech"):
                used |= set(re.findall(r"\b(\d+)-\d+\b", row["source_detail"]))
    clips = json.loads((repo / "dataset_manifest.public30.json").read_text(encoding="utf-8"))["clips"]
    used |= {s for c in clips for s in c.get("speakers_in_reference", []) if s.isdigit()}
    return used


def ids_in(obj, out: set[str]) -> set[str]:
    if isinstance(obj, dict):
        if str(obj.get("id", "")).isdigit():
            out.add(str(obj["id"]))
        for value in obj.values():
            ids_in(value, out)
    elif isinstance(obj, list):
        for value in obj:
            ids_in(value, out)
    return out


def used_fleurs_ids(repo: Path) -> set[str]:
    used: set[str] = set()
    for name in ("free-tools/test_a_manifest.json", "free-tools/test-c/test_c_manifest.json",
                 "extensions-2026-12/free-tools-ext/ext_manifest.json"):
        ids_in(json.loads((repo / name).read_text(encoding="utf-8")), used)
    return used


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--librispeech", type=Path, required=True)
    ap.add_argument("--fleurs", type=Path, required=True)
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    a = ap.parse_args()
    minutes = librispeech_minutes(a.librispeech)
    used = used_librispeech_speakers(a.repo)
    free = sorted(((m, s, sp) for s, (sp, m) in minutes.items() if s not in used), reverse=True)
    print(f"LibriSpeech test speakers: {len(minutes)}; used earlier: {len(set(minutes) & used)}; free: {len(free)}")
    print(f"  longest speaker overall: {max(m for _, m in minutes.values()):.2f} min")
    for limit in (8, 9, 10, 30):
        print(f"  free speakers with >= {limit} min: {sum(m >= limit for m, _, _ in free)}")
    print(f"  free minutes in total: {sum(m for m, _, _ in free):.1f}")
    fleurs_used = used_fleurs_ids(a.repo)
    for tsv in sorted(a.fleurs.glob("*/test.tsv")):
        with tsv.open(encoding="utf-8") as handle:
            rows = list(csv.reader(handle, delimiter="\t"))
        ids = {r[0] for r in rows}
        print(f"FLEURS {tsv.parent.name} test: {len(ids)} sentence ids, {len(rows)} recordings, "
              f"{len(ids - fleurs_used)} ids unused by Tests A, C and EXT; columns: {len(rows[0])} "
              f"(id, file, raw, normalized, phonemes, samples, gender: no speaker id)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
