# Pre-registration: AI Transcription Pricing & Free Limits Benchmark, wave 2

Status: **frozen on 2026-12-04**, before any wave-2 data is collected. Published as part of
release 1.3.0 (Git tag `ai-transcription-pricing-benchmark-2026-v1.3.0` and its Zenodo deposit),
whose dates are the public timestamp of this protocol. Any later change is listed under
"Deviations" with its date and reason; this file is not edited in place after the wave starts.

Wave 1 (releases 1.0.0 to 1.3.0, observed 2026-12-04) was **not** pre-registered: its product set
was chosen pragmatically and extended during the work. That cannot be repaired after the fact. Wave
2 is the first wave run under a protocol fixed in advance.

## 1. Question (unchanged)

What does it cost, under each product's published prices and limits, for one person to transcribe a
recurring monthly volume of saved recordings, and which limits decide whether a plan can do it?

## 2. Schedule

- Observation window: **2027-03-01 to 2027-03-07** (UTC). All prices and limits of one product are
  observed on one day inside the window; the day is recorded per source.
- Publication: within 30 days after the window closes, as a new version of the same Zenodo concept
  record (10.5281/zenodo.24837335). Wave 1 files are never edited.

## 3. Candidate products

The candidate list is the union of:

1. every product screened in wave 1 (`protocol/candidates_wave2.csv`, 30 products, including the
   8 excluded ones, which are re-screened against the criteria below);
2. every vendor whose own domain appears in the first 20 organic results of Google and Bing
   (en-US interface, logged out, no personalisation where the engine allows it) on the first day
   of the window for each of these five queries:
   `AI transcription pricing`, `audio to text transcription price`, `transcribe audio file free`,
   `speech to text software pricing`, `transcription app monthly plan`.

Every candidate, included or not, is listed in the wave-2 scope file with the rule that decided it.
Products may not be added for any other reason. LongScribe is a candidate under rule 1 only.

## 4. Inclusion criteria

A candidate is modeled when all of these hold on its observation day:

- it sells self-serve transcription of uploaded or linked audio/video files to an individual;
- the transcript can be exported or copied as text on the priced plan;
- at least one plan or a free tier has a price published in USD on the vendor's own pages.

Excluded, with the reason recorded: developer APIs priced only per request or per second of API
usage, meeting bots without file upload, human-only transcription, EUR- or other-currency-only
pricing (listed, never converted), products whose pricing page cannot be read without an account.

## 5. Data collection

- Sources: only the vendor's own pricing page, help centre, FAQ or terms. No third-party listings.
- Every source URL is captured with `scripts/capture_evidence.py` on the observation day and saved
  to the Internet Archive with `scripts/archive_sources.py`; prices and limits are then checked with
  `capture_evidence.py --offline` and `scripts/check_limits.py`. Values that appear only in a
  browser-rendered page are recorded in `evidence/browser_checks.csv` with time and excerpt.
- No purchase, no new account, no checkout, no transcription run. An existing free account may be
  used only to read a page that is identical for logged-out visitors; this is recorded.
- LongScribe facts known only from its code are recorded as `own_code` and treated as unpublished,
  exactly like any other vendor's unprinted limit.

## 6. Workloads, model and statuses (unchanged from 1.3.0)

The 42 workloads of `data/scenarios.csv`, the gates, cost rules and the five statuses of
`METHODOLOGY.md` (release 1.3.0) are used without change. The primary outcome is the per-product
lowest **fully documented** monthly cost (`summary_documented_*`); conditional (†) results are
secondary and always labelled.

## 7. Pre-specified analyses

1. Status counts and the share of fully documented results.
2. Per-product summaries (documented and conditional; no commitment and any billing).
3. Sensitivity: documented only, 64 and 192 kbit/s size assumption, one-day upload batch, without
   LongScribe (`scripts/sensitivity.py`).
4. Twelve-month cash view (`scripts/twelve_months.py`).
5. Change since wave 1 for every product observed in both waves: price, allowance and limit
   changes, each with its two source captures.

No ranking, score or "winner" is formed. Results for which a relevant limit is unpublished are
never presented as certain costs.

## 8. Conflict of interest

LongScribe publishes this benchmark and is one of the products. The rules above apply to it in the
same way; any rule that would treat it differently is a deviation and must be reported. Changes to
LongScribe's own pricing during the window are recorded with their date.

## 9. Vendor confirmation (optional, requires the publisher's approval)

If approved, each vendor is sent the same short message listing the values recorded for it and
asking it to confirm or correct them. Replies, corrections and non-replies are published in a
response log. A reply never replaces a published source; a correction is applied only if the vendor
points to a public page that states it.

## Deviations

None yet.
