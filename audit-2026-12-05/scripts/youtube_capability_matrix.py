"""Functional capability matrix of the YouTube benchmark: declared vs observed (post-hoc, added 2026-12-05).

Every observed value is computed from the released run matrix (youtube_matrix_2026-12.csv) and the scored runs
(youtube_rescore_2026-12.json); declared values come from the published tools manifest. Nothing is re-run and no
score is changed. A value is "yes (k of n)" when k of n applicable attempted entries showed the capability,
"no (0 of n)" when n applicable entries were attempted and none showed it, and "not tested" when no applicable
entry was attempted. Unattempted entries (not_tested, not_tested_due_to_quota) never count as attempts.

This is a description of what was observed on the test dates, not a ranking; no score is combined across columns.

Usage: youtube_capability_matrix.py <matrix.csv> <rescore.json> <tools_manifest.csv> <dataset_manifest.csv>
       <realworld_set.csv> <out.csv>
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

UNATTEMPTED = {"not_tested", "not_tested_due_to_quota"}
TEXT = {"completed", "partial"}
LONG_SECONDS = 1800.0
LANGUAGE_WER_LIMIT = 0.5  # N1 WER at or below this on a non-English reference counts as the original language kept

COLUMNS = [
    ("url_accepted", "Accepted the YouTube URL"),
    ("complete_transcript", "Complete transcript"),
    ("without_captions", "Complete transcript of a video with no caption track"),
    ("caption_video", "Complete transcript of a video with captions"),
    ("long_video", "Complete transcript of a 30+ minute video"),
    ("non_english_kept", "Complete non-English transcript in the original language (N1 WER <= 50%)"),
    ("paywall", "Paywall or upgrade prompt"),
    ("quota", "Quota or daily limit hit"),
]


def read_csv(path: str) -> list[dict]:
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def ratio(hits: int, n: int) -> str:
    if n == 0:
        return "not tested"
    return f"yes ({hits} of {n})" if hits else f"no (0 of {n})"


def build(matrix, scored, tools, videos, realworld):
    info = {}
    for v in videos:
        info[v["video_id"]] = (v["caption_state"], v["language"], float(v["duration_s"]))
    for r in realworld:
        info[r["id"]] = ("public", "", float(r["duration_s"]))
    score = {(s["product_key"], s["video_id"]): s for s in scored}
    manifest = {t["product_key"]: t for t in tools}
    out = []
    for key in sorted({r["product_key"] for r in matrix}, key=lambda k: int(manifest[k]["order"]) if k in manifest else 999):
        rows = [r for r in matrix if r["product_key"] == key]
        tried = [r for r in rows if r["outcome"] not in UNATTEMPTED]
        link = manifest.get(key, {}).get("expected_path", "")
        url_rows = [r for r in tried if "link" in link]

        def complete(r):
            s = score.get((key, r["video_id"]))
            return r["outcome"] == "completed" and (s is None or s.get("complete", True))

        def meta(r):
            return info.get(r["video_id"], ("", "", 0.0))

        no_caption = [r for r in tried if r["provenance"] == "audio_no_caption_track"]
        with_caption = [r for r in tried if meta(r)[0] in ("human", "auto")]
        long_rows = [r for r in tried if meta(r)[2] >= LONG_SECONDS]
        foreign = [r for r in tried if meta(r)[1] not in ("", "en") and (key, r["video_id"]) in score and complete(r)]
        kept = [r for r in foreign if score[(key, r["video_id"])]["N1"]["wer"] <= LANGUAGE_WER_LIMIT]
        accounts = sorted({r["account"] for r in tried}) or ["-"]
        row = {
            "product_key": key,
            "product": manifest.get(key, {}).get("product", key),
            "family": rows[0]["family"],
            "declared_path": link or "not stated",
            "declared_category": manifest.get(key, {}).get("category_claimed", "not stated"),
            "entries": len(rows),
            "attempted": len(tried),
            "account_used": "/".join(accounts),
            "url_accepted": ratio(sum(r["outcome"] not in ("unsupported_url", "blocked_tester_action") for r in url_rows),
                                  len(url_rows)) if "link" in link else "file only",
            "complete_transcript": ratio(sum(map(complete, tried)), len(tried)),
            "without_captions": ratio(sum(map(complete, no_caption)), len(no_caption)),
            "caption_video": ratio(sum(map(complete, with_caption)), len(with_caption)),
            "long_video": ratio(sum(map(complete, long_rows)), len(long_rows)),
            "non_english_kept": (ratio(len(kept), len(foreign)) if foreign else
                                 "no complete transcript" if any(meta(r)[1] not in ("", "en") for r in tried)
                                 else "not tested"),
            "paywall": ratio(sum(r["outcome"] == "paywall" for r in tried), len(tried)),
            "quota": ratio(sum(r["outcome"] == "quota_exceeded" for r in tried), len(tried)),
        }
        out.append(row)
    return out


def main(argv):
    matrix = read_csv(argv[1])
    scored = json.loads(Path(argv[2]).read_text(encoding="utf-8"))["scored"]
    rows = build(matrix, scored, read_csv(argv[3]), read_csv(argv[4]), read_csv(argv[5]))
    with Path(argv[6]).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} products")


if __name__ == "__main__":
    main(sys.argv)
