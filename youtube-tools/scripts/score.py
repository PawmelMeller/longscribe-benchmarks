#!/usr/bin/env python3
"""Score YouTube Transcription Tools Benchmark runs (protocol v1.0.0, PROTOCOL.md Section 8).

Layout:
  runs/<product-key>/<video-id>/run.json        run record (outcome, timing, exports, caption checks)
  runs/<product-key>/<video-id>/<raw export>    exact bytes saved from the product (SRT/VTT/TXT/...)

run.json fields used here: product, product_key, category, video_id, outcome, raw_file (name of the raw export,
or null), account ("none" | "free" | "admin" | "paid"), processing_seconds (or null), timing_comparable (bool),
caption_state_before / caption_state_after ({"manual": [...], "auto": [...]}).

Output: results.json (per run + aggregates) and results.csv (per run). Nothing is written back into runs/.

Usage:
  python score.py --manifest ../dataset_manifest.json --refs <dir with *.ref.txt> --runs ../runs --out ../results
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from pathlib import Path

import jiwer
from whisper_normalizer.english import EnglishTextNormalizer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transcription_metrics import normalize_text as asr_text_v1  # noqa: E402

EN_NORMALIZER = EnglishTextNormalizer()
BOOTSTRAP_DRAWS = 10_000
BOOTSTRAP_SEED = 20261130
COMPLETE_MAX_DELETION_SHARE = 0.20
COMPLETE_MIN_TIME_COVERAGE = 0.90
LOOP_MIN_REPEATS = 8
LOOP_MAX_INSERTION_SHARE = 0.25
TIME_RE = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")


def _seconds(h, m, s, frac) -> float:
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(frac.ljust(3, "0")[:3]) / 1000


def parse_cues(text: str) -> list[tuple[float, float, str]]:
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("﻿", "")):
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        for i, line in enumerate(lines):
            m = TIME_RE.search(line)
            if m:
                g = m.groups()
                body = re.sub(r"<[^>]+>", " ", " ".join(lines[i + 1:]))
                cues.append((_seconds(*g[:4]), _seconds(*g[4:]), body))
                break
    return cues


def hypothesis_text(path: Path) -> tuple[str, float | None]:
    """Return plain text and the end time of the last cue (None without timestamps)."""
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() in {".srt", ".vtt"}:
        cues = parse_cues(raw)
        if not cues:
            raise ValueError(f"no timed cues in {path}")
        return " ".join(c[2] for c in cues), max(c[1] for c in cues)
    return raw, None


def normalize(text: str, language: str) -> str:
    if language == "en":
        return " ".join(EN_NORMALIZER(text).split())
    return asr_text_v1(text)


def word_errors(ref: str, hyp: str) -> dict:
    if not ref.split():
        raise ValueError("empty reference")
    if not hyp.split():
        n = len(ref.split())
        return {"S": 0, "D": n, "I": 0, "N": n}
    out = jiwer.process_words(ref, hyp)
    return {"S": out.substitutions, "D": out.deletions, "I": out.insertions,
            "N": out.hits + out.substitutions + out.deletions}


def char_errors(ref: str, hyp: str) -> dict:
    r, h = ref.replace(" ", ""), hyp.replace(" ", "")
    if not h:
        return {"errors": len(r), "N": len(r)}
    out = jiwer.process_characters(r, h)
    return {"errors": out.substitutions + out.deletions + out.insertions,
            "N": out.hits + out.substitutions + out.deletions}


def longest_repeat_run(words: list[str], max_n: int = 4) -> int:
    """Longest number of consecutive repetitions of any 1..max_n-gram."""
    best = 1
    for n in range(1, max_n + 1):
        i = 0
        while i + 2 * n <= len(words):
            reps = 1
            while i + (reps + 1) * n <= len(words) and words[i + reps * n:i + (reps + 1) * n] == words[i:i + n]:
                reps += 1
            best = max(best, reps)
            i += max(1, (reps - 1) * n) if reps > 1 else 1
    return best


def score_run(run: dict, raw_path: Path | None, ref_text: str, video: dict) -> dict:
    lang = video["language"]
    row = {k: run.get(k) for k in ("product", "product_key", "category", "video_id", "outcome", "account",
                                   "processing_seconds", "timing_comparable")}
    row.update({"caption_state": video["caption_state"], "language": lang, "duration_s": video["duration_s"]})
    if raw_path is None:
        row.update({"scored": False})
        return row
    hyp_raw, last_cue = hypothesis_text(raw_path)
    ref_n, hyp_n = normalize(ref_text, lang), normalize(hyp_raw, lang)
    we = word_errors(ref_n, hyp_n)
    sec = word_errors(asr_text_v1(ref_text), asr_text_v1(hyp_raw)) if lang == "en" else None
    ce = char_errors(asr_text_v1(ref_text), asr_text_v1(hyp_raw))
    hyp_words = hyp_n.split()
    time_cov = (last_cue / video["duration_s"]) if last_cue is not None else None
    deletion_share = we["D"] / we["N"]
    complete = deletion_share <= COMPLETE_MAX_DELETION_SHARE and (
        time_cov is None or time_cov >= COMPLETE_MIN_TIME_COVERAGE)
    repeats = longest_repeat_run(hyp_words)
    row.update({
        "scored": True, **we, "wer": (we["S"] + we["D"] + we["I"]) / we["N"],
        "wer_asr_text_v1": ((sec["S"] + sec["D"] + sec["I"]) / sec["N"]) if sec else None,
        "cer": ce["errors"] / ce["N"], "cer_errors": ce["errors"], "cer_N": ce["N"],
        "word_coverage": len(hyp_words) / we["N"], "deletion_share": deletion_share,
        "time_coverage": time_cov, "complete": complete, "longest_repeat_run": repeats,
        "loop_flag": repeats >= LOOP_MIN_REPEATS or we["I"] / we["N"] > LOOP_MAX_INSERTION_SHARE,
    })
    return row


def caption_ok(run: dict, state: str) -> bool:
    """Test C eligibility: a 'none' video must show no track before and after the run."""
    if state != "none":
        return True
    checks = [run.get("caption_state_before"), run.get("caption_state_after")]
    return all(c is not None and not c.get("manual") and not c.get("auto") for c in checks)


def micro_wer(rows: list[dict]) -> float:
    n = sum(r["N"] for r in rows)
    return sum(r["S"] + r["D"] + r["I"] for r in rows) / n


def bootstrap(per_product: dict[str, dict[str, dict]], videos: list[str]) -> dict:
    """Percentile CI over videos for each product and paired differences, on a common video set."""
    rng = random.Random(BOOTSTRAP_SEED)
    draws = [[videos[rng.randrange(len(videos))] for _ in videos] for _ in range(BOOTSTRAP_DRAWS)]
    out = {}
    for p, by_vid in per_product.items():
        vals = sorted(micro_wer([by_vid[v] for v in d]) for d in draws)
        out[p] = {"wer": micro_wer([by_vid[v] for v in videos]),
                  "ci95": [vals[int(0.025 * BOOTSTRAP_DRAWS)], vals[int(0.975 * BOOTSTRAP_DRAWS) - 1]]}
    names = sorted(per_product)
    pairs = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            diffs = sorted(micro_wer([per_product[a][v] for v in d]) - micro_wer([per_product[b][v] for v in d])
                           for d in draws)
            pairs[f"{a} - {b}"] = [diffs[int(0.025 * BOOTSTRAP_DRAWS)], diffs[int(0.975 * BOOTSTRAP_DRAWS) - 1]]
    return {"videos": videos, "draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED, "products": out, "paired_diff_ci95": pairs}


def aggregate(rows: list[dict]) -> dict:
    """Test B accuracy aggregate on the main no-caption 10-minute set (protocol Section 9)."""
    main = {"ytb26-c01", "ytb26-c02", "ytb26-c03", "ytb26-c04", "ytb26-c08", "ytb26-c09", "ytb26-c10"}
    ranked = [r for r in rows if r.get("scored") and r["video_id"] in main and r["complete"]
              and r.get("account") in {"none", "free"} and r.get("test_c_eligible")]
    per_product: dict[str, dict[str, dict]] = {}
    for r in ranked:
        per_product.setdefault(r["product_key"], {})[r["video_id"]] = r
    eligible = {p: v for p, v in per_product.items() if len(v) >= 6}
    common = sorted(set.intersection(*(set(v) for v in eligible.values()))) if eligible else []
    result = {"main_set": sorted(main), "eligible_products": sorted(eligible), "common_videos": common}
    if len(common) >= 2 and eligible:
        result["bootstrap"] = bootstrap({p: v for p, v in eligible.items()}, common)
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--refs", type=Path, required=True)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    videos = {v["video_id"]: v for v in json.loads(args.manifest.read_text(encoding="utf-8"))["videos"]}
    rows = []
    for run_json in sorted(args.runs.glob("*/*/run.json")):
        run = json.loads(run_json.read_text(encoding="utf-8"))
        if run["video_id"] not in videos:  # real-world functional set (r01-r03): no reference, never scored
            rows.append({k: run.get(k) for k in ("product", "product_key", "video_id", "outcome")}
                        | {"scored": False, "functional_only": True,
                           "run_path": str(run_json.parent.relative_to(args.runs)).replace("\\", "/")})
            continue
        video = videos[run["video_id"]]
        ref = (args.refs / f"{run['video_id']}.ref.txt").read_text(encoding="utf-8")
        # hypothesis_file: text-only copy of a copied-text export whose UI timestamps were stripped mechanically
        # (amendment v1.1.0); the raw export stays in raw_file.
        scored_name = run.get("hypothesis_file") or run.get("raw_file")
        raw = run_json.parent / scored_name if scored_name else None
        row = score_run(run, raw, ref, video)
        row["test_c_eligible"] = caption_ok(run, video["caption_state"])
        row["run_path"] = str(run_json.parent.relative_to(args.runs)).replace("\\", "/")
        rows.append(row)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(json.dumps({"protocol": "1.0.0", "runs": rows, "accuracy": aggregate(rows)},
                                                      indent=2, ensure_ascii=False), encoding="utf-8")
    fields = sorted({k for r in rows for k in r})
    with (args.out / "results.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} runs scored -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
