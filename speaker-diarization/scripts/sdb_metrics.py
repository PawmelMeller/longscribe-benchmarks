"""Metrics for the Speaker Diarization Benchmark 2026 (PROTOCOL.md section 6).

Two independent implementations are kept on purpose:
  * library path: pyannote.metrics (DER, JER) and MeetEval (cpWER, tcpWER), versions pinned in requirements.txt;
  * reference path: plain numpy/scipy code in this file (frame-based DER, assignment-based cpWER), used as a
    cross-check by scripts/score.py and tests/.
Segments are dicts {"speaker", "start", "end", "text"} in seconds.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict

import numpy as np
from scipy.optimize import linear_sum_assignment

# ------------------------------------------------------------------------------------------------- text

_QUOTES = {"‘": "'", "’": "'", "‛": "'", "′": "'", "“": '"', "”": '"'}


def normalize(text: str) -> list[str]:
    """ld-text-v1 (PROTOCOL 6.3)."""
    t = unicodedata.normalize("NFKC", text or "").casefold()
    for a, b in _QUOTES.items():
        t = t.replace(a, b)
    t = t.replace("&", " and ")
    t = re.sub(r"[-‐-―/]", " ", t)
    t = re.sub(r"(?<![\w])'|'(?![\w])", " ", t)          # apostrophes not inside a word
    t = re.sub(r"[^\w\s']", " ", t)
    t = t.replace("_", " ")
    return t.split()


def edit_distance(a: list[str], b: list[str]) -> int:
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y))
        prev = cur
    return prev[-1]


def speaker_streams(segs: list[dict], default: str = "__nolabel__") -> dict[str, list[str]]:
    """Per-speaker word streams in time order (segments without times keep export order)."""
    timed = all(s.get("start") is not None for s in segs)
    order = sorted(range(len(segs)), key=lambda i: (segs[i]["start"], i)) if timed else range(len(segs))
    out: dict[str, list[str]] = defaultdict(list)
    for i in order:
        s = segs[i]
        out[s.get("speaker") or default].extend(normalize(s.get("text", "")))
    return {k: v for k, v in out.items()}


def cpwer_independent(ref: dict[str, list[str]], hyp: dict[str, list[str]]) -> dict:
    """Concatenated minimum-permutation WER, exact via the assignment problem."""
    rk, hk = list(ref), list(hyp)
    n = max(len(rk), len(hk))
    cost = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            r = ref[rk[i]] if i < len(rk) else []
            h = hyp[hk[j]] if j < len(hk) else []
            cost[i, j] = edit_distance(r, h)
    ri, ci = linear_sum_assignment(cost)
    errors = int(cost[ri, ci].sum())
    length = sum(len(v) for v in ref.values())
    mapping = {(rk[i] if i < len(rk) else None): (hk[j] if j < len(hk) else None) for i, j in zip(ri, ci)}
    return {"cpwer": errors / length if length else float("nan"), "errors": errors, "length": length,
            "mapping": mapping}


def wer_plain(ref_words: list[str], hyp_words: list[str]) -> dict:
    e = edit_distance(ref_words, hyp_words)
    return {"wer": e / len(ref_words) if ref_words else float("nan"), "errors": e, "length": len(ref_words)}


# ------------------------------------------------------------------------------------------------- DER (reference path)

def _frames(segs, step, n):
    spk = sorted({s["speaker"] for s in segs})
    m = np.zeros((len(spk), n), dtype=bool)
    for s in segs:
        a = int(round(s["start"] / step))
        b = int(round(s["end"] / step))
        m[spk.index(s["speaker"]), max(a, 0):max(min(b, n), 0)] = True
    return spk, m


def der_independent(ref: list[dict], hyp: list[dict], uem: tuple[float, float], step: float = 0.001) -> dict:
    """Frame-based DER with collar 0 and overlap scored; optimal one-to-one mapping (Hungarian on overlap time)."""
    t0, t1 = uem
    n = int(round((t1 - t0) / step))
    shift = lambda segs: [{**s, "start": s["start"] - t0, "end": s["end"] - t0} for s in segs]  # noqa: E731
    rs, R = _frames(shift(ref), step, n)
    hs, H = _frames(shift(hyp), step, n) if hyp else ([], np.zeros((0, n), dtype=bool))
    nr, nh = R.sum(0), H.sum(0)
    total = float(nr.sum())
    miss = float(np.maximum(nr - nh, 0).sum())
    fa = float(np.maximum(nh - nr, 0).sum())
    if len(rs) and len(hs):
        ov = R.astype(np.int64) @ H.T.astype(np.int64)
        ri, ci = linear_sum_assignment(-ov)
        correct = float(ov[ri, ci].sum())
        mapping = {rs[i]: hs[j] for i, j in zip(ri, ci) if ov[i, j] > 0}
    else:
        correct, mapping = 0.0, {}
    conf = float(np.minimum(nr, nh).sum()) - correct
    return {"der": (miss + fa + conf) / total if total else float("nan"), "missed": miss * step,
            "false_alarm": fa * step, "confusion": conf * step, "total": total * step, "mapping": mapping}


# ------------------------------------------------------------------------------------------------- library path

def _annotation(segs, uri):
    from pyannote.core import Annotation, Segment
    a = Annotation(uri=uri)
    for i, s in enumerate(segs):
        if s["end"] > s["start"]:
            a[Segment(s["start"], s["end"]), i] = s["speaker"]
    return a


def der_pyannote(ref, hyp, uem, collar=0.0, skip_overlap=False, uri="rec") -> dict:
    """pyannote.metrics DER. `collar` here is the TOTAL width (pyannote convention): 0.5 means +/- 0.25 s."""
    from pyannote.core import Segment, Timeline
    from pyannote.metrics.diarization import DiarizationErrorRate
    m = DiarizationErrorRate(collar=collar, skip_overlap=skip_overlap)
    d = m(_annotation(ref, uri), _annotation(hyp, uri), uem=Timeline([Segment(*uem)]), detailed=True)
    tot = d["total"]
    return {"der": d["diarization error rate"], "missed": d["missed detection"], "false_alarm": d["false alarm"],
            "confusion": d["confusion"], "total": tot}


def jer_pyannote(ref, hyp, uem, uri="rec") -> float:
    from pyannote.core import Segment, Timeline
    from pyannote.metrics.diarization import JaccardErrorRate
    m = JaccardErrorRate(collar=0.0, skip_overlap=False)
    return float(m(_annotation(ref, uri), _annotation(hyp, uri), uem=Timeline([Segment(*uem)])))


def _seglst(segs, session, default="__nolabel__"):
    from meeteval.io import SegLST
    rows = []
    for s in segs:
        words = " ".join(normalize(s.get("text", "")))
        row = {"session_id": session, "speaker": s.get("speaker") or default, "words": words}
        if s.get("start") is not None and s.get("end") is not None:
            row["start_time"], row["end_time"] = float(s["start"]), float(s["end"])
        rows.append(row)
    return SegLST(rows)


def cpwer_meeteval(ref, hyp, session="rec") -> dict:
    import meeteval
    r = meeteval.wer.cpwer(_seglst(ref, session), _seglst(hyp, session))
    e = r[session]
    return {"cpwer": e.error_rate, "errors": e.errors, "length": e.length}


def tcpwer_meeteval(ref, hyp, session="rec", collar=5.0) -> dict:
    import meeteval
    r = meeteval.wer.tcpwer(_seglst(ref, session), _seglst(hyp, session), collar=collar,
                            reference_pseudo_word_level_timing="character_based",
                            hypothesis_pseudo_word_level_timing="character_based")
    e = r[session]
    return {"tcpwer": e.error_rate, "errors": e.errors, "length": e.length}


# ------------------------------------------------------------------------------------------------- counts

def speaker_count(segs: list[dict]) -> int:
    """Labels that carry at least one word (RTTM-only outputs: labels with at least one segment)."""
    has_text = any(s.get("text") for s in segs)
    labs = {s["speaker"] for s in segs if s.get("speaker") and (normalize(s.get("text", "")) or not has_text)}
    return len(labs)


def label_coverage(segs: list[dict]) -> float:
    tot = lab = 0
    for s in segs:
        n = len(normalize(s.get("text", "")))
        tot += n
        lab += n if s.get("speaker") else 0
    return lab / tot if tot else float("nan")
