# Deviations from protocol v1.0.0

Each entry: date, affected runs, what changed, effect on metrics. The registered protocol is not edited afterwards.

## Notes recorded before registration (not deviations)

- **N-001 (2026-11-30) Qualification pilot ran before registration** on three public third-party videos
  (`pilot/`), as planned in PROTOCOL §6. No controlled dataset video was submitted to any product before
  registration.
- **N-002 (2026-11-30) Upload channel pending.** The signed-in Google account has one personal YouTube channel
  unrelated to LongScribe. Following the methodology review, the videos go to a dedicated "LongScribe Benchmarks"
  channel; creating that channel waits for the owner. Ranked runs cannot start before upload.
- **N-003 (2026-11-30) Sign-in popups.** The test browser blocks Google sign-in popups opened by automation, so
  products that need "Sign in with Google" wait for the owner to complete the sign-in click once per product.
- **N-004 (2026-11-30) Dataset redesigned before registration.** A first build used AMI meeting excerpts for 8 of 18
  videos. Before registration it was replaced by LibriSpeech and FLEURS only, because uploading meeting audio
  would publicly distribute identifiable participants' voices (privacy and personality rights outside CC BY; same
  decision as public30). Decided with the external methodology reviewer. A functional-only real-world set of three
  US government videos was added (PROTOCOL §4.2). No product had seen any dataset video.
- **N-005 (2026-11-30) Pilot video Q3 is music only.** Found during the pilot with a local whisper.cpp check; Q3
  rows cannot show whether a tool transcribes speech (`pilot/README.md`).
- **N-006 (2026-11-30) Manifest hash correction, registration tag v1.0.1.** The first registration
  (`youtube-transcription-protocol-v1.0.0`, commit 0c413c2) listed `reference_sha256` and `srt_sha256` of files that
  Windows had written with CRLF line endings, while git publishes them with LF, so the published files did not match
  their hashes. The builder now writes LF explicitly; the 40 hashes were recomputed on the LF bytes (text content
  unchanged; audio, PCM and MP4 hashes unchanged) and re-registered as `youtube-transcription-protocol-v1.0.1`
  before any ranked run. The v1.0.0 tag is kept as published.
