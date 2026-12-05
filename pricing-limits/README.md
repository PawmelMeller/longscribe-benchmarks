# AI Transcription Pricing & Free Limits Benchmark 2026

Published list prices and usage limits of **104 plan and billing variants of 22 AI transcription
products**, evaluated with a deterministic cost model on **42 monthly saved-file workloads**
(1 to 300 hours a month) — **4,368 plan × workload results**. Prices and limits observed on
vendor pages on **2026-12-04**. Version **1.4.6**.

Report: https://longscribe.com/research/ai-transcription-pricing-benchmark/

**Disclosure.** LongScribe publishes this benchmark and is one of the products in it. It is not an
independent evaluation. LongScribe's limits were verified against its own code and production
configuration; competitors only against their public pages.

**What this is not.** No subscription was bought, no account was created and no new audio was
transcribed. The results compare list prices and published limits, not accuracy, speed, real
capacity or checkout. Unpublished limits are never treated as unlimited.

## Results at a glance

Only **309 of 4,368 results (7.1%) are fully documented**: every limit relevant to the workload is
published. Since 1.2.0 the summaries come in two kinds:

- `results/summary_documented_*.csv`: each product's lowest **fully documented** monthly cost for
  seven reference workloads (status `estimate` only).
- `results/summary_no_commitment.csv`, `results/summary_any_billing.csv`: the same including
  **conditional** estimates (status `estimate_open_limits`, † in the report), where a price exists
  but a relevant limit is not published. A conditional figure is not a certain cost.

| Status | Results |
| --- | --- |
| estimate (all relevant limits published) | 309 |
| estimate_open_limits (†) | 2,179 |
| unknown (allowance, cadence, seats or overage not published) | 880 |
| excluded (a published limit fails) | 883 |
| separate_tier (LongScribe Accurate / High Accuracy) | 117 |

## Files

| Path | Content |
| --- | --- |
| `METHODOLOGY.md` | Workloads, gates, cost rules, statuses, limitations |
| `CHANGELOG.md` | Audit corrections against the unpublished 1.0.0 draft |
| `data/plans.csv`, `data/plans.json` | Plan inputs: prices, limits, overage, notes, source URLs |
| `data/scenarios.csv` | The 42 workloads |
| `data/sources.csv` | Source verification log (method and result per vendor) |
| `data/longscribe_audit.csv` | LongScribe pricing, entitlements and the discrepancy found, with code locations |
| `data/scope.csv` | All 30 products screened, including the 8 not modeled and why |
| `data/competitor_promotions.csv` | Promotions seen, not used in the baseline |
| `data/historical_quality.csv` | Earlier public30 WER results, context only, never combined with prices |
| `results/scenario_results.csv`, `.json` | Every plan × workload result: status, monthly cost, reason |
| `results/summary_documented_*.csv` | Summary tables, fully documented estimates only |
| `results/summary_no_commitment.csv`, `summary_any_billing.csv` | Summary tables including conditional estimates |
| `results/pack_cost_split.csv` | Pack purchases split into the value of minutes used and minutes left (validity) |
| `results/pricing_transparency.csv` | Supplementary, post-hoc: published conditions per provider |
| `evidence/capture_manifest.csv` | One capture per source URL: time (UTC), HTTP status, SHA-256 of raw response and text |
| `evidence/price_checks.csv` | Every price field checked against the captured source, with a short excerpt |
| `evidence/browser_checks.csv` | Prices and limits visible only in a browser-rendered page or an archive copy, with time and excerpt |
| `evidence/limit_checks.csv` | Every limit the model uses checked against the captured source, with excerpt (1.3.0) |
| `evidence/wayback_snapshots.csv` | Internet Archive snapshot of every source URL (1.3.0) |
| `evidence/tax_statements.csv` | What each product's page says about tax (1.3.0) |
| `results/sensitivity_overview.csv`, `sensitivity_variants.csv`, `sensitivity_cell_changes.csv` | Sensitivity analysis (1.3.0) |
| `results/twelve_month_costs.csv` | Twelve-month cash view of every costed result (1.3.0) |
| `protocol/PREREGISTRATION_WAVE2.md`, `protocol/candidates_wave2.csv` | Pre-registered protocol and candidate list of the next wave |
| `evidence/attribution_audit.csv`, `evidence/attribution_review.csv` | Each checked price and limit tied to its plan, with review reasoning (1.4.0) |
| `evidence/attribution_blind_check.csv` | Blind second check of the 287 automatic plan attributions (1.4.1) |
| `replication/`, `replication/round2/` | Blind re-implementations by separate AI agents: code, output, documentation-gap notes (1.4.0, 1.4.1) |
| `results/replication_summary.csv`, `replication_comparison.csv` | Replication compared with the published results (1.4.0) |
| `results/robustness_overview.csv`, `robustness_stability.csv`, `robustness_grid.csv` | Combined robustness grid on all 42 workloads (1.4.0) |
| `results/longscribe_public_only.csv`, `results/tax_variants.csv` | LongScribe public-only variant; illustrative tax variants (1.4.0) |
| `results/page_checks.csv` | Static SEO, structured-data and accessibility checks of the report (1.4.0) |
| `results/longscribe_intro_offer.csv` | LongScribe first-month offer ($4.99, then $9.99) |
| `results/longscribe_mode_capacity.csv` | Standard vs Accurate capacity |
| `results/summary.json` | Counts and version |
| `scripts/plans.py`, `scripts/build.py` | Model inputs and model |
| `scripts/audit_independent.py` | Recomputes every gate and cost from the CSVs alone |
| `scripts/evidence.py` | Writes the evidence ledgers |
| `scripts/capture_evidence.py` | Captures sources (network) or re-checks prices from local copies (`--offline`) |
| `scripts/transparency.py` | Builds the supplementary transparency table |
| `scripts/check_limits.py` | Checks limits and tax statements against the local source copies |
| `scripts/archive_sources.py` | Saves every source URL to the Internet Archive |
| `scripts/sensitivity.py`, `scripts/twelve_months.py` | Sensitivity analysis and twelve-month view |
| `scripts/attribution_audit.py`, `scripts/plan_names.py` | Plan-attribution audit (needs the local copies); plan-name matching shared with the evidence checks |
| `scripts/robustness.py`, `scripts/replication_compare.py` | Robustness grid and variants; replication comparison |
| `scripts/check_page.py` | Static checks of the rendered report |
| `scripts/render_report.py` | Builds `report/index.html` and the calculator data |
| `report/` | Published page, calculator script and data |
| `tests/` | Regression tests (pytest) |
| `audit/draft-1.0.0-field-review.csv` | Field review of the unpublished draft, kept for provenance |
| `SHA256SUMS` | Checksums of every file in this folder |

## Reproduce

Python 3.10+ standard library; pytest for the tests.

```
python pricing-limits/scripts/evidence.py
python pricing-limits/scripts/build.py
python pricing-limits/scripts/capture_evidence.py --offline   # needs the local copies; skip otherwise
python pricing-limits/scripts/check_limits.py                 # needs the local copies; skip otherwise
python pricing-limits/scripts/sensitivity.py
python pricing-limits/scripts/attribution_audit.py           # needs the local copies; skip otherwise
python pricing-limits/scripts/twelve_months.py
python pricing-limits/scripts/robustness.py
python pricing-limits/replication/replicate.py
python pricing-limits/replication/round2/replicate.py
python pricing-limits/scripts/replication_compare.py
python pricing-limits/scripts/transparency.py
python pricing-limits/scripts/audit_independent.py
python pricing-limits/scripts/render_report.py
python pricing-limits/scripts/check_page.py
python pricing-limits/scripts/package.py
python -m pytest -q pricing-limits/tests
```

A fresh build reproduces the committed `data/` and `results/` byte for byte (tested, and checked
by GitHub Actions on every change).

The local source copies (`evidence-local/`) are third-party pages and are not distributed; the
manifest's hashes let anyone holding a copy verify it. A capture records what a server returned at
that time from one location (Poland, no login); it is not evidence of earlier page contents.

## Cite

LongScribe (2026). *AI Transcription Pricing & Free Limits Benchmark 2026.* Version 1.4.6, prices
observed 2026-12-04. https://doi.org/10.5281/zenodo.24862598 (all versions:
https://doi.org/10.5281/zenodo.24837335; 1.4.5:
https://doi.org/10.5281/zenodo.24862029; 1.4.4:
https://doi.org/10.5281/zenodo.24861427; 1.4.3:
https://doi.org/10.5281/zenodo.24848050; 1.4.2:
https://doi.org/10.5281/zenodo.24846086; 1.4.1:
https://doi.org/10.5281/zenodo.24845689; 1.4.0:
https://doi.org/10.5281/zenodo.24844610; 1.3.0:
https://doi.org/10.5281/zenodo.24844108; 1.2.0:
https://doi.org/10.5281/zenodo.24842629; 1.1.0: https://doi.org/10.5281/zenodo.24837336) — report:
https://longscribe.com/research/ai-transcription-pricing-benchmark/ — see
`CITATION.cff`. Data licence CC BY 4.0; vendor names and trademarks belong to their owners.

## Corrections and updates

1. Open an issue with the product, plan, the value you believe is wrong, and the vendor page (URL)
   that shows it. Vendors can use the same route; no link or reciprocity is asked for.
2. We re-check the page, record the capture in `evidence/`, and reply in the issue.
3. A verified change to a price or limit produces a new minor version (data and results rebuilt,
   changelog entry, new checksums and DOI version). Wording or presentation fixes produce a patch
   version. Earlier versions, tags and DOIs stay available and are never edited.
4. A correction is applied only from the vendor's own public page, never from a private message alone.
