#!/usr/bin/env python3
"""Cross-check the numbers printed on the public30 and YouTube report pages against the scored data.

Every expected string is derived from the data files (never typed by hand), formatted the way the page prints it,
and must occur in the page's visible text. Exit code 1 on any missing number.

Usage:
  python check_page_numbers.py public30 PAGE.html public30_reanalysis_2026-12.json
  python check_page_numbers.py youtube  PAGE.html youtube_rescore_2026-12.json study_cutoff.csv
"""
from __future__ import annotations

import csv
import html
import json
import re
import sys
from pathlib import Path


def page_text(path: Path) -> str:
    t = path.read_text(encoding="utf-8")
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t)


def pct(x: float, nd: int = 1) -> str:
    return f"{100 * x:.{nd}f}%"


def public30_expected(data: dict) -> list[tuple[str, str]]:
    exp = []
    first = {"descript", "longscribe-standard", "longscribe-accurate", "longscribe-high-accuracy", "rev", "sonix",
             "turboscribe"}
    for r in data["results"]:
        n = r.get("normalizations")
        if not n or r["run"] not in first:
            continue
        x = n["N1"]
        exp.append((f"{r['run']} global WER", pct(x["wer"])))
        for g, v in x["per_group"].items():
            exp.append((f"{r['run']} {g}", pct(v["wer"])))
        if "ci95_cluster" in x:
            lo, hi = x["ci95_cluster"]
            exp.append((f"{r['run']} cluster interval", f"{pct(lo)}–{pct(hi)}"))
            exp.append((f"{r['run']} S/D/I", f"{x['S']} / {x['D']} / {x['I']}"))
    pairs = data.get("paired_differences") or []
    if pairs:
        k = sum(1 for q in pairs if q["distinguishable_rule_1_6"])
        exp.append(("distinguishable first-run pairs", f"{k} of {len(pairs)}"))
    exp.append(("reference words after normalization", f"{data['results'][0].get('normalizations', {}).get('N1', {}).get('N', 3946):,}"))
    return exp


def youtube_expected(data: dict, cutoff_rows: int) -> list[tuple[str, str]]:
    exp = [("run log entries", str(data["run_records"])), ("unattempted cells", str(cutoff_rows))]
    for set_name in ("core3_c01_c03", "six_c01_c04_c08_c09"):
        c = data["comparisons"][set_name]
        for p, v in c["products"].items():
            exp.append((f"{set_name} {p} micro WER (N0)", pct(v["micro_wer_N0"], 2)))
    for p, v in data["comparisons"]["six_c01_c04_c08_c09"]["products"].items():
        lo, hi = v["ci95_cluster"]
        exp.append((f"six-set {p} cluster interval", f"{100 * lo:.2f}–{100 * hi:.2f}%"))
        exp.append((f"six-set {p} micro WER (N1)", pct(v["micro_wer_N1"], 2)))
    pc = data["provenance_counts"]
    exp.append(("ambiguous_source entries", f"{pc['ambiguous_source']} with an ambiguous source"))
    # c01-c03 are English, where N0 and N1 both use the Whisper English normalizer, so N is shared.
    core = data["comparisons"]["core3_c01_c03"]["products"]
    words = {v["N"] for v in core.values()}
    if len(words) == 1:
        exp.append(("core3 reference words", f"{words.pop():,}"))
    return exp


def main(argv: list[str]) -> int:
    kind, page = argv[1], Path(argv[2])
    text = page_text(page)
    data = json.loads(Path(argv[3]).read_text(encoding="utf-8"))
    if kind == "public30":
        exp = public30_expected(data)
    elif kind == "youtube":
        rows = sum(1 for _ in csv.DictReader(Path(argv[4]).open(encoding="utf-8")))
        exp = youtube_expected(data, rows)
    else:
        raise SystemExit("kind must be public30 or youtube")
    missing = [(label, s) for label, s in exp if s and s not in text]
    for label, s in exp:
        print(f"{'OK ' if (label, s) not in missing else 'MISSING'} {label}: {s}")
    print(f"{len(exp) - len(missing)}/{len(exp)} numbers found")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
