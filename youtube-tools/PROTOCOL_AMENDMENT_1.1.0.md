# Protocol amendment v1.1.0 (2026-11-30)

Amends `PROTOCOL.md` v1.0.1 (registered as `youtube-transcription-protocol-v1.0.1`). The registered protocol is
not edited. This amendment was written after ranked runs had started, because of an observation made during them.
It is **not** part of the original pre-registration.

## Why

YouTube regenerated automatic captions on `none` videos after the owner's account had deleted them in YouTube
Studio. The tracks were deleted around 09:20 UTC and yt-dlp confirmed `auto=[]` for all of them. An English
automatic track (`en-orig`) then came back on c03 (seen 09:34 UTC) and on c01 (seen 09:45 UTC). The c01 track
could be downloaded. Studio has no setting that turns automatic captions off; it only offers deleting a track.

## Changes

1. **Stability window before Test C.** A `none` video is eligible for runs only after a 3-hour window in which
   every check, every 15 minutes, shows `manual=[]` and `auto=[]` (`scripts/caption_monitor.py`, log in
   `caption_checks/monitor_<date>.jsonl`). If a track appears, it is deleted and that video's window restarts. The
   3-hour threshold is a practical rule, not a guarantee.
2. **Runs on `none` videos pause** until the video passes the window. Runs on other caption states continue.
3. **One repeat of an ambiguous run.** A run with any caption track in its before or after check is labelled
   `ambiguous_caption_status`, as §5 already requires. It may be repeated once, after the video passes a new
   window. The same rule applies to every product. Both runs are kept and published. The repeat is flagged
   `repeat_of_ambiguous`, because the product may have cached captions from the first attempt.
4. **Exclusion.** If automatic captions keep coming back on a video, it is excluded from Test C. If too few
   `none` videos remain (§11: at least 8, with at least 6 in English), Test C is not ranked and the page says so.
5. **Interpretation.** A product is never credited with recognising speech on a `none` video unless the caption
   checks rule out an existing track at the time of its run.

## Effect on runs already made

Runs completed before this amendment with clean before and after checks stay valid. Two runs were affected:
`youtube-native/ytb26-c03` (track present before and after) and `downsub/ytb26-c01` (track present only after).
Both are labelled `ambiguous_caption_status` and may be repeated once under change 3.
