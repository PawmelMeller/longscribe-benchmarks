#!/usr/bin/env python3
"""Write dataset_manifest.csv (one row per video) from dataset_manifest.json.

Usage: python manifest_csv.py <dataset_manifest.json> <dataset_manifest.csv>
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

FIELDS = ["video_id", "purpose", "caption_state", "youtube_id", "youtube_url", "language", "duration_s", "kind",
          "speakers", "reference_words", "corpus", "license", "source_detail", "reference_origin", "mp4_sha256",
          "pcm_sha256", "reference_sha256", "srt_sha256", "caption_state_checked_utc", "test_dates"]


def detail(src: dict) -> str:
    if src["corpus"] == "AMI Meeting Corpus":
        return f"{src['meeting']} {src['stream']} {src['source_start_s']}-{src['source_end_s']} s"
    if src["corpus"] == "FLEURS":
        return f"{src['lang']} dev, {len(src['utterances'])} utterances, rev {src['revision'][:8]}"
    return f"{src['split']} chapters {' '.join(src['chapters'])}"


def main(src: str, dst: str) -> int:
    videos = json.loads(Path(src).read_text(encoding="utf-8"))["videos"]
    with open(dst, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for v in videos:
            s = v["source"]
            yid = v.get("youtube_id")
            w.writerow({
                "video_id": v["video_id"], "purpose": v["purpose"], "caption_state": v["caption_state"],
                "youtube_id": yid or "", "youtube_url": f"https://www.youtube.com/watch?v={yid}" if yid else "",
                "language": v["language"], "duration_s": v["duration_s"], "kind": v["kind"],
                "speakers": v["speakers"] if v["speakers"] is not None else "", "reference_words": v["reference_words"],
                "corpus": s["corpus"], "license": s["license"], "source_detail": detail(s),
                "reference_origin": s["reference"], "mp4_sha256": v.get("mp4_sha256", ""),
                "pcm_sha256": v.get("pcm_sha256", ""), "reference_sha256": v.get("reference_sha256", ""),
                "srt_sha256": v.get("srt_sha256", ""), "caption_state_checked_utc": v.get("caption_state_checked_utc", ""),
                "test_dates": v.get("test_dates", ""),
            })
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
