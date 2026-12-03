# Experiment queue, 2026-12 wave (value per available free credit)

Written 2026-12-03 before any wave run. Executes `PROTOCOL_EXTENSIONS_2026-12.md` sections 3.2 and 4.2 only; it
adds no new analysis rule. Every result of this wave goes into a separate "2026-12 wave" table and never replaces a
historical result. Trial results (Otter, Sonix) are labelled `existing_trial` and are never ranked with free plans.
No purchase, no new account, no trial extension, no workaround of a limit. A product that asks for a payment method
or shows an automatic paid renewal is stopped before that step and recorded as `limit`.

Value is judged by what a run adds to a claim the reports cannot make today: (a) fills an empty cell of a frozen
test, (b) measures run-to-run variation (no benchmark has it), (c) adds independent units to a comparison that is
currently too small. Cost is in the product's own unit.

| # | Product (access) | Run | Cost | Value | Deadline |
| --- | --- | --- | --- | --- | --- |
| 1 | Otter (existing second account, trial) | Test A EN, ES (PL if the language is offered; otherwise `unsupported_language`, no credit) | 2-3 imports | (a) empty Test A cells | trial ends about 2026-12-05 |
| 2 | Otter (same) | Test B / public30 23.3-min MP3, second run | 1 import | (b) first run-to-run measurement on an identical file (first run 2026-11-28, 18.4 %) | same |
| 3 | Otter (same) | Test C 60-min file | 1 import if the trial allows 60 min | (a) long-file behaviour | same |
| 4 | TurboScribe (free, 3 files / rolling 24 h, <= 30 min) | day 1: Test B MP3 repeat (fresh upload, new export); Test A EN/ES repeat | 3 files | (b) run-to-run, and a second Test B export that is not byte-identical by construction (D-026) | daily |
| 5 | TurboScribe | day 2+: YouTube c05 (if <= 30 min) and extension sentences EN/ES/PL (3.2(3)) | 3 files/day | (a)/(c) | daily until 2026-12-31 |
| 6 | Clipchamp (free) | Test B MP3 repeat; extension sentences EN/ES/PL | 4 uploads | (b), (c) | any day |
| 7 | Local tools (whisper.cpp, Buzz, Faster-Whisper, Whisper Web) | extension sentences EN/ES/PL; repeat of Test B with the registered configuration | CPU time | (c); (b) checks determinism of local decoders | any day |
| 8 | Rev, Descript, Recall (free, balance unknown) | read balance first; if > 0: Test A EN/ES (Rev, Descript), YouTube core cell (Recall) | balance | (a) | after sign-in |
| 9 | Sonix (existing trial, about 6.7 min) | Test A EN only (2 min) if the balance is confirmed | 2 min | (a), trial class | after sign-in |
| 10 | Riverside file tool (no sign-in) | extension sentences EN/ES/PL | none | (c) | any day |
| 11 | LongScribe Free (ordinary account) | Test A EN/ES/PL after the VAD fix | 3 jobs | publisher supplemental, never ranked | 2027-01-01 (later wave) |
| 12 | YouTubeTranscript.dev | caption-track videos only (0 credits) | 0 | caption extractor family only | any day |

Not run in this wave: Notta (exports locked until 2026-12-28; on-screen text is not scored), Happy Scribe,
Transkriptor, BibiGPT, Otter Basic (0 balance), ElevenLabs account (no account; no new accounts), Adobe Podcast,
Fireflies, VEED, Kapwing, ScreenApp (paywalled or need new accounts).

Stopping rules: section 5 of the protocol (2026-12-31 or an owner decision). Before scoring, every unattempted cell
of this queue is listed with its reason.
