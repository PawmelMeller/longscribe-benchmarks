# Changelog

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
