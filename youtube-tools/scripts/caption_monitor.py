#!/usr/bin/env python3
"""Stability watch for `none` videos (protocol amendment v1.1.0).

Checks every `none` video in upload_log.csv every --interval minutes for --hours hours and appends one JSON line per
check to caption_checks/monitor_<date>.jsonl. Prints a line whenever a video shows any caption track, so the tester
can remove it in Studio and restart that video's window. A video is eligible for Test C runs only after a full window
with manual=[] and auto=[] in every check.

Usage: python caption_monitor.py [--interval 15] [--hours 3]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from caption_state import check  # noqa: E402


def none_videos() -> list[tuple[str, str]]:
    states = {r["video_id"]: r["caption_state"] for r in csv.DictReader(open(ROOT / "upload_plan.csv", encoding="utf-8"))}
    return [(r["video_id"], r["youtube_id"]) for r in csv.DictReader(open(ROOT / "upload_log.csv", encoding="utf-8"))
            if r["youtube_id"] and states.get(r["video_id"]) == "none"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=float, default=15)
    ap.add_argument("--hours", type=float, default=3)
    a = ap.parse_args()
    out = ROOT / "caption_checks" / f"monitor_{dt.date.today().isoformat()}.jsonl"
    rounds = int(a.hours * 60 / a.interval) + 1
    for i in range(rounds):
        for vid, yid in none_videos():
            st = check(yid)
            line = {"video_id": vid, "round": i, **st}
            with open(out, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(line) + "\n")
            if st.get("error") or st.get("manual") or st.get("auto"):
                print(f"ALERT {st['checked_at_utc']} {vid} {yid} manual={st.get('manual')} "
                      f"auto_n={len(st.get('auto') or [])} err={(st.get('error') or '')[:80]}", flush=True)
        print(f"round {i} done {dt.datetime.now(dt.timezone.utc):%H:%M:%SZ}", flush=True)
        if i < rounds - 1:
            time.sleep(a.interval * 60)


if __name__ == "__main__":
    main()
