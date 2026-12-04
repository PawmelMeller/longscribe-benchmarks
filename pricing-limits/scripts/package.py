"""Write SHA256SUMS for the package and, optionally, export the public page files to a site folder.

python pricing-limits/scripts/package.py                      # package checksums only
python pricing-limits/scripts/package.py <site>/static/research/ai-transcription-pricing-benchmark
"""
from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SITE_FILES = {
    "report/index.html": "index.html",
    "report/calculator.js": "calculator.js",
    "report/calculator-data.json": "calculator-data.json",
    "data/plans.csv": "plans.csv",
    "data/scenarios.csv": "scenarios.csv",
    "data/sources.csv": "sources.csv",
    "data/longscribe_audit.csv": "longscribe_audit.csv",
    "results/scenario_results.csv": "scenario_results.csv",
    "results/scenario_results.json": "scenario_results.json",
    "results/summary_no_commitment.csv": "summary_no_commitment.csv",
    "results/summary_any_billing.csv": "summary_any_billing.csv",
    "results/summary_documented_no_commitment.csv": "summary_documented_no_commitment.csv",
    "results/summary_documented_any_billing.csv": "summary_documented_any_billing.csv",
    "results/pack_cost_split.csv": "pack_cost_split.csv",
    "results/pricing_transparency.csv": "pricing_transparency.csv",
    "evidence/capture_manifest.csv": "capture_manifest.csv",
    "evidence/price_checks.csv": "price_checks.csv",
    "evidence/browser_checks.csv": "browser_checks.csv",
    "evidence/limit_checks.csv": "limit_checks.csv",
    "evidence/wayback_snapshots.csv": "wayback_snapshots.csv",
    "evidence/tax_statements.csv": "tax_statements.csv",
    "results/sensitivity_overview.csv": "sensitivity_overview.csv",
    "results/sensitivity_variants.csv": "sensitivity_variants.csv",
    "results/sensitivity_cell_changes.csv": "sensitivity_cell_changes.csv",
    "results/twelve_month_costs.csv": "twelve_month_costs.csv",
    "evidence/attribution_audit.csv": "attribution_audit.csv",
    "evidence/attribution_review.csv": "attribution_review.csv",
    "results/robustness_overview.csv": "robustness_overview.csv",
    "results/robustness_stability.csv": "robustness_stability.csv",
    "results/robustness_grid.csv": "robustness_grid.csv",
    "results/longscribe_public_only.csv": "longscribe_public_only.csv",
    "results/tax_variants.csv": "tax_variants.csv",
    "evidence/attribution_blind_check.csv": "attribution_blind_check.csv",
    "results/replication_summary.csv": "replication_summary.csv",
    "results/replication_comparison.csv": "replication_comparison.csv",
    "results/page_checks.csv": "page_checks.csv",
    "CITATION.cff": "CITATION.cff",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package_sums() -> None:
    # Sorted by the POSIX path string, so the order is the same on every OS (Windows Path ordering
    # ignores case).
    files = sorted((p for p in ROOT.rglob("*") if p.is_file() and p.name != "SHA256SUMS"
                    and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
                    and "evidence-local" not in p.parts), key=lambda p: p.relative_to(ROOT).as_posix())
    lines = [f"{sha(p)}  {p.relative_to(ROOT).as_posix()}" for p in files]
    (ROOT / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"SHA256SUMS: {len(lines)} files")


def export(target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for src, name in SITE_FILES.items():
        shutil.copyfile(ROOT / src, target / name)
    lines = [f"{sha(target / name)}  {name}" for name in sorted(SITE_FILES.values())]
    (target / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"exported {len(SITE_FILES)} files to {target}")


if __name__ == "__main__":
    package_sums()
    if len(sys.argv) > 1:
        export(Path(sys.argv[1]))
