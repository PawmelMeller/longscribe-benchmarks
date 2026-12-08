# Speaker Diarization Benchmark 2026 (LongScribe)

Which AI transcription tools attribute words to the right speaker, and how often do they find the right number of
speakers? A small, pre-registered, reproducible comparison on identical saved recordings.

**Disclosure.** LongScribe designs, funds and publishes this benchmark and sells a transcription product with speaker
labels. This is a vendor study, not an independent evaluation. LongScribe's Free plan has no speaker labels and no
ordinary paid account was available, so LongScribe has no result in the wave-1 consumer comparison.

Report: https://longscribe.com/research/speaker-diarization-benchmark/

## Status

See `CHANGELOG.md` for the current release and `results/` for numbers. Wave 1 = 6 recordings (3 controlled
synthetic mixtures of real read speech, 3 natural meeting excerpts; 2 to 6 speakers; 3.4-3.6 min each).
Consumer-app collection runs to 2027-03-31 (PROTOCOL.md section 10); the local open-source reference class is
published first because it cannot be selectively re-run.

## Layout

| Path | Content |
| --- | --- |
| `CITATION.cff` | Citation metadata; DOI [10.5281/zenodo.24969938](https://doi.org/10.5281/zenodo.24969938) |
| `PROTOCOL.md` | Frozen protocol (tag `speaker-diarization-protocol-v1.0.0`, amended in `-v1.1.0`) |
| `PRIOR_KNOWLEDGE.md` | What was known before the freeze |
| `DEVIATIONS.md` | Every amendment, with date and reason |
| `SOURCE_LICENCES.md` | Corpus licences, upload rights, what is and is not redistributed |
| `LIMITATIONS.md` | Limits of the evidence |
| `DATA_DICTIONARY.md` | Columns of every CSV/JSON |
| `data/` | Selection log, manifest (SHA-256 of every test file), reference RTTM, UEM, public references |
| `tools_manifest.csv`, `eligibility_matrix.csv`, `credit_inventory.csv`, `vendor_claims.csv`, `feature_matrix.csv` | Product audit |
| `research/` | GEO prompt matrix, research notes, monitoring plan |
| `runs/` | One `run.json` per attempt (and published outputs of local tools) |
| `results/` | `attempts.csv`, `scores.csv`, `summary.csv`, `results.json` |
| `scripts/` | Build, run, parse, score, cross-check |
| `tests/` | Unit tests of metrics and parsers |

## Reproduce

```
pip install -r requirements-scoring.txt
python -m pytest -q tests                       # metric and parser unit tests
python scripts/score.py --data data --runs runs --out repro          # public mode; do not write over results/
python scripts/crosscheck.py                    # pyannote.metrics + MeetEval vs the reference implementation
```

Public mode reproduces 30 of the 42 scored rows. The other 12 need outputs that are not redistributed because they
contain meeting text or vendor exports (Riverside, and WhisperX on the three meeting recordings).

Rebuild the test files byte-exactly (needs the pinned public archives listed in `data/selection.json` and ffmpeg):

```
python scripts/build_dataset.py build --data <DATA> --out data --audio-out <WAV_DIR> --private-out <PRIVATE_DIR>
sha256sum <WAV_DIR>/*.wav    # compare with data/dataset_manifest.csv
```

`<DATA>/downloads` holds `dev-clean.tar.gz`, `dev-other.tar.gz` (OpenSLR SLR12), `ami_public_manual_1.6.2.zip`,
`ICSI_core_NXT.zip`, unpacked into `<DATA>/ann/ami` and `<DATA>/ann/icsi`; `<DATA>/signals` holds
`IS1009a.Mix-Headset.wav`, `Bed013.interaction.wav`, `Bmr024.interaction.wav` (and `Btr001.interaction.wav` for the withdrawn N56-1) from the University of Edinburgh.

## Licence

Data, protocol and documentation: CC BY 4.0. Code: MIT. Source corpora keep their licences (SOURCE_LICENCES.md).
