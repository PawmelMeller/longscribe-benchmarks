# LongScribe transcription benchmarks

Protocols, run records, aggregate results and scripts for benchmarks published by LongScribe, which is also a
participant in each of them. None of them is an independent evaluation.

| Benchmark | Report | Current release | Folder |
| --- | --- | --- | --- |
| public30 English WER benchmark | https://longscribe.com/research/transcription-benchmark-2026-11-28/ | 1.0.0 (re-analysis; 0.9.0 files at the root), tag `transcription-benchmark-2026-11-28-v1.0.1` | `public30/v1.0.0/`, root files |
| Free AI Transcription Tools Benchmark 2026 | https://longscribe.com/research/free-ai-transcription-benchmark/ | 1.1.0 analysis, tag `free-ai-transcription-benchmark-2026-v1.1.1` (1.0.0 DOI 10.5281/zenodo.24712359) | `free-tools/` |
| YouTube Transcription Tools Benchmark 2026 | https://longscribe.com/research/youtube-transcription-tools-benchmark/ | results 1.0.0, tag `youtube-transcription-tools-benchmark-2026-results-v1.0.1` (protocol 1.2.0) | `youtube-tools/` |
| AI Transcription Pricing & Free Limits Benchmark 2026 | https://longscribe.com/research/ai-transcription-pricing-benchmark/ | 1.4.6, tag `ai-transcription-pricing-benchmark-2026-v1.4.6`, all-versions DOI 10.5281/zenodo.24837335 (list prices and published limits observed 2026-12-04; no accuracy runs) | `pricing-limits/` |
| Whisper vs ElevenLabs Scribe on Norwegian and Swiss German speech (dialect ASR benchmark, exploratory, one run) | https://longscribe.com/research/asr-dialect-benchmark/ | 1.0.0, tag `asr-dialect-benchmark-v1.0.0` (metrics only, no audio) | `asr-dialect-benchmark/` |

**External review:** [EXTERNAL_REVIEW.md](EXTERNAL_REVIEW.md) lists what we ask a reviewer to check and how to reproduce each benchmark. No external review has been received.

**Statistical interpretation correction:** Read [the 2026-12-03 review note](STATISTICAL_REVIEW_CORRECTION_2026-12-03.md) alongside the release files. The re-analysis and sign-flip checks are conditional and post-hoc relative to the original results.

The 2026-12 upgrade (`extensions-2026-12/`) adds a frozen extension protocol, a re-analysis of all three benchmarks
on their stored data (no product was re-run), a byte-exact public reconstruction of the public30 test set, pinned
requirements, integrity tests (`python -m pytest -q tests`) and a permutation robustness check of every paired
comparison (clarification C-3, added after the results were known). Historical files, tags and the DOI are unchanged.
Zero-cost capacity for new product runs is recorded in `extensions-2026-12/CREDIT_INVENTORY.csv`.

---

## public30 release 0.9.0 (historical description)

Results, protocol and run records for a word-error-rate (WER) benchmark of speech-to-text products on one
23.3-minute English audio file built from 30 clips of public corpora (LibriSpeech test-clean and test-other,
AMI, ICSI). Tested 2026-11-28 on free plans and trials. Protocol v3.1, release 0.9.0.

**Disclosure.** LongScribe publishes this benchmark and participates in it. It is not an independent
evaluation. One run per product on one file; the results do not establish a definitive ranking.

Report: https://longscribe.com/research/transcription-benchmark-2026-11-28/

## What is in this repository

| Path | Content |
| --- | --- |
| `PROTOCOL_PUBLIC30.md` | Protocol v3.1 with amendments A-F |
| `results.public30.csv`, `results.public30.json` | Scores, outcome codes, paired differences |
| `runs/*/run.json` | Settings, plan, timestamps and outcome for each product run |
| `dataset_manifest.public30.json` | Source archives, member names, SHA-256 hashes, clip boundaries |
| `FACTS_TABLE.md` | Plan limits and sources, checked 2026-11-28 |
| `SOURCE_LICENCES.md` | Corpus licences and attribution |
| `scripts/score_public30.py` | Scoring script (jiwer, Whisper English normalizer, bootstrap) |
| `scripts/build_public30_benchmark.py` | Script that built the test file (depends on other LongScribe-internal scripts; published for transparency, not standalone-runnable) |

## What is not published, and why

- **The compiled audio file and the AMI/ICSI reference text and product transcript exports.** The corpora are
  CC BY 4.0, but privacy and personality rights of the people in the meeting recordings fall outside that
  grant and have not been reviewed for this compilation. See `SOURCE_LICENCES.md`.
- **Consequence:** the scoring step cannot be rerun from this repository alone. The manifest lets anyone rebuild
  the clips from the publishers' own archives (SHA-256 pinned) and score their own runs; verification of the
  stored exports can be arranged on request (open an issue).

## Reproducing the scoring

```
pip install jiwer numpy whisper-normalizer
python scripts/score_public30.py benchmarks/transcription/v3/public30/runs
```

The script resolves paths as `<repo root>/benchmarks/transcription/v3/public30/` (the LongScribe-internal layout)
and needs `references/` and `runs/*/export.srt` next to the manifest. Those inputs are not in this repository.
Since release 1.0.0, `extensions-2026-12/scripts/reconstruct_public30.py` rebuilds the clips and references from
the publishers' sources and `reanalyze_public30.py` scores runs without the internal layout; see
`public30/v1.0.0/README.md`.

## Licence

Results, protocol and documentation: CC BY 4.0. Scripts: MIT. Source corpora keep their own licences
(see `SOURCE_LICENCES.md`).

## Cite

See `CITATION.cff`.
