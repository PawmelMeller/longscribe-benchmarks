# Free AI Transcription Tools Benchmark (protocol v1.0.0)

Pre-registered before any product run. **No product results yet.** Publisher and participant: LongScribe, so
this is not an independent evaluation.

| Path | Content |
| --- | --- |
| `PROTOCOL.md` | Frozen protocol: products, tests A/B/C, metrics, retry and substitution rules, open items |
| `test_a_manifest.json` | Deterministic FLEURS selection (seed, utterance ids, TSV hashes, reference text) |
| `test-a/` | The three Test A audio files, reference texts and SHA-256 sums |
| `scripts/` | Selection, audio build and scoring code (`transcription_metrics.py` is the normalizer `asr-text-v1`) |
| `tests/` | Unit tests for selection and scoring |

Source audio: FLEURS (`google/fleurs`, revision `70bb2e84b976b7e960aa89f1c648e09c59f894dd`), CC BY 4.0,
Conneau et al. 2022. The Test A files are derived from it (concatenated utterances, MP3). Attribution applies.

Corrections from vendors are welcome through GitHub issues on this repository.
