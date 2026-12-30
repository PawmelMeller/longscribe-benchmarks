# Dialect ASR benchmark protocol (dialect-bench-v1)

Status: written before any result existed; the decision rules below were fixed in advance.
The first round (29 December 2026) is exploratory.

## Question

1. Does ElevenLabs Scribe (v2, v3) recognise dialectal speech better than the
   Whisper large-v3 family that LongScribe Standard uses?
2. If so, is the advantage specific to dialects, or just general quality? The
   standard-speech control per language answers this.

The question arose from a single anecdotal observation; no independent Whisper-vs-Scribe dialect
benchmark was known to us when this protocol was written.

## Models and settings (identical audio, no prompts, no LLM post-correction)

| Key | Provider | Model | Price/h |
|---|---|---|---|
| di-whisper-turbo | DeepInfra (as in production) | openai/whisper-large-v3-turbo | $0.012 ($0.0002/min) |
| di-whisper-v3 | DeepInfra (as in production) | openai/whisper-large-v3 | check provider price list |
| whisper-turbo | Groq (optional) | whisper-large-v3-turbo | $0.040 (10 s minimum per request) |
| whisper-v3 | Groq (optional) | whisper-large-v3 | $0.111 (10 s minimum) |
| scribe-v2 | ElevenLabs | scribe_v2 | $0.20 |
| scribe-v3 | ElevenLabs | scribe_v3 | $0.20 |

Whisper: `temperature=0`. Scribe: `diarize=false`, `tag_audio_events=false`,
`no_verbatim=false`. Language modes: `forced` (main test, language sent to every
model) and `auto` (run on a 20-25% subset). Verify the Scribe v3 model id and all
prices before a large run.

## Data

- Norwegian: NB Samtale (spontaneous, 5 dialect areas) first, NPSC as an
  independent second set, NB Tale as a supplement.
- Swiss German: SPC_R (Bernese; references are Standard German). STT4SG-350 was planned but not used.
- Arabic was planned in the protocol but has not been tested.
- Per language a **control** group of standard speech with similar audio quality.
- A **silence** set: 20 digital silence, 20 background noise, 20 speech with long pauses.
- Per dialect: about 40 clips of 15-30 s from at least 10 speakers (100-150 clips
  for short-sentence corpora). Random draw with a fixed seed. Do not concatenate
  speakers. Add 10-15 longer clips (2-5 min) as a separate check.
- Corpus licences were checked on each official download page before use. Public
  corpora may have been seen in training by any model; confirm on a second corpus
  and, before strong public claims, on new recordings made with speaker consent.

## Manifest (JSONL, one clip per line, audio paths relative to the file)

```json
{"id":"nbs-0001","audio":"audio/nbs-0001.wav","reference":"...","corpus":"nb-samtale","dialect":"nord","group":"dialect","speaker":"spk12","language":"no","duration_s":21.4}
```

`group` is `dialect`, `control` or `silence` (silence needs an empty reference).
Optional `language_by_provider` overrides the code per provider, e.g.
`{"elevenlabs":"nor"}`.

## Scoring (same rules for references and outputs, set before seeing results)

- NFC, case folding, punctuation removal (`benchmarking.transcription_metrics`),
  plus removal of `[...]` and `<...>` annotations. Arabic: diacritics and tatweel
  removed, alef variants and alef maqsura unified, nothing else.
- WER and CER are summed per (corpus, dialect), never averaged per clip. Insertion
  rate flags added words. Failed requests count as an empty hypothesis and are
  reported, never dropped.
- Swiss German and Norwegian Bokmal/Nynorsk: WER measures agreement with the
  written reference, not understanding. Add a blind human check of 30-50 differing
  clips by a dialect speaker, and chrF/BLEU as a side metric.
- Silence set scored separately: share of clips with text and words per minute.
  Also report the result after LongScribe's own hallucination filter.

## Decision rule for "strong advantage" (per stratum)

All of: relative WER reduction at least 20%, at least 2 percentage points
absolute, 95% CI of the difference above zero (paired bootstrap resampling whole
speakers, 10,000 iterations), Holm-adjusted p below 0.05, and still at least 20%
after removing the two speakers that contribute most of the gain. The first
round is exploratory; mark it so on any public page.

## Running it

```powershell
python scripts/run_dialect_benchmark.py plan   --manifest data/manifest.jsonl --cache out/cache
python scripts/run_dialect_benchmark.py run    --manifest data/manifest.jsonl --cache out/cache --max-cost-usd 5
python scripts/run_dialect_benchmark.py report --manifest data/manifest.jsonl --cache out/cache --out out/report
```

- Keys come from the environment only (`DEEPINFRA_API_KEY`, `ELEVENLABS_API_KEY`, optionally
  `GROQ_API_KEY`), never from the repository, never printed. Run sequentially.
- `run` refuses to start above `--max-cost-usd` or when a key is missing, caches
  every raw response (a re-run does not pay twice) and never prints keys.
- Budget for the first round: about $5 (about $0.3 per hour of audio for the
  DeepInfra Whisper pair plus Scribe v2 and v3).

## What may and may not be published

Allowed: "In our test of <corpus>, Scribe v3 had a lower WER than Whisper large-v3",
with model names and versions, corpus names, speakers, clips and durations, the
results of all four models (also the unfavourable ones), the normalization, the
confidence intervals and the limitations.

Not allowed: "best dialect transcription", "supports all Norwegian dialects",
"99% accuracy" (100% - WER is not a guarantee), "eliminates hallucinations".
