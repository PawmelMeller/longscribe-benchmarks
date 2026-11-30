# LongScribe High Accuracy, Test C 60 min, attempt 1: technical_error
2026-11-29 22:07:30Z, administrator account (D-011), quality High Accuracy, language English, source AI audio, file testc-60m00s.mp3 (SHA-256 in test_c_manifest.json).
The job ended FAILED: the ASR provider returned HTTP 400 `invalid_audio` "File is corrupted. Please ensure it is playable audio."
The same file was transcribed by other tools and by LongScribe's Automatic (Fastest) quality, so the file is valid. Per protocol: one retry after 10 minutes (about 22:18Z), same settings.

## Retry (attempt 2), 2026-11-29 22:17Z, same settings
Failed again with the same provider error (HTTP 400 `invalid_audio`, "File is corrupted"). Final status: technical_error. No further attempts (protocol: one retry).
Likely cause to investigate in LongScribe (not verified): the High Accuracy path (ElevenLabs Scribe v2) rejects the 60 minute 16 kbit/s MP3 or its server-side conversion of it; the Fastest path processed the same file. Suggest a separate issue.
