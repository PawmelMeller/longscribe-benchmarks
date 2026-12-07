"""Score every attempt in runs/ against the references (PROTOCOL.md sections 6 and 9).

  python score.py --data <speaker-diarization/data> --private-ref <dir with reference.json> --runs <runs> --out <results>

Without --private-ref (public reproduction), meeting (N) recordings have no reference text: only DER/JER/speaker
counts are computed for them, and text metrics are computed for C recordings only. Results record which mode ran.
Every attempt is listed with its outcome, including failures; nothing is dropped.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import random
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import parse_exports as pe  # noqa: E402
import sdb_metrics as m  # noqa: E402

EXPORT_PREFERENCE = [".rttm", ".json", ".vtt", ".srt", ".docx", ".txt"]
TIER_RANK = {"T1": 0, "T2": 1, "T3": 2, "T4": 3}


def load_refs(data: pathlib.Path, private: pathlib.Path | None):
    man = json.loads((data / "dataset_manifest.json").read_text(encoding="utf-8"))
    uem = {}
    for ln in (data / "uem.uem").read_text().splitlines():
        f = ln.split()
        uem[f[0]] = (float(f[2]), float(f[3]))
    src = private / "reference.json" if private else data / "reference.public.json"
    ref = json.loads(src.read_text(encoding="utf-8"))
    ref.pop("_words", None)
    # Score on the times as published in data/reference.rttm (start and duration rounded to 1 ms) so that every
    # published score can be reproduced exactly from the public files (CHANGELOG, protocol-v1.1.0 follow-up).
    for segs in ref.values():
        for s in segs:
            st, du = round(s["start"], 3), round(s["end"] - s["start"], 3)
            s["start"], s["end"] = st, st + du
    return {r["recording_id"]: r for r in man["recordings"]}, uem, ref, ("full" if private else "public")


def best_hypothesis(att: pathlib.Path, run: dict, duration: float):
    files = [att / f for f in run.get("export_files", {})]
    cands = []
    for f in files:
        if f.suffix.lower() in EXPORT_PREFERENCE and f.exists():
            try:
                h = pe.parse_export(str(f), duration)
                cands.append((TIER_RANK[h["tier"]], EXPORT_PREFERENCE.index(f.suffix.lower()), f.name, h))
            except Exception as e:  # noqa: BLE001
                cands.append((9, 9, f.name, {"tier": "parse_error", "segments": [], "format": f.suffix,
                                             "notes": [repr(e)]}))
    if not cands:
        return None, None
    cands.sort(key=lambda c: (c[0], c[1]))
    return cands[0][2], cands[0][3]


def score_attempt(rid, refsegs, uem, hyp, text_ok):
    out = {}
    tier = hyp["tier"]
    segs = hyp["segments"]
    nref = len({s["speaker"] for s in refsegs})
    nhyp = m.speaker_count(segs) if tier != "T4" else (1 if segs else 0)
    spoken = {}
    for s in refsegs:
        spoken[s["speaker"]] = spoken.get(s["speaker"], 0.0) + s["end"] - s["start"]
    # an output without labels (T4) has no speaker count; its cpWER is still computed (PROTOCOL section 5)
    out.update({"speaker_labels": "none" if tier == "T4" else "yes", "n_ref_speakers": nref,
                "n_ref_speakers_5s": sum(v >= 5.0 for v in spoken.values()),
                "n_hyp_speakers": "" if tier == "T4" else nhyp, "count_error": "" if tier == "T4" else nhyp - nref,
                "label_coverage": m.label_coverage(segs) if tier != "T1" or any(s.get("text") for s in segs)
                else float("nan")})
    if tier in ("T1", "T2"):
        hs = [s for s in segs if s.get("speaker") and s.get("start") is not None and s.get("end") is not None]
        ind = m.der_independent(refsegs, hs, uem)
        try:
            lib0 = m.der_pyannote(refsegs, hs, uem, uri=rid)
            lib25 = m.der_pyannote(refsegs, hs, uem, collar=0.5, uri=rid)
            libno = m.der_pyannote(refsegs, hs, uem, skip_overlap=True, uri=rid)
            jer = m.jer_pyannote(refsegs, hs, uem, uri=rid)
        except ImportError:
            lib0 = lib25 = libno = {"der": float("nan"), "missed": float("nan"), "false_alarm": float("nan"),
                                    "confusion": float("nan"), "total": float("nan")}
            jer = float("nan")
        key = "der" if tier == "T1" else "der_approx"
        out.update({f"{key}_c0": lib0["der"], f"{key}_c025": lib25["der"], f"{key}_nooverlap": libno["der"],
                    "missed_s": lib0["missed"], "false_alarm_s": lib0["false_alarm"], "confusion_s": lib0["confusion"],
                    "scored_s": lib0["total"], "jer": jer, "der_independent_c0": ind["der"],
                    "der_check_abs_diff": abs(ind["der"] - lib0["der"]) if not math.isnan(lib0["der"]) else
                    float("nan")})
    if text_ok:
        if tier == "T1" and not any(s.get("text") for s in segs):
            pass  # diarization-only output: no text metrics
        else:
            rs = m.speaker_streams(refsegs)
            hs = m.speaker_streams(segs)
            cp = m.cpwer_independent(rs, hs)
            ref_words = [w for s in sorted(refsegs, key=lambda s: s["start"]) for w in m.normalize(s["text"])]
            hyp_words = [w for s in segs for w in m.normalize(s.get("text", ""))]
            if all(s.get("start") is not None for s in segs):
                hyp_words = [w for s in sorted(segs, key=lambda s: s["start"]) for w in m.normalize(s["text"])]
            wer = m.wer_plain(ref_words, hyp_words)
            out.update({"cpwer": cp["cpwer"], "cpwer_errors": cp["errors"], "ref_words": cp["length"],
                        "wer": wer["wer"], "speaker_attribution_gap": cp["cpwer"] - wer["wer"]})
    return out


def bootstrap(vals, n=10000, seed=20261205):
    if len(vals) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(vals, k=len(vals))) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n) - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--private-ref")
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--include", nargs="*", help="limit to these product directories")
    a = ap.parse_args()
    data, runs, out = pathlib.Path(a.data), pathlib.Path(a.runs), pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    man, uem, ref, mode = load_refs(data, pathlib.Path(a.private_ref) if a.private_ref else None)
    attempts, scores = [], []
    for rj in sorted(runs.glob("*/*/*/attempt-*/run.json")):
        run = json.loads(rj.read_text(encoding="utf-8"))
        product, config, rid = rj.parts[-5], rj.parts[-4], rj.parts[-3]
        if a.include and product not in a.include:
            continue
        if rid not in man:
            if (data / "withdrawn" / rid).is_dir():  # kept and listed, never scored (DEVIATIONS.md D-6)
                attempts.append({"product": product, "access_class": run.get("access_class"), "config": config,
                                 "recording": rid, "attempt": rj.parts[-2], "outcome": run.get("outcome"),
                                 "input_sha256_ok": "", "outcome_note": "recording withdrawn (amendment 1.1.0)"})
            continue  # pilot or unknown recording ids are never scored here
        row = {"product": product, "access_class": run.get("access_class"), "config": config, "recording": rid,
               "attempt": rj.parts[-2], "outcome": run.get("outcome"), "input_sha256_ok":
               run.get("input_sha256") == man[rid]["sha256"]}
        attempts.append(row)
        if run.get("outcome") not in ("completed", "completed_no_speaker_labels", "partial"):
            continue
        fname, hyp = best_hypothesis(rj.parent, run, man[rid]["duration_s"])
        if hyp is None:
            row["outcome_note"] = "no export file"
            continue
        text_ok = mode == "full" or rid.startswith("C")
        s = {"product": product, "access_class": run.get("access_class"), "config": config, "recording": rid,
             "type": man[rid]["type"], "bucket": man[rid]["bucket"], "attempt": rj.parts[-2],
             "outcome": run.get("outcome"), "export_scored": fname, "tier": hyp["tier"],
             "parser_notes": "; ".join(hyp.get("notes", []))}
        s.update(score_attempt(rid, ref[rid], uem[rid], hyp, text_ok))
        scores.append(s)
    # keep only the first scored attempt per product/config/recording (PROTOCOL 5)
    first = {}
    for s in scores:
        k = (s["product"], s["config"], s["recording"])
        if k not in first:
            first[k] = s
    scores = list(first.values())
    write_csv(out / "attempts.csv", attempts)
    write_csv(out / "scores.csv", scores)
    summary = summarize(attempts, scores, man)
    write_csv(out / "summary.csv", summary)
    (out / "results.json").write_text(json.dumps({"reference_mode": mode, "attempts": attempts, "scores": scores,
                                                  "summary": summary}, indent=1, default=fmt) + "\n",
                                      encoding="utf-8", newline="\n")
    for r in summary:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


def fmt(v):
    return None if isinstance(v, float) and math.isnan(v) else v


def summarize(attempts, scores, man):
    groups = {}
    for s in scores:
        groups.setdefault((s["product"], s["access_class"], s["config"], s["tier"]), []).append(s)
    res = []
    for (p, cls, cfg, tier), ss in sorted(groups.items()):
        att = [x for x in attempts if x["product"] == p and x["config"] == cfg and x["recording"] in man]
        done = [x for x in att if x["outcome"] in ("completed", "completed_no_speaker_labels")]
        r = {"product": p, "access_class": cls, "config": cfg, "tier": tier, "recordings_scored": len(ss),
             "attempted": len({x["recording"] for x in att}), "completed": len({x["recording"] for x in done}),
             "completion_rate": len({x["recording"] for x in done}) / len(man)}
        for metric in ("der_c0", "der_c025", "der_nooverlap", "der_approx_c0", "jer", "cpwer", "wer"):
            vals = [s[metric] for s in ss if metric in s and not math.isnan(s[metric])]
            if vals:
                r[f"{metric}_macro"] = statistics.fmean(vals)
                lo, hi = bootstrap(vals)
                r[f"{metric}_boot95_lo"], r[f"{metric}_boot95_hi"] = lo, hi
                r[f"{metric}_n"] = len(vals)
        der_key = "der_c0" if tier == "T1" else "der_approx_c0"
        if any(der_key in s for s in ss):
            err = sum(s["missed_s"] + s["false_alarm_s"] + s["confusion_s"] for s in ss if der_key in s)
            tot = sum(s["scored_s"] for s in ss if der_key in s)
            r[f"{der_key}_micro"] = err / tot if tot else float("nan")
        if any("cpwer_errors" in s for s in ss):
            r["cpwer_micro"] = sum(s["cpwer_errors"] for s in ss if "cpwer_errors" in s) / sum(
                s["ref_words"] for s in ss if "cpwer_errors" in s)
        ce = [s["count_error"] for s in ss if s["count_error"] != ""]
        if ce:
            r.update({"count_exact_rate": sum(c == 0 for c in ce) / len(ce), "count_mae": statistics.fmean(
                abs(c) for c in ce), "overcount": sum(c > 0 for c in ce), "undercount": sum(c < 0 for c in ce)})
        res.append(r)
    return res


def write_csv(path, rows):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if isinstance(v, float) and math.isnan(v) else
                            (f"{v:.6f}" if isinstance(v, float) else v)) for k, v in r.items()})


if __name__ == "__main__":
    main()
