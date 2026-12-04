# Changelog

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
