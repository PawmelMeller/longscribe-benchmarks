# Deviations and decisions relevant to release 1.0.0

Historical decisions (protocol v3.1, unchanged; full text in `../../PROTOCOL_PUBLIC30.md`): Addendum A (retries of
publisher downloads, reference clean-up), B (turn-ordered meeting references, MP3 upload file), C (LongScribe High
Accuracy repeat bug: first run stays primary), D (free plans only; `limit` outcomes; Otter trial follow-up reported
separately), E (five LongScribe-only post-fix repeats, never used for ranking), F (aligned attribution added after a
20-second cue spanning clips 09-10 was found).

Added in the 2026-12 extension (all applied to every run):

- **X-1 Resampling unit.** Clips are linked by shared global participant IDs (LibriSpeech speaker; AMI
  `global_name`; ICSI `participant` of segments overlapping the window). Inference uses the 22 connected clusters.
- **X-2 Inference on aligned errors.** Intervals are computed on the alignment-attributed errors whose sum equals the
  global WER, not on the timestamp clip sum.
- **X-3 Rule 1.6** for any "lower/higher" statement (four intervals plus sign agreement across normalizers).
- **X-4 Clarifications C-1 and C-2** of the extension protocol (normalizer naming; minimum of 5 clusters for an
  interpretable interval). Both are logged in the protocol with timing.
- **X-5 Permutation robustness check (C-3, 2026-12-03, post-hoc).** Paired sign-flip permutation test on cluster
  error differences (Monte Carlo, 200,000 sign vectors, seed 20261204), Bonferroni over 21 pairs. Rule-1.6 labels
  are unchanged; only the 2 pairs that also pass are described as robust findings.
