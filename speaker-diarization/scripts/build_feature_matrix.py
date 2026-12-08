"""Build feature_matrix.csv: speaker features per product, with an evidence status on every cell.

Status values (PROTOCOL.md section 9):
  observed      seen in a benchmark run of this study (results/scores.csv or runs/*/run.json)
  vendor_claim  stated by the vendor (vendor_claims.csv / tools_manifest.csv), not verified here
  pricing_data  copied from the LongScribe Pricing & Limits benchmark v1.4.6 (DOI 10.5281/zenodo.24862598)
  unavailable   the vendor says the feature is not offered on that access
  unknown       no source found
  not_tested    could be observed, but no run of this study has done so yet

Usage: python scripts/build_feature_matrix.py   (run from speaker-diarization/)
"""
import csv
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent.parent
DONE = ("completed", "completed_no_speaker_labels")
WAVE = {r["recording_id"] for r in json.loads((HERE / "data" / "dataset_manifest.json").read_text(
    encoding="utf-8"))["recordings"]}  # withdrawn and pilot files are not counted
PLANS = HERE.parent / "pricing-limits" / "data" / "plans.csv"
PRICING_SRC = "pricing-limits/data/plans.csv (v1.4.6, DOI 10.5281/zenodo.24862598)"

CLAIM_FEATURE = {  # vendor_claims.csv field -> feature
    "speaker_labels_free": "labels_free_access", "speaker_labels_free_tool": "labels_free_access",
    "speaker_labels": "labels_any_plan", "speaker_labels_paid": "labels_paid_plan",
    "rename_speakers": "rename_speakers", "known_count": "set_speaker_count", "overlap": "overlap_handling",
    "exports": "exports", "exports_free": "exports", "exports_free_tool": "exports", "transcript_exports": "exports",
}
FEATURES = ["labels_free_access", "labels_paid_plan", "labels_any_plan", "set_speaker_count", "rename_speakers",
            "overlap_handling", "exports", "observed_diarization_wave1", "cheapest_paid_monthly_usd",
            "cheapest_paid_annual_usd_per_month"]


def status_of(claim):
    c = claim.strip().lower()
    if c.startswith(("not stated", "not mentioned", "not listed", "unknown")):
        return "unknown"  # silence of a vendor page is not evidence that the feature is missing
    return "unavailable" if re.match(r"(no|not available|not offered|locked)(?![a-z])", c) else "vendor_claim"


def cheapest(provider, billing):
    best = None
    if not PLANS.exists():
        return None
    with PLANS.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["provider"].lower() != provider.lower() or r["billing"] != billing:
                continue
            try:
                v = float(r["monthly_usd"])
            except ValueError:
                continue
            if v > 0 and (best is None or v < best[0]):
                best = (v, r["plan"], r["observed_date"])
    return best


def observed():
    """product -> list of 'config: n completed/attempted' from published runs."""
    out = {}
    # runs/<product>/<config>/<recording>/attempt-01/run.json; first attempt only (PROTOCOL section 10)
    for rj in sorted((HERE / "runs").glob("*/*/*/attempt-01/run.json")) if (HERE / "runs").exists() else []:
        try:
            d = json.loads(rj.read_text(encoding="utf-8"))
        except Exception:
            continue
        if rj.parts[-3] not in WAVE:
            continue
        key = (rj.parts[-5], rj.parts[-4])
        tot, ok = out.setdefault(key, [0, 0]), d.get("outcome") in DONE
        tot[0] += 1
        tot[1] += int(ok)
    res = {}
    for (prod, cfg), (n, ok) in out.items():
        res.setdefault(prod, []).append(f"{cfg}: {ok}/{n} completed")
    return res


def observed_exports():
    """product -> (tiers seen, export file extensions seen) from first attempts of published runs."""
    res = {}
    for rj in sorted((HERE / "runs").glob("*/*/*/attempt-01/run.json")) if (HERE / "runs").exists() else []:
        try:
            d = json.loads(rj.read_text(encoding="utf-8"))
        except Exception:
            continue
        if d.get("outcome") not in DONE or rj.parts[-3] not in WAVE:
            continue
        tiers, exts = res.setdefault(rj.parts[-5], (set(), set()))
        tiers.add(d.get("tier"))
        exts.update(pathlib.Path(f).suffix.lstrip(".") for f in d.get("export_files", {}))
    return res


def main():
    tools = list(csv.DictReader((HERE / "tools_manifest.csv").open(encoding="utf-8")))
    claims = list(csv.DictReader((HERE / "vendor_claims.csv").open(encoding="utf-8")))
    obs = observed()
    rows = []
    for t in tools:
        p = t["product"]
        cells = {}
        for c in claims:
            f = CLAIM_FEATURE.get(c["field"])
            if c["product"] == p and f and f not in cells:
                cells[f] = (c["claim"], status_of(c["claim"]), c["source_url"], c["checked"])
        if "labels_free_access" not in cells and t["access_class"].startswith("free"):
            cells["labels_free_access"] = (t["diarization_on_this_access"], "vendor_claim"
                                           if t["diarization_on_this_access"].startswith("vendor_claim") else "unknown",
                                           "tools_manifest.csv", t["checked"])
        if t["access_class"] == "local_open_source":
            cells.setdefault("labels_any_plan", ("yes (open-source pipeline)", "vendor_claim", t["url"], t["checked"]))
        oe = observed_exports().get(p)
        if oe and not p.startswith(("pyannote", "whisperx")):
            tiers, exts = oe
            if tiers == {"T4"}:
                cells["labels_free_access"] = ("observed: no speaker labels in any export (tier T4)", "observed", "runs/", "")
            cells["exports"] = ("observed formats: " + ", ".join(sorted(exts)), "observed", "runs/", "")
        if any(x.startswith("known_count") for x in obs.get(p, [])):
            cells["set_speaker_count"] = ("observed: accepted a given number of speakers", "observed", "runs/", "")
        if p in obs:
            cells["observed_diarization_wave1"] = ("; ".join(obs[p]), "observed", "runs/", "")
        else:
            cells["observed_diarization_wave1"] = ("", "not_tested", "", "")
        for feat, billing in (("cheapest_paid_monthly_usd", "monthly"), ("cheapest_paid_annual_usd_per_month", "annual")):
            ch = cheapest(t["official_name"], billing)
            if ch:
                cells[feat] = (f"{ch[0]:.2f} ({ch[1]})", "pricing_data", PRICING_SRC, ch[2])
        for feat in FEATURES:
            v, s, src, chk = cells.get(feat, ("", "unknown", "", ""))
            rows.append({"product": p, "official_name": t["official_name"], "access_class": t["access_class"],
                         "feature": feat, "value": v, "status": s, "source": src, "checked": chk})
    with (HERE / "feature_matrix.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows")


if __name__ == "__main__":
    main()
