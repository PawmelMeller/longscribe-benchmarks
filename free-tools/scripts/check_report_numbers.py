#!/usr/bin/env python3
"""Check that every WER in report/free-tools-benchmark.html matches results/final_results.csv,
and that the visible FAQ matches the FAQPage JSON-LD word for word.

Usage: python scripts/check_report_numbers.py [report.html]
Exit code 0 when every expected value is found in the right bar or table row, 1 otherwise.
"""
from __future__ import annotations

import csv
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "report" / "free-tools-benchmark.html"
RESULTS = ROOT / "results" / "final_results.csv"
# supplemental LongScribe Free Test A rows (D-022, D-023): results file -> row label prefix
SUPPLEMENTAL = {
    ROOT / "results" / "testA_longscribe_free_primary.csv": "LongScribe Free (publisher supplemental",
    ROOT / "results" / "testA_longscribe_free_postfix_primary.csv": "LongScribe Free after fix (publisher supplemental",
}

# product id in final_results.csv -> label used on the page
A_LABELS = {
    "clipchamp/primary": "Clipchamp", "riverside/primary": "Riverside", "turboscribe/primary": "TurboScribe",
    "buzz/controlled": "Buzz small", "whispercpp/controlled": "whisper.cpp small",
    "fasterwhisper-xxl/controlled": "Faster-Whisper small", "buzz/primary": "Buzz tiny",
    "whisperweb/primary": "Whisper Web", "longscribe-admin/primary": "LongScribe (publisher result",
}
A_COLUMN = {"A-en": 1, "A-es": 2, "A-pl": 3}
B_LABELS = {
    "clipchamp": "Clipchamp", "turboscribe": "TurboScribe", "fasterwhisper-xxl-small-cpu": "Faster-Whisper small",
    "buzz-controlled": "Buzz small", "riverside": "Riverside (incomplete)", "whisperweb-primary": "Whisper Web tiny",
    "buzz-primary": "Buzz tiny", "whispercpp": "whisper.cpp small", "longscribe-admin-ha": "LongScribe High Accuracy",
    "longscribe-admin-fast": "LongScribe Fastest", "elevenlabs-demo": "ElevenLabs demo",
}
C_LABELS = {
    "clipchamp/60m": ("Clipchamp", "60 min"), "fasterwhisper-xxl/60m": ("Faster-Whisper small", "60 min"),
    "whispercpp/60m": ("whisper.cpp small", "60 min"), "buzz-controlled/60m": ("Buzz small", "60 min"),
    "buzz-primary/60m": ("Buzz tiny", "60 min"), "riverside/60m": ("Riverside", "60 min"),
    "whisperweb/29m59s": ("Whisper Web tiny", "29:59"), "turboscribe/29m59s": ("TurboScribe", "29:59"),
    "turboscribe/30m01s": ("TurboScribe", "30:01"), "longscribe-admin-fast/60m": ("LongScribe Fastest", "60 min"),
    "longscribe-admin-high-accuracy/60m/postfix": ("LongScribe High Accuracy", "60 min, after fix"),
}


def text(cell: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", cell)).split())


def main() -> int:
    page = REPORT.read_text(encoding="utf-8")
    bars = {text(lbl): val for lbl, val in re.findall(
        r'<div class="bar[^"]*"><span>(.*?)</span>.*?<b>([\d.]+)%</b></div>', page)}
    rows = [[text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
            for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S)]
    rows = [r for r in rows if r]
    problems, checked = [], 0
    with RESULTS.open(encoding="utf-8") as f:
        results = list(csv.DictReader(f))
    for r in results:
        test, prod, want = r["test"], r["product"], f"{float(r['wer_pct']):.1f}%"
        if test in A_COLUMN:
            label = A_LABELS[prod]
            hit = [row for row in rows if len(row) == 5 and row[0].startswith(label)] if label.startswith("LongScribe") else \
                  [row for row in rows if len(row) == 5 and row[0].startswith(label) and not row[0].startswith("LongScribe")]
            got = hit[0][A_COLUMN[test]] if hit else None
        elif test == "B":
            label = B_LABELS[prod]
            got = next((v + "%" for k, v in bars.items() if k.rstrip("*†") == label), None)
        else:
            label, length = C_LABELS[prod]
            hit = [row for row in rows if len(row) == 6 and row[0].rstrip("*†") == label and row[1] == length]
            got = hit[0][2] if hit else None
        checked += 1
        if got != want:
            problems.append(f"{test:9} {prod:45} expected {want:7} page {got}")
    # supplemental LongScribe Free Test A rows, not part of the frozen table
    for path, prefix in SUPPLEMENTAL.items():
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                want = f"{float(r['wer']) * 100:.1f}%"
                hit = [row for row in rows if len(row) == 5 and row[0].startswith(prefix)]
                got = hit[0][A_COLUMN["A-" + r["lang"]]] if hit else None
                checked += 1
                if got != want:
                    problems.append(f"A-{r['lang']:7} {r['product']} expected {want:7} page {got}")
    # supplemental Test C row (D-024 superseded on the page by D-025)
    with (ROOT / "results" / "testC_longscribe_admin_fast_vadfix.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            want = f"{float(r['wer_pct']):.1f}%"
            hit = [row for row in rows if len(row) == 6 and row[0].rstrip("*†") == "LongScribe Fastest after fix"
                   and row[1] == "60 min, after fix"]
            got = hit[0][2] if hit else None
            checked += 1
            if got != want:
                problems.append(f"C-60m00s  {r['product']} expected {want:7} page {got}")
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))
    faq = next(g for g in ld["@graph"] if g["@type"] == "FAQPage")["mainEntity"]
    shown = re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>",
                       re.search(r'<section id="faq">(.*?)</section>', page, re.S).group(1), re.S)
    if len(shown) != len(faq):
        problems.append(f"FAQ: {len(shown)} visible questions, {len(faq)} in JSON-LD")
    for (q, a), e in zip(shown, faq):
        checked += 1
        if text(q) != e["name"] or text(a) != e["acceptedAnswer"]["text"]:
            problems.append(f"FAQ text differs from JSON-LD: {text(q)}")
    for p in problems:
        print("MISMATCH", p)
    print(f"checked {checked} values, {len(problems)} mismatches")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
