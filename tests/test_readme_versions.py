"""The root README's release table must name the current pricing release (it showed 1.2.0 until 1.4.4)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_root_readme_names_current_pricing_release():
    version = json.loads((ROOT / "pricing-limits" / "results" / "summary.json").read_text(encoding="utf-8"))["version"]
    row = next(line for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
               if line.startswith("| AI Transcription Pricing"))
    assert f"| {version}, tag `ai-transcription-pricing-benchmark-2026-v{version}`" in row
    cff = (ROOT / "pricing-limits" / "CITATION.cff").read_text(encoding="utf-8")
    assert re.search(rf'^version: "{re.escape(version)}"$', cff, re.M)
    readme = (ROOT / "pricing-limits" / "README.md").read_text(encoding="utf-8")
    assert f"Version **{version}**." in readme and f"Version {version}, prices" in readme
