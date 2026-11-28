# Reproducible Public-Corpus Transcription Benchmark — protocol v3.1 ("public30")

**Status:** pre-registered 2026-11-28, before any audio for this study was selected, downloaded or sent to any
transcription product. Amends [../PROTOCOL.md](../PROTOCOL.md) (v3 draft, never frozen, 0/100 references).
Owner and publisher: LongScribe, which is also a participant in the comparison.

## Why the amendment

The v3 draft required two independent human transcribers for every clip. Nobody was recruited, so the study
stayed at 0/100 for 18 days. v3.1 uses the corpus publishers' own human transcripts as references, which is
standard practice in public ASR benchmarks (for example, the Hugging Face Open ASR Leaderboard and OpenAI's
Whisper evaluation both use publisher references for LibriSpeech and AMI).

## Disclosure (shown on the published page)

> This benchmark is conducted and funded by LongScribe, a participant in the comparison. All raw results,
> reference sources and scoring scripts are publicly available for independent verification.

- This is a vendor study, not an independent laboratory test.
- These public corpora may appear in the training data of tested models. The set is not a guaranteed holdout.
- English only. No conclusions about other languages.
- LibriSpeech, AMI and ICSI have been used in earlier LongScribe research. Sessions and speakers that appear in
  any earlier LongScribe benchmark or research file are excluded (rule S0 below).

## Sources and references

| Corpus | Release | Licence | Reference |
| --- | --- | --- | --- |
| LibriSpeech test-clean, test-other | OpenSLR SLR12 | CC BY 4.0 | Publisher `*.trans.txt` |
| AMI Meeting Corpus | University of Edinburgh, Mix-Headset audio, manual annotations v1.6.2 | CC BY 4.0 | Publisher NXT word annotations |
| ICSI Meeting Corpus | University of Edinburgh, `interaction.wav`, core NXT v1.0 | CC BY 4.0 | Publisher NXT word annotations |

The OpenSLR SLR16 AMI mirror (different licence) is never used. Annotation archives are pinned by SHA-256.

## Selection rules (deterministic; seed `longscribe-public30-2026-11-28`)

- **S0 exclusion:** drop any AMI/ICSI session or LibriSpeech speaker named in any file under
  `benchmarks/transcription/`, `tests/*v3*` or `scripts/*v3*`/`scripts/*benchmark*` at commit time (except the
  candidate intake list itself).
- **AMI (10) and ICSI (10):** candidates are the 60-second windows in
  `../research_intake_priority_100plus30_20261110.json` (primary and reserve), filtered by S0. They are ordered by
  `sha256(seed + "|" + proposal_id)`, and windows are taken in that order with at most one window per session.
  A window is skipped only when it has fewer than 50 publisher words fully inside it, or its audio cannot be
  fetched byte-exactly. Every skip is logged with its reason.
- **LibriSpeech (5 test-clean + 5 test-other):** speakers not excluded by S0 are ordered by
  `sha256(seed + "|" + subset + "|" + speaker)`. Each speaker contributes one utterance: the first by
  `sha256(seed + "|" + utterance_id)` with a duration between 12 and 35 seconds.
- **Reference words:** publisher words lying fully inside the window. Words crossing a window edge are recorded
  but not scored. The cut audio is identical for every product.

### Addendum A (2026-11-28, after a dry run of the meeting selection, before the frozen build and before any product run)

- Transient publisher errors (HTTP 429/5xx, timeouts) are retried with backoff (6 attempts). The dry run hit many
  HTTP 503 responses from the AMI server, and skipping those windows would have made the selection depend on
  server load. A window is skipped only after all retries fail.
- Reference cleanup: NXT punctuation tokens are omitted, truncated word fragments (`trunc="true"` in AMI, or a
  trailing `-` in ICSI) are not scored, and AMI spelled letters such as `L_C_D_` become `LCD`. No other edits.

### Addendum B (2026-11-28, after the build, before any product run)

- **Turn-ordered meeting references.** The first build ordered AMI/ICSI words strictly by start time, which
  interleaves overlapping speakers word by word ("maybe it won't for the be native very w"). No single-stream
  transcript can reproduce that. Each speaker's words are now grouped into turns (gap < 1.0 s), and turns are
  ordered by start time, as in the utterance-level references commonly used for AMI/ICSI. Audio and selection
  are unchanged; only `references/1[1-9]*`, `references/2*` and `references/30*` were regenerated
  (`--rebuild-references`).
- **Upload file = MP3.** Upload automation accepts at most 10 MB per file, and the WAV is 45 MB. Every product
  receives the same MP3 derived from the frozen WAV (48 kbit/s CBR, mono, 16 kHz, libmp3lame/ffmpeg 9.0.1,
  bitexact, no metadata; SHA-256 in the manifest). This is lossy compression applied identically to all
  products. The WAV and clips stay published as the canonical source.

### Addendum C (2026-11-28, after the LongScribe runs, before any competitor run)

- The first LongScribe High Accuracy run (job `48c363ca…`) delivered about 3 minutes of transcript twice. The
  cause was an ElevenLabs Scribe v2 repeat with zero-length timestamps, which LongScribe passed through. It was
  fixed and deployed in PR #1595 (prod commit `4196303f`).
- That first run **stays the primary published High Accuracy result** and is scored exactly as delivered.
- One additional, clearly labelled LongScribe-only rerun after the fix is published next to it. Competitors get
  a single attempt, so the rerun is never used to rank High Accuracy above a competitor. Prod logs show the rerun
  received a clean Scribe response (nothing dropped), so it does not exercise the fix itself.
- The bootstrap intervals in `results.public30.json` are computed on the clip-summed WER (output assigned to
  clips by timestamps), which can differ from the global WER.

### Addendum D (2026-11-28, competitor runs, free plans only)

- Per the owner's decision, no paid plan was bought and no paid trial was started. Every competitor ran on its
  free plan or free trial with default settings, language set to English where offered. Google sign-in was used
  where a product requires an account; Sonix and Rev accounts were created that way, and their mandatory sign-up
  surveys were answered with generic values.
- **Free-plan promotional lines.** TurboScribe (SRT, first cue) and Sonix (SRT, a line in two cues) insert an
  advertising sentence into the export. The primary figure is scored **as delivered**; a second figure with those
  sentences removed (regexes in each `run.json`) is reported next to it. The two figures are identical in this run, because
  the Whisper English normalizer already drops parenthesised text, which is how both sentences are written.
- **Outcome `limit`:** Happy Scribe (balance 0 min, order needs 23 min), Otter.ai (no free imports left on the
  account), Transkriptor (free path gives only the first 5:33 of 23:19; partial, excluded; a second, newly created account on the trial gave the same partial result) and Notta (transcript accepted but every export locked to Pro/Business). Nothing was copied out of the Notta UI, so Notta has no score.
- **Otter.ai, second run (not a free-plan result).** The first Otter account had no imports left (`limit`). At the
  owner's request a second Google account of the owner was used. It had no Otter account, so signing in created one
  and started a 7-day Pro trial (10 imports). The file was run there once: global WER 18.4% (18.3% without the one
  'Unknown:' speaker prefix), clip-level 95% interval 15.2-22.0%. This is a **new account on a trial**, kept in
  `runs/otter-pro-trial-new-account/` and reported separately; it is not comparable with the free-plan runs and is
  not used to rank Otter against them. The same attempt on Notta was abandoned at Google's first-time consent screen
  (no account existed; none was created).
- All eleven configurations were attempted; none is left untested. Otter.ai and Transkriptor sign in through a Google
  pop-up that the automation cannot drive, so the owner completed those two sign-ins by hand.
- Export formats differ (segment length, line splitting) and were left at each product's defaults; the primary
  metric is global WER on the exported text, so cue boundaries do not affect it.
- Processing times for these runs are upper bounds only (not polled continuously).

### Addendum E (2026-11-28, LongScribe High Accuracy stability)

- To get a fair single figure for High Accuracy, four more LongScribe-only runs were made on the same file, same
  settings, prod commit `4196303f` (jobs in `runs/longscribe-high-accuracy-repeat-1..4/`). Together with the earlier
  labelled rerun that is five runs after fix #1595.
- Global WER of those five: 17.4%, 17.8%, 17.7%, 18.1%, 17.4%. Median 17.7%, range 17.4-18.1%.
- The first run (30.4%, Scribe repeat bug) stays the primary published result of that first attempt. Out of six full
  runs of this file, one showed the bug (before the fix); none of the five after the fix did.
- Prod logs (app and source-worker, previous 40 minutes) show **zero** `SCRIBE_V2_UNALIGNED_REPEAT_DROPPED`
  events: Scribe answered cleanly in all four new runs, so these runs again do **not** exercise the fix itself. The
  bug is intermittent and the sample is small; the figure above describes a clean Scribe response, not protection
  against a repeat.
- None of the repeats is used to rank High Accuracy against a competitor (competitors got one attempt). They are
  reported as a LongScribe stability range only.

### Addendum F (2026-11-28, per-clip scoring artifact found after the runs)

- **What was found.** With the pre-registered per-clip method (a whole subtitle cue goes to the clip containing its
  midpoint), LongScribe Standard and Accurate showed 13.0% and 13.9% WER on LibriSpeech other against 2.6-4.8% for
  the other products. Clips 09 and 10 explained all of it: LongScribe wrote one 20 s cue (132.08-152.36 s) that
  spans the end of clip 09 and most of clip 10, so clip 10's words were counted as 13 insertions in clip 09 and 13
  deletions in clip 10. This is a scoring artifact, not a recognition difference. The **global WER is unaffected**.
- **What was added.** `score_public30.py` now also reports `per_clip_aligned` / `per_group_aligned`: one global
  alignment of the whole transcript to the concatenated references, with each substitution or deletion counted for
  the clip that owns the reference word and each insertion for the clip of the preceding reference word. No
  timestamps are used, and the per-clip sums equal the global S/D/I exactly (checked for every run).
- **Rule.** The pre-registered timestamp method stays in the results. Per-corpus figures that are published must use
  the aligned method, and must say so. With it, LongScribe Accurate/Standard score 3.0% / 3.9% on LibriSpeech other.
- This is a post-hoc scoring change, applied identically to every product, and was made after seeing the results; it
  is disclosed here for that reason. Per-clip bootstrap intervals still use the timestamp method and are therefore
  unreliable for products that write long cues.

## Test file

- Single 16 kHz mono PCM16 WAV: the 30 clips in fixed order (LibriSpeech clean, LibriSpeech other, AMI, ICSI,
  each group in selection order), separated by 2.0 s of digital silence. No other processing.
- The 30 individual clips, the clip timestamp map and SHA-256 of every file are published as well.
- Every product receives this exact file (same SHA-256), in one upload, with language set to English where the
  product allows it, and default settings otherwise. Settings are recorded per product.

## Products (11 configurations)

LongScribe Standard (Groq, Whisper large-v3-turbo), LongScribe Accurate (Groq, Whisper large-v3), LongScribe High
Accuracy (ElevenLabs Scribe v2), TurboScribe, Notta, Happy Scribe, Descript, Otter.ai, Sonix, Rev (AI
transcription only) and Transkriptor. Model and provider are disclosed where known; otherwise "not disclosed". All
are tested as complete products (pipeline + post-processing), not as raw models. No free-trial circumvention and
no paid plan without the owner's approval. A product that cannot process the file gets an outcome code
(`unsupported`, `limit`, `failed`, `timeout`, `empty`) and is never imputed or silently dropped.

## Metrics

- **Normalization:** `whisper-normalizer==0.1.12` `EnglishTextNormalizer` (the OpenAI Whisper English normalizer,
  also used by the Open ASR Leaderboard). It removes fillers (um, uh, hmm, mm...), punctuation and casing, and
  standardizes numbers and spelling. Applied identically to references and outputs.
- **Primary:** global WER of the whole file, `jiwer==3.1.0`, reference = the 30 clip references joined in file
  order. S, D, I and N are reported.
- **Secondary:** WER per corpus and per clip. Output words are assigned to clips by the export's timestamps
  (SRT/VTT/JSON) and the timestamp map, using the segment midpoint. Segment boundaries can be imprecise, so this
  is supporting evidence only.
- **Uncertainty:** 95% intervals from 2,000 paired bootstrap resamples over clips, numpy seed 20261128.
  Differences whose interval includes zero are reported as "not distinguishable".
- **Also reported:** processing time (upload complete to transcript ready, one job, single measurement), price
  for 1/10/50/100 hours/month from dated public pricing pages, limits and features from dated sources.
- **No combined score.** Category leaders are named only after measurement.

## Not claimed

No "independent", "most accurate overall" or "guaranteed" claims. A single upload per product says nothing
about reliability over time. Context from earlier clips in the same file may help or hurt models.
