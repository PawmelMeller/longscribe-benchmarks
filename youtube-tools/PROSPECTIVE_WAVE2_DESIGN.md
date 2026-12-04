# YouTube Transcription Tools Benchmark: prospective wave 2 design

Status: **registered design, not started.** Registered by the commit that adds this file to the public repository (its commit date is the
registration date), before
any wave 2 video is selected, uploaded or run. It extends the existing benchmark
(https://longscribe.com/research/youtube-transcription-tools-benchmark/); it is not a new benchmark and gets no new
page. LongScribe designs, funds and publishes the study and is one of the products tested: it is not independent.

## 0. Preconditions (all must hold before the first upload)

1. Addendum S of the free-tools wave (collection window to 2027-01-31) is closed. Nothing here runs earlier, and no
   module S file, speaker or result is used here.
2. The owner approves the start in writing; the approval and date are recorded in `DEVIATIONS.md`.
3. This design is unchanged since registration, or every change is a dated amendment committed **before** the
   affected step and listed in section 12. Changes after any wave 2 output exists are post-hoc and labelled so.
4. Budget: 0 (no purchases, no new accounts, no new trials). Only allowances of existing accounts and public tools.

## 1. Questions

- Q1 (primary). On YouTube videos with **no caption track**, how do the word error rates of the URL tools that
  returned complete transcripts in wave 1 compare on the same videos?
- Q2. Which tools accept the link, return a complete transcript, keep the original language and handle 30+ minute
  videos (functional, per video, declared vs observed as in the wave 1 capability table)?
- Q3. Does the order of Q1 hold within language and speech-type strata? (descriptive only)

Not asked: an overall winner, equivalence of any two products, run-to-run reliability (one upload per cell).

## 2. Video selection (deterministic)

Candidate pools, all with redistribution rights and verbatim references:

| Stratum | Source (licence) | Language | Speech type |
| --- | --- | --- | --- |
| R-EN | LibriSpeech test-clean and test-other (CC BY 4.0) | en | read audiobook |
| F-ES, F-PL, F-DE | FLEURS test split (CC BY 4.0) | es, pl, de | read sentences |

Exclusions, applied before ranking: every speaker used in wave 1 (`dataset_manifest.csv`), in public30
(`dataset_manifest.public30.json`), in free-tools Tests A to C and in module S; FLEURS sentences used in wave R.

Ranking: each candidate speaker is ranked by `sha256("ytb-wave2-20270201|" + speaker_id)`; lowest first. One video
per speaker, so videos are speaker-independent by construction (wave 1 had LibriSpeech speakers recurring across
videos, which reduced its independent clusters). A video is the speaker's utterances in corpus order, trimmed at the
last utterance boundary before the target length.

Core set: **12 videos of about 10 minutes**: 6 R-EN, 2 F-ES, 2 F-PL, 2 F-DE. Long set: **3 R-EN videos of 30 to 35
minutes** (three further speakers), functional and WER per video, not pooled with the core set. Reserves: the next 2
ranked speakers per stratum, used only to replace a video whose upload or rights check fails before any product run.

Rights check per video before upload: source licence, attribution text in the video description, no music or third-
party content (wave 1 video c07 drew an automated audio claim), recorded in `wave2/rights_check.csv`.

## 3. References and scoring

References are the corpus transcripts in utterance order, frozen with SHA-256 before upload. Scoring reuses the
wave 1 pipeline unchanged: normalizations N0 to N3 (N1 primary), jiwer 3.1.0 global alignment, S/D/I, deletion
share, word-count ratio, repetition screen, completeness rule of wave 1. Synthetic-data tests of the scorer must pass
before scoring (`youtube-tools/tests/test_score.py`).

## 4. Upload and caption control

- Upload unlisted to the existing study channel; remove every caption track in YouTube Studio as in wave 1, then confirm
  "no caption track" with `scripts/caption_state.py` at three points: after upload, within 1 h before each product
  run, and within 1 h after it.
- If a caption track exists at any of the three checks, the cell is `ambiguous_source`: kept, listed and excluded
  from Q1. The caption track is removed again and the cell is **not** re-run.
- A check showing no captions at one moment is never taken as proof that a product ran its own speech recognition;
  the page states only "returned a transcript for a video with no caption track".

## 5. Products and free allowance (state at registration; re-read on the start day)

| Product | Access | Allowance used for planning | Cells planned |
| --- | --- | --- | --- |
| TurboScribe | existing Free account | 3 transcriptions per rolling 24 h, 30 min per file | core 12 + long 3 (cut at 30:00 is recorded as partial) |
| TubeTranscript.io | existing Free account | 15 per day signed in | core 12 + long 3 |
| Recall | existing Free account | 10 per month | core 12 over two monthly allowances |
| whisper.cpp (local, ggml-small) | local | none | core 12 + long 3 (file path, category C, never ranked as a link tool) |
| LongScribe | existing ordinary Free account, never admin | 3 jobs per calendar month | first 9 core videos by rank over three months |
| YouTubeTranscript.dev | existing Free account | 10 credits per month; about 6 credits per 10-minute video without captions | first 4 core videos by rank |
| Caption-only tools (YouTube native, DownSub, Tactiq) | public | none | 2 caption-control videos (one manual, one automatic track) |

Products with no free path to a complete no-caption transcript in wave 1 (Kapwing, ScreenApp, NoteGPT, Riverside,
Transkriptor, Notta exports, VEED, Happy Scribe, BibiGPT after its 3 videos) get one functional attempt on core video
1 to record whether that changed, and no more.

Cost in free allowance: about 15 TurboScribe uploads over 5 days, 15 TubeTranscript.io runs in 1 to 2 days,
12 Recall items over 2 months, 9 LongScribe jobs over 3 months, about 24 YouTubeTranscript.dev credits over 3
months. If an allowance is lower on the start day, the planned cells for that product shrink to the first k videos
by rank; this is recorded before the first run of that product.

## 6. Run order and retries

- Window: 2027-02-01 to 2027-04-30, after the preconditions. Order: caption controls, then core videos by rank,
  then long videos; LongScribe runs last within each month, after every competitor cell of that month.
- One first attempt per cell. Retries only for infrastructure failures before processing (HTTP 5xx, upload
  timeout, tester error, page crash), at most 2, logged with the reason. Never retry because of output quality,
  WER or a missing passage. A retry never replaces a completed first attempt.
- A byte-identical repeat export counts as one observation.

## 7. Stopping and freezing

Collection stops when every planned cell is attempted or the window ends. Then, **before any scoring**, the list of
unattempted cells and reasons is committed (`wave2/unattempted.csv`) and the results tag is frozen. Wave R scored
outputs before this list existed; that deviation is not repeated.

## 8. Statistical plan

- Q1 set: videos completed by every product in a comparison set. Primary: N1 micro WER per product. Pairwise
  differences with paired video-level sign-flip permutation tests (exact enumeration up to 20 nonzero videos) and
  Holm correction across the pairs of that set; percentile video bootstrap intervals as description.
- Minimum attainable two-sided p with k nonzero videos is 2/2^k. With 4 products (6 pairs) a pair can pass Holm at
  0.05 only if k >= 8, which is why the core set has 12 speaker-independent videos. LongScribe (9 videos) and
  YouTubeTranscript.dev (4 videos) are compared only on their shared subsets; with 4 videos no difference can pass
  and none is claimed.
- A pair is called different only if the permutation test passes and N1, N2 and N3 agree in sign. Otherwise "not
  distinguishable", which does not mean equivalent (no equivalence margin is set).
- Leave-one-video-out on every reported difference; a difference whose sign flips is reported as fragile.
- Strata (Q3), long set and functional results are descriptive; no test.
- Wave 1 and wave 2 results are reported side by side and never pooled: different videos, dates and speakers.

## 9. Publication

A versioned addendum to the existing page and release (`youtube-tools/wave2-v1.0.0/`), with CHANGELOG, checksums and
a new Zenodo version. Historical wave 1 results, including unfavourable LongScribe results, stay unchanged.
Product exports are not published where corpus licences or vendor terms do not allow it; per-video error counts are.

## 10. Known limitations accepted in advance

One upload per cell; read speech only in the core set (no conversational speech); four languages; free plans on
the test dates only; LongScribe is the organizer; allowances may change before the start.

## 11. Data and code

Inputs and scripts: `youtube-tools/scripts/` (wave 1 pipeline), `extensions-2026-12/scripts/` (scoring, permutation),
`audit-2026-12-05/scripts/youtube_capability_matrix.py` (capability table). Nothing in this design requires private data.

## 12. Amendments

None.
