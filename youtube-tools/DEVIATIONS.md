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
- **N-010 (2026-11-30) Run notes from the first ranked day.**
  - **Notta (Free):** each transcript shows only about the first 3 minutes. The rest is blurred placeholder text,
    and the full video length is still charged to the monthly quota. All Notta runs are `partial`. p01 and p02
    were first logged as `completed` and corrected the same day; the note is kept in their run.json.
  - **Language field:** for c08, c09 and c10 the tester set the language in Notta's required language field
    (Spanish, Polish, German). For English videos the preset English was kept.
  - **NoteGPT:** asks for sign-in on no-caption videos. Signed in with the owner's Google account (redirect
    OAuth, basic scopes), then "Upgrade your plan to process YouTube videos without subtitles" (`paywall`).
  - **Recall:** transcribed p01 and p02 without an account, then reported the weekly free limit. Its Google
    sign-up opens a popup that the test browser blocks, so c01 waits for the owner's click.
  - **GetYouTubeTranscript:** p01 showed "no captions" and offered AI transcription after sign-in. The sign-in
    is a popup, so the run waits for the owner.
  - **Repeats:** the two ambiguous runs were repeated once (`-repeat1`); both returned "no captions".
- **N-011 (2026-11-30) LongScribe Free test account.**
  - The owner created a new Free account with an e-mail and password at 15:54 UTC in the test browser, through
    the normal sign-up form. Google sign-in failed in the test browser's popup (HTTP 400 from Google). The
    address is on a temporary-mailbox domain and was never used in LongScribe before.
  - LongScribe's automatic abuse check flagged the account at sign-up (`purchased_minutes = -1000`, the soft
    "ip"/"denylist" signal). The owner's IP had earlier been used by two of the owner's own accounts: a former
    Premium account that is over the Free cap this month, and a blocked work account.
  - The owner cleared the flag with the admin endpoint (`POST /api/admin/users/flag`, `flagged: false`). That
    sets `purchased_minutes` to 0, the value every clean Free sign-up gets. Read-only check afterwards:
    plan `free`, 0 jobs, 0 minutes used, budget 1000 minutes.
  - No other change: no code or `.env` edits, no quota changes, no admin account in the ranking. A first-time
    user on an IP with no history would get this state directly.
  - Two accounts were not used: the former Premium account (used 25 jobs and 1,740 minutes in November on
    Premium) and a work account with a hard block. Neither is an ordinary Free account.
- **N-012 (2026-11-30) LongScribe is tested on its default source only; no forced-Whisper extra.**
  - LongScribe offers three transcript sources: "Auto - existing captions" (the default), "Existing captions"
    (captions only) and "AI - download audio and transcribe" (always speech recognition). On YouTube, Auto
    uses the video's captions when there are any. When there are none it downloads the audio and runs speech
    recognition (`captions_preferred` in the app code).
  - Runs use the default Auto source, like every other product (protocol section 7, step 3). Each run records
    which path LongScribe took.
  - No extra forced-AI run is made on captioned videos. Reasons: competitors were tested on defaults only; the
    3 Free jobs are already allotted to p01, p02 and c01; and another account or a later month would break
    the protocol.
  - Test C already measures LongScribe's own speech recognition, because Auto falls back to it when captions
    are missing. Decided with an outside reviewer (ChatGPT) because the tester has a conflict of interest.
- **N-013 (2026-11-30, 16:45 UTC) Review decisions after day 1.** Decided with the outside reviewer (ChatGPT).
  - **c01:** if the watch page or yt-dlp still lists caption tracks, c01 counts as a video with captions,
    whatever Studio shows. No further `none` runs on c01 until a check shows 0. Earlier valid c01 runs are
    kept, but the main WER comparison uses only the videos where every compared product has a valid run. If
    the tracks never clear, c01 leaves the no-caption category, and the reason is published.
  - **Product status:** Glasp is `blocked_environment` (a browser extension that the test browser cannot
    install). TurboScribe is `pending_quota_reset` (the owner's account says all free transcriptions are
    used). Buzz is an optional local reference outside the ranking (whisper.cpp already covers local Whisper).
  - **LongScribe:** may run the pilot videos p01 and p02 now, because every other product that can run on them
    already has. Free quotas are calendar months in UTC, so these two jobs use the November allowance. Runs from
    1 December use a new allowance of 3 jobs. Any user signing up on 30 November would get the same; it is
    disclosed here because it gives LongScribe more free jobs in this test than a single month would.
- **N-014 (2026-11-30, evening) YouTubeTranscript.dev, paid-credit ASR confirmation and partial coverage.**
  Decided with the outside reviewer (ChatGPT).
  - The product was tested in the owner's real Chrome, because the test browser failed a Cloudflare check.
    The owner's Google account was already signed in (Free plan, 10 credits a month, renewed on the 1st).
  - Its default source "Auto Fallback" first looks for captions. When there are none, it shows "No captions
    detected" with a "Proceed (N credits)" button for audio transcription. Clicking it counts as part of the
    default workflow, not a settings change, because the credits come with the free plan and no payment or
    trial is involved. The same reading applies to every product with such a step.
  - Cost observed: 2 credits for a 4-minute video and 6 for an 11-minute one. After p01, p02 and c02 the
    credits were used up, so at most one more c-video fits in December.
  - Timing for these runs is marked not comparable (confirmation step and page freezes).
  - Reporting: p01 and p02 are reported as pilot results. WER is reported only on the ranking videos it
    completed, and the other products are compared on that same subset. YouTubeTranscript.dev is left out
    of the overall accuracy ranking because of low coverage. Videos it never reached are recorded as
    `not_tested_due_to_quota`; `quota_exceeded` is used only when the limit is actually hit. The benchmark is
    not extended into January for it.
  - Free-plan limits are reported as findings. No credits are bought and no quota is reset to get full coverage.
- **N-015 (2026-11-30, evening) Validation set selected and frozen (amendment v1.2.0, item 6).** Decided with the
  outside reviewer (ChatGPT): keep the §7 order, so r01-r03 run only after the a- and b-videos; tonight only select
  and document the validation set; runs follow tomorrow under the protocol.
  - Criteria: public, not from the LongScribe channel, published at least 30 days ago, no manual or automatic
    caption track, 5-30 minutes, at least 3 English and 2 other-language videos, varied topics, speakers and
    acoustics, chosen without looking at any product's results.
  - Method: `scripts/validation_scan.py` ran 34 YouTube searches (8 languages) in two passes and checked 233
    results of 5-30 minutes with yt-dlp (`caption_checks/validation_scan_2026-11-30.jsonl`). 20 had no track.
    A one-minute audio sample of the candidates was run through whisper.cpp only to confirm there is speech;
    music-only or wrong-language videos were dropped. The sample text is not published.
  - Frozen list in `validation_set.csv`: 5 main videos (3 English, Basque, Spanish) and 2 reserves (English,
    Polish). The caption check at selection is in `caption_checks/validation_selection_2026-11-30.jsonl`;
    all 7 showed no track.
  - Caption history before 30 November cannot be confirmed, so every video is marked `caption_history_unknown`.
    No caption history does not prove a video never had captions.
  - Use: functional validation only (completion, coverage, errors, exports). No WER, not in the accuracy
    ranking, no transcript text published.
  - **Validation stage order and sampling (fixed before any validation run).** Accepted by the outside reviewer.
    v01-v05 are appended after r03 as the last stage of the §7 order. Products that offer a no-caption path run
    all five, as far as their free quota allows. Caption-only extractors (YouTube native, YouTubeTranscript.com,
    DownSub, Kome, Tactiq) are negative controls and run v01 and v04 only (the first English and the first
    non-English video). No product is skipped because it failed on the controlled videos. Reserves v06/v07
    replace a main video only if it becomes ineligible (for example a caption track appears or it is removed),
    never because of a product's result. Caption state is checked before, during and after each run.
    Results are reported separately as full, partial, no captions, paywall, quota or processing failure, with
    no accuracy claim. The page says only that no captions were available during testing.
- **N-016 (2026-12-01) Uploads b02-b04 and a01-a04.** Uploaded unlisted in the owner's Chrome to the benchmark
  channel; the YouTube daily limit had reset. b02-b04 keep YouTube's automatic track (verified manual=[], auto
  present). a01-a04 have the reference SRT uploaded and published in the video language, and the automatic track
  removed in Studio (verified manual=[lang]; yt-dlp lists one automatic entry in the same language, as it does for
  any video with only an uploaded track). The video language was set to Polish (a03) and Spanish (a04); b03 (es)
  and b04 (de) kept the channel default English, and YouTube still generated Spanish and German automatic tracks.
  The descriptions of b03 and b04 first named LibriSpeech by mistake; they were corrected to FLEURS the same
  morning, before any product run used the description (caption extractors read captions only).
  c05-c07 stay pending: over 15 minutes and too large for the automated upload (owner action).
- **N-017 (2026-12-01) Long uploads c05-c07.**
  - c05 (30 min) and c06 (60 min) were uploaded unlisted after the owner picked the files in the upload dialog.
    The tester lost control of that browser tab during c06, and c06 ended up uploaded twice; b5wkZrRyk7M is
    the c06 used in the study, the duplicate nmA0IPVeK70 stays a private draft (not used, owner may delete).
  - c07 (120 min, 87 MB) was sent by the tester without the owner: the file was split into 9 MB parts, the parts
    were loaded into the Studio page one at a time (tool limit 10 MB per file), joined in the page into one
    file whose SHA-256 matched the original (3279b55b...), and handed to the Studio upload input. Studio then
    refused it: "Osiągnięto dzienny limit przesyłania" (daily upload limit; the duplicate c06 used a slot).
    c07 is pending until the limit resets; the same method will be used.
  - c05 had an automatic track right after processing; it was removed (caption_checks/window_restarts.md).
- **N-018 (2026-12-01, afternoon) Quota and setting notes for the b/a runs and TurboScribe.**
  - TurboScribe: the 30 Nov block is gone. On 1 Dec the owner's Free account (Google sign-in) showed 0 of 3 daily
    transcriptions, so it moved from `pending_quota_reset` to running. c01, c02, c03 ran in §7 order
    (c01 was rechecked first: 0 manual and 0 automatic tracks). Defaults kept (Whale mode, English preset).
    The free TXT export adds a vendor notice line at the start and end; the hypothesis drops only those two
    lines. The daily limit sets the pace: about 3 videos per day.
  - Notta: the Free account had 110 of 120 monthly minutes used (reset 28 Dec 2026). b01 was submitted and rejected
    ("transcription time limit exceeded"); b02-a04 are `not_tested_due_to_quota` because each one is longer than
    the 10 minutes left.
  - Transkriptor: the language field remembers the last choice, so it was set per video to the spoken language
    (English (United States), German (Germany), Polish (Poland), Spanish (Spain) for the es_419 FLEURS clips).
    Each run shows about the first 5.5 minutes; the trial counter went from 90 to 48.
  - Riverside: all 8 b/a videos ended on "Oops! We had an error getting the transcript" (same as the c-videos on
    30 Nov), this time with the URL typed with real key presses.
  - c05/c06 round (1 Dec, 16:04-16:36 UTC): c06 got an automatic track between two checks (yt-dlp 16:04:37);
    it was removed at 16:08 before any c06 run (caption_checks/window_restarts.md). Recall shows only part of
    the long videos in its Reader, with no notice: c05 ends at 18:07 of 30:01, c06 at 16:47 of 60:03, while the
    card says 'Read time 17/35 minutes'. Both are recorded as `partial`. TurboScribe and TubeTranscript.io have
    daily limits already used today, so their c05/c06 runs move to 2 Dec; YouTubeTranscript.dev has 4 credits
    left (`not_tested_due_to_quota`).
- **N-019 (2026-12-01, evening) Real-world set r01-r03: evidence and modes.** Decided with the outside reviewer
  (ChatGPT, 18:03 UTC).
  - Evidence: where the product runs only in the owner's signed-in Chrome (NoteGPT, Recall, GetYouTubeTranscript
    signed in, YouTubeTranscript.dev), the transcript text of r01-r03 is not stored. The run records hold the
    outcome, last timestamp against duration, character and word counts and the SHA-256 of the copied text
    (or the product's own word and segment counts). Timestamp coverage alone does not prove the text is
    complete. Where the built-in browser works (DownSub, Tactiq, YouTube native, Maestra, Transkriptor) the
    exports are stored as before. No r01-r03 text is published.
  - Track choice: DownSub lists several tracks for r01; the first human track ('English - CC1') was saved.
  - Maestra r02: the first attempt reset with no transcript; the one allowed retry returned YouTube's Arabic
    auto-translated track over the full duration. Recorded as failed (`failure_reason=wrong_language`).
  - GetYouTubeTranscript: signed out, r01 hit the daily signed-out limit (`quota_exceeded`); r02 and r03 ran with
    the owner's signed-in free account (`mode=signed_in_free`). The two modes are reported separately.
  - YouTubeTranscript.dev: with all monthly credits used, captioned videos still open (source manual/auto)
    with no credit charge; r01-r03 completed this way.
  - Recall shows about 1,560-1,660 words in its Reader on each captioned r-video (r01 to 10:47, r02 to 07:56,
    r03 to 31:31), with no notice, while the card's read time matches the full video. Recorded as `partial`.
  - Transkriptor r03: the free window (~5.5 min) falls in the silence before the hearing, so the readable part is
    'No audio detected' (`partial`).
  - TurboScribe and TubeTranscript.io (daily limits used today) and whisper.cpp (needs a local copy of the
    public videos) have no r-runs yet.
- **N-020 (2026-12-01, 18:26-18:40 UTC) Validation stage started.** The five caption-only extractors ran the
  negative controls v01 and v04 (all: no captions message, or Tactiq's empty result page). Maestra (captions only,
  no audio path) ran v01-v05: all reset with 'Failed to fetch transcript' in the console and no message to the
  user. Transkriptor ran v01 and v02 (partial, ~5.5 min readable); on v03 it showed 'You've hit the minute limit'
  (trial counter 0), so v04/v05 are `not_tested_due_to_quota`. `run_log.py` now also looks up validation ids.
  Remaining validation runs (Recall, NoteGPT, TubeTranscript.io, TurboScribe, GetYouTubeTranscript AI path,
  LongScribe) continue on 2 Dec.
- **N-021 (2026-12-01, 19:33-20:05 UTC) Validation v01-v05, second batch.** Riverside (error page on all five),
  Kapwing (paywall on pasted links), GetYouTubeTranscript signed in ('no captions' and an AI offer of 60-87 credits
  that the account cannot pay) and NoteGPT (paywall) ran v01-v05. Recall transcribed the audio of all five
  (cards ready in 80-120 s) but its Reader stops with no notice at 12:35-22:52 of videos that are 19-28 min long
  (`partial`); on v05 (Spanish) the visible text is English. YouTubeTranscript.dev has 1 credit left, so v01-v05 are
  `not_tested_due_to_quota`; Happy Scribe, Notta, BibiGPT, VEED, Descript, Sonix and ScreenApp repeat the block
  recorded on the other videos. Text of the validation videos is measured in the page (length, words, SHA-256)
  and not stored or published (as N-019). Pending for 2 Dec: TurboScribe and TubeTranscript.io on v01-v05 and on
  c04-c06 and r01-r03, then LongScribe last.
- **N-022 (2026-12-01, 20:45 UTC) LongScribe runs tonight instead of strictly last.** Decided with the outside
  reviewer (ChatGPT, 20:3x UTC); the owner asked why it was waiting.
  - Reason: the point of running LongScribe last was to prevent bias, not a chronological rule. The competitor
    runs still open (TurboScribe and TubeTranscript.io on c04-c06, r01-r03, v01-v05, after their daily limits
    reset; whisper.cpp reference on v01-v05, running locally) do not depend on any LongScribe result.
  - Queue frozen before the first LongScribe job: the remaining products and videos are exactly those listed above;
    nothing is added, dropped or reordered because of what LongScribe returns.
  - Safeguards: 3 Free jobs on c01, c02, c03 in that order (all three had manual=[] and auto=[] at 20:43 UTC),
    default settings and default Auto source on the owner's ordinary Free account (never the admin account);
    caption state recorded before, during and after each run (caption monitor running); no quota reset, special
    setting or extra attempt; LongScribe outputs are not opened, read or scored until every competitor run is
    finished. The run records hold only the outcome, timings and the source the app reports.
  - c07 stays pending for the natural reset of the YouTube upload limit (retried 20:23 UTC, still blocked); the
    limit is not circumvented.
  - **Result (N-022):** LongScribe ran c01 (20:47:14 UTC), c02 (20:50:17) and c03 (20:52:14) on the owner's ordinary
    Free account with default settings. All three jobs completed in about 30 s with `source=whisper` (no caption
    track on any of the videos), using the 3 December jobs. SRT files were downloaded through the app's own endpoint
    and saved unread.
  - **Incident:** during the first job a status poll of mine used a text pattern that matched the on-page transcript,
    so the c01 text was printed into my working log once. I did not score, compare or use it, and no competitor run
    or setting changed because of it. The other two jobs were polled through the job API only (status fields).
    c02's first click at 20:49:29 missed the form (nothing submitted); its submit time was moved to the real click.
    Scoring of the three LongScribe runs stays blocked until every competitor run is finished.
- **N-023 (2026-12-01, night) whisper.cpp on the validation videos.** With the owner's go-ahead, the audio of the
  public videos v01-v05 was downloaded with yt-dlp (best audio) into a separate folder and run through the same
  local whisper.cpp setup (ggml-small, auto language). The audio was deleted after each run; only the SRT stays
  in the local data folder. Run times (11-22 min each) include the download. Functional only: no WER and no
  text published.

- **N-024 (2026-12-02, work in progress)** c05 auto captions regenerated and were removed; see caption_checks/window_restarts.md. c07 upload accepted by YouTube after the daily limit cleared; Studio reported upload complete and SD processing pending. Unlisted visibility selected and saved; wait for processing and independently verify visibility and caption state before product runs. A c05 TubeTranscript run record was opened but no URL was submitted: Cloudflare requested a human check. Refresh the pre-run caption check and submit timestamp before the first actual submission. whisper.cpp r01 is processing locally; downloaded audio and WAV are retained rather than deleted. No results were scored.
  - Follow-up: c07 SD processing completed and Studio confirmed unlisted visibility; caption check 15:49:43 UTC found no tracks. The original MP4 was uploaded directly through the browser file chooser. TubeTranscript c05 and c06 both returned a free-plan 30-minute AI length limit and a Pro upsell (31 and 61 minutes respectively); both recorded as paywall, with non-comparable timing.
  - Later: TubeTranscript c05, c06 and c07 were actually submitted after fresh caption checks; c07 reported 121 minutes against the 30-minute Free limit. The earlier c05 preparation had not submitted a URL. b01-b04 and a01-a04 returned SRT exports on the signed-in Free account; elapsed times are marked non-comparable. TurboScribe in this browser requires sign-in; the existing Chrome session does not display the benchmark c01-c03 jobs, so it was not used for further runs.
  - TurboScribe c04 record was opened after a clean caption check, but no URL was submitted: the signed-in in-app browser did not open the Transkrybuj pliki dialog after multiple clicks and a reload. Refresh the pre-run caption check and submit timestamp immediately before the actual submission.
  - Subsequent follow-up: TurboScribe c04, c08 and c09 completed on the owner's existing Free account; the 3/3 rolling quota is now exhausted. The prior c04 dialog issue was resolved before submission. Further videos remain pending until quota renewal.
  - TubeTranscript.io states that Free transcripts of public videos can appear in its public transcript library. The pending public r01-r03 and v01-v05 were not submitted, in keeping with the owner's no-publication instruction; this is a privacy constraint, not a measured product failure. The completed b/a/c test videos are unlisted.
  - c07: Recall displayed only a partial Reader result through 10:47 while a loading indicator remained; captured text is checksum-verified and marked partial. GetYouTubeTranscript offered AI for 363 credits while the account had 0; no paid trial or upgrade was started. Other c07 results are recorded per product; pre-existing quota/access blockers were marked not tested rather than presented as attempts.
  - whisper.cpp r01 completed locally; r02, r03 and c07 are being processed from locally held audio/video under the existing download authorization. Keep public-video transcript files local. LongScribe outputs remain unread and scoring is still blocked.
  - At 17:53 UTC the caption monitor first observed automatic captions on c07. whisper.cpp c07 consumes the local MP4, so captions could not affect its transcription; nevertheless its log truthfully records caption_state_stable=false. Its supervising shell did not close the run after the output was written; the run was closed later using the SRT file's completion timestamp and a delayed after-check. r03 remains in progress.
  - YouTube Studio subsequently showed a copyright claim for audio “Introduction” by Michele Fry on c07. Studio says the video remains viewable under its current visibility setting and this is not a channel copyright strike; the video remains unlisted. No dispute or editing action was taken.
  - Correction: c07 local whisper input WAV measured 7207.055 seconds while the MP4 is 7236 seconds. The first run was mistakenly closed as completed before verifying the input duration; it is now marked partial with the missing tail documented. A single protocol-permitted technical retry will use a freshly decoded, duration-checked input.
  - Correction to the preceding duration observation: ffprobe shows that the source MP4 audio stream itself lasts 7207.055312 seconds, matching the decoded WAV (7207.055313 seconds); only the video stream lasts 7236 seconds. The input was complete. The run is restored to completed, and no retry is needed or submitted.
  - whisper.cpp r01-r03 and c07 are now complete. r03 output completed after its supervising shell exited; its record was closed from the completed SRT modification time with a delayed caption after-check. Full public-video texts remain local; run records retain byte counts and SHA-256 evidence per N-019.
  - After the last open run closed, the caption monitor was stopped; restart it before the next batch and take fresh before/after checks. The rolling TurboScribe quota is next expected to free places around 16:14-16:20 UTC on 3 December, subject to the actual product UI.

- **N-025 (2026-12-02, study cutoff before unblinding).** The owner requested a report now rather than waiting approximately a week for TurboScribe's rolling quota. Before inspecting any LongScribe output, the competitor queue was closed without additional submissions; the exact 20 TurboScribe and eight TubeTranscript public-video cells and their distinct reasons are frozen in `study_cutoff_2026-12-02.csv`. A `quota_exceeded` result means an observed refusal only; unattempted cells are not failures, zero-accuracy scores, or proof of absent capability. TubeTranscript public r/v cells were skipped because the service states that free transcripts of public videos may enter its public library, conflicting with the owner's no-publication direction. In the existing methodology chat, the reviewer advised closing the queue before unblinding, comparing WER only on identical eligible videos, reporting coverage/completion and reference-word counts, not declaring an overall winner from c01–c03, and disclosing the organizer's conflict, early cutoff, owner-performed admin IP-flag clearance (N-011) and all deviations. The prespecified >=6/7 accuracy eligibility rule remains unchanged. This record and the cutoff list were committed before inspecting LongScribe outputs. The report remains local and unpublished.

- **N-026 (2026-12-02, supplementary Premium question).** After the cutoff was committed and scoring started, the owner briefly asked whether an existing Premium account could be tested, then decided to use only the already measured Free account. The existing Chrome homepage was inspected and automatically displayed its logged-in administrator dashboard; no job, settings change or action was performed there and no administrator account was used to generate benchmark results. No Premium test was run and no additional account or payment was used. The existing methodology chat advised that any future Premium test be separately preregistered and excluded from Free rankings; this was not needed for the closed study.

- **N-027 (2026-12-02, publication).** The owner explicitly chose to publish despite outstanding visual issues and the inability to inspect the local HTML in the computer-use browser. A minimal publication branch based on current main was merged as PR #1652 and deployed as main commit `141dc5f6`; the original research branch/PR remains separate. Only the report, aggregate comparison JSON and study-cutoff CSV were shipped, not full public-video transcripts. Conflict-of-interest and early-cutoff disclosures remain on the page. Local tests: 736 passed, 2 skipped; the initial run exposed a pre-existing mocked-process fixture issue, which was corrected and independently exercised. The production server returned HTTP 200 and the response hashes matched the deployed Git files for the report and both data files; the sitemap includes the report and health was OK. A separate local Python request received Cloudflare HTTP 403 even for healthz, so external access from this environment was not established. The page was not visually verified.

## Results release 1.0.0 (2026-12-03, written after the study cutoff of 2026-12-02)

- **N-028 Matrix rebuilt from run records.** `results-v1.0.0/run_matrix.csv` is generated from the 598 run
  records, with product family (`caption_extractor`, `url_asr_or_hybrid`, `hybrid_caption_then_asr`,
  `local_or_file_asr`) and an audio-provenance class (`audio_no_caption_track`, `ambiguous_source`,
  `captions_available`, `source_unknown`, `functional_only_no_reference`). Seven records are `ambiguous_source`
  (caption state changed during the run); they stay in the matrix and are excluded from WER comparisons.
- **N-029 Re-scoring and intervals.** Every run with stored text was re-scored with N0 (historical), N1, N2 and N3.
  N0 reproduces every published aggregate. Intervals use speaker-linked video clusters computed within each
  comparison set; no interval is interpreted below 5 clusters (clarification C-2, disclosed as post-hoc in
  `../extensions-2026-12/PROTOCOL_EXTENSIONS_2026-12.md`). Consequence: no statement is made about c01-c03 (3
  clusters), where LongScribe Free, TurboScribe, Recall and whisper.cpp were all tested.
- **N-030 Permutation robustness check (2026-12-03, post-hoc, clarification C-3).** A review found the percentile
  cluster bootstrap too narrow with few units. Every paired comparison was re-checked with an exact paired
  sign-flip permutation test, Bonferroni within the set (`results-v1.0.0/permutation_check.json`). On the six
  videos c01-c04, c08, c09 the smallest attainable two-sided p-value is 2/2^6 = 0.031, above the Bonferroni level
  0.05/3 = 0.017, so no pair can pass: the rule-1.6 labels "TurboScribe lower than Recall" and "TurboScribe lower
  than whisper.cpp" are kept in the data but are not robust, and the report no longer states an order among
  these tools. A non-distinguishable difference is not evidence that tools are equivalent.
