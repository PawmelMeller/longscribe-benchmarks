# Changelog: YouTube Transcription Tools Benchmark 2026

## Results 1.0.1 (2026-12-03, tag `youtube-transcription-tools-benchmark-2026-results-v1.0.1`)
- Permutation check review (C-3 (e)): sensitivity columns added; no label changed. Files stay in `results-v1.0.0/`.
- Integrity fix: in the 1.0.0 tag some files (here: `run_matrix.csv`, `study_cutoff_2026-12-02.csv`) were stored with different
  line endings than the bytes hashed in `SHA256SUMS`, so `sha256sum -c` failed on a fresh clone. Content was
  otherwise identical. This release stores the exact hashed bytes; a fresh clone verifies.

## Results 1.0.0 (2026-12-03, tag `youtube-transcription-tools-benchmark-2026-results-v1.0.0`)
- First versioned data release: run matrix (598 records), scored runs, identical-video comparisons, paired
  differences, study cutoff list, data dictionary, checksums.
- Re-analysis under `../extensions-2026-12/PROTOCOL_EXTENSIONS_2026-12.md` section 4.1: family and provenance
  classes, N0-N3 normalization (N0 reproduces the report), speaker-linked cluster intervals, minimum 5 clusters.
- DEVIATIONS N-010 to N-027 (previously only in the private study repository) and N-028 to N-030 added.

## Protocol 1.2.0 (2026-11-30), 1.1.0 (2026-11-30), 1.0.1 (2026-11-30), 1.0.0 (2026-11-30)
- See tags `youtube-transcription-protocol-v1.*`. Unchanged.
