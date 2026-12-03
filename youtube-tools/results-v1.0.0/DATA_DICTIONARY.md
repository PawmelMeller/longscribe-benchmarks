# Data dictionary: YouTube results release 1.0.0

Metric definitions (N, S/D/I, WER, N0-N3, deletion share, word-count ratio, repetition screen, intervals) follow
`../../public30/v1.0.0/DATA_DICTIONARY.md`. Here N0 is the historical scorer: Whisper English normalizer for English
videos, `asr-text-v1` for Spanish, Polish and German videos. N1 uses the Whisper Basic normalizer for non-English.

## run_matrix.csv
- `product_key`: tool id from `../tools_manifest.csv`. `video_id`: id from `../dataset_manifest.json`, or r01-r03 /
  v01-v07 for public third-party videos (functional tests, no reference).
- `attempt_dir`: folder under `runs/<product>/`; `is_retry`: True for the one allowed retry after a technical failure.
- `family`: `caption_extractor` (protocol category B), `url_asr_or_hybrid` (A), `hybrid_caption_then_asr` (uses
  captions when present, audio otherwise, per vendor description), `local_or_file_asr` (C).
- `account`: `none` (no account), `free` (free plan on an existing or test account).
- `outcome`: protocol outcome code. `video_caption_state`: `none`, `auto`, `human`, or `public_video`.
- `provenance`: `audio_no_caption_track` (caption state empty before and after, stable during), `ambiguous_source`
  (state changed during the run), `captions_available` (video has captions), `source_unknown` (state not recorded),
  `functional_only_no_reference`.
- `timing_comparable`, `processing_seconds`: as recorded; never used for a speed ranking.
- `has_text`: True when an export or hypothesis file is stored privately for scoring.

## scored_runs.csv
One row per run with stored text, all languages. `complete`: deletion share <= 20 % and, when the export has
timestamps, last cue start >= 90 % of the video (protocol rule). `time_coverage`: last cue start / video duration.

## comparisons.csv / paired_differences.csv
`set`: `core3_c01_c03` or `six_c01_c04_c08_c09`; `independent_clusters`: speaker-linked clusters inside the set;
`micro_wer_*`: pooled WER per normalizer; `macro_wer_N1`: mean of per-video WER; intervals: 10,000-draw cluster
bootstrap, seed 20261203; Bonferroni level 1 - 0.05/m with m pairs in the set; `distinguishable_rule_1_6`.
