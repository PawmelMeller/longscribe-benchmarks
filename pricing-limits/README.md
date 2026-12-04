# AI Transcription Pricing & Free Limits Benchmark 2026

Published list prices and usage limits of **104 plan and billing variants of 22 AI transcription
products**, evaluated with a deterministic cost model on **42 monthly saved-file workloads**
(1 to 300 hours a month) — **4,368 plan × workload results**. Prices and limits observed on
vendor pages on **2026-12-04**. Version **1.1.0**.

Report: https://longscribe.com/research/ai-transcription-pricing-benchmark/

**Disclosure.** LongScribe publishes this benchmark and is one of the products in it. It is not an
independent evaluation. LongScribe's limits were verified against its own code and production
configuration; competitors only against their public pages.

**What this is not.** No subscription was bought, no account was created and no new audio was
transcribed. The results compare list prices and published limits, not accuracy, speed, real
capacity or checkout. Unpublished limits are never treated as unlimited.

## Results at a glance

`results/summary_no_commitment.csv` and `results/summary_any_billing.csv` give each product's
lowest modeled monthly cost for seven reference workloads. A dagger in the report (status
`estimate_open_limits`) means a price exists but a limit relevant to the workload is not published.

| Status | Results |
| --- | --- |
| estimate (all relevant limits published) | 418 |
| estimate_open_limits (†) | 2,070 |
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
| `results/summary_*.csv` | The two summary tables of the report |
| `results/longscribe_intro_offer.csv` | LongScribe first-month offer ($4.99, then $9.99) |
| `results/longscribe_mode_capacity.csv` | Standard vs Accurate capacity |
| `results/summary.json` | Counts and version |
| `scripts/plans.py`, `scripts/build.py` | Model inputs and model |
| `scripts/audit_independent.py` | Recomputes every gate and cost from the CSVs alone |
| `scripts/evidence.py` | Writes the evidence ledgers |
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
python pricing-limits/scripts/audit_independent.py
python pricing-limits/scripts/render_report.py
python -m pytest -q pricing-limits/tests
```

A fresh build reproduces the committed `data/` and `results/` byte for byte (tested).

## Cite

LongScribe (2026). *AI Transcription Pricing & Free Limits Benchmark 2026.* Version 1.1.0, prices
observed 2026-12-04. https://doi.org/10.5281/zenodo.24837336 — report:
https://longscribe.com/research/ai-transcription-pricing-benchmark/ — see
`CITATION.cff`. Data licence CC BY 4.0; vendor names and trademarks belong to their owners.

## Corrections

Open an issue with the vendor page that shows a different price or limit. Verified corrections get
a new version and a changelog entry; earlier versions stay available.
