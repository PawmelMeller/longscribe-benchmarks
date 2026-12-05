# GEO/SEO and competitor research notes (2026-12-05)

Searches run 2026-12-05 (web search, US index) and vendor pages fetched the same day. No search volumes are stated:
we have no volume data for these prompts and do not estimate any.

## What already exists, by kind

| Kind | Examples found | What they measure | Gap for our question |
| --- | --- | --- | --- |
| ASR model benchmarks | Open ASR Leaderboard; LongScribe public30, free-tools, YouTube benchmarks | WER on single-stream text | No speaker attribution |
| Diarization model benchmarks | pyannote model cards (DER on AMI, DIHARD 3, VoxConverse, no collar, overlap scored); "Benchmarking Diarization Models" (arXiv 2509.26177, collar 0.25 s); Picovoice speaker-diarization-benchmark (VoxConverse, vendor-run); NVIDIA Nemotron 3 Diarization paper (arXiv 2611.12246) | DER/JER of models on academic sets | Models, not ready-made apps; settings differ (collar, overlap) so numbers are not comparable across sources |
| Commercial API benchmarks | Argmax OpenBench `BENCHMARKS.md` (DER per dataset for AWS, Deepgram, pyannoteAI, open models); AssemblyAI blog "Top 8 speaker diarization libraries and APIs in 2026" (vendor-authored) | DER of APIs | APIs need paid keys; consumer apps not covered |
| Consumer app comparisons | Roundups and vendor blogs (Sonix "Best transcription apps ... tested", Guideflow, Wonder Tools, rework.com, vexascribe "15 compared"; TurboScribe and Transkriptor comparison pages) | Feature lists, prices, vendor accuracy claims; one roundup quotes a consumer DER without method | **No found source runs the same multi-speaker files through consumer apps and scores speaker attribution** |
| Export comparisons | Vendor help pages; one 2026 roundup on renaming behaviour | Format lists | Rarely checks whether labels and timestamps survive in each exported file |
| Metrics tooling | pyannote.metrics (Bredin 2017); MeetEval (von Neumann et al., CHiME 2023, arXiv 2307.11394), tcpWER adopted as CHiME-8 DASR ranking metric | Scoring definitions | — |

Conclusion: the defensible contribution is a small, fully documented, reproducible comparison of **consumer apps
on identical saved files**, with cpWER (who said which words) and speaker-count accuracy as primary app metrics,
DER only where exact segments exist, plus a feature matrix that separates observed exports from vendor claims.

## Sources

- pyannote speaker-diarization-community-1 model card: https://huggingface.co/pyannote/speaker-diarization-community-1
- pyannote.audio: https://github.com/pyannote/pyannote-audio
- Benchmarking Diarization Models (arXiv 2509.26177): https://arxiv.org/abs/2509.26177
- Argmax OpenBench benchmarks: https://github.com/argmaxinc/OpenBench/blob/main/BENCHMARKS.md
- SDBench / Argmax paper (arXiv 2507.16136): https://arxiv.org/abs/2507.16136
- Picovoice speaker diarization benchmark: https://github.com/Picovoice/speaker-diarization-benchmark
- Nemotron 3 Diarization (arXiv 2611.12246): https://arxiv.org/abs/2611.12246
- MeetEval (arXiv 2307.11394): https://arxiv.org/abs/2307.11394 ; https://github.com/fgnt/meeteval
- AssemblyAI, Top speaker diarization libraries and APIs (vendor): https://www.assemblyai.com/blog/top-speaker-diarization-libraries-and-apis
- vexascribe, Best speaker diarization tools (no method stated): https://vexascribe.com/compare/best-speaker-diarization-tools
- Sonix, Best transcription apps (vendor): https://sonix.ai/resources/best-transcription-apps-for-speech-to-text/
- WhisperX: https://github.com/m-bain/whisperX ; noScribe: https://github.com/kaixxx/noScribe
- Vendor pages for each product: see `../vendor_claims.csv` (URL per claim).

## Existing LongScribe pages and cannibalisation

Relevant live pages (sitemap 2026-12-05): `/transcription-with-speaker-labels` (product landing, "Transcription with
Speaker Labels & Detection"), `/separate-speakers-in-a-recording`, `/interview-transcription`,
`/podcast-transcription`, `/meeting-transcription`, `/otter-ai-alternative-free`, `/turboscribe-alternative-free`,
`/platform-exports`, the four `/research/` reports.

Risk: the report and `/transcription-with-speaker-labels` answer overlapping "which tool labels speakers" prompts.
Mitigation: the report targets evidence prompts (benchmark, accuracy, error rate, comparison data) and links to the
landing page for the product task; the landing page links to the report for evidence. No new landing pages are
created for GEO. Earlier internal notes (docs/growth, 2026-11) already require that the High Accuracy WER holdout is
never marketed as a diarization benchmark.

## Search Console observations

Already recorded in the private repo's growth notes (Search Console exports of 2026-10/11, not re-queried today):
queries "speaker labeling transcription", "speaker label in transcription" and "multi speaker transcription" had
impressions without clicks; `/transcription-with-speaker-labels` had about 430 impressions at average position about 28,
`/separate-speakers-in-a-recording` 42 impressions at about 40. A fresh 28-day export is a follow-up item; these figures
are not used in the report.
