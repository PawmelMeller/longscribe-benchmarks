# Blind replication: documentation gaps and chosen interpretations

Replication of METHODOLOGY.md v1.3.0 from `METHODOLOGY.md`, `plans.csv` (104 rows) and
`scenarios.csv` (42 rows) only. No original code or results were consulted.
Output: `replication_results.csv`, 4,368 rows.

Result counts: estimate 418, estimate_open_limits 2,070 (numeric total 2,488),
separate_tier 117, excluded 883, unknown 880.

Figures published in the methodology: 2,488 standard-mode numeric results (matches), 117
`separate_tier` (matches), **309 `estimate`** (does not match: 418 here; see G1).

Section references are to METHODOLOGY.md ("Model" steps 1-8, "Workloads", "Verification",
"Limitations", "Twelve-month view").

## Order of evaluation

The methodology numbers the steps but never says that they are applied in that order, or which
status wins when several apply. Chosen order per plan x scenario:

1. Gates (Model 1) -> `excluded`.
2. LongScribe Accurate / High Accuracy -> `separate_tier` (Model 6), only after the gates.
3. Unpublished terms (Model 2) -> `unknown`; free plan over its allowance -> `excluded`.
4. Cost (Model 3-4), then the flag (Model 5).

Consequence: a plan that is "not costed" (Notta Business, Transkriptor Team, Maestra Lite/Basic/
Premium, GoTranscript AI Subscription) is still `excluded`, not `unknown`, where a published limit
is broken (e.g. Notta Business, 300 min/file and 200 uploads/month, is `excluded` for 600-minute
files and for > 200 files). The `separate_tier` count of 117 (= 3 x 42 - 9) is only reached if
the gates run before the separate-tier rule: Premium (Accurate) breaks its 500 recordings/month
on 7 workloads and Premium Pro (Accurate) its 2,000 on 2. This confirms the order for those
two steps; the order between gates and `unknown` is not confirmed by any published number.

## G1. LongScribe `estimate` vs `estimate_open_limits`, and the 309 figure (Model 5, Model 7)

Model 5 says LongScribe's per-file duration is known from code, so LongScribe plans with an empty
`max_file_minutes` (Free, Free + one-time top-up, Premium, Premium Pro) are flagged `estimate`
here. That yields 418 `estimate` results. Model 7 says 309 of 4,368 are `estimate`. The difference
(109 after G2) is exactly the number of numeric results of those four LongScribe plans (2 + 32 + 35
+ 40). The published 309 is therefore reproducible only if every LongScribe result is flagged †,
which contradicts the sentence in Model 5. I followed the text. Either the 309 figure is stale or
the text is; the documentation should say which.

## G2. Lifetime file caps (Model 1; Otter Basic)

Model 1 lists "lifetime" among the file gates but not how a lifetime cap is compared with a
monthly workload. Otter Basic allows 3 file imports per user, lifetime. On `1h_30min` (2 files,
60 min) the first month fits. Chosen: any finite lifetime cap is broken by a recurring monthly
workload, so the plan is `excluded` on every workload. This also makes the numeric total equal
the published 2,488; comparing the month's files with the cap would give 2,489.

## G3. LongScribe Free + one-time top-up: when is the pack bought? (Model 3-4, Limitations,
Twelve-month view, plan note)

The plan note says the 3-recording cap is lifted only by a positive top-up balance; the
Twelve-month view says the cap applies "whenever its pack balance is zero". Neither says what the
single modeled month costs when minutes fit in the 1,000-minute allowance but there are more than
3 recordings. Chosen: one $10 pack is bought in that month to lift the cap (cost $10.00, e.g.
`1h_3min`, `5h_60min`). With <= 3 recordings and <= 1,000 minutes no pack is needed and the cost
is $0.00 (identical to the Free row, e.g. `1h_30min`, `1h_60min`). Otherwise packs =
ceil((minutes - 1,000) / 10,000). Not addressed: whether the cap re-applies within the month
after an exactly-consumed pack (no workload hits this edge with the current data). Alternative
readings (always charge the pack because it is in the plan name; or `excluded` when no pack is
"needed" for minutes) change results.

## G4. Annual pools: monthly cost of overage (Model 3)

"Annual pools are compared with 12 months of demand" does not say how the annual overage becomes
a monthly figure. Model 4 ("bought in the month they are needed", "first-month cash outlay")
could imply that nothing is charged until the annual pool is used up. Chosen:
monthly = (annual invoice + overage on (12 x monthly minutes - annual pool)) / 12. Applies to Sonix
Core/Advanced/Pro annual, HappyScribe Basic/Pro/Business annual and Simon Says Starter/Pro/Pro+
annual (`quota_period = year`). All of these are prorated, so block rounding does not interact.

## G5. "Unpublished overage price" vs "allowance exceeded" for paid plans (Model 2)

Model 2 says unpublished extra-minute prices give `unknown`, and that a free plan over its
allowance is `excluded`. It is silent on whether a paid plan's published minute pool is a hard
limit (which would be a gate -> `excluded`). Chosen: paid plan over its pool with no overage price
-> `unknown`. Concerned rows (notes say "No priced overage", "top-ups not priced here", or
"extra-hour rates ... are not modeled"): Notta Pro, Otter Pro/Business, Descript
Hobbyist/Creator/Business, Rev Essentials/Pro, Transkriptor Lite/Pro/Bulk *, ElevenLabs
Starter/Creator/Pro. ElevenLabs is notable: the vendor publishes approximate extra-hour rates,
but the plan note says they are not modeled; I followed the note.

## G6. What exactly triggers † (Model 5)

Model 5 names two triggers: an unpublished per-file duration limit, and a fair-use cap on a plan
"advertised as unlimited or without a minute pool". Chosen mapping to columns:
- empty `max_file_minutes` (except LongScribe, G1) -> †;
- `minute_pool = none_published` -> † (TurboScribe Unlimited, Transcribethis.io Standard/Premium,
  Transcript LOL Unlimited, ScreenApp Pro/Max, Riverside Free).
- `minute_pool = bounded_by_file_limits` (TurboScribe Free, Transcribethis.io Free, Transcript LOL
  Free) is **not** †: these free plans have no minute pool, which literally matches "without a
  minute pool", but their per-day and per-file caps bound the monthly volume. The column name
  suggests that was the intent; the text does not say so.
Silent: an unpublished per-file **size** limit, files-per-month or files-per-day limit does not
make a result † under the text (e.g. Notta Pro, Otter, Sonix have no `max_file_mb`); I did not add
it. Usage/per-minute plans with `minute_pool = published` and a 0 pool (Sonix PAYG, Temi, etc.)
are † only through the empty duration limit.

## G7. Which "free plan without transcript export" (Model 1)

No column records export. Only Notta Free's note says "transcript export is a paid feature";
it is `excluded` on every workload. Descript Free's note mentions watermarked *video* export only;
treated as having transcript export. Riverside and Clipchamp notes state TXT/SRT export.

## G8. Trials (Model 1)

"A one-time trial" is a gate, but whether it excludes always or only when the trial allowance is
exceeded is not said. Chosen: `billing = trial` or `quota_period = one_time` -> `excluded` on
every workload (Sonix Free trial 30 min, HappyScribe Free 10 min, ScreenApp Free), because a
one-time allowance cannot cover a recurring monthly workload. Same reasoning as G2.

## G9. Team / per-seat plans (Model 2, Limitations)

Model 2 lists "seat minimum" as an unpublished term, and Limitations says per-seat plans assume one
seat. Many rows have `per_user = True` (Otter, Sonix, Descript, Rev, Simon Says) and are costed as
one seat. No column records whether the seat minimum is published. Chosen: `unknown` only where
the notes say the minimum seat count is unresolved/not confirmed: Transkriptor Team (monthly and
annual, whose pool, price and `minute_pool = published` would otherwise allow costing) and Notta
Business (which is unknown anyway, `quota_period = unpublished`).

## G10. "Unresolved" billing and unpublished pools (Model 2)

`billing = unresolved` (Maestra Lite/Basic/Premium: prices captured under the yearly toggle only;
GoTranscript AI Subscription) -> `unknown`. `quota_period = unpublished` (Notta Business, Clipchamp
Free) -> `unknown`. For Clipchamp, Model 2's "free plan whose allowance is exceeded is excluded"
cannot be applied because the allowance is unknown; I chose `unknown`, not `excluded`.

## G11. Annual base price: invoice/12 vs the `monthly_usd` column (Model 3)

Model 3 says "annual invoice / 12". For annual rows the `monthly_usd` column is a 4-decimal rounding
of that (e.g. Notta Pro 8.1658 vs 97.99/12 = 8.16583). Chosen: `upfront_usd / commitment_months`
in Decimal, rounded once at the end. Same cents either way on the current data. For Otter and
Descript annual the invoice is itself derived (12 x printed monthly equivalent, per notes).

## G12. Rounding (Model 3; Verification mentions "rounding" tests)

The rounding rule and the point at which it applies are not stated. Chosen: full Decimal precision
throughout, one ROUND_HALF_UP to cents on the final monthly figure. Whole-block overage uses
ceil(excess / block) whole packs (LongScribe, UniScribe, Maestra), prorated overage uses
excess x price / block minutes (Sonix "per second", Simon Says "rounded to the minute",
HappyScribe, GoTranscript, Temi, TranscribeMe, Wreally). Workloads are whole minutes, so per-second
vs per-minute proration does not change results.

## G13. Size gate units (Model 1)

"128 kbit/s MP3 = 0.96 MB per minute" is stated, but limits are given in decimal MB in the CSV
while vendors quote GB/GiB (LongScribe 90 MiB = 94.3718 MB, 2 GiB = 2147.4836 MB; TurboScribe
"5 GB" = 5000 MB). Chosen: file_minutes x 0.96 > max_file_mb -> excluded (strict `>`, so a limit
met exactly passes). LongScribe Free / Free + top-up therefore pass 60-minute files (57.6 MB) and
fail 180-minute files (172.8 MB). Model 1 does not say whether "limit met exactly" passes; I
assumed yes for all gates (`>` not `>=`).

## G14. Files spread over the month (Workloads)

Daily caps use the `peak_files_day` column (= ceil(files/30)). Whether the per-day count also has
to respect "one file at a time" (UniScribe Free, TurboScribe Free, Transcript LOL Free notes) is
not modeled; such concurrency notes are ignored.

## G15. LongScribe Accurate mode and High Accuracy (Model 6)

Model 6 says these are "priced" but reported as `separate_tier`. It does not give the pricing rule
for them, so I applied the standard LongScribe rule (Model 3-4) with the plan-row inputs, and every
`separate_tier` row (117 of 117) carries a cost:

- Premium (Accurate mode) / Premium Pro (Accurate mode): monthly price ($9.99 / $14.99) plus
  ceil(max(0, 3 x audio minutes - 5,000 or 20,000) / 10,000) x $10 packs. The 3x factor comes from
  the Model 6 text and the plan notes ("Accurate consumes 3x"). Assumed, not stated: top-up packs
  are also consumed at 3x (the overage_terms cell says "Accurate consumes 3x" next to the pack
  price, which I read as applying to the pack balance too), and the 3x applies to the whole
  workload (no mix of modes).
  Example: 100 h -> 18,000 plan minutes, 13,000 over Premium's 5,000 -> 2 packs -> $29.99.
- High Accuracy: $24.99 plus ceil(max(0, audio minutes - 2,000) / 1,000) x $12.99 (its own
  balance; the plan note says it is separate from the standard balance). Example: 100 h -> 4 packs
  -> $76.95.
- Whole packs bought in the month of need, carried-over minutes not valued (Model 4), the same as
  for the standard LongScribe plans.

Gates still apply first: the Accurate rows inherit the 500 / 2,000 recordings-per-month and 2 GiB
size limits (9 results `excluded`, which reproduces the published 117). High Accuracy has no
published file gates (all limit columns empty), so it is `separate_tier` on all 42 workloads.
Silent in the methodology: whether High Accuracy has a recording cap, a per-file size or duration
limit, or whether its result would be † (its `max_file_minutes` is empty; Model 5's LongScribe
"known from code" sentence may or may not cover it). The status `separate_tier` sidesteps the flag.
The 3x consumption does not affect any gate, since no minute-based gate exists for those rows.

## G16. Notes that state rules used

- LongScribe Free + one-time top-up (note): cap lifted by positive balance; 90 MB upload cap still
  applies -> used (G3; `files_month` empty, size gate kept).
- UniScribe paid (note): packs valid 90 days, modeled as bought in the month of need -> used
  (Model 4).
- Simon Says annual (note): "whether credits are granted upfront is not stated". Not treated as an
  unpublished term: with uniform monthly demand and prorated overage, an annual pool and twelve
  monthly grants give the same cost under G4.
- Transcribethis.io Free (note): "only the first 5 minutes of a file are transcribed" -> encoded as
  max_file_minutes = 5, so only 3-minute files pass.
- TranscribeMe (note): "billing-increment limits not published" -> not treated as an unpublished
  overage price (price per minute is published, workloads are whole minutes); flagged † via the
  missing duration limit.
- Descript (note): "media minutes are not a dedicated transcription balance" -> ignored; the pool
  is treated as transcription minutes, assuming no other use. Same for ElevenLabs shared credits
  (the note itself states this assumption).
- Notta Free (note): "Only the first 3 minutes of each recording" -> excluded anyway by the export
  rule (G7) and the 3-minute cap.

## G17. Things the methodology mentions that are outside this replication

Summaries (Model 7), pack split (Model 8), sensitivity analysis and twelve-month view need only
the per-plan results and were not replicated. Promotions are "recorded but not used"; no promotion
column exists, so nothing was applied.
