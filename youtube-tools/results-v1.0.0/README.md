# YouTube Transcription Tools Benchmark 2026, results release 1.0.0

Publisher and participant: LongScribe. Not an independent evaluation. Data collected 2026-11-30 to 2026-12-02;
the owner ended collection early (study cutoff 2026-12-02, `study_cutoff_2026-12-02.csv`, frozen in commit
`ec49298b` before LongScribe results were scored).

This is the first versioned data release of the study. Protocol v1.0.0 with amendments 1.1.0 and 1.2.0 (`../`),
deviations N-001 to N-028 (`../DEVIATIONS.md`), re-analysis rules in
`../../extensions-2026-12/PROTOCOL_EXTENSIONS_2026-12.md` section 4.1.

## What the data can and cannot say

- **Coverage:** 28 tools considered, 24 with run records, 598 run records (not 598 transcripts), 28 cells closed
  without a run at the cutoff, 4 retries.
- **Tool families are reported separately.** Caption extractors return an existing caption track; on videos without
  captions they correctly return nothing. That is not an audio-transcription failure.
- **Accuracy comparisons use identical videos only**, caption-free videos whose caption state was empty before and
  after the run, complete outputs, free or no-account access.
  - c01-c03 (LongScribe Free, TurboScribe, Recall, whisper.cpp; 4,533 reference words; 3 independent clusters):
    point estimates only; with 3 units no interval is interpretable and no pair is declared different.
  - c01-c04, c08, c09 (TurboScribe, Recall, whisper.cpp; 6 clusters): rule 1.6 labels TurboScribe lower than Recall
    and whisper.cpp, but the permutation check (N-030, post-hoc) cannot confirm any pair: with 6 units the smallest
    attainable p-value (0.031) is above the Bonferroni level (0.017). No order among the three is stated. LongScribe Free ran only 3
    videos (its Free plan allows 3 jobs a month) and is not in this set.
- **Not established:** an overall winner, behaviour on other videos or languages, speed rankings (several timings are
  marked non-comparable), LongScribe's length limit on the Free plan.

## Files

| File | Content |
| --- | --- |
| `permutation_check.json` | Paired sign-flip permutation p-values per comparison set (N-030) |
| `run_matrix.csv` | 598 rows: product, video, attempt folder, retry flag, family, account class, outcome, video caption state and purpose, provenance class, timing fields, whether text was stored |
| `scored_runs.csv` | 151 runs with stored text: N0-N3 WER, S/D/I, deletion share, word-count ratio, time coverage, completeness, repetition screen |
| `comparisons.csv` | Micro/macro WER on the two identical-video sets with cluster intervals |
| `paired_differences.csv` | Pairs on each set; `interval_interpretable` is False below 5 clusters |
| `rescore.json` | Everything above plus video clusters and outcome counts |
| `study_cutoff_2026-12-02.csv` | Cells not attempted at the cutoff and the reason |
| `SHA256SUMS` | Hashes |

The aggregate file published with the report as `wyniki.json` (Polish for "results") is kept at its URL for
existing links; `comparisons.csv` and `rescore.json` are the English, versioned equivalents.

## Reproduce

References and test-video hashes are in `../references/` and `../dataset_manifest.json` (LibriSpeech and FLEURS,
CC BY 4.0). `python extensions-2026-12/scripts/rescore_youtube.py --root <youtube-tools folder with runs/>
--refs youtube-tools/references --outdir out/`. Transcripts of public third-party videos (r- and v-videos) and
product exports of the own-channel videos are not published in this repository; their run records carry byte
counts and SHA-256.

Column definitions: `DATA_DICTIONARY.md`. Limitations: `../LIMITATIONS.md` and below.

## Additional limitations of this release

- Most test videos are LibriSpeech audiobook speech or FLEURS read sentences rendered as videos on our own channel,
  not typical YouTube content; LibriSpeech is a common training corpus.
- Several LibriSpeech speakers occur in more than one video (c01 with c05, c06 and b02; c02 with c07 and a01; c03
  with c06; c05 with c06; b01 with c07). The two comparison sets contain no such pair; FLEURS videos have no speaker
  IDs, so their independence is assumed.
- YouTube regenerated automatic captions during the study; affected runs are `ambiguous_source`.
- The minimum-cluster rule (C-2) and within-set clustering were introduced after a first run of the comparison
  script; the change removed a statement that favoured LongScribe.
