"""Shared scoring helpers for the 2026-12 benchmark extension (PROTOCOL_EXTENSIONS_2026-12.md).

Standalone: depends only on jiwer==3.1.0, numpy and whisper-normalizer==0.1.12.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

import jiwer
import numpy as np
from whisper_normalizer.basic import BasicTextNormalizer
from whisper_normalizer.english import EnglishTextNormalizer

_EN = EnglishTextNormalizer()
_BASIC = BasicTextNormalizer()

TIME_RE = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")

# N3 format cleaning (section 1.10). Applied to every product identically.
_SPEAKER_PREFIX = re.compile(r"(?m)^\s*(?:speaker\s*\d+|unknown|[A-Z][\w .'-]{0,30})\s*:\s+")
_INLINE_TS = re.compile(r"\[?\(?\b\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?\b\)?\]?(?:\s*-->\s*\[?\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?\]?)?")
_SOUND_TAG = re.compile(r"\[[^\]]{1,40}\]|\((?:music|laughs?|laughter|applause|inaudible|silence|noise)[^)]{0,20}\)", re.I)


def _seconds(h, m, s, frac) -> float:
    return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(frac.ljust(3, "0")[:3]) / 1000


def parse_cues(text: str) -> list[tuple[float, float, str]]:
    """Parse SRT/VTT into (start, end, text). Identical to the historical public30 parser."""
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


def export_text(raw: str, suffix: str) -> str:
    """Text of an export: cue bodies for SRT/VTT, the file as-is otherwise."""
    if suffix.lower() in {".srt", ".vtt"}:
        cues = parse_cues(raw)
        if cues:
            return "\n".join(c[2] for c in cues)
    return raw


def n1(text: str, lang: str = "en") -> str:
    f = _EN if lang == "en" else _BASIC
    return " ".join(f(text).split())


def n2(text: str, lang: str = "en") -> str:
    t = unicodedata.normalize("NFKC", text).lower()
    t = re.sub(r"(?<=\w)['’](?=\w)", "\u0000", t)
    t = re.sub(r"[^\w\s\u0000]", " ", t)
    t = t.replace("\u0000", "'")
    return " ".join(t.split())


def format_clean(text: str) -> str:
    t = _SPEAKER_PREFIX.sub(" ", text)
    t = _INLINE_TS.sub(" ", t)
    t = _SOUND_TAG.sub(" ", t)
    return t


def n3(text: str, lang: str = "en") -> str:
    return n1(format_clean(text), lang)


NORMALIZERS = {"N1": n1, "N2": n2, "N3": n3}


def align(ref_words: list[str], hyp: str):
    return jiwer.process_words(" ".join(ref_words), hyp if hyp else "")


def attributed(ref_units: list[list[str]], hyp: str) -> tuple[list[dict], dict, object]:
    """One global alignment of hyp to the concatenated unit references.

    S and D go to the unit owning the reference word, I to the unit of the preceding reference word
    (leading insertions to unit 0). Per-unit sums equal the global S/D/I exactly.
    """
    words, owner = [], []
    for ui, w in enumerate(ref_units):
        words.extend(w)
        owner.extend([ui] * len(w))
    out = align(words, hyp)
    st = [{"S": 0, "D": 0, "I": 0, "N": len(w)} for w in ref_units]
    longest_ins = 0
    for ch in out.alignments[0]:
        if ch.type == "substitute":
            for k in range(ch.ref_start_idx, ch.ref_end_idx):
                st[owner[k]]["S"] += 1
        elif ch.type == "delete":
            for k in range(ch.ref_start_idx, ch.ref_end_idx):
                st[owner[k]]["D"] += 1
        elif ch.type == "insert":
            n = ch.hyp_end_idx - ch.hyp_start_idx
            st[owner[max(ch.ref_start_idx - 1, 0)]]["I"] += n
            longest_ins = max(longest_ins, n)
    tot = {"S": out.substitutions, "D": out.deletions, "I": out.insertions,
           "N": out.hits + out.substitutions + out.deletions, "longest_insert_run": longest_ins}
    assert sum(u["S"] for u in st) == tot["S"] and sum(u["D"] for u in st) == tot["D"]
    assert sum(u["I"] for u in st) == tot["I"] and sum(u["N"] for u in st) == tot["N"]
    return st, tot, out


def summary(tot: dict, hyp_words: int) -> dict:
    n = tot["N"]
    e = tot["S"] + tot["D"] + tot["I"]
    return {"N": n, "S": tot["S"], "D": tot["D"], "I": tot["I"], "errors": e,
            "wer": e / n, "deletion_share": tot["D"] / n, "insertion_share": tot["I"] / n,
            "word_count_ratio": hyp_words / n}


def repeated_novel_ngrams(hyp_words: list[str], ref_words: list[str], n: int = 6) -> int:
    """Number of distinct hyp n-grams occurring >= 2 times in hyp and never in the reference."""
    def grams(ws):
        return [tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)]
    ref = set(grams(ref_words))
    c = Counter(grams(hyp_words))
    return sum(1 for g, k in c.items() if k >= 2 and g not in ref)


def repetition_flags(longest_ins: int, rep6: int) -> bool:
    return longest_ins >= 15 or rep6 >= 3


def cluster_draws(cluster_of_unit: list[int], draws: int, seed: int, strata: list[int] | None = None):
    """Return a (draws x n_clusters) index matrix over cluster ids (stratified if strata given)."""
    rng = np.random.default_rng(seed)
    clusters = sorted(set(cluster_of_unit))
    if strata is None:
        return rng.integers(0, len(clusters), size=(draws, len(clusters))), clusters
    # strata: stratum id per cluster (aligned with `clusters`)
    idx = np.empty((draws, len(clusters)), dtype=int)
    col = 0
    for s in sorted(set(strata)):
        members = [i for i, st in enumerate(strata) if st == s]
        pick = rng.integers(0, len(members), size=(draws, len(members)))
        idx[:, col:col + len(members)] = np.array(members)[pick]
        col += len(members)
    return idx, clusters


def cluster_totals(units: list[dict], cluster_of_unit: list[int], clusters: list[int]):
    e = np.zeros(len(clusters))
    n = np.zeros(len(clusters))
    pos = {c: i for i, c in enumerate(clusters)}
    for u, c in zip(units, cluster_of_unit):
        e[pos[c]] += u["S"] + u["D"] + u["I"]
        n[pos[c]] += u["N"]
    return e, n


def boot_wer(e: np.ndarray, n: np.ndarray, idx: np.ndarray) -> np.ndarray:
    return e[idx].sum(axis=1) / n[idx].sum(axis=1)


def pct_interval(draws: np.ndarray, level: float = 0.95) -> list[float]:
    a = (1 - level) / 2
    return [float(np.percentile(draws, 100 * a)), float(np.percentile(draws, 100 * (1 - a)))]
