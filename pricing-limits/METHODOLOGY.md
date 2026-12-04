# Methodology — version 1.2.0

## Question

What does it cost, under each product's published prices and limits, for one person to transcribe
a recurring monthly volume of saved recordings, and which limits decide whether a plan can do it?

## Products

30 products were screened (`data/scope.csv`). 22 have plans priced in USD and are modeled; 8 are
excluded with a reason (EUR-only pricing, unreadable or missing pricing pages, meeting assistants or
editors whose transcript export terms are unresolved, a note-rewriting tool). The set was chosen
pragmatically and extended during the work; it was not pre-registered and does not represent the
market.

## Data collection

- One observation date: 2026-12-04. Each vendor's own pricing page, help centre or FAQ.
- Four pages blocked automated fetching (TurboScribe, HappyScribe help centre, Temi, Notta's
  monthly toggle) and were read in a browser.
- LongScribe was checked deeper: pricing page, the live `/api/platforms` endpoint and the
  entitlement code at production commit 011dac5e (`data/longscribe_audit.csv`).
- No purchase, no new account, no checkout and no transcription run. Promotions are recorded but
  not used in the baseline.
- **Evidence archive (added in 1.2.0).** All 28 public source URLs were captured once on
  2026-12-04 at 18:52 UTC (HTTP GET, no login or cookies, egress Poland). The manifest stores
  status, final URL and SHA-256 of raw response and extracted text; the copies are kept locally
  and not redistributed. Each of the 159 price fields was checked against its capture
  (`evidence/price_checks.csv`): printed in the HTML, printed only in the browser-rendered page
  (`evidence/browser_checks.csv`), or derived from a printed price (invoice ÷ 12, or 12 × a printed
  monthly equivalent). The captures were taken on the observation date and are not evidence of
  earlier page contents.

## Workloads

42 workloads (`data/scenarios.csv`): 1, 5, 10, 20, 50, 100, 156 and 300 hours a month, split into
equal files of 3, 15, 30, 60, 180, 360 or 600 minutes where the hours divide evenly, plus three
400-minute files (20 hours). Files are spread evenly over a 30-day month; the busiest day carries
ceil(files / 30). One user, one pass per file, no splitting, no extra accounts. English audio is
assumed because language support differs.

## Model

1. **Gates.** A plan is `excluded` when the workload breaks a published limit: per-file duration,
   per-file size, files per month, per day or lifetime, a one-time trial, or a free plan without
   transcript export. Size limits use one assumption: 128 kbit/s MP3 = 0.96 MB per minute.
2. **Unpublished terms.** If the allowance, billing cadence, seat minimum or the price of extra
   minutes is not published, the result is `unknown`. A free plan whose allowance is exceeded is
   `excluded`.
3. **Cost.** Base monthly price, or annual invoice / 12, plus published overage: whole packs where
   the vendor sells packs (LongScribe, UniScribe, Maestra), exact proration where the vendor bills
   per minute or second (Sonix, Simon Says, HappyScribe, per-minute services). Annual pools are
   compared with 12 months of demand.
4. **Top-ups** are bought in the month they are needed and carried-over minutes are not valued.
   This is a first-month cash outlay; it is conservative for products whose packs last (LongScribe's
   never expire, UniScribe's last 90 days).
5. **Flags.** A numeric result is `estimate` when every relevant limit is published and
   `estimate_open_limits` (†) when at least one is not: a per-file duration limit, or a fair-use cap
   on a plan advertised as unlimited or without a minute pool. LongScribe's per-file duration is
   known from code (no cap beyond the minute budget).
6. **Separate tiers.** LongScribe Accurate (3 plan minutes per audio minute) and High Accuracy are
   priced but reported as `separate_tier` and never enter the summaries.
7. **Summaries** take each product's lowest numeric result, preferring `estimate` over † on ties,
   once among free/monthly/usage plans and once with annual plans allowed. They are per-product
   minimums under this model, not a ranking. Since 1.2.0 each summary exists twice: fully
   documented (`estimate` only; 309 of 4,368 results, 7.1%) and including conditional estimates
   (†). A conditional estimate is the cost if the unpublished limit does not bind, not a certain cost.
8. **Pack split (1.2.0).** For plans sold in whole packs, `results/pack_cost_split.csv` reports the
   purchase in the month (the cost used everywhere else) next to the value of the minutes actually
   used at the pack's per-minute rate, the unused minutes and the vendor's stated validity. Later
   use of carried-over minutes is not modeled.

## Supplementary analysis (post-hoc, 1.2.0)

`results/pricing_transparency.csv` was added after the 1.1.0 results were known. For each provider
it counts the plan rows that meet six criteria: price in the page HTML, minute allowance published,
per-file duration published, per-file size published, overage price published (paid plans with an
allowance), annual invoice printed. Only what the vendor's own pages state counts, for LongScribe
too (its paid-plan 2 GiB upload limit is known from code but not printed). It forms no score or
ranking and does not feed the cost model.

## Verification

- `scripts/audit_independent.py` re-derives every gate and every numeric cost from the CSV files,
  without importing the model: 4,368 results, 0 disagreements.
- `tests/test_pricing_model.py` pins the audit findings (LongScribe entitlements, Sonix pools,
  rounding, trial exclusion, unpublished limits) and checks that a fresh build reproduces the
  committed files byte for byte.

## Accuracy data

`data/historical_quality.csv` repeats public30 word error rates (one 23.3-minute English file,
2026-11-28) measured on free plans, trials and LongScribe's admin account. They are context only:
no WER is attached to any paid plan or used in any cost, and "paid plan transfer" is "not
established" for every row. Read them with the 2026-12-03 statistical interpretation note in the
repository root.

## Limitations

- List prices and published limits only: no tax, currency conversion, regional pricing, checkout,
  real entitlement, throughput, fair-use enforcement or quality.
- Evidence is asymmetric: LongScribe from code, competitors from public pages.
- A competitor's unpublished limit can make its number too optimistic; an unpublished generous
  allowance can make it too pessimistic.
- Per-seat plans assume one seat; team plans without published seat minimums are not costed.
- LongScribe's Free plan plus the one-time pack is the cheapest LongScribe option for some
  high-volume workloads because of a rule deployed on the observation date (a positive top-up
  balance lifts the 3-recording cap). It may change and is not presented as a plan.
- Prices change. Everything is a snapshot of 2026-12-04.

## Conflict of interest

LongScribe designed the model, chose the products and workloads, and is a participant. All inputs,
code and results are public so that anyone can change an assumption and rerun the model.
