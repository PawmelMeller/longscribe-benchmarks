# Methodology — version 1.4.0

## Question

What does it cost, under each product's published prices and limits, for one person to transcribe
a recurring monthly volume of saved recordings, and which limits decide whether a plan can do it?

## Products

30 products were screened (`data/scope.csv`). 22 have plans priced in USD and are modeled; 8 are
excluded with a reason (EUR-only pricing, unreadable or missing pricing pages, meeting assistants or
editors whose transcript export terms are unresolved, a note-rewriting tool). The set was chosen
pragmatically and extended during the work; it was not pre-registered and does not represent the
market. The next wave is pre-registered (`protocol/PREREGISTRATION_WAVE2.md`, frozen 2026-12-04
before any wave-2 data): fixed candidate rule, inclusion criteria, sources, workloads and analyses.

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
- **Limit checks (added in 1.3.0).** `scripts/check_limits.py` looks for every limit value the
  model uses in the same captures, as a number with its unit and with words that tie it to the
  field within 60 characters (for example "per file", "up to", "month"). It matches text, not plan
  cards, so each row carries an excerpt. Of 225 values, 209 are found in the HTML, 9 only in the
  rendered page, 2 in an Internet Archive copy and 5 only in LongScribe's code.
- **Public copies (1.3.0).** Each source URL was submitted to the Internet Archive on the observation
  date (`evidence/wayback_snapshots.csv`), so the pages can be checked without our local copies. 25 of
  28 were saved; three sites (Transkriptor, Trint, TurboScribe) returned origin errors to the archive.
- **Location and tax (1.3.0).** Pages were read from Poland. GoTranscript converts its displayed
  price to euros by location (the archived US copy shows the $0.20 used here). Only 2 of 22
  products state on the page whether prices include tax (`evidence/tax_statements.csv`); prices are
  used as displayed and no tax or currency conversion is applied.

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
   on a plan advertised as unlimited or without a minute pool (`minute_pool = none_published`).
   LongScribe's per-file duration is known only from its own code and is not printed on its pricing
   page, so since 1.2.0 it is treated as unpublished like any other vendor's: every numeric result
   of LongScribe's standard plans is †. (Versions 1.2.0 and 1.3.0 of this file still carried the
   1.1.0 sentence here; the blind replication found it. The results always followed the 1.2.0 rule.)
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

## Evaluation order and edge rules (stated in 1.4.0)

These rules were always applied by the code; 1.4.0 writes them down because the blind replication
(below) had to guess them. Each item names the replication note (`replication/replication_notes.md`).

- **Order (all notes).** Gates first (`excluded`), then the separate-tier rule, then unpublished
  terms (`unknown`), then cost and the † flag. A plan that is not costed can therefore still be
  `excluded` where it breaks a published limit.
- **Limits met exactly pass** (G13): a gate fails only when the workload is strictly above it.
- **Lifetime and one-time allowances** (G2, G8): a lifetime file cap or a one-time trial cannot
  sustain a recurring monthly workload, so the plan is `excluded` on every workload.
- **LongScribe Free + one-time top-up** (G3): the 3-recording cap is lifted only by a positive pack
  balance. In the modeled month one $10 pack is bought when the workload has more than 3 recordings
  or more than 1,000 minutes (packs = ceil(excess minutes / 10,000), at least 1); otherwise the
  cost is $0. The 90 MB upload cap still applies.
- **Annual pools** (G4): monthly cost = (annual invoice + overage on 12 × monthly demand beyond the
  pool) / 12.
- **Paid plan over its pool with no overage price** (G5): `unknown`, not `excluded` (the vendor may
  sell more minutes at a price we cannot see). A free plan over its allowance is `excluded`.
- **† triggers** (G6): only an empty `max_file_minutes` or `minute_pool = none_published`. Free plans
  with `minute_pool = bounded_by_file_limits` are not †, because their daily and per-file caps bound
  the month. An unpublished per-file size or file-count limit does not make a result †: no product
  is assumed to have one. This is a choice; see the sensitivity grid.
- **Export, seats, unresolved billing** (G7, G9, G10): Notta Free is excluded for lacking transcript
  export; Transkriptor Team and Notta Business are `unknown` (minimum seats not published); billing
  `unresolved` and `quota_period = unpublished` are `unknown`.
- **Rounding** (G11, G12): Decimal throughout, one half-up rounding to cents at the end; annual base
  = invoice / commitment months; whole packs = ceil(excess / block); prorated = excess × price / block.
- **Separate tiers** (G15): Accurate mode consumes 3 plan minutes per audio minute, including pack
  minutes; High Accuracy = $24.99 plus $12.99 per 1,000 minutes beyond 2,000.
- **First-minutes-only free plans** (stated in 1.4.1, round-2 note 1): where a free plan transcribes only
  the first N minutes of a file (Transcribethis.io Free, Notta Free), `max_file_minutes` is a per-file
  gate: a longer file is not fully transcribed, so the plan is `excluded`.
- **Not modeled** (G14, G16): concurrency notes ("one file at a time"); whether credits are granted
  upfront or monthly (with even demand and prorated overage the cost is the same).

## Sensitivity analysis (1.3.0, post-hoc)

`scripts/sensitivity.py` re-runs the unchanged model with one assumption changed at a time: 64 and
192 kbit/s MP3 instead of 128 kbit/s; all of the month's files uploaded on one day (daily caps
bind); only fully documented results counted; LongScribe removed. It reports the plan statuses
that change, the per-product summary cells that change (`sensitivity_cell_changes.csv` lists each),
and the cheapest overall and cheapest paid plan for the seven reference workloads.

## Combined robustness grid (1.4.0, post-hoc)

`scripts/robustness.py` runs every combination of size assumption (64/128/192 kbit/s), upload
schedule (even / one day), evidence rule (conditional allowed / documented only) and product set
(all / without LongScribe), 24 variants, on all 42 workloads with and without annual billing, and
records the cheapest paid plan (cost above $0) in each (`results/robustness_grid.csv`,
`results/robustness_stability.csv`). It also runs two further checks:

- **LongScribe public-only.** The five LongScribe values known only from its code are blanked, as
  for any vendor's unprinted limit (`results/longscribe_public_only.csv`).
- **Tax variants.** Hypothetical rates of 0/19/23/27% are applied to every price, and also only to
  the two products whose pages say prices exclude tax (`results/tax_variants.csv`). The rates are
  illustrative.

## Plan-attribution audit (1.4.0)

`scripts/attribution_audit.py` checks that each of the 384 checked values (159 prices, 225 limits)
belongs to the plan it is recorded for, not only that it is printed on the page. For every
occurrence of the value on the captured page it finds the plan name printed nearest before it
(within 1,500 characters). Values whose nearest name is another plan (comparison tables, "Everything
in Basic, plus") were reviewed by reading the page. The verdict and reasoning are in
`evidence/attribution_review.csv`. The reviewer was an AI assistant (Claude), not an independent
human. Values confirmed in a rendered page or archive copy are attributed by their recorded
excerpt; derived values are arithmetic on checked values.

Excerpts (1.4.2): `capture_evidence.py` and `check_limits.py` record the excerpt of the occurrence
printed for the row's own plan (the plan name printed nearest before it, as in this audit) whenever
there is one, and otherwise the first occurrence; a plan price is never matched where the number is
followed by a per-unit or pack marker ("$10/500 min", "$10/hr"); a file count is matched as "label:
number" before "number label". `attribution_audit.csv` records the plan nearest the excerpt's own
value (`excerpt_plan`): for all 287 automatically attributed values it is the recorded plan. 1.4.2
moved 67 excerpts (18 prices, 49 limits); no value, status or attribution changed.

Blind check (1.4.1): for the 287 values attributed automatically by the nearest plan name, a separate
AI agent was shown only the page text around the value (700 characters before, 160 after) and the
provider's plan names, not the recorded plan, and said which plan the value is stated for
(`evidence/attribution_blind_check.csv`, reasons only; the contexts are third-party text and are not
republished). 277 name the recorded plan, 5 name several plans including it, 1 differs only in our
label. In 4 the automatic match pointed to the wrong sentence (UniScribe Basic $10, ScreenApp Pro 50
files); each value is printed for that plan elsewhere on the same page, recorded in `resolution`.

## Blind replication (1.4.0, round 2 in 1.4.1)

A separate AI agent (Claude, a new session) re-implemented the model from `METHODOLOGY.md` 1.3.0,
`data/plans.csv` and `data/scenarios.csv` only, without the code or any result (`replication/`).
`scripts/replication_compare.py` compares its output with the published results
(`results/replication_comparison.csv`, `results/replication_summary.csv`). The agent listed 17
points where the text was silent or ambiguous; the rules it guessed are now stated above. This is a
technical replication by an AI agent, not an independent human or peer review.

Round 2 (1.4.1, `replication/round2/`): a new agent was given METHODOLOGY 1.4.0 and the same two
input files. All 4,368 statuses and all 2,605 costs match. It noted one remaining point of
interpretation (first-minutes-only free plans), now stated in the edge rules; it does not change any
result.

## Twelve-month view (1.3.0, post-hoc)

`scripts/twelve_months.py` simulates twelve identical months for every costed result, recording by
recording: allowances reset monthly; a pack is bought when the next recording does not fit in the
remaining allowance plus pack balance; packs last as long as the vendor states (LongScribe no
expiry, UniScribe 90 days = month of purchase plus two; otherwise no carry-over); LongScribe's
3-recording cap applies whenever its pack balance is zero, as in its code. Non-pack plans are 12 ×
the modeled month; annual plans pay the invoice in month 1. With carry-over disabled the
simulation reproduces 12 × the modeled month exactly (tested).

## Supplementary analysis (post-hoc, 1.2.0)

`results/pricing_transparency.csv` was added after the 1.1.0 results were known. For each provider
it counts the plan rows that meet six criteria: price in the page HTML, minute allowance published,
per-file duration published, per-file size published, overage price published (paid plans with an
allowance), annual invoice printed. 1.3.0 adds two: limit values confirmed by a public source
(from `evidence/limit_checks.csv`) and whether the page states tax terms. Only what the vendor's own pages state counts, for LongScribe
too (its paid-plan 2 GiB upload limit is known from code but not printed). It forms no score or
ranking and does not feed the cost model.

## Verification

- `scripts/audit_independent.py` re-derives every gate and every numeric cost from the CSV files,
  without importing the model: 4,368 results, 0 disagreements.
- The audit covers 2,605 costed results: 2,488 standard-mode estimates (`estimate` and
  `estimate_open_limits`) plus 117 `separate_tier` results.
- `tests/test_pricing_model.py` pins the audit findings (LongScribe entitlements, Sonix pools,
  rounding, trial exclusion, unpublished limits) and checks that a fresh build reproduces the
  committed files byte for byte.
- `tests/test_edge_cases.py` (1.3.0) tests every rule at its boundary: limits met exactly and
  exceeded by one unit, MB and MiB, whole blocks and proration, annual pools, unpublished terms,
  ties, summary labels, the LongScribe top-up cap, and the consistency of the sensitivity and
  twelve-month scripts with the main results. GitHub Actions rebuilds and tests on every change.

## Accuracy data

`data/historical_quality.csv` repeats public30 word error rates (one 23.3-minute English file,
2026-11-28) measured on free plans, trials and LongScribe's admin account. They are context only:
no WER is attached to any paid plan or used in any cost, and "paid plan transfer" is "not
established" for every row. Read them with the 2026-12-03 statistical interpretation note in the
repository root.

## Limitations

- List prices and published limits only: no tax, currency conversion, regional pricing, checkout,
  real entitlement, throughput, fair-use enforcement or quality.
- The sensitivity analysis, the robustness grid, the twelve-month view and the transparency table
  were designed after the first results were known; they are supplementary and do not change the
  main results.
- The plan-attribution review and the blind replication were done by AI assistants. They check
  consistency and documentation, not the truth of the vendors' pages.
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
