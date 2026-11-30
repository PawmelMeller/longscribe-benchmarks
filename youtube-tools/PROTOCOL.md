# YouTube Transcription Tools Benchmark 2026: protocol v1.0.0

Publisher and participant: **LongScribe** (longscribe.com). This is not an independent study. The protocol, dataset,
scoring code and every run record are public so that others can check the results.

Status: registered by a public commit and the tag `youtube-transcription-protocol-v1.0.0` (manifest hash correction: `v1.0.1`, see DEVIATIONS N-006) in
`PawmelMeller/longscribe-benchmarks` **before any ranked run**. The only product interactions before registration
were the qualification pilot on three public third-party videos (Section 6), which never enters a ranking. Changes
after registration are recorded in `DEVIATIONS.md` with date, affected runs and effect. This file is not edited
after registration except to fix typos (each such edit is listed in `DEVIATIONS.md`).

Methodology review: the design was checked by an external AI reviewer (ChatGPT) on 2026-11-30, as the owner
asked. Its corrections are listed in Section 13. This is not peer review.

## 1. Questions

1. Which tools turn a YouTube **link** into a transcript, and which of them work when the video has **no captions**?
2. How accurate are the transcripts on identical videos (WER), separately for videos without captions, with
   YouTube auto-captions only, and with human captions?
3. What does a **free** user actually get: sign-up, card, number of videos, maximum length, complete output, exports?
4. How do tools handle **long** videos (about 10, 30, 60 and 120 minutes)?
5. How many steps and how much time does it take to get a complete transcript?

There is no single overall winner. Each question gets its own answer, and none is declared where the data do not
support one (Section 10).

## 2. Tool categories

Assigned from observed behaviour, not from marketing copy. A product with several paths is tested per path.

| Code | Category | Rule |
| --- | --- | --- |
| A | Direct URL transcription | Accepts a YouTube link and returns a transcript for a video **with no caption track** (verified in Test C). |
| B | Caption extraction | Accepts a YouTube link but returns text only when a caption track exists. |
| C | File-based transcription | Needs an audio/video file from the user (no YouTube link). Tested with the same audio, reported separately and never ranked as a "YouTube link" tool. |
| U | Unknown | Accepts links but its mechanism could not be established. Labelled `unknown`, not guessed. |

"Uses its own speech recognition" is never claimed for a product. The page says "returned a transcript for a video
with no caption track", which is what was observed.

## 3. Products

Initial list from the owner's brief, extended with tools found in current search results and AI recommendations
(2026-11-29/30). The frozen list with entry URLs and pilot outcomes is `tools_manifest.csv`. Inclusion: the
product has an official site reachable on the test date and claims YouTube link or file transcription. Excluded:
products whose official site could not be identified (`excluded_unverifiable`), summary-only products that give no
full transcript, and paid-only products with no free path (listed as `paid_only`, not tested, no purchase without
the owner's consent).

LongScribe is tested on an **ordinary Free account**: no administrator rights, no extra credits, no trial, no
manual limit reset, no configuration change made because of competitor results. Any LongScribe run on an admin or
paid account is shown in a separate table and never in a free ranking.

## 4. Dataset (frozen; `dataset_manifest.csv`, `dataset_manifest.json`)

### 4.1 Controlled set (accuracy and limits)

**Controlled YouTube benchmark dataset**, not a representative sample of all YouTube videos. Twenty videos are
built deterministically (`scripts/build_dataset.py`, seed `youtube-tools-2026-11-30`) from corpora with
human-verified reference transcripts and CC BY 4.0 licences:

- LibriSpeech test-clean / test-other (read audiobook speech from LibriVox volunteers; whole chapters in seeded
  order; several speakers per video in sequence; test-other is the acoustically harder split),
- FLEURS dev split, Spanish, Polish, German (read sentences; one recording per sentence id; revision
  `70bb2e84b976b7e960aa89f1c648e09c59f894dd`).

Every chapter used by earlier LongScribe benchmarks (v1 2026-09, public30 2026-11-28) is excluded in code, and
FLEURS *test* (used by free-tools 2026-11-29) is not used. Earnings-22 was dropped because the redistribution terms
of its audio were not clear.

**Design decision (before registration): no meeting corpora on YouTube.** AMI and ICSI meetings would give
spontaneous, overlapping, far-field speech, but uploading them is a public distribution of identifiable
participants' voices. Privacy and personality rights are outside CC BY 4.0 and were not reviewed, which is why
public30 also kept that audio unpublished. The accuracy ranking therefore covers **read speech** and does not
generalize to spontaneous conversation (stated on the page). Conversation is covered only functionally (4.2).

Each video is a static title card plus audio, uploaded **unlisted** to a dedicated LongScribe channel. The title card
names the source corpus and licence. Each video id has one **fixed caption state** for the whole study (never changed
on the same URL, because tools may cache):

| State | Videos | Meaning |
| --- | --- | --- |
| `none` | c01–c10, p01–p02 | No caption track at all (automatic captions deleted/unpublished in YouTube Studio). |
| `auto` | b01–b04 | Only YouTube's own automatic captions. |
| `human` | a01–a04 | The corpus reference uploaded as a caption track (SRT built from the reference). |

| Id | State | Source | Length | Purpose |
| --- | --- | --- | --- | --- |
| c01, c03 | none | LibriSpeech test-other | ~10 min each | read speech, harder recordings |
| c02, c04 | none | LibriSpeech test-clean | ~10 min each | clean read speech |
| c05 | none | LibriSpeech test-other | ~30 min | long |
| c06 | none | LibriSpeech test-other | ~60 min | long |
| c07 | none | LibriSpeech test-clean | ~120 min | very long |
| c08 / c09 / c10 | none | FLEURS es_419 / pl_pl / de_de | ~10 min each | Spanish, Polish, German |
| b01 / b02 / b03 / b04 | auto | LibriSpeech clean / LibriSpeech other / FLEURS es_419 / FLEURS de_de | ~10 min each | auto-caption extraction |
| a01 / a02 / a03 / a04 | human | LibriSpeech clean / LibriSpeech other / FLEURS pl_pl / FLEURS es_419 | ~10 min each | human-caption extraction |
| p01 / p02 | none | LibriSpeech test-other / test-clean | ~3 min | pilot only, never ranked |

Sample size: 10 videos without captions (7 English incl. 3 long, 3 non-English); the main accuracy set is the seven
~10-minute no-caption videos c01–c04 and c08–c10. 4 + 4 more cover the other caption states. This supports an
exploratory comparison with bootstrap intervals over videos, not fine rankings. Close results are reported as ties.

Frozen hashes: PCM audio, reference and SRT SHA-256 per video are reproducible (two independent builds on
2026-11-30 matched for all 20 videos). The MP4 SHA-256 identifies the exact file uploaded; MP4 bytes are not
bit-reproducible across builds (video encoder nondeterminism), which does not affect the audio. YouTube ids are added
to the manifest at upload time, before the first ranked run; adding them is not a change of the dataset.

### 4.2 Real-world functional set (no WER)

Three public-domain US government videos already on official YouTube channels, with real multi-speaker
conversation. Used only for Tests A, D, E, F (does the link work, completion, coverage of duration, time, paywall,
exports). No WER, because no verified verbatim reference exists. Their caption state is whatever YouTube shows and
is recorded before and after each run. No transcript text from them is published.

| Id | YouTube id | Channel | Length | Captions at selection (2026-11-30) |
| --- | --- | --- | --- | --- |
| r01 | `_43Ei9eQVww` | NASA (Artemis II news conference) | 61 min | manual + automatic |
| r02 | `TwKmY8wu7cQ` | CISA (CISA Live!) | 41 min | automatic only |
| r03 | `SLqi22MdCFU` | House Science, Space, and Technology Committee (hearing) | 184 min | to record at first run |

Not covered: real-world YouTube production (music beds, multiple languages in one video, on-screen text), live
streams, Shorts, members-only or age-restricted videos. These are limitations, not hidden.

## 5. Caption state verification

Directly **before and after each product's test of each video**, the tester records the caption tracks reported by
YouTube for that video (`scripts/caption_state.py`, which stores the raw `subtitles` and `automatic_captions` keys
from yt-dlp's metadata, UTC timestamp, and yt-dlp version). A `none` video counts for Test C only if both checks
show no track. If an automatic track appears, the run is labelled `ambiguous_caption_status` and excluded from Test C
(it is still shown in the run list). "No captions" is a recorded state, never inferred from a tool's error.

## 6. Qualification pilot (before registration, not ranked)

Three public third-party videos (NASA with human captions, CBC with auto-captions only, NASA 60 s with no caption
track), listed in `pilot/pilot_videos.csv`. Purpose: find each product's entry point, whether it accepts a link,
needs sign-in, and whether it returns anything for a no-caption video. Outcomes are in
`pilot/qualification_log.csv`. Pilot outcomes do not enter any ranking and are reported only as functional notes.
After registration, the controlled pilot videos p01–p02 are run first by each product to confirm the workflow.

## 7. Procedure

For every product, in the order of `tools_manifest.csv` (caption extractors and no-login tools first, LongScribe
last):

1. Open the official entry URL. Decline non-essential cookies.
2. Try without signing in. If sign-in is required, use one standard free account (Sign in with Google, owner's
   account). No card, no paid trial, no extra accounts to reset limits, no VPN, no bot-check bypass.
3. Paste the exact video URL `https://www.youtube.com/watch?v=<id>`. Default settings; set the spoken language only
   when the product requires a choice.
4. Videos in this fixed priority order, so that limited free quotas are spent the same way for every product:
   p01, p02 (pilot) then c01, c02, c03, c04, c08, c09, c10, c05, c06, c07, b01, b02, b03, b04, a01, a02, a03, a04,
   then r01, r02, r03.
5. Time: wall clock from the submit click to the moment the complete transcript is visible or downloadable (UTC
   timestamps; first partial output time when shown). Timeout: 60 min or 2× video length, whichever is greater.
   Browser-tab throttling or polling makes times upper bounds; this is stated per run.
6. Save without editing: the best available export in this order: SRT, VTT, TXT, DOCX, copied text. Record every
   export format offered and whether it worked (`exports_*` fields).
7. Record plan limits shown in the product (minutes, videos, max length, watermark, ads), steps (clicks/screens
   from landing page to text), and screenshots with personal data removed.

**Retries.** One attempt per product × video. At most one retry after ≥10 min, same settings, only for technical
failures with no usable output (server error, crash, upload/fetch failure). Never for quota, paywall, unsupported
URL, truncation or poor quality. Completed transcripts are never regenerated. Retry-assisted completions are
flagged.

**Outcome codes** (one per run): `completed`, `partial` (output shorter than the video, see completeness),
`no_captions_message`, `quota_exceeded`, `paywall`, `signup_required_blocked`, `unsupported_url`,
`processing_failed`, `timeout`, `blocked_tester_action` (the tester could not complete a step the product needs,
e.g. a bot check or a popup sign-in; **not** counted as a product failure), `not_tested`.

Quotas reset naturally (daily/monthly) and testing resumes in the same priority order; extra accounts are never
created to get around a limit.

## 8. Metrics (`scripts/score.py`)

- **WER** = (S + D + I) / N with jiwer word alignment. English primary normalizer: Whisper `EnglishTextNormalizer`
  (package `whisper_normalizer`, as in public30). Spanish, Polish, German: `asr-text-v1` (NFKC, casefold,
  punctuation removed, diacritics kept; `scripts/transcription_metrics.py`, same as the free-tools benchmark).
  English `asr-text-v1` WER is reported as a secondary column.
- **CER** with `asr-text-v1`, spaces removed (non-English only, where WER is less informative).
- **S, D, I, N** per run; aggregate rates are micro-averages (sum of errors / sum of reference words).
- **Word coverage** = hypothesis words / reference words. **Deletion share** = D / N.
- **Completeness**: a run is `complete` if D/N ≤ 0.20 and, when timestamps exist, the last cue ends after 90% of
  the video duration. Otherwise `partial`. WER of a partial run is reported with the label and is **never** shown
  as the accuracy of the whole video; partial runs are excluded from accuracy rankings.
- **Repetition/hallucination flag**: any 1–4-gram repeated ≥ 8 times in a row, or I/N > 0.25.
- **Confidence intervals**: percentile bootstrap over videos (10,000 draws, seed 20261130), on the subset of videos
  completed by every compared product; paired differences between products use the same draws.
- **Task success rate** (completed / attempted) is reported next to accuracy, never folded into it.
- **Speed**: processing time and time ÷ video length; ranked only between runs whose timing is comparable.
- **VFTM** (verified free transcript minutes, from the free-tools benchmark): minutes of video for which the free
  user received a complete transcript without paying, with the observation window.

WER is not comparable with public30 or the free-tools benchmark (different audio and, for some, a different
normalizer). The page says so.

## 9. Tests

- **A. Link functionality**: link accepted, download needed, sign-up, card, free full result, caption-free support.
- **B. Accuracy**: WER etc. on c01–c04 and c08–c10 (10-min, no captions), and separately on b- and a-videos.
- **C. No captions**: which tools return a complete transcript for c01–c10.
- **D. Long videos**: c05 (30 min), c06 (60 min), c07 (120 min) plus the 10-min videos and r01–r03: completion, coverage, time, paywall, truncation, export.
- **E. Free limits and export**: vendor claim, highest value tested, limit observed; formats offered and working.
- **F. Usability and speed**: steps, extension/install needed, time to first and complete output, errors.

## 10. Recommendations (criteria fixed now)

A title is given only if its criterion is met; otherwise "no winner declared".

| Title | Criterion |
| --- | --- |
| Most accurate (videos without captions) | Lowest micro WER on the common completed subset of c01–c04, c08–c10, with ≥ 6 of 7 videos complete, and the bootstrap 95% CI of the paired difference to the runner-up excluding 0. |
| Best for videos without captions | Highest number of complete c-videos; tie broken by WER as above. |
| Best free | Highest VFTM on a free plan without card; tie → WER. |
| Best without sign-up | Among runs completed without any account: most complete c-videos, then WER. |
| Best for long videos | Complete on the longest of c05/c06/c07 on a free plan; tie → coverage, then time; r01–r03 reported alongside. |
| Fastest | Lowest median time ÷ length on complete c-videos, comparable timings only, ≥ 5 videos. |
| Best caption extractor | Category B tool with the most complete a- and b-videos and lowest WER there. |
| Best offline alternative | Category C local tool with the lowest WER on the same audio. |
| Best for subtitle exports | Working SRT and VTT on complete runs, with timestamps; tie → number of working formats. |

No category is added after results are seen. LongScribe results, including negative ones, are published with the
same rules.

## 11. Exclusions

A run is excluded from rankings (still listed) when: the caption state is ambiguous; the tester deviated from the
procedure; the output belongs to another video; or the product was tested on an admin/paid account.

## 12. Conflict of interest (shown on the page)

> Disclosure: This benchmark was conducted by LongScribe, a company whose own transcription product is included in
> the comparison. To reduce potential bias, the testing protocol and evaluation criteria were defined and publicly
> registered before testing. Results, methodology, and reproducibility materials are made available to support
> independent verification.

## 13. External methodology review (ChatGPT, 2026-11-30), applied

Earnings-22 dropped (audio redistribution unclear); AMI/ICSI kept off YouTube (participant privacy), real-world conversation covered by a functional-only set of US government videos; human-caption, auto-caption and no-caption results reported
separately; caption state checked before and after each product test; ≥ 8 no-caption videos with ≥ 6 English;
bootstrap ≥ 10,000 draws over videos; `blocked_tester_action` not counted as product failure; fixed caption state per
video id; qualification pilot before the full matrix; summary-only tools excluded; Whisper/Buzz kept as local
reference points outside the link ranking; dedicated channel instead of the owner's personal channel.
