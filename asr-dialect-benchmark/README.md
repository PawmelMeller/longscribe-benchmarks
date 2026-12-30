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

## Contents
- `PROTOCOL.md` - the protocol written before any result existed (models, settings,
  scoring, decision rule for "strong advantage").
- `results/` - metrics only: `summary.csv`, `results.json` (same numbers) and `clip_scores.csv` (per-clip error counts, no text).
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
DOI: https://doi.org/10.5281/zenodo.25788091 (all versions: https://doi.org/10.5281/zenodo.25788090)
Hugging Face (metrics only): https://huggingface.co/datasets/LongScribe/asr-dialect-benchmark-2026
