# Fireflies.ai, Test A: pending_authentication

2026-11-29. "Continue with Google" opens a Google sign-in that asks for an e-mail address and password in this
browser window (no signed-in Google session), and the OAuth request includes the Google Calendar read scope
(`calendar.readonly`). The tester does not type passwords and does not grant calendar access to an account, so the
flow was stopped before sign-in and no account was created. The reviewer's rule was "Google OAuth, no calendar
integration"; Fireflies' Google sign-in does not offer that choice on this screen.

Status: not_tested, reason `pending_authentication` (owner sign-in) and an open question whether a Microsoft
sign-in or an e-mail link avoids the calendar scope. No audio was uploaded.

## Update, after the owner signed in (2026-11-29)
The owner completed the Google sign-in in the browser. The account then lands in an onboarding wizard
("How can I help you get started?") and the next step is "Connect your calendar" with a single button,
"Connect Google Calendar", and no skip or later option. Opening `/dashboard` redirects back to the wizard. No
file upload page could be reached without connecting the calendar. The tester did not grant calendar access
(reviewer rule: no calendar integration).

Status: not_tested, reason `onboarding_requires_calendar_connection` (an observed product gate on this path, not
a tester limitation). No audio was uploaded. The owner could connect the calendar or skip through another path.
