# Deviations from protocol v1.0.0

Recorded with date, run ids and effect on metrics. The registered protocol is not edited retroactively.

## D-001 (2026-11-29) Explicit Buzz model in the command line
- Runs: `A-en|es|pl-buzz-primary-01`.
- Buzz Primary was started with `--model-type whisper --model-size tiny` on the command line. This matches the
  default reported from the 1.4.5 source and CLI docs, but the application's own default was not verified in a
  clean UI at the time.
- Effect: none on transcripts if Tiny is the real default. Follow-up: verify defaults in the UI, never described
  as factory settings if preferences were already written.

## D-002 (2026-11-29) Timing script matched the wrong file
- Runs: `A-es-buzz-primary-01`, `A-pl-buzz-primary-01`.
- The first timing script used the wildcard `*es*`, which also matches `test-a-en (transcribed on ...).txt`.
  It declared the ES job finished after 10 s and started the PL job while Buzz was still processing ES. The jobs
  were queued in one Buzz instance.
- Effect: ES and PL elapsed times are not comparable and the PL time is not reported. Transcripts and WER are
  unaffected and were not regenerated. EN elapsed (206.5 s) includes application start and model download.
- Fix: `scripts/run_buzz.ps1` uses exact per-language names and runs jobs strictly one after another, with a
  regression test in `tests/test_run_buzz_script.py`.

## D-003 (2026-11-29) whisper.cpp skipped four English utterances
- Run: `A-en-whispercpp-controlled-01`. Not a deviation from the protocol but a result that needs context.
- 4 of 11 reference utterances are missing from the output (117 deletions). First attempt kept as primary; the
  word coverage of 0.56 is not time coverage. Applying the frozen completeness criteria decides ranking
  eligibility.

## D-004 (2026-11-29) Whisper Web: model changed for ES and PL
- Runs: `A-es-whisperweb-primary-01`, `A-pl-whisperweb-primary-01`.
- The default model `whisper-tiny.en` is English only. For Spanish and Polish, Multilingual was ticked
  (`whisper-tiny`, 152 MB) and the language was chosen explicitly (Spanish/Castilian, Polish). Reason:
  `required_for_language_support`. EN ran on the default model and was not repeated on the multilingual one.
  Models therefore differ between languages and this is stated next to the results.
- Timing: the page is blocked during WASM inference, so only an upper bound is reported
  (EN 354 s cold, ES 310 s). These times are not ranked as accurate timings. For later runs an external
  monotonic clock outside the browser is preferred.

## D-005 (2026-11-29) Whisper Web ES output ends in a repetition loop
- Run: `A-es-whisperweb-primary-01`. Roughly 200 repeated "Y" tokens after a correct start: 241 insertions,
  WER above 100%. First attempt kept as primary, no regeneration.

## D-006 (2026-11-29) Buzz Controlled: unconfirmed CPU/threads
- Runs: `A-en|es|pl-buzz-controlled-01`. CPU use and 4 threads were requested through environment variables only.
  Buzz's own cached model hash, if read later, is recorded as verified after the test.

## D-007 (2026-11-29) Subtitle Edit tested at engine level
- Runs: `A-en|es|pl-fasterwhisper-xxl-controlled-01`.
- Subtitle Edit (v5.5.0-beta16, a beta build) is a window application and its Whisper engine is a separate
  program. The engine it uses (Faster-Whisper-XXL r245.4, `faster-whisper-xxl.exe 1.1.1`) was run from the command
  line with model small (multilingual), CPU, 4 threads, explicit language and all other options at the engine
  defaults. The Subtitle Edit window was not driven, so its own defaults, preprocessing and export were not tested.
  The result is labeled as an engine result and not as a Subtitle Edit Primary result.
- The vendor publishes no checksum for the engine archive; the SHA-256 recorded is our own.

## D-008 (2026-11-29) Products not run in Test A
- Google Pinpoint: not_tested, tester_tooling_limitation (see runs/pinpoint/STATUS.md).
- Adobe Podcast: pending_owner_input, date of birth needed to create the account (runs/adobe-podcast/STATUS.md).
- Otter: not_tested, the signed-in account is on a Pro trial (runs/otter/STATUS.md).
- VEED: export_blocked, EN only (runs/veed/STATUS.md).
- ElevenLabs demo: EN completed; ES technical_error after the one permitted retry; PL pending until its 60-minute timeout.

## D-009 (2026-11-29) Clipchamp: existing Microsoft account, imported through a timeline
- Runs: `A-en|es|pl-clipchamp-primary-01`. Existing owner Microsoft account (fresh_account false). Audio must be
  imported into a video project and added to the timeline before auto captions can run; only SRT is offered, so text
  was derived by removing cue numbers and time ranges. Spanish variant: Mexico. Times are upper bounds.

## D-010 (2026-11-29) Adobe Podcast: technical_error after the permitted retry
- Two sign-up attempts, ten minutes apart, both ended in an unknown-error page. See runs/adobe-podcast/STATUS.md.

## D-011 (2026-11-29) LongScribe tested on the owner's admin account
- Runs: `A-en|es|pl-longscribe-admin-primary-01`. The registered protocol and the reviewer asked for a fresh account with no
  admin rights. The owner instructed that the admin account be used, so these runs are labeled `admin: true` and are NOT
  a public Free-plan result: limits, credits and models of an admin account can differ. They must be shown separately
  from products tested on ordinary accounts and must not be presented as what a Free user gets. Quality was left on the
  default 'Automatic (Fastest)'; the language was set explicitly.

## D-012 (2026-11-29) Test B and C: timing is an upper bound for browser tools and was disturbed for some local runs
- Browser tools (Whisper Web, Clipchamp, Riverside) block or are polled, so their times are upper bounds. Test B local runs of
  whisper.cpp and Buzz Controlled overlapped with other jobs, so their Test B times are not comparable and are not ranked.
  Test C local runs (Faster-Whisper, whisper.cpp, Buzz) ran strictly one after another with no other CPU job and have exact times.

## D-013 (2026-11-29) Test C audio quality
- The 60 minute Test C file is 16 kbit/s mono MP3 to fit the tester's 10 MB upload tool limit; the 29:59 and 30:01 files are 32 kbit/s.
  Accuracy in Test C is secondary to completeness and limits.

## D-014 (2026-11-29) 120 minute Test C not run
- Only about 58 minutes of unique English FLEURS sentences exist in the chosen split and audio is not looped. Status: not_tested for all products.

## D-015 (2026-11-29) Riverside 60 minute result is incomplete
- The file was accepted and the last cue is at 3542 s, but only 48% of reference words were returned. Reported as incomplete and excluded
  from rankings of complete results. Word coverage is not the share of processed time.

## D-016 (2026-11-29) TurboScribe Test B/C blocked by the daily quota
- See runs-testb/turboscribe/STATUS.md. A second attempt on a second existing owner account was refused by the service ("one account per
  person"); no workaround was used. Pending the natural reset on the Test A account.

## D-017 (2026-11-29) Local file paths removed from logs
- Absolute local paths in committed run records and logs were replaced by `<scratchpad>`, `<repo>` and `<downloads>`; no result values changed.
  Test C MP3 files are not committed (rebuilt from `test-c/test_c_manifest.json`); an earlier commit in this PR branch history contains them.

## D-018 (2026-11-29) LongScribe High Accuracy 60 min: result after a product fix
- Attempts 1 and 2 (22:07Z, 22:17Z) failed with ElevenLabs HTTP 400 `invalid_audio`. Cause found in production logs and fixed in PR #1620 (an empty tail chunk was sent to Scribe), deployed 22:30Z.
  The run at 22:31Z (`runs-testc/longscribe-admin-high-accuracy/60m/postfix/`) is therefore not a first attempt on the same software: WER 4.66%, coverage 100%.
  Both the failures and the post-fix result are reported. Administrator account, outside the Free ranking (D-011).

## D-019 (2026-11-29) Completeness rule set after the data
- Rule: a transcript is `incomplete` when more than 20% of reference words are deleted (D/N), same rule in tests A, B and C (`results/completeness_all.csv`).
  The protocol listed coverage as a metric but gave no numeric threshold; this threshold was chosen after seeing results and is descriptive. Borderline: Riverside Test B (21.1%) and Test A EN (21.7%).
  Incomplete runs stay in the tables and are excluded from rankings of complete results. Word coverage (hypothesis words / reference words) is also reported but can be inflated by repeated text.

## D-020 (2026-11-30) whisper.cpp post-hoc diagnostic run before the results freeze
- `exploratory_analysis/whispercpp-max-context-0/`: the Test B whisper.cpp command with one change, `--max-context 0` (no previous-text prompt).
  Started 2026-11-29 22:45Z, i.e. before the freeze planned in NEXT_STEPS (step 9 was meant to follow step 8). No ranked result was changed or rerun.
- Result (public30 scorer unchanged): WER 26.6% (S 268, D 585, I 195, N 3946; 95% CI 23.2-31.5%), vs 74.2% registered (I 1224, S 1166).
  The registered failure is mostly repetition loops (insertions/substitutions), which disabling the context prompt removes.
- `post_hoc: true`, `eligible_for_ranking: false`. The registered 74.2% stays the whisper.cpp Test B result in all tables.

## D-021 (2026-11-30) TurboScribe Test B/C run one day after Test A
- Closes D-016. Test B and Test C (29:59, 30:01) ran on 2026-11-30 16:01-16:10Z on the Test A account after the natural daily reset, three files in order, no new account.
  Software may have changed between the days; this is disclosed, not corrected.
- 30:01 is truncated to 30:00 instead of being refused. Because Test C speech ends at 1797 s, this run cannot show speech loss past 30 minutes; it is reported as limit behaviour only.
- The TurboScribe SRT carries a promotional line in parentheses in the first cue. Test B: the public30 normalizer drops parenthesized text, so raw = stripped WER. Test C: raw is primary, stripped reported alongside.

## D-022 (2026-11-30) LongScribe Free supplemental runs after the results freeze
- Owner request before publication: replace the admin-only LongScribe evidence with an ordinary Free-plan run. Accepted by the
  methodology reviewer (ChatGPT, 2026-11-30 ~20:25 local) as a supplemental study. Label: "Publisher supplemental result - Free plan,
  administrator-assisted account activation, tested after the original results freeze. Excluded from the ranking."
- Earlier attempt (2026-11-29 21:57Z, runs-testb/longscribe-free/STATUS.md): a regular Free account was refused on Test B by the
  abuse protection ("You've used your free minutes for this month"); no transcription ran. That is why D-011 used the admin account.
- Account: fresh LongScribe Free account created 2026-11-30 by the owner. Two product interventions came first and are disclosed:
  (1) the per-network daily signup limit (1 account per IP per UTC day) blocked signup and was removed from the product
  (PR #1624, deployed 2026-11-30 ~19:00Z); (2) the automatic free-tier abuse flag gave the new account 0 minutes and was cleared by the
  owner through the admin panel. Result: 1000 min and 3 jobs, the ordinary Free allowance, no extra credits. An ordinary user is not
  guaranteed such an unflag.
- Settings: UI defaults (Automatic (Fastest), transcript source Auto), language explicit, first attempt counts, no retries.
- Input: public direct URL of the Test A MP3 in the public `longscribe-benchmarks` repository instead of a file upload (the browser
  used could not upload local files). Public file SHA-256 = local Test A file. The backend's temporary copy was deleted after each job,
  so its hash could not be checked; the server log shows a 2.00 MiB download for EN and the job durations (132/130/137 s) match.
  Timing is recorded but not compared with other products.
- Test A (2026-11-30 19:26-19:28Z), WER with asr-text-v1: EN 65.0% (S1 D169 I1, 64.3% deleted, incomplete), ES 6.0%, PL 6.3%.
  EN and ES are identical to the admin-account runs (D-011); PL differs by one substitution. The EN loss looks like a product defect
  (7 of 11 sentences missing), reported as recorded and not fixed for this study.
- Tests B and C: `quota_blocked_at_test_date`. After Test A the account showed 3/3 jobs, and a fourth submission was refused with
  "You've used all 3 free transcriptions for this month." No coupons or credits on this account.
- The frozen tag `free-tools-results-frozen-20261130` and its tables are unchanged; admin results stay and move to an appendix in the report.

## D-023 (2026-11-30) LongScribe Free, Test A after a product fix
- The D-022 English result (65.0%, 7 of 11 sentences missing) exposed a LongScribe defect: the Silero VAD gate kept 44 of 131 s of
  read speech, so most sentences never reached ASR. Fixed in PRs #1625-#1627 (stretched segments are re-transcribed from the original
  audio window; replacement only when the second pass has more text), deployed 2026-11-30 ~20:30Z. Not tuned on competitor results.
- A second fresh Free account (the D-022 account had used its 3 jobs) was created by the owner. It shared a device with the exhausted
  test accounts, so a device-correlated hard abuse flag (-2000) applied; an admin un-flag was undone by the first-job recheck until that
  bug was fixed (PR #1628, deployed ~21:00Z). The owner then cleared the flag: 1000 min, 3 jobs, no extra credits.
- Same settings and input path as D-022 (defaults, explicit language, public direct URL). The URL carries `?d022=postfix` because the
  shared URL transcript cache still held the pre-fix result for the plain URLs; same file bytes.
- Result 2026-11-30 21:07-21:09Z (asr-text-v1): EN 21.7% (S5 D51 I1, 19.4% deleted, complete by the 20% rule), ES 6.0%, PL 5.9%.
  In this EN run one stretched window (66 s) was recovered; two sentences in another window were still missing (the decoder split that
  window into segments under the trigger rate). An admin-account verification of the same build gave 7.6%; it is not a benchmark run.
- Publisher supplemental result after a product fix, post-freeze, excluded from the ranking. Pre-fix results (D-022) stay in the report.

## D-024 (2026-11-30) LongScribe Fastest 60 min, administrator verification after the ASR fix
- Owner request: show whether the ASR fix (#1625-#1627) also changes the 60 minute result. The Free accounts had no jobs left, so this
  ran on the administrator account (file upload, Automatic (Fastest), English), 2026-11-30 21:17-21:18Z, build e5b0203a.
- Result: WER 37.4% (S246 D2442 I55 of 7342), 33.3% of reference words deleted, so still incomplete. Before the fix: 61.9%, 59.8% deleted.
  Server logs show the VAD gate keeping 186-273 s of speech per 600 s chunk; the refill covers at most 4 windows per chunk.
- Publisher verification on an administrator account, not a benchmark run, excluded from the ranking. The original 61.9% stays.

## D-025 (2026-11-30) LongScribe Fastest 60 min after the VAD fix, administrator verification
- Root cause of the LongScribe losses in D-022 to D-024: the Silero speech gate missed quiet read speech next to loud speech (FLEURS
  levels vary from about -25 to -67 dBFS within one file); speech probability there was 0.00, so threshold changes did not help.
  Fixed by levelling a copy of the audio locally before detection (PR #1629, linear-time version #1630, deployed 2026-11-30 ~21:40Z);
  ASR still receives the original audio. Probe in the prod container: Test A EN kept as speech 32% -> 82%, 60 min chunks 29-62% -> 82-87%,
  meeting audio 94.8% -> 96.4%; silence, noise and hum stay removed.
- Same file and settings as D-024 (administrator account, upload, Fastest, English), 2026-11-30 21:43Z, build 3758d1c1:
  WER 12.5% (S446 D380 I91 of 7342), 5.2% deleted, complete. Before: 61.9% (original), 37.4% (D-024, refill only).
- An administrator check of the Test A English file on the same build gave 13.7% WER with all 11 sentences present (not a benchmark run).
- Publisher verification on an administrator account, not a benchmark run, excluded from the ranking. The Free-account Test A runs
  (D-022, D-023) predate this fix and are not repeated: both test accounts have used their monthly jobs.

## D-026 (2026-12-03) Byte-identical TurboScribe exports across runs (found in the 2026-12 audit)
- The Test B export `runs-testb/turboscribe/export.srt` (run recorded on 2026-11-30, 16:01-16:04Z) has the same
  SHA-256 (`c16fd4d1...a0`) as the public30 TurboScribe export of 2026-11-28. A deterministic decoder given the same
  MP3 can produce identical output, and the TurboScribe dashboard showed the 2026-11-30 job, but the stored files
  cannot prove that the second export came from a second run.
- Handling: the value stays; the cell is marked `provenance_unverifiable_duplicate_export` in the 1.1.0 analysis and
  the limitation is shown on the page. The two identical exports are **not two independent observations** of
  TurboScribe: they count as one observation, they are never pooled or averaged as two runs, and they say nothing
  about run-to-run variation. No ranking statement depends on this cell alone.
- The same check found two other identical pairs, both expected and disclosed: TurboScribe 29:59 and 30:01 (speech
  ends at 29:57, so the 30:01 output is the same file) and LongScribe Test A Spanish on the administrator account
  and on the post-fix Free account (same ASR configuration).

## D-027 (2026-12-03) Analysis release 1.1.0
- Re-scoring under the 2026-12 extension protocol (section 3.1). Normalizer naming corrected before execution
  (clarification C-1). Interval rule: at least 5 units (clarification C-2). Results in `analysis-v1.1.0/`.

## D-028 (2026-12-03) Permutation robustness check (clarification C-3, post-hoc)
- Added after a review of the 1.1.0 analysis: paired sign-flip permutation tests with Bonferroni within each
  comparison set (`analysis-v1.1.0/permutation_check.json`). Pairs that pass rule 1.6 keep that label; only pairs
  that also pass the permutation check are described as robust. Test B: 10 of 16 rule-1.6 pairs robust; Test A:
  English 1 of 5, Spanish 0 of 12 (8 units cannot reach the threshold), Polish 14 of 14.
