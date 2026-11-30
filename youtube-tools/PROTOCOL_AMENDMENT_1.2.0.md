# Protocol amendment v1.2.0 (2026-11-30, 10:15 UTC)

Replaces changes 1 and 2 of amendment v1.1.0. Written during the study after ranked runs had started; **not** part
of the original pre-registration. Decided with the external methodology reviewer.

## Why

Within 20 minutes of the v1.1.0 stability window starting, YouTube regenerated an automatic track on a third video
(c02, 10:04 UTC). Studio describes automatic captions as available on the video regardless of what the uploader
does. A silence window therefore does not prevent regeneration, and it could leave no video eligible.

## Changes

1. **No silence window.** A run on a `none` video may start at any time.
2. **Checks during the run.** Caption state is checked right before submission, at least every 5 minutes while
   the product processes (`scripts/caption_monitor.py --interval 5`, all `none` videos, logged to
   `caption_checks/monitor_<date>.jsonl`), and right after the result. `run_log.py finish` attaches every monitor
   check for that video between submission and completion.
3. **Ambiguous runs.** If any check before, during or after the run shows a caption track, the run is
   `ambiguous_caption_status` and is excluded from Test C. It may be repeated once (v1.1.0 change 3 still applies:
   same rule for every product, both runs published, the repeat flagged `repeat_of_ambiguous`).
4. **Caption history.** Each video's record of tracks that appeared and were deleted is published
   (`caption_checks/`). If a video ever had a track, a product may have cached it, and the page says so.
5. **What Test C claims.** It is renamed **"Transcription when YouTube captions are unavailable"**. It shows
   whether the user gets a transcript when YouTube exposes no caption track at the time of the run. It does
   **not** prove that a product ran its own speech recognition. The page does not claim that without further
   evidence.
6. **Validation set (planned).** Public videos that have never had captions, with a documented history, will be
   looked for and used as a separate functional validation set. They are not part of the WER ranking.
7. **Order.** Runs resume in the §7 priority order.

Changes 4 and 5 of v1.1.0 (exclusion rule and interpretation) still apply.
