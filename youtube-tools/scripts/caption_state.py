#!/usr/bin/env python3
"""Record YouTube caption tracks for one video (protocol Section 5).

Prints one JSON line: {"checked_at_utc", "video_url", "yt_dlp_version", "manual": [...], "auto": [...]}
where manual/auto are the language keys of yt-dlp's `subtitles` and `automatic_captions`.
Append the line to the run's caption log; copy it into run.json as caption_state_before / caption_state_after.

Usage: python caption_state.py <youtube id or url>
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys


def check(video: str) -> dict:
    url = video if video.startswith("http") else f"https://www.youtube.com/watch?v={video}"
    proc = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-update", "-J", "--skip-download", url],
                          capture_output=True, text=True, encoding="utf-8")
    version = subprocess.run([sys.executable, "-m", "yt_dlp", "--version"], capture_output=True, text=True).stdout.strip()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if proc.returncode != 0:
        return {"checked_at_utc": stamp, "video_url": url, "yt_dlp_version": version, "error": proc.stderr[-500:]}
    meta = json.loads(proc.stdout)
    return {"checked_at_utc": stamp, "video_url": url, "yt_dlp_version": version,
            "manual": sorted(meta.get("subtitles") or {}),
            "auto": sorted(meta.get("automatic_captions") or {})}


if __name__ == "__main__":
    print(json.dumps(check(sys.argv[1])))
