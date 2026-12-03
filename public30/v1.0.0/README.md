# public30 English WER benchmark, release 1.0.0 (re-analysis)

Publisher and participant: LongScribe. Not an independent evaluation.

Release 1.0.0 re-analyses the product runs of 2026-11-28 (release 0.9.0, files at the repository root and tag
`transcription-benchmark-2026-11-28-v0.9.0`). No product was re-run, no run was added or removed, and the historical
numbers stay where they were. What changed is how the numbers are attributed and how uncertainty is estimated:

| | 0.9.0 (historical) | 1.0.0 (this folder) |
| --- | --- | --- |
| Global WER | whole-file alignment | unchanged, reproduced exactly |
| Per-corpus WER | timestamp attribution, aligned attribution added in Addendum F | aligned attribution for every run |
| Resampling unit | 30 clips, treated as independent | 22 speaker-linked clusters (`speaker_clusters.json`) |
| Interval on | timestamp clip sum | global-alignment errors |
| "Distinguishable" | 95 % interval excludes 0 (78 pairs, no multiplicity control) | rule 1.6: cluster, stratified, clip and Bonferroni intervals all exclude 0, and N1/N2/N3 agree in sign (7 of 21 pairs) |
| Robustness | none | paired sign-flip permutation test over the 22 clusters, Bonferroni over 21 pairs (post-hoc, C-3): 2 of the 7 pairs robust, Sonix lower than LongScribe Standard and than TurboScribe |
| Normalization | Whisper English (N1) | N1 primary, N2 minimal and N3 format-cleaned as sensitivity |
| Reproduction | scoring needed private inputs | test set rebuilt byte-exactly from publisher sources |

Protocol: `../../extensions-2026-12/PROTOCOL_EXTENSIONS_2026-12.md`, section 2, frozen before the analysis was run.
The analysis is post-hoc relative to protocol v3.1 because the 0.9.0 results were known when it was written.

## Units (always stated with the numbers)

30 clips, 4 corpus groups (LibriSpeech test-clean 5, test-other 5, AMI 10, ICSI 10), 22 speaker-linked clusters
(10 LibriSpeech speakers, 9 AMI clusters, 3 ICSI clusters), 1 upload file (23.3 min), 3,946 normalized reference
words, 17 run directories: 11 first-run configurations (7 with a full export), 5 LongScribe post-fix repeats and 1
follow-up on a new Otter trial account. One upload per configuration: the intervals describe variation over speakers
and clips, not run-to-run variation of a product.

## Files

| File | Content |
| --- | --- |
| `runs.csv` | One row per run directory: outcome, access class, S/D/I/N, WER under N1/N2/N3, micro and macro WER, deletion share, word-count ratio, three 95 % intervals, repetition screen |
| `per_corpus.csv` | Aligned per-corpus S/D/I/N and WER, with clip and cluster counts |
| `paired_differences.csv` | 21 pairs among the 7 complete first-run configurations, four intervals each, the rule-1.6 verdict |
| `reanalysis.json` | Everything above plus per-clip attribution |
| `permutation_check.json` | Permutation p-values and robustness labels for the 21 pairs |
| `speaker_clusters.json` | Global speaker IDs per clip and the 22 clusters (frozen before scoring) |
| `clean-env-reproduction/` | `verification.json` of the byte-exact rebuild, pinned `requirements.lock.txt`, log |
| `SHA256SUMS` | Hashes of the files in this folder |

Column definitions: `DATA_DICTIONARY.md`. Limitations: `LIMITATIONS.md`. Change history: `../CHANGELOG.md`.

## Reproduce

Requirements: Python 3.11+, `ffmpeg` (tested with 9.0.1), about 700 MB of downloads.

```
python -m venv venv
venv/bin/pip install jiwer==3.1.0 numpy==1.26.4 whisper-normalizer==0.1.12
# 1. Rebuild the 30 clips, 30 references, combined WAV (and the upload MP3) from the publishers' servers
venv/bin/python -I extensions-2026-12/scripts/reconstruct_public30.py \
    --manifest dataset_manifest.public30.json --cache cache --out rebuilt --mp3
# 2. Score your own product exports (one folder per run: run.json + export file) against the rebuilt references
venv/bin/python -I extensions-2026-12/scripts/reanalyze_public30.py \
    --manifest dataset_manifest.public30.json --refs rebuilt/references \
    --runs YOUR_RUNS --clusters public30/v1.0.0/speaker_clusters.json --out my_results.json
```

Step 1 was run on 2026-12-03 in a fresh virtual environment with only the pinned packages: all 72 artefacts (30 clip
WAVs, 30 references, 10 LibriSpeech FLAC members, the combined WAV and the MP3) matched the manifest hashes. Re-scoring
the stored exports against the rebuilt references gave results identical to `reanalysis.json`.

What is **not** reproducible from this repository: the product exports themselves (they are not published, see
`LIMITATIONS.md`), so a third party can rebuild the test and score new runs but cannot re-score our runs. The
deterministic selection also needs the private candidate list `research_intake_priority_100plus30_20261110.json`;
the manifest records the outcome of that selection (clips, positions, hashes, skip log).

## Licence

Results and documentation CC BY 4.0, scripts MIT. LibriSpeech, AMI and ICSI are CC BY 4.0 (see
`../../SOURCE_LICENCES.md`).
