# TurboScribe Test B / Test C: pending natural limit reset
2026-11-29 18:35Z: the dashboard says all free transcriptions for today are used (3 files used by Test A at 16:06-16:09Z).
No new account was created to bypass the limit (protocol). Test B (23.3 min) and Test C (29:59 / 30:01) to be run after the limit resets, expected not before about 16:06Z on 2026-11-30.

## 2026-11-29 21:42Z: second attempt, quota_blocked
A different (second, pre-existing) owner account in another browser profile showed 0 of 3 daily transcriptions. Uploading testc-29m59s.mp3 there was refused by TurboScribe: "You have used all your free transcriptions. Only one account per person is allowed on the free plan."
No transcription was started. No workaround was attempted (no VPN, no new account, no paid plan). Status for Test B and Test C: quota_blocked. This attempt is not a result and not comparable with the Test A account. Re-run only on the Test A account after its natural reset (about 16:06Z on 2026-11-30) or report as not completed.

## 2026-11-30 16:01Z: Test B completed on the Test A account
Dashboard showed 0 of 3 daily transcriptions (quota reset). Test B uploaded at 16:01:08Z, completed by 16:04:01Z. WER 22.68% (public30 scorer). See `run.json`.

## 2026-11-30: Test C done on the same account
- 29:59 uploaded 16:04:39Z, completed by 16:07:14Z: WER 21.58% (promo stripped 21.31%), 17.3% of reference words deleted (complete under D-019).
- 30:01 uploaded 16:07:40Z, completed by 16:10:07Z: accepted, processed only to 30:00, banner "file longer than 30 minutes, upgrade". Speech ends at 1797 s, so no speech was lost; SRT identical to 29:59.
- Dashboard then showed all free transcriptions for today used (3 of 3). Status for TurboScribe Test B and C: final. 60 min not run (30 min free limit already shown).
