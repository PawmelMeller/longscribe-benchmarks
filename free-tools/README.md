# Free AI Transcription Tools Benchmark 2026

Accuracy, verified free limits and export restrictions of free AI transcription tools on English, Spanish and
Polish recordings, including 23 and 60 minute English files. Protocol v1.0.0 (registered before any product run),
tests on 29 and 30 November 2026, results frozen 30 November 2026.

Report: https://longscribe.com/research/free-ai-transcription-benchmark/

**Disclosure.** LongScribe publishes this benchmark and took part in it. LongScribe results are shown separately
and are never ranked. Results added after the freeze (D-022 to D-025, LongScribe only) are labelled as such.

## What is in this folder

| Path | Content |
| --- | --- |
| `PROTOCOL.md` | Registered protocol v1.0.0 |
| `DEVIATIONS.md` | Every deviation from the protocol, D-001 to D-025 |
| `FROZEN.md` | Freeze record, review rounds, supplemental releases |
| `results/final_results.csv`, `.json` | The 49 frozen runs: WER, S/D/I, completeness, ranking flags |
| `results/completeness_all.csv`, `results/test*_*.csv/json` | Per-test scores the final table is built from |
| `results/testA_longscribe_free*.csv`, `results/testC_longscribe_admin_fast_*.csv` | LongScribe supplemental runs (not ranked) |
| `runs/`, `runs-testb/`, `runs-testc/`, `exploratory_analysis/` | `run.json`, `score.json` and status notes per run |
| `test_a_manifest.json`, `test-a/`, `test-c/test_c_manifest.json` | Test inputs: FLEURS selection, Test A audio and references, Test C build manifest |
| `report/free-tools-benchmark.html` | Report source |
| `scripts/` | Selection, audio build, scoring (`free_tools_bench.py`, `score_test_c.py`), final table and report checks |

## What is not published

- **Product-generated transcripts and subtitle exports.** Redistribution rights under each service's terms were not
  reviewed, so only scores and run records are published. Verification of stored exports can be arranged on request.
- **The Test B audio (public30) and its AMI/ICSI reference text**, for the privacy reasons given in the public30 release.
- **Test C audio files.** They are rebuilt from `test-c/test_c_manifest.json` with `scripts/build_test_c_audio.py`.

## Reproducing

```
pip install jiwer numpy
python scripts/free_tools_bench.py score test-a/references/en.txt <your transcript>   # Test A, normalizer asr-text-v1
python scripts/build_final_results.py                                                  # rebuild results/final_results.*
python scripts/check_report_numbers.py                                                 # check the report against the results
```

Test B uses the public30 scorer from the `transcription-benchmark-2026-11-28` release (Whisper English normalizer).

## Licence

Original benchmark results, tables, report and metadata: CC BY 4.0, to the extent that LongScribe holds the relevant
rights. Scripts: MIT. Source corpora keep their own licences: FLEURS (Google, CC BY 4.0, revision
`70bb2e84b976b7e960aa89f1c648e09c59f894dd`), LibriSpeech, AMI Meeting Corpus, ICSI Meeting Corpus (all CC BY 4.0).

## Cite

See `CITATION.cff`. Corrections from vendors and readers are welcome through GitHub issues on this repository.
