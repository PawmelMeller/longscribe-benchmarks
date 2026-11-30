# YouTube Transcription Tools Benchmark 2026

Which tools turn a YouTube link into a transcript, which still work when a video has **no captions**, how accurate
they are, and what a free user actually gets. Publisher and participant: LongScribe (conflict of interest
disclosed in `PROTOCOL.md` §12).

**Status (2026-11-30): protocol and dataset prepared; ranked runs not started.** Nothing in this folder is a
result yet except the qualification pilot in `pilot/`, which is functional evidence only and never ranked.

| File | What it is |
| --- | --- |
| `PROTOCOL.md` | Registered protocol v1.0.0: dataset, categories, procedure, metrics, award criteria, exclusions |
| `dataset_manifest.json` / `.csv` | 20 controlled videos (18 ranked, 2 pilot): source, licence, length, language, speakers, caption state, SHA-256 |
| `tools_manifest.csv` | Products, entry URLs, claimed vs observed category, pilot status, inclusion source |
| `pilot/` | Qualification pilot on three public third-party videos (before registration) |
| `scripts/build_dataset.py` | Deterministic dataset builder (LibriSpeech, FLEURS; no network) |
| `scripts/caption_state.py` | Records YouTube caption tracks before/after each run |
| `scripts/score.py` | WER/CER/S/D/I, coverage, completeness, loop flag, bootstrap CIs → `results/` |
| `scripts/transcription_metrics.py` | `asr-text-v1` normalizer (same file as the free-tools benchmark) |
| `tests/test_score.py` | Scorer tests on synthetic data |
| `environment.json` | Tester machine and tool versions |
| `DEVIATIONS.md`, `LIMITATIONS.md` | Every departure from the protocol; known limits of the design |

Planned after registration: `runs/<product>/<video>/run.json` + raw export, `test_runs.csv`, `results/results.json`,
`results/results.csv`.

## Rebuild the dataset

```
python scripts/build_dataset.py --downloads <dir> --out <dir>
```

`<dir>` must hold `test-clean.tar.gz`, `test-other.tar.gz` (openslr.org/12) and `fleurs/<lang>/dev.tar.gz` + `dev.tsv` for `es_419`, `pl_pl`, `de_de`
at the pinned revision. The script writes the SHA-256 of every output. `pcm_sha256`, `reference_sha256` and
`srt_sha256` must match the manifest (verified by two independent builds); `mp4_sha256` identifies the uploaded file
and can differ on a rebuild because the video encoding is not bit-reproducible.

## Licences

Audio and references: LibriSpeech (CC BY 4.0, Panayotov et al.) and FLEURS (CC BY 4.0, Google). AMI meetings are
not used on YouTube (participant privacy; see PROTOCOL §4.1). Licence of this folder follows the longscribe-benchmarks repository: protocol, data and documentation CC BY 4.0, scripts MIT. The uploaded test videos
name the corpus and licence on screen.
