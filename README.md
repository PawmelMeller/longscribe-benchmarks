# LongScribe public30 English transcription benchmark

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
and needs `references/` and `runs/*/export.srt` next to the manifest. Those inputs are not in this repository,
so place your own rebuilt inputs in that layout to run it.

## Licence

Results, protocol and documentation: CC BY 4.0. Scripts: MIT. Source corpora keep their own licences
(see `SOURCE_LICENCES.md`).

## Cite

See `CITATION.cff`.
