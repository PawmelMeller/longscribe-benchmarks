# Deviations from protocol v1.0.0

Each entry: date, affected runs, what changed, effect on metrics. The registered protocol is not edited afterwards.

## Notes recorded before registration (not deviations)

- **N-001 (2026-11-30) Qualification pilot ran before registration** on three public third-party videos
  (`pilot/`), as planned in PROTOCOL §6. No controlled dataset video was submitted to any product before
  registration.
- **N-002 (2026-11-30) Upload channel pending.** The signed-in Google account has one personal YouTube channel
  unrelated to LongScribe. Following the methodology review, the videos go to a dedicated "LongScribe Benchmarks"
  channel; creating that channel waits for the owner. Ranked runs cannot start before upload.
  Update 2026-11-30: the owner approved it and the brand channel "LongScribe Benchmarks" (@LongScribeBenchmarks)
  was created. Videos are not uploaded yet.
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
- **N-007 (2026-11-30) Partial upload.** 10 of 20 videos were uploaded unlisted on 2026-11-30 (`upload_log.csv`).
  YouTube then reported the daily upload limit for unverified channels. The remaining 10 wait for the owner's
  one-time phone verification or the 24-hour reset. The 30/60/120-minute videos (c05–c07) need a verified channel
  anyway, because unverified channels cannot upload videos longer than 15 minutes. Caption actions per
  `upload_plan.csv` are not done yet. No ranked run has started.
  Update 2026-11-30: the owner verified the channel by phone. That turned on uploads longer than 15 minutes, but
  the daily upload limit stayed in place, so uploads resume after the reset. Caption setup is done for the 10
  uploaded videos: video language set, YouTube's automatic track removed on p01, p02, c01–c04 and c08–c10, and kept
  on b01. yt-dlp confirmed each state (`caption_checks/setup_2026-11-30.jsonl`).
- **N-008 (2026-11-30) Ranked runs started in stages, then automatic captions regenerated.** Ranked runs began
  on 2026-11-30 on the uploaded videos, in the §7 priority order, before the remaining videos were uploaded. §7
  already allows testing to pause and resume in the same order, and the external reviewer agreed. During the runs
  YouTube regenerated automatic captions on c03 and c01 after they had been deleted. Two runs are therefore
  `ambiguous_caption_status` (`youtube-native/ytb26-c03`, `downsub/ytb26-c01`). Runs on `none` videos are paused
  under `PROTOCOL_AMENDMENT_1.1.0.md` (3-hour stability window, one repeat of ambiguous runs, exclusion rule).
  Completed so far: YouTube native, YouTubeTranscript.com and DownSub on p01, p02, c01–c04 and c08–c10. All 27
  returned "no captions". The time of each batched caption-extractor run is marked as not comparable.
- **N-009 (2026-11-30) Amendment v1.2.0 replaces the 3-hour window.** An automatic track also came back on c02
  at 10:04 UTC (deleted at 10:06). With the reviewer, the silence window was replaced by checks before, every 5
  minutes during, and after each run. Test C is renamed "Transcription when YouTube captions are unavailable";
  it does not claim that a product ran its own speech recognition (`PROTOCOL_AMENDMENT_1.2.0.md`). Tracks that
  came back and were deleted: c03 (seen 09:34), c01 (09:45), c02 (10:04).
