#!/usr/bin/env python3
"""Score public30 product outputs (protocol v3.1, PROTOCOL_PUBLIC30.md).

Each run directory holds the product's raw export (SRT, VTT or TXT) and a
run.json describing the product, settings and timing. Output: results.json
with global WER (primary), per-corpus and per-clip WER, and paired bootstrap
95% intervals.

Usage:
  python scripts/score_public30.py benchmarks/transcription/v3/public30/runs
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import jiwer
import numpy as np
from whisper_normalizer.english import EnglishTextNormalizer

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "benchmarks/transcription/v3/public30"
MANIFEST = BASE / "dataset_manifest.public30.json"
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261128
NORMALIZER = EnglishTextNormalizer()
TIME_RE = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")


def norm(text: str) -> str:
    return " ".join(NORMALIZER(text).split())


def _seconds(h: str | None, m: str, s: str, frac: str) -> float:
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(frac.ljust(3, "0")[:3]) / 1000


def parse_cues(text: str) -> list[tuple[float, float, str]]:
    """Parse SRT or VTT into (start, end, text) cues."""
    cues = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("﻿", ""))
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        for i, line in enumerate(lines):
            m = TIME_RE.search(line)
            if m:
                g = m.groups()
                body = " ".join(lines[i + 1:])
                body = re.sub(r"<[^>]+>", " ", body)  # VTT voice/style tags
                cues.append((_seconds(*g[:4]), _seconds(*g[4:]), body))
                break
    return cues


def plain_text(path: Path) -> tuple[str, list[tuple[float, float, str]] | None]:
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() in {".srt", ".vtt"}:
        cues = parse_cues(raw)
        if not cues:
            raise ValueError(f"no timed cues in {path}")
        return " ".join(c[2] for c in cues), cues
    return raw, None


def wer_parts(ref: str, hyp: str) -> dict:
    if not ref:
        raise ValueError("empty reference")
    out = jiwer.process_words(ref, hyp if hyp else "")
    n = out.hits + out.substitutions + out.deletions
    return {"wer": (out.substitutions + out.deletions + out.insertions) / n,
            "S": out.substitutions, "D": out.deletions, "I": out.insertions, "N": n}


def assign_to_clips(cues, clips) -> list[str]:
    """Assign each cue to the clip containing its midpoint (nearest if in a gap)."""
    buckets = [[] for _ in clips]
    for start, end, text in cues:
        mid = (start + end) / 2
        best = min(range(len(clips)), key=lambda i: (
            0 if clips[i]["combined_start_s"] <= mid <= clips[i]["combined_end_s"]
            else min(abs(mid - clips[i]["combined_start_s"]), abs(mid - clips[i]["combined_end_s"]))))
        buckets[best].append(text)
    return [" ".join(b) for b in buckets]


def aligned_per_clip(refs: list[str], hyp: str, clips) -> tuple[list[dict], dict]:
    """Per-clip errors from ONE global alignment of the whole hypothesis to the concatenated
    references; no timestamps are used. A substitution/deletion counts for the clip that owns
    the reference word; an insertion counts for the clip of the preceding reference word.
    Sums equal the global S/D/I exactly. Reported next to the pre-registered timestamp method."""
    ref_words = []
    owner = []
    for ci, r in enumerate(refs):
        w = norm(r).split()
        ref_words.extend(w)
        owner.extend([ci] * len(w))
    out = jiwer.process_words(" ".join(ref_words), hyp if hyp else "")
    stats = [{"S": 0, "D": 0, "I": 0, "N": 0} for _ in refs]
    for ci in owner:
        stats[ci]["N"] += 1
    for ch in out.alignments[0]:
        if ch.type == "substitute":
            for k in range(ch.ref_start_idx, ch.ref_end_idx):
                stats[owner[k]]["S"] += 1
        elif ch.type == "delete":
            for k in range(ch.ref_start_idx, ch.ref_end_idx):
                stats[owner[k]]["D"] += 1
        elif ch.type == "insert":
            ci = owner[max(ch.ref_start_idx - 1, 0)]
            stats[ci]["I"] += ch.hyp_end_idx - ch.hyp_start_idx
    per = []
    for clip, st in zip(clips, stats):
        e = st["S"] + st["D"] + st["I"]
        per.append({"clip_id": clip["clip_id"], "group": clip["group"], **st, "wer": e / st["N"] if st["N"] else 0.0})
    groups = {}
    for g in dict.fromkeys(c["group"] for c in clips):
        rows = [p for p in per if p["group"] == g]
        e = sum(p["S"] + p["D"] + p["I"] for p in rows)
        n = sum(p["N"] for p in rows)
        groups[g] = {"wer": e / n, "N": n, "errors": e}
    return per, groups


def score_run(run_dir: Path, manifest: dict, refs: list[str]) -> dict:
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    result = {"product": meta["product"], "configuration": meta.get("configuration"),
              "run_dir": run_dir.resolve().relative_to(BASE).as_posix(), "outcome": meta["outcome"]}
    if meta["outcome"] != "completed":
        return result
    export = run_dir / meta["export_file"]
    result["export_sha256"] = sha256(export.read_bytes()).hexdigest()
    text, cues = plain_text(export)
    full_ref = norm(" ".join(refs))
    result["global"] = wer_parts(full_ref, norm(text))
    patterns = meta.get("promo_strip_regexes")
    if patterns:
        # Free-plan promo lines inserted by the product itself. Primary result stays
        # as delivered; this second figure is reported next to it, never instead of it.
        stripped = text
        for pat in patterns:
            stripped = re.sub(pat, " ", stripped, flags=re.I)
        result["global_without_promo"] = wer_parts(full_ref, norm(stripped))
    if cues is None:
        result["per_clip"] = None
        return result
    clip_hyps = assign_to_clips(cues, manifest["clips"])
    per = []
    for clip, ref, hyp in zip(manifest["clips"], refs, clip_hyps):
        part = wer_parts(norm(ref), norm(hyp))
        per.append({"clip_id": clip["clip_id"], "group": clip["group"], **part})
    result["per_clip"] = per
    groups = {}
    for g in dict.fromkeys(c["group"] for c in manifest["clips"]):
        rows = [p for p in per if p["group"] == g]
        e = sum(p["S"] + p["D"] + p["I"] for p in rows)
        n = sum(p["N"] for p in rows)
        groups[g] = {"wer": e / n, "N": n, "errors": e}
    result["per_group"] = groups
    per_a, groups_a = aligned_per_clip(refs, norm(text), manifest["clips"])
    result["per_clip_aligned"] = per_a
    result["per_group_aligned"] = groups_a
    errors = np.array([p["S"] + p["D"] + p["I"] for p in per], dtype=float)
    words = np.array([p["N"] for p in per], dtype=float)
    result["clip_sum_wer"] = float(errors.sum() / words.sum())
    return result


def bootstrap(results: list[dict], n_clips: int) -> None:
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    idx = rng.integers(0, n_clips, size=(BOOTSTRAP_DRAWS, n_clips))
    scored = [r for r in results if r.get("per_clip")]
    mats = {}
    for r in scored:
        e = np.array([p["S"] + p["D"] + p["I"] for p in r["per_clip"]], dtype=float)
        n = np.array([p["N"] for p in r["per_clip"]], dtype=float)
        draws = e[idx].sum(axis=1) / n[idx].sum(axis=1)
        mats[r["configuration"] or r["product"]] = draws
        r["clip_sum_wer_ci95"] = [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]
    pairs = []
    names = list(mats)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            diff = mats[a] - mats[b]
            lo, hi = float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5))
            pairs.append({"a": a, "b": b, "wer_diff_a_minus_b_ci95": [lo, hi],
                          "distinguishable": not (lo <= 0 <= hi)})
    return pairs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", type=Path)
    ap.add_argument("--out", type=Path, default=BASE / "results.public30.json")
    args = ap.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    refs = []
    for clip in manifest["clips"]:
        path = BASE / clip["reference_file"]
        if sha256(path.read_bytes()).hexdigest() != clip["reference_sha256"]:
            raise SystemExit(f"reference changed: {path}")
        refs.append(path.read_text(encoding="utf-8").strip())
    results = [score_run(d, manifest, refs) for d in sorted(args.runs.iterdir())
               if (d / "run.json").is_file()]
    pairs = bootstrap(results, len(refs))
    out = {
        "benchmark": manifest["benchmark"], "manifest_sha256":
            sha256(MANIFEST.read_bytes()).hexdigest(),
        "combined_wav_sha256": manifest["combined_wav"]["sha256"],
        "normalizer": "whisper-normalizer==0.1.12 EnglishTextNormalizer",
        "wer_library": f"jiwer=={jiwer.__version__}" if hasattr(jiwer, "__version__") else "jiwer==3.1.0",
        "bootstrap": {"draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED, "unit": "clip"},
        "results": results, "paired_differences": pairs,
    }
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8", newline="\n")
    for r in results:
        g = r.get("global", {})
        print(f"{(r['configuration'] or r['product']):40s} {r['outcome']:10s} "
              f"WER={g.get('wer', float('nan')):.4f} CI={r.get('clip_sum_wer_ci95')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
