# Qualification pilot (2026-11-30, before protocol registration)

Functional checks only; nothing here is ranked or scored.

**Correction found during the pilot:** pilot video Q3 (NASA "Artemis II: Mission Overview", no caption track) turned
out to contain **music only, no speech** (local whisper.cpp small output: `[MUSIC PLAYING]`). Q3 therefore cannot tell a
caption extractor from a tool that transcribes audio: "no transcript" or an empty transcript on Q3 is a correct result.
The Q3 rows show only whether a product accepts a no-caption link, what it says, and whether it requires sign-in.
The no-caption speech check is done on the controlled pilot videos p01/p02 after upload.

Accounts: Notta and TurboScribe were reached through the owner's existing accounts (not fresh); Happy Scribe sign-in
was cancelled because Google consent requested calendar access. Sign-in popups (YouTubeTranscript.dev) and bot checks
(TubeTranscript.io) could not be completed by the automated tester.
