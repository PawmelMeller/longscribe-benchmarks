# Whisper vs ElevenLabs Scribe on Norwegian and Swiss German speech

Exploratory ASR benchmark, protocol `dialect-bench-v1`, run once on 29 December 2026,
published 30 December 2026 by [LongScribe](https://longscribe.com). Web report:
<https://longscribe.com/research/asr-dialect-benchmark/>.

**Disclosure.** LongScribe sells transcription that uses Whisper models and ElevenLabs
Scribe. This is not an independent evaluation.

## Question
Do speech recognition models lose accuracy on dialects, and does the model choice matter?

## Result in one paragraph
Scribe v2 had a lower word error rate (WER) than Whisper large-v3 in every Norwegian and
Bernese Swiss German stratum that we tested (lower point estimate; all 13 strata are in the
CSV). The advantage also appeared on parliamentary speech, which is not a dialect set, so
these results give no evidence that it is specific to dialects (the comparison is not
controlled): about 57% relative on Norwegian parliamentary speech (NPSC), 46-60% on the
Norwegian dialect conversations in the table (NB Samtale) and about 30% on Bernese Swiss
German (SPC_R). Scribe v3 showed no consistent advantage over Scribe v2.

The table shows the strata with the clearest results. Every stratum (13 in total, covering
all 500 clips) is in `results/summary.csv`, and per-clip error counts without any text are in
`results/clip_scores.csv` (they reproduce `summary.csv` exactly). The Norwegian strata whose
reference is written in Nynorsk have smaller gaps (for example East, Nynorsk reference: 42.4%
vs 39.1%) and are not strong differences. SPC_R WER measures agreement with a Standard German
text, not the accuracy of a dialect transcript; its unit is the parliamentary sitting (120
clips from 120 sittings, inferred from clip ids). These findings cover two languages and three
public corpora; they do not show that any model is best on dialects in general.

| Stratum | Clips | Speakers | Whisper large-v3 | Scribe v2 | Scribe v3 |
|---|---|---|---|---|---|
| NB Samtale, East | 40 | 34 | 22.1% | 12.0% | 10.3% |
| NB Samtale, North | 40 | 9 | 29.9% | 11.8% | 11.6% |
| NB Samtale, Central | 19 | 4 | 34.8% | 16.4% | 17.5% |
| NPSC (Bokmal reference) | 150 | 31 | 17.6% | 7.6% | 7.6% |
| SPC_R, Bernese (sessions) | 120 | 120 | 30.9% | 21.8% | 26.6% |

All strata, character error rate and insertion rate: [`results/summary.csv`](results/summary.csv)
(checksum in `results/SHA256SUMS`).

## Wave A1 (added 30 December 2026, version 1.1.0)
Same models, scorer and statistics, plus the rules in `PROTOCOL-A1-ADDENDUM.md` (written and hashed before the run). Read speech in regional varieties (OpenSLR 70-73, 57), not spontaneous dialect conversation; OpenSLR 57 speakers were recorded at military courses and exercises (Niger: officers and sergeants; Gabon: a UN exercise) and do not represent a country. WER, lower is better:

| Variety | Clips | Speakers | Whisper turbo | Whisper large-v3 | Scribe v2 | Scribe v3 | Reduction large-v3 to Scribe v2 (95% CI, pp) | Strong? |
|---|---|---|---|---|---|---|---|---|
| Nigerian English | 429 | 31 | 7.9% | 8.6% | 5.1% | 5.0% | 41% (2.7 to 4.5 pp) | yes |
| Chilean Spanish | 460 | 31 | 4.0% | 5.0% | 4.1% | 4.7% | 18% (0.3 to 1.4 pp) | no |
| Colombian Spanish | 490 | 33 | 5.2% | 6.4% | 3.6% | 4.6% | 44% (2.0 to 3.7 pp) | yes |
| Peruvian Spanish | 455 | 38 | 4.3% | 5.3% | 3.1% | 3.5% | 42% (1.4 to 3.2 pp) | yes |
| French, Niger | 705 | 23 | 20.5% | 20.1% | 16.7% | 16.7% | 17% (2.4 to 4.5 pp) | no |
| French, Gabon | 615 | 23 | 18.4% | 18.7% | 13.3% | 13.6% | 29% (4.3 to 6.7 pp) | yes |

Scribe v2 had a lower WER than Whisper large-v3 in all six varieties; it is not better than Whisper large-v3-turbo on Chilean Spanish. Wu (WenetSpeech-Wu-Bench, no sub-dialect or speaker labels, mixed Wu varieties and Mandarin code-mixing) is a separate exploratory analysis by CER only: with automatic language detection (primary) Whisper large-v3-turbo 87.1%; Whisper large-v3 76.9%; Scribe v2 68.6%; Scribe v3 44.2%; with Mandarin forced (supplementary) Whisper large-v3-turbo 74.6%; Whisper large-v3 75.3%; Scribe v2 66.5%; Scribe v3 43.2%. Files: `results/a1/summary_a1.csv`, `comparisons_a1.csv`, `wu_cer_a1.csv`, `wu_pairs_a1.csv`, `selection_report.json`; scripts `scripts/a1_secondary_metrics.py` and `scripts/a1_wu_cer.py` are the analysis code as it was run (they contain local paths).

## Contents
- `PROTOCOL.md` - the protocol written before any result existed (models, settings,
  scoring, decision rule for "strong advantage").
- `PROTOCOL-A1-ADDENDUM.md` - extra rules for Wave A1, frozen before its run.
- `results/` - metrics only (`results/a1/` for Wave A1): `summary.csv`, `results.json` (same numbers) and `clip_scores.csv` (per-clip error counts, no text).
- `benchmarking/`, `scripts/`, `tests/` - the code that plans, runs and scores a benchmark.
- `CORPORA.md` - sources, licences and attribution of the public corpora.
- `LIMITATIONS.md` - what this benchmark cannot tell you.

## Statistics
Paired bootstrap over speakers (sittings for SPC_R), 10,000 iterations, seed 20261229; interval = 2.5th-97.5th percentile of the WER difference in percentage points; two-sided bootstrap p-value; Holm correction within each corpus run across all model pairs and strata (60 comparisons NB Samtale, 12 NPSC, 6 SPC_R), not across runs. "Strong" is our own pre-set decision rule (see `PROTOCOL.md`), not a standard test. The protocol was written before the run but not pre-registered.

## What is not here
Audio and reference transcripts are not redistributed. Obtain them from the original
corpora listed in `CORPORA.md`. API keys are read from the environment only
(`DEEPINFRA_API_KEY`, `ELEVENLABS_API_KEY`, optionally `GROQ_API_KEY`) and are never stored.

## Reproduce
```
python scripts/run_dialect_benchmark.py plan   --manifest data/manifest.jsonl --cache out/cache
python scripts/run_dialect_benchmark.py run    --manifest data/manifest.jsonl --cache out/cache --max-cost-usd 5
python scripts/run_dialect_benchmark.py report --manifest data/manifest.jsonl --cache out/cache --out out/report
```
`run` refuses to start above the cost cap or without keys and caches every raw response.
Provider output can change over time, so a re-run may differ.

## Licences
Code: MIT (`LICENSE`). Result tables and text: CC BY 4.0 (`DATA_LICENSE.md`). The corpora keep
their own licences.

## Cite
See `CITATION.cff`, or: LongScribe (2026). *Whisper vs ElevenLabs Scribe on Norwegian and
Swiss German Speech: ASR Benchmark.* Exploratory, protocol dialect-bench-v1.
https://longscribe.com/research/asr-dialect-benchmark/
DOI: https://doi.org/10.5281/zenodo.25806908 (version 1.1.0; all versions: https://doi.org/10.5281/zenodo.25788090; version 1.0.0: https://doi.org/10.5281/zenodo.25788091)
Hugging Face (metrics only): https://huggingface.co/datasets/LongScribe/asr-dialect-benchmark-2026
