# Free AI Transcription Tools Benchmark 2026, analysis release 1.1.0

Publisher and participant: LongScribe. Not an independent evaluation. LongScribe results are never ranked.

Release 1.1.0 re-scores the stored exports of the 2026-11-29/30 runs (release 1.0.0, frozen tag
`free-tools-results-frozen-20261130`). No product was re-run and no result changed class. The historical figures
(`../results/`) remain the release-1.0.0 record.

What 1.1.0 adds, per `../../extensions-2026-12/PROTOCOL_EXTENSIONS_2026-12.md` section 3.1:

- **Exact reproduction** of every published WER with the historical normalizer N0 (`asr-text-v1` for Test A and C,
  Whisper English for Test B): 0 mismatches (at the published precision) over all 58 scored run records.
- **Harmonized normalization**: N1 (Whisper English / Basic), N2 (minimal) and N3 (format-cleaned) for every run, so
  English figures can be compared with public30 and the YouTube benchmark.
- **Intervals for every test**: Test A and Test C use sentence units (Test A has 11 EN, 8 ES and 13 PL sentences;
  FLEURS publishes no reliable speaker IDs, so sentence independence is assumed); Test B uses the 22 public30
  speaker-linked clusters.
- **Paired differences** with rule 1.6 (95 % and Bonferroni intervals exclude 0, N1/N2/N3 agree in sign, at least 5
  units).
- **Deletion share, word-count ratio and repetition screen** as separate columns.

Main consequences for the report (see `../CHANGELOG.md`):

1. Test A cannot name a most accurate product. Clipchamp vs TurboScribe is not distinguishable in English, Spanish or
   Polish; the English interval for Clipchamp alone spans 0-23 % (263 reference words).
2. Faster-Whisper's Test A English, Spanish and Polish WER of 30.0/28.3/65.1 % (N0, as delivered) is mostly its TXT
   export's time ranges being scored as words; under N3 it is 18.6/15.1/17.1 %.
3. Test B: Clipchamp, TurboScribe and Faster-Whisper small are not distinguishable from one another (which does not
   make them equivalent). Under rule 1.6, 16 of 28 pairs are distinguishable; 10 of them are also robust in the
   permutation check (`permutation_check.json`): Clipchamp lower than Buzz tiny, Whisper Web, whisper.cpp and
   Riverside; TurboScribe lower than Buzz tiny, Whisper Web and whisper.cpp; Faster-Whisper small lower than Buzz tiny
   and Whisper Web; Buzz small lower than Buzz tiny.
4. The TurboScribe Test B export is byte-identical to the public30 TurboScribe export from two days earlier (see
   DEVIATIONS D-026). The two exports count as one observation, not two.
5. Robustness review (clarification C-3, D-028, post-hoc): paired sign-flip permutation tests with Bonferroni within
   each test and language. Test A robust pairs: English 1 of 5 rule-1.6 pairs, Spanish 0 of 12 (8 sentences cannot
   reach the threshold), Polish 14 of 14. Only robust pairs should be read as findings.

## Files

| File | Content |
| --- | --- |
| `rescored_runs.csv` | One row per run record of tests A, B and C: status, published WER, N0-N3 WER, S/D/I, intervals, deletion share, word-count ratio, repetition screen |
| `paired_differences.csv` | Pairs among ranked-eligible products for Test A (per language) and Test B |
| `rescore.json` | The same with all normalizers in full, including per-unit error and word counts |
| `permutation_check.json` | Paired sign-flip permutation p-values, smallest attainable p, Bonferroni level, robustness label |
| `SHA256SUMS` | Hashes |

Reproduce: `python extensions-2026-12/scripts/rescore_free_tools.py --free-root <folder with runs and exports>
--public30-root <public30 folder with references> --clusters public30/v1.0.0/speaker_clusters.json --out x.json`.
The product exports are not published (terms of service not reviewed), so a third party can run the scorer on its
own runs but cannot re-score ours. Column definitions follow `../../public30/v1.0.0/DATA_DICTIONARY.md`; Test-specific
columns: `test` (A/B/C), `lang`, `length` (Test C file), `bootstrap_units` (sentences or clusters),
`published_wer` (value in the 1.0.0 run record).
