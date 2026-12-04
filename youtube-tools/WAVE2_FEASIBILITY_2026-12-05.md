# YouTube wave 2 feasibility audit (2026-12-05)

Done before any wave 2 selection, upload or run, to check whether `PROSPECTIVE_WAVE2_DESIGN.md` (as first
registered) can be carried out. `scripts/wave2_feasibility.py` only counts: it never ranks, hashes or chooses a
speaker or a sentence. Inputs: LibriSpeech test-clean and test-other (OpenSLR SLR12, the archives used for public30)
and the FLEURS test TSV files of en_us, es_419 and pl_pl used by the free-tools benchmark.

## Output

```
LibriSpeech test speakers: 73; used earlier: 59; free: 14
  longest speaker overall: 10.31 min
  free speakers with >= 8 min: 13
  free speakers with >= 9 min: 6
  free speakers with >= 10 min: 5
  free speakers with >= 30 min: 0
  free minutes in total: 119.5
FLEURS en_us test: 350 sentence ids, 647 recordings, 10 ids unused by Tests A, C and EXT; columns: 7 (id, file, raw, normalized, phonemes, samples, gender: no speaker id)
FLEURS es_419 test: 348 sentence ids, 908 recordings, 10 ids unused by Tests A, C and EXT; columns: 7 (id, file, raw, normalized, phonemes, samples, gender: no speaker id)
FLEURS pl_pl test: 330 sentence ids, 758 recordings, 10 ids unused by Tests A, C and EXT; columns: 7 (id, file, raw, normalized, phonemes, samples, gender: no speaker id)
```

## Findings

| # | Design clause | Finding | Consequence (amendment 1) |
| --- | --- | --- | --- |
| 1 | Long set: 3 single-speaker videos of 30 to 35 min | No LibriSpeech test speaker has 30 min (longest 10.31 min) | Impossible; at most one multi-speaker long video, descriptive only (A1.2) |
| 2 | R-EN core: 6 videos of about 10 min, one speaker each | 14 speakers unused by wave 1 and public30; 13 have at least 8 min, 5 have 10 min | Feasible if a video is all of one speaker's test utterances (8.0 to 10.3 min) (A1.1) |
| 3 | F-ES, F-PL: FLEURS test, one video per speaker | FLEURS metadata has no speaker id; 10 test sentence ids per language are unused by Tests A, C and EXT, and module S uses them as control files; all 150 dev ids were used in wave 1 | FLEURS cannot provide speaker-independent videos; candidate replacement MLS test, after a committed licence and minutes check (A1.3) |
| 4 | F-DE: FLEURS test | Same metadata limit; FLEURS sentence ids are shared across languages, so the ids used by Tests A, C and EXT are used for German too | As for row 3 (A1.3); German ids not counted here (no de_de file was downloaded) |
| 5 | TurboScribe long cells "cut at 30:00 recorded as partial" | Conflicts with the wave R c05 precedent (not attempted above the file limit) | Not uploaded, listed as `exceeds_file_limit` (A1.4) |
| 6 | Statistical plan, section 8 | Unit, statistic and Holm family were not stated exactly | Unit = video = speaker, statistic = summed error differences, families F1 and F2 fixed in advance (A1.5) |

Not checked here, because the archives are not downloaded: the MLS licence text and its per-speaker minutes
(check F-2 of amendment 1, to be committed before selection).
