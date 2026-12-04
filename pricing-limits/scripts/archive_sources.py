"""Ask the Internet Archive (Wayback Machine) to save every source URL and record the snapshot.

Our own source captures (evidence/capture_manifest.csv) are hashed but not redistributed, so a
reader without a copy cannot check them. A Wayback snapshot is an independent, public copy taken
by a third party; anyone can open it. Snapshots are requested anonymously through the public
Save Page Now endpoint, one URL at a time with a pause between requests.

Output: evidence/wayback_snapshots.csv (url, requested_at_utc, snapshot_url, snapshot_timestamp,
result). A failed or refused save is recorded, not hidden.
"""
from __future__ import annotations

import csv
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "wayback_snapshots.csv"
USER_AGENT = "LongScribeBenchmarkEvidence/1.3 (+https://longscribe.com/research/ai-transcription-pricing-benchmark/)"
PAUSE_SECONDS = 20


def source_urls() -> list[str]:
    with (ROOT / "evidence" / "capture_manifest.csv").open(encoding="utf-8") as handle:
        return [row["url"] for row in csv.DictReader(handle)]


def save(url: str) -> dict:
    requested = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    request = urllib.request.Request("https://web.archive.org/save/" + url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            final = response.geturl()
            location = response.headers.get("Content-Location") or ""
    except urllib.error.HTTPError as exc:
        return dict(url=url, requested_at_utc=requested, snapshot_url="", snapshot_timestamp="",
                    result=f"http_{exc.code}")
    except Exception as exc:  # network failure is recorded, not hidden
        return dict(url=url, requested_at_utc=requested, snapshot_url="", snapshot_timestamp="",
                    result=type(exc).__name__)
    path = location if location.startswith("/web/") else final.replace("https://web.archive.org", "")
    match = re.match(r"/web/(\d{14})", path)
    if not match:
        return dict(url=url, requested_at_utc=requested, snapshot_url="", snapshot_timestamp="",
                    result="no_snapshot_in_response")
    return dict(url=url, requested_at_utc=requested, snapshot_url=f"https://web.archive.org/web/{match.group(1)}/{url}",
                snapshot_timestamp=match.group(1), result="saved")


def main() -> int:
    done: dict[str, dict] = {}
    if OUT.exists():
        with OUT.open(encoding="utf-8") as handle:
            done = {r["url"]: r for r in csv.DictReader(handle) if r["result"] == "saved"}
    rows = []
    for url in source_urls():
        if url in done:
            rows.append(done[url])
            continue
        row = save(url)
        rows.append(row)
        print(row["result"], url, file=sys.stderr, flush=True)
        time.sleep(PAUSE_SECONDS)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    saved = sum(r["result"] == "saved" for r in rows)
    print(f"wayback_snapshots.csv: {saved}/{len(rows)} saved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
