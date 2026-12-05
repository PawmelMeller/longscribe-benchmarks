# Changelog

## 1.4.6 — 2026-12-05

Report wording only. No price, limit, modeled cost or status changed. Version DOI
10.5281/zenodo.24862598. Prompted by a third reading of
the published pages by an AI assistant (ChatGPT, at the publisher's request); not an independent
review.

- `#finding-documented-only` compares the evidence rule with the assumptions actually varied (file
  size and upload schedule), not with "any modeling assumption".
- `#finding-per-minute-scaling` calls its figures modeled list-price costs, not measured bills.
- `#finding-no-commitment-20h`: the limitation says tax is not modeled and most products do not state
  whether prices include it (it said "before tax").
- `tests/test_checks_146.py`.

## 1.4.5 — 2026-12-05

Report wording only. No price, limit, modeled cost or status changed. Version DOI
10.5281/zenodo.24862029. Prompted by a second reading
of the published pages by an AI assistant (ChatGPT, at the publisher's request); not an independent
review.

- **Introduction.** "Every price and limit comes from the vendor's own public page" contradicted the
  5 LongScribe limit values known only from LongScribe's code (paid-plan upload size caps, High
  Accuracy pack size). The sentence now states that exception.
- **Quick answer.** "Has the model been independently replicated?", answered "Technically, yes", is
  now "Has the model been re-implemented blind?": yes, by AI agents; no independent external
  replication or human peer review has been done.
- **Citable findings.** Each key finding now names its sample, its main limitation and the data file
  it is computed from, under its existing anchor.
- `tests/test_checks_145.py`.

## 1.4.4 — 2026-12-05

Report wording only. No price, limit, modeled cost or status changed. Version DOI
10.5281/zenodo.24861427. Prompted by a reading of the
published page by an AI assistant (ChatGPT, at the publisher's request); this is not an independent
review.

- **Replication finding title.** "Two blind re-implementations reproduce every result" overstated the
  first run, which matched every cost but not every status (the gaps traced to one outdated sentence).
  The title now says the second blind re-implementation reproduces every result; the text is unchanged.
- **Quick answer.** "How many of the benchmark's cost results are certain?" is now "How many cost
  results rest on fully published limits?"; every result is a list-price model, not a measured bill.
- **Annual prepayment.** The 20-hour quick answer and the annual-commitment finding listed Riverside's
  free tool among annual-prepayment options. Free plans need no prepayment: both now list paid plans
  and name free options separately.
- The repository README listed release 1.2.0 for this benchmark; it now names the current release,
  and `tests/test_readme_versions.py` keeps it in step with `results/summary.json`.

## 1.4.3 — 2026-12-05

Report text and checks. No price, limit, modeled cost or status changed. Version DOI
10.5281/zenodo.24848050.

- **Corrected finding.** The long-file finding (three 400-minute files a month) filtered the summary
  for "no eligible plan", a label the model never writes, so 1.4.2 printed "0 of 22 products ... ()".
  It now reports the 4 products whose month-to-month plans all break a published limit (Notta, Otter,
  ScreenApp, UniScribe), names the 3 that are annual-only or not costed, and states that none of the
  15 modeled prices for that workload rests on fully published limits.
- **Five quick answers** (also in the FAQPage structured data), each computed from the result files:
  cheapest for 10 hours a month, most usable free minutes, cost of 100 hours, annual commitments, and
  free-plan exports (not answerable from this dataset; stated as such).
- **Source note.** Temi's home page now first redirects to a Rev promotion; its "continue using Temi"
  link shows the same $0.25 per minute and one-transcript trial (rechecked 2026-12-05, `sources.csv`).
- **Tests** (`tests/test_checks_143.py`): one second over a per-file limit, one file over a free cap,
  monthly reset, costs never falling or becoming feasible again as volume grows (checked on all real
  results), the long-file finding matching the summary, no empty lists in findings or answers, and the
  FAQ structured data matching the quick-answer table. Against the 1.4.2 report three of them fail.

## 1.4.2 — 2026-12-04

Evidence excerpts. No price, limit, modeled cost, status or attribution changed.

- Excerpts in `evidence/price_checks.csv` and `evidence/limit_checks.csv` now come from the occurrence
  printed for the row's own plan (shared logic in `scripts/plan_names.py`, also used by the
  attribution audit) instead of the first occurrence on the page. A plan price is never matched to a
  per-unit or pack price, and file counts are matched as "label: number" first. 67 excerpts moved
  (18 prices, 49 limits), including the four flagged by the 1.4.1 blind check (UniScribe Basic $10,
  ScreenApp Pro 50 files) and two it could not see (UniScribe Standard $20 had pointed to the Pro
  minute pack, Simon Says Starter annual $15 to the hourly rate).
- `evidence/attribution_audit.csv` gains `excerpt_plan`, the plan printed nearest the excerpt's
  value; all 287 automatically attributed excerpts sit at their own plan (tested).

## 1.4.1 — 2026-12-04

Checks and documentation. No price, limit, modeled cost or status changed.

- **Second blind replication** (`replication/round2/`, `results/replication_*.csv` now have a `round`
  column): a new AI agent re-implemented the model from METHODOLOGY 1.4.0 and the two input files
  only. All 4,368 statuses and all 2,605 costs match. Its one remaining note (free plans that
  transcribe only the first minutes of a file) is now stated in the edge rules; it changes no result.
- **Blind check of the 287 automatic plan attributions** (`evidence/attribution_blind_check.csv`): a
  separate AI agent saw only the page text around each value and the provider's plan names. 277 name
  the recorded plan, 5 several plans including it, 1 differs only in our label. In 4 the automatic
  match pointed to the wrong sentence (UniScribe Basic $10 matched the add-on pack line; ScreenApp
  Pro 50 files matched the AI-chat allowance); the values are printed for those plans elsewhere on
  the same page, so nothing changes.

## 1.4.0 — 2026-12-04

Checks and documentation. No price, limit, modeled cost or status changed.

- **Plan-attribution audit** (`scripts/attribution_audit.py`, `evidence/attribution_audit.csv`,
  `evidence/attribution_review.csv`): all 384 checked values (159 prices, 225 limits) are tied to
  their plan, not only found on the page. 287 by the nearest printed plan name; 55 in comparison
  tables or "Everything in X, plus" lists, reviewed by reading the page with the reasoning
  recorded; 21 by the recorded rendered-page or archive excerpt; 16 derived; 5 LongScribe values
  with no public source. None was attributed to the wrong plan. The review was done by an AI
  assistant. Transcribethis.io names its paid plans differently on its cards (Standard, Premium)
  and in its annual billing note (Pro, Business).
- **Blind replication** (`replication/`, `scripts/replication_compare.py`,
  `results/replication_*.csv`): a separate AI agent re-implemented the model from METHODOLOGY 1.3.0
  and the two input files only. All 2,605 costs match to the cent; 4,259 of 4,368 statuses match.
  The 109 others are LongScribe results: METHODOLOGY step 5 still carried the 1.1.0 sentence that
  LongScribe's per-file duration counts as published. Fixed. The agent's 17 notes on unstated rules
  are now written in METHODOLOGY ("Evaluation order and edge rules").
- **Combined robustness grid** (`scripts/robustness.py`, `results/robustness_*.csv`): 24
  combinations of size assumption, upload schedule, evidence rule and product set on all 42
  workloads. The cheapest fully documented paid plan is the same in all size x schedule variants for
  84 of 84 workload cells (conditional: 71 of 84); the two evidence rules agree on 12 of 84 (in 43 of
  the 72 others the conditional pick is LongScribe; without LongScribe they agree on 21 of 84).
- **LongScribe public-only variant** (`results/longscribe_public_only.csv`): its five code-only
  values blanked. 23 High Accuracy results become "not costed"; no standard result or summary cell
  changes.
- **Tax variants** (`results/tax_variants.csv`): 0/19/23/27% on every price never changes the
  cheapest plan; on only the two products that state prices exclude tax, 0, 3 and 3 of 14 cells
  change at 19, 23 and 27%.
- **Page checks** (`scripts/check_page.py`, `results/page_checks.csv`): 24 static SEO,
  structured-data and accessibility checks. Fixed: page title shortened to 62 characters, meta
  description to 157, the disclosure heading level (h1 then h3), and 11 tables without an
  accessible name (now labelled by their section heading).
- New headline finding: counting only fully documented results changes 234 of 308 per-product
  summary cells (76%).

## 1.3.0 — 2026-12-04

Checks and context. No price, limit, modeled cost or status changed.

- **Limit evidence.** `scripts/check_limits.py` checks all 225 limit values the model uses
  (allowance, per-file duration and size, file counts, overage blocks and prices) against the
  captured sources, requiring words that tie each number to its field. `evidence/limit_checks.csv`:
  209 in the static HTML, 9 only in the browser-rendered page, 2 in an Internet Archive copy, 5 known
  only from LongScribe's code (the 2 GiB paid upload cap on four rows and the High Accuracy pack
  size). Every other product's limits used by the model are confirmed by a public source.
- **Independent public copies.** `scripts/archive_sources.py` asked the Internet Archive to save each
  source URL (`evidence/wayback_snapshots.csv`): 25 of 28 saved; Transkriptor, Trint and TurboScribe
  returned origin errors (HTTP 520/523) on two attempts each, recorded as such. The archived GoTranscript page shows the $0.20 per
  minute used in the model; from Poland the same page shows €0.18 (rate 0.9236).
- **Tax statements.** `evidence/tax_statements.csv`: only 2 of 22 products (ElevenLabs,
  Transcribethis.io) state on the captured page that prices exclude tax; LongScribe does not say.
- **Sensitivity analysis** (`scripts/sensitivity.py`, `results/sensitivity_*.csv`): 64 and
  192 kbit/s size assumption, one-day upload batch, documented results only, and without
  LongScribe. The bitrate changes 2 and 0 plan statuses and no summary cell; the one-day batch 51
  statuses and 6 of 308 cells; documented only 234 of 308 cells.
- **Twelve-month view** (`scripts/twelve_months.py`, `results/twelve_month_costs.csv`): every
  costed result simulated over twelve identical months, recording by recording, with packs kept as
  long as the vendor states. In 125 of 2,605 results the average differs from the modeled month
  (LongScribe Free plus packs at 100 hours: $10.00 in month one, $5.00 a month over a year).
- **Summary labels.** "No eligible plan" is split into "limits exceeded", "not costed" and "limits
  exceeded or not costed", so a broken published limit is never reported together with an
  unpublished price.
- **Report fixes.** The audit line states both denominators (2,605 costed results = 2,488
  standard-mode estimates + 117 separate-tier results). Free plans that pass only conditionally
  carry a † in the findings and answers. The LongScribe finding adds the twelve-month cost, the
  cheapest paid option without LongScribe and LongScribe's unconfirmed limits.
- **Transparency table** gains two columns: limits confirmed by a public source, tax terms on page.
- **Tests and CI.** `tests/test_edge_cases.py` covers every rule at its boundary; a GitHub Actions
  workflow rebuilds all outputs, requires byte-identical files, verifies checksums and runs the
  tests on every change.
- **Pre-registration.** `protocol/PREREGISTRATION_WAVE2.md` and `protocol/candidates_wave2.csv`
  fix the next wave's product-selection rule, sources, workloads and analyses before any data is
  collected. Wave 1 remains not pre-registered.
- The ElevenLabs annual rows now also cite the speech-to-text page, which prints their allowance
  (`source_2`); no value changed.

## 1.2.0 — 2026-12-04

Presentation, evidence and one correction of a rule that favoured LongScribe. No price, limit or
modeled cost changed; 109 statuses changed.

- **Correction: the same publication rule for LongScribe.** 1.1.0 did not flag a missing per-file
  duration limit when the fact came from LongScribe's own code (status `estimate` instead of
  `estimate_open_limits`). LongScribe's public pages do not state that there is no per-file
  duration cap, so under the rule applied to everyone else that limit is unpublished. All 109
  numeric LongScribe standard-mode results move from `estimate` to `estimate_open_limits` (†):
  `estimate` 418 → 309, `estimate_open_limits` 2,070 → 2,179. Costs are unchanged.
- **Documented vs conditional.** New `results/summary_documented_no_commitment.csv` and
  `summary_documented_any_billing.csv` use only fully documented estimates (status `estimate`,
  309 of 4,368 results, 7.1%). The report shows them first and the tables including conditional
  (†) estimates second; the calculator gained a "fully documented only" filter; a new
  "conditional only" label marks products whose only numbers depend on an unpublished limit.
- **Source evidence archive.** `scripts/capture_evidence.py` captured all 28 public source URLs on
  2026-12-04 (18:52 UTC, from Poland, no login) and records status and SHA-256 hashes in
  `evidence/capture_manifest.csv`; copies stay local. `evidence/price_checks.csv` checks all 159
  price fields: 133 in the page HTML, 10 only in the rendered page (`evidence/browser_checks.csv`:
  TurboScribe blocks automated requests; Notta and Otter monthly prices appear after a toggle),
  16 derived from a printed price. None unaccounted for.
- **Pack split.** `results/pack_cost_split.csv` separates a pack bought in the month from the value
  of the minutes used, with the vendor's validity for unused minutes. For LongScribe Free plus a
  $10 pack at 100 hours: $10.00 bought, $5.00 of minutes used, 5,000 minutes left, no expiry.
- **Pricing transparency (supplementary, post-hoc).** `results/pricing_transparency.csv`: six
  published-condition criteria per provider, the same for LongScribe (its 2 GiB paid upload limit
  is only in code, so it counts as unpublished). No score or ranking.
- The overage description of the two LongScribe Accurate rows now states that the pack does not
  expire (as for the standard rows); no number changed.
- First finding rewritten around the documented share; findings keep their anchors.
- A public correction and update procedure in the README.

## 1.1.0 DOI note — 2026-12-04

Release 1.1.0 is archived on Zenodo as https://doi.org/10.5281/zenodo.24837336. Only `CITATION.cff`, the
report page and the checksums were updated to show the DOI; no data, code or result changed.

## 1.1.0 — 2026-12-04 (first public release)

Version 1.0.0 was an unpublished draft. An independent audit on 2026-12-04 re-read every vendor
source (four of them in a browser because automated fetching was blocked), reviewed LongScribe's
entitlement code at production commit 011dac5e, and rewrote the model. Changes against the draft:

**LongScribe (verified in code and the live `/api/platforms` endpoint)**
- Added the 90 MB per-file limit for Free uploads and the 2 GiB chunked-upload limit for paid plans.
- A Free account with a positive top-up balance has no 3-recording cap since PR 1675 (deployed
  2026-12-04). The draft kept the cap. The public pricing FAQ still said the cap applied and is
  corrected in the same site release.
- Accurate mode now gets a computed cost (3 plan minutes per audio minute, top-up allowed),
  still reported as a separate tier.
- First-month offer: confirmed in code ($5.00 coupon, once, only for accounts that never paid for
  Premium, advertised only while the coupon validates) and live on the configuration endpoint.

**Competitors**
- Sonix annual plans: hours are an annual pool and the invoices ($275/$550/$880) are printed, not
  derived.
- Transcribethis.io: added annual billing ($99.99 / $139.99); paid plans are now costed with their
  published files-per-day and per-file limits, flagged for the missing minute/fair-use cap.
- Simon Says: overage is hourly, rounded to the minute (draft: prorated per minute).
- Temi: source moved to temi.com (help article had no content); trial is one transcript under 45 min.
- Maestra: subscription prices are shown under the yearly toggle; still not costed.
- UniScribe overage packs expire after 90 days; Transkriptor minutes expire monthly (notes).
- Free plans whose capacity is bounded by published per-file and per-day limits are no longer
  flagged for a missing minute pool.

**Method**
- New status `estimate_open_limits` (†): a price exists but a relevant limit is not published.
  The draft passed such cases silently as `conditional`.
- Hourly overage is computed exactly (draft: 4-decimal per-minute rates, e.g. $180.02 instead of
  $180.00).
- Annual plans use invoice / 12 instead of rounded display prices.
- Summary split into no-commitment and any-billing tables; the draft mixed annual equivalents with
  monthly prices in one table.
- Per-file size limits are applied with one stated assumption (128 kbit/s MP3, 0.96 MB/min).
- The independent audit now recomputes every gate as well as every cost.
- Historical accuracy table: added LongScribe High Accuracy post-fix repeats, labelled
  non-primary; no accuracy figure enters any cost result.
