#!/usr/bin/env python3
"""Record one product x video run (protocol Sections 5 and 7).

  python run_log.py start  <product> <video_id>
      -> checks caption state, writes runs/<product>/<video_id>/run.json with start time.
  python run_log.py finish <product> <video_id> <outcome> [--export FILE] [--text-file FILE]
                           [--first-output-utc ISO] [--done-utc ISO] [--note TEXT] [--set key=value ...]
      -> checks caption state again, copies the raw export unchanged, fills outcome and times.

Outcome codes: completed, partial, no_captions_message, quota_exceeded, paywall, signup_required_blocked,
unsupported_url, processing_failed, timeout, blocked_tester_action, not_tested.
Times are UTC. The submit time is the `start` call, made right before the submit click.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from caption_state import check  # noqa: E402

OUTCOMES = {"completed", "partial", "no_captions_message", "quota_exceeded", "paywall", "signup_required_blocked",
            "unsupported_url", "processing_failed", "timeout", "blocked_tester_action", "not_tested"}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def youtube_id(video_id: str) -> str:
    for row in csv.DictReader(open(ROOT / "upload_log.csv", encoding="utf-8")):
        if row["video_id"] == video_id and row["youtube_id"]:
            return row["youtube_id"]
    for row in csv.DictReader(open(ROOT / "realworld_set.csv", encoding="utf-8")):
        if row["id"] == video_id:
            return row["youtube_id"]
    raise SystemExit(f"{video_id} is not uploaded (upload_log.csv)")


def run_dir(product: str, video_id: str) -> Path:
    d = ROOT / "runs" / product / video_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["start", "finish"])
    ap.add_argument("product")
    ap.add_argument("video_id")
    ap.add_argument("outcome", nargs="?")
    ap.add_argument("--export")
    ap.add_argument("--text-file")
    ap.add_argument("--first-output-utc")
    ap.add_argument("--done-utc")
    ap.add_argument("--note", default="")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--category", help="A, B or C as observed for this run")
    ap.add_argument("--account", default="none", choices=["none", "free", "admin", "paid"])
    ap.add_argument("--timing-not-comparable", action="store_true")
    a = ap.parse_args()

    d = run_dir(a.product, a.video_id)
    path = d / "run.json"
    yid = youtube_id(a.video_id)
    if a.action == "start":
        if path.exists() and json.loads(path.read_text(encoding="utf-8")).get("outcome"):
            raise SystemExit(f"{path} already finished; one attempt per product x video")
        meta = next((r for r in csv.DictReader(open(ROOT / "tools_manifest.csv", encoding="utf-8"))
                     if r["product_key"] == a.product), None)
        if meta is None:
            raise SystemExit(f"{a.product} not in tools_manifest.csv")
        run = {"product": meta["product"], "product_key": a.product,
               "category": a.category, "account": a.account,
               "video_id": a.video_id, "youtube_id": yid,
               "video_url": f"https://www.youtube.com/watch?v={yid}", "protocol": "youtube-transcription-protocol-v1.0.1",
               "caption_state_before": check(yid), "submit_utc": now()}
        path.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({"started": str(path.relative_to(ROOT)), "submit_utc": run["submit_utc"],
                          "manual": run["caption_state_before"].get("manual"),
                          "auto_n": len(run["caption_state_before"].get("auto") or [])}))
        return

    if a.outcome not in OUTCOMES:
        raise SystemExit(f"unknown outcome {a.outcome}")
    run = json.loads(path.read_text(encoding="utf-8"))
    run["done_utc"] = a.done_utc or now()
    if a.first_output_utc:
        run["first_output_utc"] = a.first_output_utc
    run["outcome"] = a.outcome
    run["caption_state_after"] = check(yid)
    if a.export:
        src = Path(a.export)
        dst = d / ("export" + src.suffix.lower())
        shutil.copyfile(src, dst)
        run["raw_file"] = dst.name
        run["raw_sha256"] = hashlib.sha256(dst.read_bytes()).hexdigest()
    else:
        run.setdefault("raw_file", None)
    if a.category:
        run["category"] = a.category
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    run["processing_seconds"] = (dt.datetime.strptime(run["done_utc"], fmt)
                                 - dt.datetime.strptime(run["submit_utc"], fmt)).total_seconds()
    run["timing_comparable"] = not a.timing_not_comparable
    if a.text_file:
        shutil.copyfile(a.text_file, d / "hypothesis.txt")
        run["hypothesis_file"] = "hypothesis.txt"
        run["hypothesis_derivation"] = "UI timestamps removed mechanically from the copied text; words unchanged"
    if a.note:
        run["note"] = a.note
    for kv in a.set:
        k, v = kv.split("=", 1)
        run[k] = v
    before, after = run["caption_state_before"], run["caption_state_after"]
    run["caption_state_stable"] = (before.get("manual"), before.get("auto")) == (after.get("manual"), after.get("auto"))
    # amendment v1.2.0: attach monitor checks made while the product processed
    during = []
    for mon in sorted((ROOT / "caption_checks").glob("monitor_*.jsonl")):
        for line in mon.read_text(encoding="utf-8").splitlines():
            m = json.loads(line)
            if m.get("video_id") == a.video_id and run["submit_utc"] <= m.get("checked_at_utc", "") <= run["done_utc"]:
                during.append({"checked_at_utc": m["checked_at_utc"], "manual": m.get("manual"),
                               "auto_n": len(m.get("auto") or []), "error": bool(m.get("error"))})
    run["caption_checks_during"] = during
    seen = (before.get("manual") or before.get("auto") or after.get("manual") or after.get("auto")
            or any(c["manual"] or c["auto_n"] for c in during))
    if seen and run.get("video_id", "").startswith("ytb26-") and a.video_id[6] in "cp":
        run["caption_status_label"] = "ambiguous_caption_status"
    path.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"finished": str(path.relative_to(ROOT)), "outcome": a.outcome,
                      "caption_state_stable": run["caption_state_stable"]}))


if __name__ == "__main__":
    main()
