# Data dictionary: public30 release 1.0.0

Common definitions (all files):

- **N**: reference words after normalization. **S/D/I**: substitutions, deletions, insertions from one global
  `jiwer==3.1.0` alignment of the whole export to the 30 concatenated references.
- **WER** = (S + D + I) / N, pooled (micro). **macro_wer_clips**: unweighted mean of the 30 per-clip WERs;
  **macro_wer_groups**: unweighted mean of the 4 per-corpus WERs. Secondary only.
- **N1**: `whisper-normalizer==0.1.12` EnglishTextNormalizer (primary, as in 0.9.0). **N2**: NFKC, lowercase, punctuation
  removed except intra-word apostrophes, no filler removal. **N3**: N1 after removing speaker-label prefixes, inline
  timestamps and bracketed sound tags, applied to every product. Regexes: `extensions-2026-12/scripts/wer_tools.py`.
- **deletion_share** = D / N (missing reference words). **insertion_share** = I / N.
  **word_count_ratio** = hypothesis words / N; it is not a measure of completeness.
- **Intervals**: percentile 95 % intervals of pooled WER. `cluster`: 10,000 draws over 22 speaker-linked clusters, seed
  20261203 (primary). `stratified`: same, clusters resampled within corpus group. `clip`: 2,000 draws over 30 clips,
  seed 20261128, aligned attribution (the 0.9.0 resampling unit). `bonferroni`: cluster interval at 1 - 0.05/21.
- **longest_insert_run**: longest block of consecutive inserted words. **repeated_novel_6grams**: distinct 6-word
  sequences that occur at least twice in the export and never in the reference. **repetition_flag**: run >= 15 or
  6-grams >= 3 (descriptive screen; no run is excluded because of it).

## runs.csv
`run` folder name in `../../runs/`; `product`, `configuration` as recorded; `outcome` (`completed` or `limit`);
`access_class` (`free`, `existing_trial`, `admin_diagnostic`); `first_run_comparison_set` (True for the 7 complete
first-run configurations compared pairwise); the metrics above; `wer_N1_without_promo` for exports with a recorded
promotional line (TurboScribe, Sonix), otherwise empty.

## per_corpus.csv
`corpus_group`, `clips`, `clusters` (independent clusters inside the group; ICSI has 3, so its per-corpus figure has no
meaningful interval), `N`, `S`, `D`, `I`, `wer_N1`.

## paired_differences.csv
`a`, `b`; `diff_N1` = WER(a) - WER(b) (negative: a had fewer errors); interval bounds for each method; `diff_N2`,
`diff_N3` point differences; `distinguishable_rule_1_6` (all four intervals exclude 0 and the three point differences
share a sign).

## reanalysis.json
Same content with `per_clip` attribution for every completed run, the bootstrap settings, library versions and the
SHA-256 of the manifest and cluster file.
