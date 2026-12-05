#!/usr/bin/env python3
"""YouTube wave 2, amendment 1, check F-2: Multilingual LibriSpeech (MLS) test split, counts only.

Reads the metadata columns of the MLS test split (speaker_id, chapter_id, audio_duration, transcript) for Spanish,
Polish and German from the Hugging Face datasets-server rows API (dataset facebook/multilingual_librispeech, a
mirror of OpenSLR SLR94). Audio is never downloaded. It never ranks, hashes or chooses a speaker: it writes
per-speaker totals and prints how many speakers reach 8.0 minutes. Standard library only.

Usage: wave2_f2_mls.py --out <per_speaker.csv>
"""
from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from collections import defaultdict

API = "https://datasets-server.huggingface.co/rows"
DATASET = "facebook/multilingual_librispeech"
CONFIGS = {"es": "spanish", "pl": "polish", "de": "german"}
PAGE = 100


def rows(config: str):
    offset = 0
    while True:
        query = urllib.parse.urlencode({"dataset": DATASET, "config": config, "split": "test",
                                        "offset": offset, "length": PAGE})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(f"{API}?{query}", timeout=60) as response:
                    data = json.load(response)
                break
            except Exception:  # transient API errors: back off and retry
                time.sleep(5 * (attempt + 1))
        else:
            raise RuntimeError(f"{config} offset {offset}: API unavailable")
        batch = data["rows"]
        for item in batch:
            r = item["row"]
            yield {k: r[k] for k in ("id", "speaker_id", "chapter_id", "audio_duration", "transcript")}
        offset += len(batch)
        if not batch or offset >= data["num_rows_total"]:
            return
        time.sleep(0.5)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = []
    for lang, config in CONFIGS.items():
        seconds, utts, chapters, empty = defaultdict(float), defaultdict(int), defaultdict(set), 0
        for r in rows(config):
            seconds[r["speaker_id"]] += float(r["audio_duration"])
            utts[r["speaker_id"]] += 1
            chapters[r["speaker_id"]].add(r["chapter_id"])
            empty += not (r["transcript"] or "").strip()
        minutes = {s: v / 60 for s, v in seconds.items()}
        print(f"{lang}: {sum(utts.values())} utterances, {len(minutes)} speakers, "
              f"{sum(minutes.values()):.1f} min, empty transcripts {empty}; speakers >= 8 min: "
              f"{sum(m >= 8 for m in minutes.values())}; >= 10 min: {sum(m >= 10 for m in minutes.values())}; "
              f"longest {max(minutes.values()):.1f} min")
        for s in sorted(minutes):  # sorted by id only; no ranking
            out.append({"language": lang, "speaker_id": s, "utterances": utts[s], "chapters": len(chapters[s]),
                        "minutes": f"{minutes[s]:.2f}"})
    with open(a.out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(out[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
