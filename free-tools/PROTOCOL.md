# Free AI Transcription Tools Benchmark — protocol v1.0.0

**Status:** registered by public commit and tag `free-transcription-protocol-v1.0.0` in
`PawmelMeller/longscribe-benchmarks`, approved by the owner on 2026-11-29, before any product run. Test A audio
and manifest were built before registration and no product has been run on them. The sections below that say
"draft", "proposed" or "pending approval" were approved as written on that date; "to verify" items stay open and
are recorded as `unverified` until checked. Deviations after registration are documented in the final report.
Publisher: LongScribe, which is also a participant in the comparison.

## Question

Which tools let a person transcribe their own recordings without paying? Accuracy matters, but the main
output is what a free plan actually delivers: complete transcript, file length, exports, sign-up, card.
Related earlier study: `transcription-benchmark-2026-11-28` (public30, English accuracy, 8 free plans).

## Disclosure (shown on the page)

> This benchmark is conducted and funded by LongScribe, a participant in the comparison. Protocol, raw
> results and scoring code are public for independent verification.

## Products (candidate list, NOT yet verified)

The list below came from an LLM brainstorm. Each row must be checked against the vendor's own page before it is
frozen. Anything that cannot be tested on a free plan without payment is reported as `limit`, not dropped.

| # | Product | Kind | To verify before freeze |
| --- | --- | --- | --- |
| 1 | Riverside free transcription tool | Online | Is it a public tool? Account needed? Limits |
| 2 | Buzz | Open source, local | Model, export formats, hardware |
| 3 | MacWhisper Free | Desktop (macOS) | Needs a Mac. If none is available: `not_tested` |
| 4 | whisper.cpp | Open source, local | Model and quantization |
| 5 | Adobe Podcast | Online | Does it transcribe, and export? |
| 6 | Google Pinpoint | Online | Is it still available? Eligibility |
| 7 | ElevenLabs Scribe (free credits) | Online | Credits, export |
| 8 | Microsoft Clipchamp | Online/desktop | Free auto-captions, SRT export |
| 9 | Fireflies.ai | Online | File import and export on Free |
| 10 | VEED | Online | Watermark, export paywall |
| 11 | Whisper Web | In-browser, local | Does the site exist as named? |

Reference points: LongScribe Free (ordinary new Free account, **no admin rights**), TurboScribe Free, Otter Basic.
Buzz, whisper.cpp and MacWhisper may run the same Whisper weights. They are compared as products and
configurations, not as independent models.

## Plan classes

`unlimited_free`, `recurring_free`, `lifetime_allowance`, `free_trial`, `free_preview`, `bundled`.
Local tools get an extra `local_processing` flag. A `free_trial` cannot win "best for regular use".

## Tests

- **A. Accuracy, all products.** Three 2-minute clips (English, Spanish, Polish), new samples with a verified
  licence (see Proposed resolutions: FLEURS). Short files let restrictive plans participate.
- **B. public30 link.** The identical 23.3-minute public30 upload file (MP3, SHA-256 `d982a558f08d801e526ac6e7b79992d525bcb0942cc306e9992c0e7036272d4f`,
  1399.87 s), scored with the public30 scorer unchanged (`scripts/score_public30.py` in this repository: jiwer,
  Whisper English normalizer, bootstrap). The audio file itself is not published (privacy of meeting
  participants, see the public30 README), so Test B cannot be rerun from this repository alone. Test B is
  therefore reported as a reproducibility-limited result.
  Historical public30 results stay in a separate, dated table. Admin-account LongScribe results are never shown
  as the public Free result.
- **C. Real limits.** Boundary probes near each *claimed* limit (e.g. 29:59 and 30:01), plus 60 and 120 min
  real speech where a plan claims to allow it. No looped audio or silence. No bulk account creation to get
  around limits. If a test would need payment, the result is an availability outcome.

## Metrics

Accuracy: WER (global and per language), CER, S/D/I, transcript coverage, completion rate, bootstrap 95% CI
over clips, processing time, real-time factor. Test A uses the language-neutral normalizer `asr-text-v1` (NFKC, casefold, punctuation removal, diacritics
kept) for EN, ES and PL, implemented in `scripts/free_tools_bench.py`. It differs from the Whisper English
normalizer used by public30, so Test A English WER is NOT directly comparable with public30 WER. Other
languages get separate frozen rules that keep diacritics.

Free usability, recorded per product: minutes per month/day/lifetime, file count, max duration, max size,
actual completed duration, full transcript access, copy, TXT/SRT/VTT/DOCX/PDF/JSON export, account, card, ads,
watermark, speakers, timestamps, queue, install, offline, retention, hardware. Limits are three separate
values: vendor claim, highest value actually tested, detected limit. "No published limit; 120 min tested" is
the correct wording, not "verified unlimited".

**VFTM (Verified Free Transcript Minutes):** minutes of recording for which the user received a complete,
copyable or downloadable transcript without payment and without a paid trial, stated with its observation
window (one session, day or month). It is not extrapolated from a single session. This is our own metric,
not an industry standard.

## Use-case scenarios

Student 60 min, journalist 30 min with speakers, podcaster 120 min, YouTuber 15 min SRT, anonymous 5 min no
sign-up, privacy (fully local), regular user 10 × 30 min per month. Outcomes: PASS, PARTIAL, FAIL, NOT_TESTED.
Executed vs inferred from published limits are labeled separately. No single 0–100 score.

## Fairness rules

Public protocol commit before the first run. Frozen product list, configs and metrics. Hashed inputs.
Ordinary free accounts only, no paid API or own keys. Default settings, language set explicitly where possible.
First attempt is the primary result. Retries only by pre-written rules, same for all. No manual transcript
edits. Partial, blocked and unverified results are marked as such. Local tools record version, model,
quantization, CPU/GPU/RAM, OS. Screenshots with personal data removed. Test date, country and vendor
documentation link per product. Public channel for vendor corrections.

Category winners (most accurate, longest, no sign-up, subtitles, privacy, multilingual, regular use,
open source) use criteria frozen before testing. If differences are within the CI, no winner is declared.
If Buzz or Riverside wins a category, that is what gets published.

## Proposed resolutions (ChatGPT review, 2026-11-29; sources NOT yet checked by us, owner approval pending)

1. **Registration:** public commit plus tag `free-transcription-protocol-v1.0.0` in the existing public
   `PawmelMeller/longscribe-benchmarks` repo, before the first run; Zenodo archive of the protocol recommended. A commit is a practical
   registration, not independent review.
2. **Test A corpus:** FLEURS (CC BY 4.0; check the dataset card) instead of Common Voice. `en_us`, `es_419`,
   `pl_pl`, test split, seed 42, about 120 s of whole utterances per language, 1 s gaps, MP3 mono 16 kHz.
   Sample IDs are generated deterministically and pinned in a manifest before registration. FLEURS is read
   speech and may be in model training data; results do not generalize to conversation.
3. **No Mac:** MacWhisper is `not_tested` (documented facts kept, excluded from the WER ranking). Subtitle Edit
   is the pre-declared substitute. Google Pinpoint substitute if access fails: AudioScribe. Substitution rules
   are written before registration. Fireflies and VEED stay as paywall examples.
4. **Local tools:** one Windows machine; record CPU, cores, RAM, GPU/VRAM, OS, app version or commit, model,
   model hash, quantization, backend, threads. Two variants kept in separate columns: Primary (vendor default)
   and Controlled (Whisper Small multilingual, CPU-only).
5. **Accounts:** one dedicated test Google identity, a fresh free account per product, no card, no paid trial,
   no VPN or region change, no extra accounts to reset limits. No-login tools are tested without signing in.
   If the limit is exhausted, wait for renewal or record `blocked_by_limit`.
6. **Authorship:** a named responsible person plus LongScribe as publisher, with a conflict-of-interest line.
   Name and CITATION.cff to be confirmed by the owner.
7. **Evidence field:** every result carries `evidence_type` = `official_documentation` | `observed_in_test` |
   `unverified`.

### Draft rules from the second ChatGPT review (2026-11-29, pending owner approval)

**References and numbers.** Reference = FLEURS `raw_transcription`. Primary WER: NFKC, casefold, punctuation
removal, diacritics kept, whitespace collapsed, no number conversion. Optional second metric, number-normalized
WER, only if a closed dictionary of unambiguous number expressions, its code and unit tests are frozen before
any competitor result is seen. Otherwise only Primary WER is reported and the limitation is stated.

**Test A reporting.** Test A reports descriptive WER without confidence intervals. The utterances are
concatenated into three language-specific audio files (about 130 s each, EN 11, ES 8, PL 13 utterances), one run
per file and product. Utterance-level independent observations are not available across products. Results
describe performance on the selected recordings and are not statistically representative estimates of language
accuracy. Report per-language WER, pooled WER weighted by reference words, S/D/I counts and coverage.
Bootstrap CI stays for Test B only if the public30 clip boundaries can be reproduced.

**Retry policy.** One initial attempt per product and test file. At most one retry, only for technical failures
with no usable result (server error, connection failure, crash, failed upload), after 10 minutes, same file,
account, version and settings. Timeout 60 min for Tests A and B; for Test C the greater of 60 min or twice the
audio duration. No retry while the original job is active or queued. Completed transcripts are never
regenerated, even if poor. Truncation, unsupported language or format, quotas and paywalls are product
limitations, not retry grounds. Quotas are not bypassed with extra accounts, VPNs, paid trials or other
identities; tests blocked by a temporary quota resume after its natural reset per the frozen schedule. All
attempts, errors, retries and consumed quota are recorded. The first eligible completed result is scored;
retry-assisted completion is flagged.

**Substitution policy.** MacWhisper may be replaced by Subtitle Edit only if compatible macOS hardware is
unavailable. Google Pinpoint may be replaced by AudioScribe.io only if an ordinary personal Google account
cannot reach audio transcription without professional verification or special approval, after the standard
retry policy. No substitution because of accuracy, speed, quotas, export limits or payment. Replaced products
stay documented as not tested or access unavailable, with reason and evidence. Substitutes use the same files,
scoring and evidence rules. All substitutions and deviations are disclosed in the report.

**LongScribe Free.** Fresh account on a separate Google address, verified as a normal Free user: no admin
rights, no extra credits, no trial, same limits and models as other Free users, no configuration change based on
competitor results. If the Free plan allows only 3 recordings per month (to be re-read from the live pricing
page on test day), Test A uses all three, and Tests B and C wait for the natural reset or are reported as
`quota_blocked_at_test_date`. Both limits (minutes and recordings) are shown. No manual reset, no admin credits.

**Test order.** A for all products, then B, then C, so limit tests do not use the free pool needed for accuracy.
Local tools first (whisper.cpp, Buzz, Subtitle Edit if substituting, Whisper Web), then Riverside, Pinpoint or
AudioScribe, Adobe Podcast, Clipchamp, ElevenLabs, Fireflies, VEED, Otter, TurboScribe, LongScribe last.

**Stop conditions.** STOP_PROTOCOL_NOT_APPROVED, STOP_PUBLIC_REGISTRATION_REQUIRED,
STOP_ACCOUNT_CREATION_NOT_APPROVED, STOP_LICENSE_UNVERIFIED, STOP_PAYMENT_REQUIRED (record, move on),
STOP_PROTOCOL_DEVIATION.

**Freeze checklist (15).** 1 approve product list [owner]; 2 archive vendor limit/export docs; 3 pin FLEURS
revision and verify licence; 4 freeze utterance selection; 5 generate audio, references, manifest, SHA-256;
6 freeze test schedule incl. quota renewals; 7 freeze normalization, WER, CER, coverage, VFTM; 8 freeze retry,
timeout, error and substitution rules; 9 record hardware, models, OS, browser; 10 prepare CSV/JSON schema and
evidence archive; 11 test scorers on synthetic data; 12 approve authorship, conflict of interest, data
publication [owner]; 13 approval to create test accounts [owner]; 14 final review and approval of PROTOCOL.md
[owner]; 15 publish protocol, manifest, commit and tag before the first transcription, optional Zenodo [owner].

### Pins and environment (2026-11-29)

- FLEURS: `google/fleurs` on Hugging Face, revision `70bb2e84b976b7e960aa89f1c648e09c59f894dd` (last modified
  2026-05-15 per the Hugging Face API), licence `cc-by-4.0` per the dataset metadata. Files were fetched from
  `main` minutes before the revision was read, so the pin is the revision that `main` pointed to at that time.
- Local tools machine: AMD Ryzen 3 5300U (4 cores / 8 threads), 15.3 GB RAM, integrated AMD Radeon (512 MB
  reported), Windows 11 Pro Education. No discrete GPU: the Controlled variant (Whisper Small, CPU-only) is
  feasible, larger models may be slow. Software versions are recorded at run time.

### Verification log (2026-11-29, web search, secondary sources unless stated)

- Google FAQ rich results: several trade outlets report the display ended 2026-05-07. FAQPage markup is still
  read for understanding. Google's own page was not opened by us. Status: `unverified_primary`.
- Riverside: its own page is reported to say unlimited free transcription without sign-up (MP3, WAV, MP4, MOV;
  TXT and SRT download). An older press article says 3 per month and 30 min per file. Current limit needs a test.
- Riverside (2026-11-29, opened riverside.com/transcription): page text says "You can transcribe unlimited audio
  or video files without signing up". Per-file length limit is not stated; needs a test. Status: official claim.
- Whisper Web (2026-11-29, opened whisperweb.dev/pl/terms): terms say free transcription supports files up to
  200 MB and 30 minutes. Confirmed official claim. The 23.3 min public30 file fits.
- ChatGPT's second round (unchecked by us unless listed above): Pinpoint personal Google accounts eligible,
  audio up to 2 h, help pages support.google.com/pinpoint/answer/17007004 and /11991982. AudioScribe substitute:
  5 min without account, 25 min and 3 files/day on a free account, 100 MB without account
  (audioscribe.io/help/transcribe-a-file-free). Google FAQ changelog entry at developers.google.com/search/updates.
- (superseded) Whisper Web: earlier search found no official statement of limits.
- Google Pinpoint: availability by country not found. A March 2026 review says it is free for verified
  journalists, so eligibility for a normal account is doubtful. Likely falls to the AudioScribe substitute.

Vendor claims from the review still to confirm on the vendor pages: Riverside no-sign-up unlimited tool,
Whisper Web limits (30 min, 200 MB claimed), Adobe Podcast Free export formats, Pinpoint availability for a new
Polish account, ElevenLabs free export formats. Google FAQ rich result deprecation (claimed 2026-05-07) to be
checked on Search Central.
