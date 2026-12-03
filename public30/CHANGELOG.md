# Changelog: public30 English WER benchmark

## 1.0.1 (2026-12-03, tag `transcription-benchmark-2026-11-28-v1.0.1`)
- Permutation check review: zero-difference clusters excluded from the smallest attainable p-value, Monte Carlo
  p-values as (b+1)/(M+1), Holm and unweighted-statistic sensitivity columns (C-3 (e)). No label changed. Files stay
  in `v1.0.0/` (the folder names the minor line).
- Integrity fix: in the 1.0.0 tag some files (here: `clean-env-reproduction/*`, `speaker_clusters.json`) were stored with different
  line endings than the bytes hashed in `SHA256SUMS`, so `sha256sum -c` failed on a fresh clone. Content was
  otherwise identical. This release stores the exact hashed bytes; a fresh clone verifies.

## 1.0.0 (2026-12-03, tag `transcription-benchmark-2026-11-28-v1.0.0`)
- Re-analysis of the 2026-11-28 runs under `extensions-2026-12/PROTOCOL_EXTENSIONS_2026-12.md` section 2. No new
  product run; historical global WER, S/D/I and outcomes reproduced exactly.
- Aligned (global-alignment) attribution for per-clip and per-corpus results of every run.
- Uncertainty: speaker-cluster bootstrap (22 clusters) replaces the clip bootstrap for inference; clip, stratified and
  Bonferroni intervals reported as sensitivity. Rule 1.6 for "distinguishable"; permutation robustness check (C-3).
- Micro and macro WER, deletion and insertion shares, word-count ratio, repetition screen, N1/N2/N3 normalization.
- `reconstruct_public30.py`: byte-exact rebuild of the test set from publisher sources, verified in a clean
  environment (72 of 72 artefacts).
- Why 1.0.0 and not 0.10.0: first release with independent reconstruction; the 0.x line was the initial release.

## 0.9.0 (2026-11-28)
- First release: protocol v3.1 with Addenda A-F, 11 configurations, 78 paired differences (timestamp clip bootstrap).
  Files at the repository root, tag `transcription-benchmark-2026-11-28-v0.9.0`. Unchanged.
