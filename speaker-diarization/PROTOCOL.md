# Speaker Diarization Benchmark 2026: protocol

Status: **v1.1.0** (amendment of 2026-12-06, DEVIATIONS.md D-6). v1.0.0 was frozen 2026-12-05 before the first wave-1
attempt (tag `speaker-diarization-protocol-v1.0.0`); v1.1.0 adds rule 3.4.4a and replaces the withdrawn N56-1 by N56-2.
Selection rules (section 3) were committed before any recording was selected (commit 01b4c51); amendments made
before the freeze are listed in DEVIATIONS.md D-1 to D-5; the pilot is reported in PILOT.md.
Publisher: LongScribe (longscribe.com), which sells a competing product and is a candidate in this benchmark (its
Free plan has no speaker labels; see eligibility_matrix.csv). This is a vendor study, not an independent evaluation.

## 0. What this benchmark is and is not

- Unit of interest: **ready-to-use consumer applications** that transcribe saved audio/video files and label
  speakers ("who said what"). Developer APIs and research models are tested only as a separate, labelled
  reference class (section 6.3) and are never ranked against consumer apps.
- Diarization here means grouping speech by anonymous speaker. It is **not** speaker identification by real name or
  voiceprint. No product is given real names, reference transcripts, segments or the true number of speakers in the
  primary test.
- Earlier LongScribe benchmarks (public30, free-tools incl. module S, YouTube, pricing) are not changed. Module S
  (free-tools addendum S, collection until 2027-01-31) is under embargo: none of its files, exports or allowances are
  used here. Its files contain 11 speakers in sequence; any later diarization analysis of its exports would be a
  separate, post-hoc analysis under its own protocol and is not part of this benchmark.

## 1. Research questions

- RQ1. On identical saved recordings with 2 to 6 speakers, how accurately do consumer transcription apps attribute
  words to speakers (cpWER, primary for apps) and, where exact segments are available, how large is the diarization
  error (DER, primary for full-segment outputs)?
- RQ2. How often does each app detect the correct number of speakers (exact match, MAE, over/undercount)?
- RQ3. How do errors change with overlap, number of speakers, short interjections, level differences, noise and a
  speaker returning after a long absence?
- RQ4. Which diarization features (labels, renaming, merging, export formats that keep labels and timestamps) are
  available on free and cheapest paid plans, observed versus vendor-claimed?

RQ1-RQ3 are descriptive. No formal winner is declared unless section 9.5 holds.

## 2. Observation unit and access classes

- Observation unit: one **attempt** = one product x one configuration x one recording. Accuracy statements are made per
  recording and aggregated over recordings; words and seconds are never treated as independent observations.
- Access classes (never pooled in one ranking): `free` (ordinary free plan of an existing account), `public_free_tool`
  (no account), `existing_trial`, `paid` (an existing ordinary paid account, labelled; never the LongScribe admin
  account), `local_open_source` (software and open models run on our own CPU), `public_demo` (vendor demo page;
  never ranked).
- The LongScribe administrator account is never used for any attempt.

## 3. Dataset design

Target: 24 recordings of 3-5 minutes. Wave 1 (the only wave run under v1.0.0): 6 recordings of 3.5 minutes.

### 3.1 Two recording types

- **C (controlled synthetic mixtures of real speech)**: LibriSpeech read-speech utterances of different speakers placed
  on one timeline by a seeded script. They are *not* natural conversations or podcasts and are always labelled
  "controlled synthetic mixture of real speech".
- **N (natural meetings)**: excerpts of real multi-party meetings (AMI, ICSI) with manual word-level annotations.

### 3.2 Buckets and conditions

Speaker-count buckets: 2, 3, 4, 5-6. Full design: 3 C + 3 N recordings per bucket (24). Wave 1:

| id | type | speakers | condition profile |
| --- | --- | --- | --- |
| C2-1 | C | 2 | clean; rapid turns; >= 4 short interjections (<= 2.5 s); second speaker 6 dB quieter |
| C3-1 | C | 3 | 20% of turn changes overlap by 0.5-1.5 s; one speaker absent >= 60 s, then returns |
| C6-1 | C | 6 | additive pink noise, 15 dB SNR against the speech mixture; >= 2 short interjections |
| N2-1 | N | 2 | natural; selected by rule 3.4 |
| N4-1 | N | 4 | natural; selected by rule 3.4 |
| N56-2 | N | 5-6 | natural; selected by rule 3.4 (replaces N56-1, withdrawn under v1.1.0: DEVIATIONS.md D-6) |

Remaining design (not run in wave 1): C2-2, C2-3, C3-2, C3-3, C4-1..3, C56-2..3 (5 or 6 speakers alternately),
N2-2..3, N3-1..3, N4-2..3, N56-2..3, built by the same rules with the next items in the seeded order.

### 3.3 Controlled mixtures (C) - selection and construction rules

Seed: `SEED = "longscribe-speaker-diarization-2026-v1"`.

1. Source: LibriSpeech `dev-clean.tar.gz` and `dev-other.tar.gz` from OpenSLR SLR12 (CC BY 4.0). The LibriSpeech
   test sets were used by earlier LongScribe benchmarks; the dev sets were not.
2. Speaker order: all dev speakers ranked by `sha256(SEED|"spk"|speaker_id)`. Recordings take speakers in that order;
   no speaker appears in two recordings. Each recording with >= 2 speakers must contain at least one female and one
   male speaker (SPEAKERS.TXT); a speaker that would break this is deferred to the next recording.
3. Utterances per speaker: ranked by `sha256(SEED|"utt"|utterance_id)`, after trimming and levelling (rule 6).
   Normal turns use utterances of 2.5-12 s; "short" utterances are those of <= 2.5 s, used for interjections; if a
   speaker has none, <= 3.5 s.
4. Turn script: a random generator seeded with `int(sha256(SEED|recording_id)[:16], 16)` (Python `random.Random`)
   picks the next speaker uniformly among the others (never the same speaker twice in a row) and takes that speaker's
   next unused utterance. The first turn starts at 0.5 s; each later turn starts after a gap drawn uniformly from
   0.2-0.8 s; the script stops at the first utterance that would end after 215 s; the file ends 0.5 s after the last
   utterance. Interjections: before the loop, the required number of turn indices is drawn from 2..19; those turns
   use the speaker's next short utterance. Returning speaker: a seeded speaker is excluded from turns starting between
   its first appearance + 10 s and + 70 s; the first turn after that window is given to it if it is allowed by the
   no-repeat rule; the build fails if it never returns.
5. Overlap: for overlap profiles, a seeded 20% of turn changes start 0.5-1.5 s (uniform) before the previous utterance
   ends (never before it starts + 1.0 s).
6. Trimming and level: each utterance is trimmed of leading/trailing audio whose 20 ms frame RMS is below -45 dBFS,
   then scaled to -26 dBFS RMS. The level-difference profile scales one seeded speaker by -6 dB. Pink noise (seeded,
   Voss-McCartney) is added at 15 dB SNR relative to the RMS of the speech mixture over samples where reference
   speech is active. Output is clipped-checked (peak <= -1
   dBFS, else the whole file is scaled down) and written as 16 kHz mono 16-bit PCM WAV.
7. Reference: one RTTM turn per trimmed utterance (exact sample positions); STM/JSON text = LibriSpeech transcript of
   that utterance. Pauses inside an utterance count as speech for that speaker (stated limitation; identical for all
   products).

### 3.4 Natural meetings (N) - selection rules

1. Sources: AMI Meeting Corpus `ami_public_manual_1.6.2.zip` (manual NXT word annotations) with `Mix-Headset.wav`;
   ICSI Meeting Corpus `ICSI_core_NXT.zip` with the headset mix `*.interaction.wav`; both from the University of
   Edinburgh distribution, CC BY 4.0.
2. Excluded sessions: every AMI or ICSI session id that appears anywhere in earlier LongScribe benchmark material
   (list in `data/excluded_sessions.txt`, generated by `scripts/list_excluded_sessions.py` before selection). For AMI
   only the official full-corpus-ASR **test** meetings (EN2002, ES2004, IS1009, TS3003) are eligible, because the
   train/dev meetings are in the training data of open diarization models; ICSI meetings are all eligible unless
   excluded.
3. Reference words: NXT `w` elements that are words (AMI: no `punc` attribute; ICSI: `c="W"`), excluding truncated
   words (`trunc="true"`); speaker = the word's agent (AMI via `meetings.xml` global name, ICSI via the segment's
   `participant`). Non-word vocal sounds and punctuation tokens are not reference words. About 11% of ICSI words carry
   no times (checked on Bmr011 before selection); they get times by linear interpolation by character count between
   the nearest timed neighbours of the same channel, bounded by their segment's start and end. A speaker's reference
   speech is the union of its word intervals, with gaps <= 0.25 s merged. (Amendment before selection, 2026-12-05:
   the interpolation and the truncated-word rule were added and the "channel marked missing" clause of rule 4 was
   removed because NXT has no such marker; no window had been computed.)
4. Candidate windows: start every 30 s from 60 s into the meeting; length 210 s; each boundary is moved to the closest
   point within +/- 10 s where no speaker has speech for 0.3 s (the window is dropped if none exists). Eligible if
   reference speech covers >= 70% of the window.
   4a. (v1.1.0) A window is chosen only if every 10 s block of it in the source mix has an RMS level of at least
   -60 dBFS, so the reference never describes speech the audio does not contain. Checked on the window about to be
   chosen; a rejected window is logged and the next one in rank order is tried.
5. Speaker count of a window = speakers with at least one reference word in it (secondary count: speakers with >= 5 s
   of speech). Bucket by primary count.
6. Choice: per bucket, candidates ranked by `sha256(SEED|"win"|session|start_ms)`; take the first window whose
   session and whose speakers (global ids: AMI `meetings.xml` global names, ICSI speaker ids) are not used by an
   already chosen N recording.
7. If a bucket has no eligible window, the bucket is filled with the first window of the next larger bucket and the
   substitution is reported (no other fallback).
8. Audio: the mono headset mix cut at the window, resampled to 16 kHz mono 16-bit PCM WAV.

### 3.5 Integrity

`scripts/build_dataset.py` downloads nothing itself; it reads pinned archives (SHA-256 in `data/source_archives.json`),
selects, builds the WAVs and writes `dataset_manifest.csv/json`, `reference.rttm`, `reference.stm`, `reference.json`,
`uem.uem` and `SHA256SUMS`. Re-running it must reproduce byte-identical WAVs and references. The selection is run
once, after this section is committed; its log is published.

## 4. Products, configurations and queue

- Candidate list and eligibility: `tools_manifest.csv`, `eligibility_matrix.csv`, `credit_inventory.csv` (frozen with
  this protocol).
- Primary configuration (`auto`): language set to English where the product asks; speaker labelling / speaker
  recognition / diarization turned **on** if the product has such an option; number of speakers left automatic; all
  other settings default. No per-recording tuning.
- Secondary configuration (`known_count`): same, with the true number of speakers given. Only after all `auto`
  attempts of that product, only if allowance remains, and always reported separately.
- Identical input: the same 16 kHz mono WAV files for every product. Products that refuse WAV get a FLAC or MP3
  conversion only if this is recorded before upload (MP3 adds codec delay; the offset is measured on the file and
  reported, never corrected per product).
- Queue order: recordings in the order N4-1, C2-1, N56-2, C3-1, N2-1, C6-1 (fixed here, before selection; it
  interleaves types so a product that stops part-way still covers both). Products in the order of
  `eligibility_matrix.csv`.
- A product may spread its queue over several allowance periods inside the collection window, always in queue
  order; the date and allowance of each attempt are recorded.
- Allowances reserved for other benchmarks are not used (TurboScribe daily slots for module S until its queue says
  otherwise; Rev minutes; LongScribe Free jobs reserved for module S). Nothing is bought, no account is created, no
  limit is circumvented.

## 5. Completion, repeats, exclusions, missing data

- Completed attempt: the product returned a transcript for the full file and an export (or page-text capture, labelled)
  was saved and hashed.
- Outcome codes: `completed`, `completed_no_speaker_labels`, `partial` (stops before the end of the file),
  `failed_processing`, `export_locked`, `quota_exhausted`, `refused_input`, `not_attempted_file_limit`, `not_attempted_reserved`,
  `not_attempted_no_access`, `not_attempted_no_feature`.
- Repeat only for a predefined technical failure: upload error, processing error message, browser crash, export
  download failure. Never because of accuracy. Each repeat is a new attempt number; the first completed attempt is
  scored; all attempts are kept.
- Exclusions: none after seeing results. A recording is withdrawn from all products (and reported) only if its
  reference is shown to be wrong; this is an amendment.
- Missing data: never imputed. A product without speaker labels gets `speaker_labels=none`; its cpWER is computed with
  all words on one speaker (that is what the user receives) and reported with that status; it is not given DER.
- LongScribe bugs found during runs: first results are kept; any re-run after a fix is a separate, labelled
  post-fix result.

## 6. Output types and metrics

### 6.1 Output tiers (never mixed in one table or ranking)

- T1 `full_segments`: exact speaker turns (RTTM, JSON with per-word or per-segment times and speakers).
- T2 `subtitle_segments`: speaker-labelled SRT/VTT cues or timestamped speaker paragraphs; segments reconstructed from
  cue or paragraph times (approximate). DER from T2 is reported as `DER_approx`.
- T3 `speaker_text`: speaker-attributed text without usable times (cpWER only).
- T4 `no_labels`: text without speaker labels.

No timestamps are invented. A product that exports several formats is scored on the highest tier it delivers, and the
tier is reported.

### 6.2 Metrics

- DER (pyannote.metrics, pinned): primary collar 0 s, overlap scored; sensitivity collar 0.25 s; sensitivity with
  overlapped regions excluded (`skip_overlap=True`). Components: missed speech, false alarm, speaker confusion.
  Optimal one-to-one mapping per recording (Hungarian). UEM = whole recording for C, the window for N.
- JER (pyannote.metrics), same mapping.
- cpWER and tcpWER (MeetEval, pinned): reference = per-speaker word streams; hypothesis = per-label word streams.
  tcpWER collar 5 s, hypothesis word times from the segment by `character_based` interpolation; tcpWER only for T1/T2.
- WER (speaker-agnostic, all words in time order): jiwer on the same normalized text.
- Speaker count: exact-match rate, mean absolute error, overcount and undercount counts (labels with >= 1 word).
- Label coverage: share of hypothesis words that carry a speaker label.
- Completion rate per product: completed / attempted recordings.

### 6.3 Text normalization (`ld-text-v1`)

NFKC, casefold, map curly quotes, remove punctuation except intra-word apostrophes, `&` -> `and`, hyphens -> space,
digits are kept as written (LibriSpeech/AMI references spell numbers; numeral mismatches count as errors for all
products alike), remove product boilerplate lines listed in `scripts/parse_exports.py` (vendor promo lines, headers),
remove speaker-label prefixes and timestamps from the text stream after reading them. Unknown/unassigned labels
(e.g. "Unknown speaker") are treated as one additional hypothesis speaker.

### 6.4 Statistics

- Per-recording values for every metric; macro mean over recordings (primary aggregate); micro (pooled errors over
  pooled reference) as secondary.
- Uncertainty: with 6 recordings, a percentile bootstrap over recordings (10,000 resamples, seed fixed) is reported
  as descriptive only; recordings are the resampling unit.
- Paired comparison only on recordings that both products completed with the same tier; reported as per-recording
  differences and a sign count. Exact sign-flip permutation test over recordings only if >= 6 paired recordings; Holm
  correction over all pairs tested. With wave 1 alone, no p-value supports a winner claim.
- Dependence: C recordings share no speakers; N recordings share no session or speaker by rule 3.4.6; independent
  speaker groups are reported.
- Not significant does not mean equivalent; small differences are described as such.

## 7. Feature matrix

Per product and field: `observed`, `vendor_claim`, `unavailable`, `unknown`, `not_tested`. Observed requires an
actual export file or screenshot-free page text inspected by us on the date stated; format support is observed only
when the exported file was opened and checked for labels and timestamps.

## 8. Run records

Per attempt (`runs/<product>/<config>/<recording>/attempt-NN/run.json`): UTC timestamp, product and visible version,
plan and access class, settings, input SHA-256, allowance before/after (as shown), outcome code, export file names and
SHA-256, error text, parser status, tier, origin of labels and times. Exports of natural (N) recordings are kept
private (they contain AMI/ICSI text); hashes are published.

## 9. Publication conditions

1. Results are published only after all `auto` attempts allowed by the queue for a wave are closed (or the collection
   window in section 10 ends), so that no product is selectively re-run after its numbers are seen.
2. Every table shows completion rate and outcome codes next to accuracy.
3. Classes and tiers are never pooled.
4. Wording: no "most accurate", "best overall", "industry-leading". Statements give product, plan, metric, value,
   number of recordings and date.
5. A formal ranking is published only if >= 4 consumer apps of the same access class complete the same >= 6 recordings
   at the same tier. Otherwise the release is called "pilot" or "preliminary benchmark" and is descriptive only.
6. LongScribe results are reported with the deployed commit at run time and any diarization-related code change
   between protocol freeze and the run.

## 10. Collection window

Wave 1 collection runs from the protocol freeze until 2027-03-31. Results of the `local_open_source` reference class
may be published before the consumer collection closes, because they cannot be re-run selectively (deterministic
software, pinned versions, all attempts published); consumer app results are published only under 9.1.

## 11. Multilingual module

Polish, Spanish and German are not part of wave 1. MLS offers single-speaker read speech only, which allows controlled
mixtures but no natural conversations; a module will be registered separately if allowances permit.

## 12. Pilot

Parser and configuration pilot uses only pilot files built from LibriSpeech speakers ranked after all 24 C recordings
(ids `P-*`), and stored exports from earlier benchmarks. Pilot files and results are never part of any comparison.

## 13. Conflicts of interest

LongScribe publishes the benchmark and sells a transcription product with speaker labels. Its production diarization
uses open models (pyannote and NVIDIA Sortformer) that also appear in the reference class. LongScribe did not tune
anything on these recordings; any change is disclosed under 9.6.

## 14. Freeze

v1.0.0 is frozen by a commit to the public repository `PawmelMeller/longscribe-benchmarks` and a tag
`speaker-diarization-protocol-v1.0.0`, before the first wave-1 product attempt. The tag message records the SHA-256 of
this file, of the dataset manifest and the statement of previously known results (`PRIOR_KNOWLEDGE.md`). Later
changes are amendments in `DEVIATIONS.md`, with date and reason; original results are kept.
