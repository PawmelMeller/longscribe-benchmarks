# Google Pinpoint, Test A: pending (tester limitation, not a product limit)

2026-11-29. An ordinary personal Google account reaches the Pinpoint workspace and can create a private
collection (no professional-access request was made; the "Check eligibility" prompt was dismissed). The
"Upload from computer" step opens Google's file picker inside cross-origin iframes. The automation tools used by
the tester cannot select a local file there, so no audio was uploaded and no transcript exists.

Status: `not_tested` with reason `tester_tooling_limitation`. This is NOT an `access_unavailable` result, so the
AudioScribe substitution rule does not apply. The step needs a person to pick the three Test A files in the
picker, or another approach agreed with the reviewer. Account used: the owner's personal Google account (not
recorded here).
