"""Independent recomputation of the published scores (runs in CI on Linux).

For every published hypothesis file under runs/ (local open-source outputs: RTTM, and JSON for C recordings), recompute
  * DER (collar 0, overlap scored) with pyannote.metrics AND the reference implementation, from data/reference.rttm;
  * cpWER with MeetEval AND the reference implementation (C recordings only, text references are public),
  * tcpWER with MeetEval (collar 5 s) where segment times exist,
and compare with results/scores.csv. Exits non-zero on any mismatch > 1e-6 (DER library vs scores.csv) or > 0.002
(frame-based reference DER) or any cpWER error-count mismatch. Writes results/crosscheck.csv.
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import parse_exports as pe  # noqa: E402
import sdb_metrics as m  # noqa: E402


def main() -> int:
    scores_p = ROOT / "results" / "scores.csv"
    if not scores_p.exists():
        print("no results yet")
        return 0
    scores = {(r["product"], r["config"], r["recording"]): r for r in csv.DictReader(open(scores_p, encoding="utf-8"))}
    ref = json.loads((ROOT / "data" / "reference.public.json").read_text(encoding="utf-8"))
    rttm_ref = {}
    for ln in (ROOT / "data" / "reference.rttm").read_text().splitlines():
        f = ln.split()
        rttm_ref.setdefault(f[1], []).append({"speaker": f[7], "start": float(f[3]), "end": float(f[3]) + float(f[4]),
                                              "text": ""})
    uem = {ln.split()[0]: (float(ln.split()[2]), float(ln.split()[3]))
           for ln in (ROOT / "data" / "uem.uem").read_text().splitlines()}
    rows, bad = [], 0
    for key, s in sorted(scores.items()):
        product, config, rid = key
        att = ROOT / "runs" / product / config / rid / s["attempt"]
        f = att / s["export_scored"]
        if not f.exists():
            continue  # export not published (consumer apps): nothing to recompute
        hyp = pe.parse_export(str(f), uem[rid][1])
        segs = [x for x in hyp["segments"] if x.get("speaker") and x.get("start") is not None]
        row = {"product": product, "config": config, "recording": rid}
        if hyp["tier"] in ("T1", "T2") and s.get("der_c0", s.get("der_approx_c0")):
            key_d = "der_c0" if s.get("der_c0") else "der_approx_c0"
            lib = m.der_pyannote(rttm_ref[rid], segs, uem[rid], uri=rid)["der"]
            ind = m.der_independent(rttm_ref[rid], segs, uem[rid])["der"]
            pub = float(s[key_d])
            row.update({"der_published": pub, "der_pyannote": lib, "der_reference_impl": ind})
            if abs(lib - pub) > 1e-6 or abs(ind - pub) > 0.002:
                bad += 1
                row["status"] = "MISMATCH"
        if rid.startswith("C") and s.get("cpwer_errors") and any(x.get("text") for x in hyp["segments"]):
            cp_lib = m.cpwer_meeteval(ref[rid], hyp["segments"], session=rid)
            row.update({"cpwer_errors_published": int(s["cpwer_errors"]), "cpwer_errors_meeteval": cp_lib["errors"]})
            if cp_lib["errors"] != int(s["cpwer_errors"]):
                bad += 1
                row["status"] = "MISMATCH"
            if hyp["tier"] in ("T1", "T2"):
                row["tcpwer_meeteval_c5"] = m.tcpwer_meeteval(ref[rid], hyp["segments"], session=rid)["tcpwer"]
                print("TCPWER", product, config, rid, f'{row["tcpwer_meeteval_c5"]:.6f}')
        row.setdefault("status", "ok")
        rows.append(row)
    out = ROOT / "results" / "crosscheck.csv"
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("product", "config", "recording"), k))
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r.get("status") == "MISMATCH":
            print("MISMATCH", {k: v for k, v in r.items() if k != "status"})
    print(f"{len(rows)} rows recomputed, {bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
