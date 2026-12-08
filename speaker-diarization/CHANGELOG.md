# Changelog

## Unreleased

- Zenodo DOI of pilot-v1.0.1 added: 10.5281/zenodo.24969938 (all versions: 10.5281/zenodo.24969937).

## pilot-v1.0.1 (2026-12-08)

- Review corrections 2026-12-07 (DEVIATIONS.md D-9, D-10; LIMITATIONS.md 16, 17): outcome code for Riverside,
  no speaker count for unlabelled output, secondary speaker count, two feature-matrix cells corrected.

- D-8: reference times rounded to 1 ms in scoring (reproducible from public RTTM); all runs re-scored, changes at most 3e-5 per recording.
- Fix: MeetEval 0.4.3 keyword names in the tcpWER cross-check (`ref_pseudo_word_timing`, `hyp_pseudo_word_timing`); scores unchanged.
- D-7: interim pilot publication of the closed local-tool results; see DEVIATIONS.md.
- Results for wave 1 local tools (`results/`, `runs/`, `feature_matrix.csv`).

## protocol-v1.1.0 (2026-12-06)

- Amendment D-6: N56-1 withdrawn (source audio silent for most of the window while the annotation continues);
  rule 3.4.4a added; N56-2 (ICSI Bmr024, 5 speakers) replaces it. Other recordings byte-identical.
- `run_local.py --resume`; `score.py` lists runs on withdrawn recordings without scoring them;
  `scripts/build_feature_matrix.py` and `feature_matrix.csv`; `QUEUE.md`.

## protocol-v1.0.0 (2026-12-05)

- Protocol frozen before the first wave-1 attempt. Dataset wave 1 built (6 recordings, SHA-256 in
  `data/dataset_manifest.csv`), references, scorer, parsers, unit tests, pilot report, product audit (tools manifest,
  eligibility, credit inventory, vendor claims), GEO prompt matrix and monitoring plan.
- No results yet.
