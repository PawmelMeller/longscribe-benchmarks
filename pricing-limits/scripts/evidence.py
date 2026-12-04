"""Write the hand-checked evidence ledgers (sources, scope, LongScribe audit).

These rows record what was read on the observation date; they are inputs, not model output.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = "2026-12-04"
FETCH = "fetched official page"
BROWSER = "rendered in a browser and read"


def write(path: str, fields: list[str], rows: list[tuple]) -> None:
    with (ROOT / path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


SOURCES = [
    ("LongScribe", "prices, allowances, recording caps, top-up", "https://longscribe.com/pricing", D, FETCH, "confirmed",
     "Free $0 1,000 min/3 recordings; Premium $9.99 5,000/500; Premium Pro $14.99 20,000/2,000; High Accuracy $24.99 2,000; top-up $10/10,000."),
    ("LongScribe", "live configuration", "https://longscribe.com/api/platforms", D, "public JSON endpoint", "confirmed",
     "premium_price_label $9.99/mo; premium_intro_offer $4.99 first_month; free_monthly_jobs 3; top-up 10,000 for $10."),
    ("LongScribe", "entitlement code", "private application repository, main 011dac5e", D, "source code review", "confirmed",
     "See data/longscribe_audit.csv."),
    ("TurboScribe", "Free and Unlimited prices and limits", "https://turboscribe.ai/pricing", D, BROWSER, "confirmed",
     "Automated fetch returned HTTP 403. Free 3 files/day, 30 min/file; Unlimited $120 billed annually, 10 h / 5 GB per file."),
    ("UniScribe", "plans, file caps, overage packs", "https://www.uniscribe.co/pricing", D, FETCH, "confirmed",
     "Annual invoices $72/$144/$216; overage packs valid 90 days."),
    ("Notta", "plans, uploads, monthly prices", "https://www.notta.ai/en/pricing", D, BROWSER, "confirmed",
     "Monthly toggle: Pro $13.49, Business $27.99; annual $97.99/$199.99. Support article returned HTTP 403."),
    ("Otter", "plans, imports, conversation length", "https://otter.ai/pricing", D, FETCH, "confirmed",
     "Annual invoices not printed; derived as 12 x monthly equivalent. Cyber Monday 50% annual banner not modeled."),
    ("Sonix", "PAYG, plans, annual hours", "https://sonix.ai/pricing", D, FETCH, "corrected",
     "Annual hours apply to the whole year and annual invoices are printed ($275/$550/$880); the draft treated them as derived monthly quotas."),
    ("HappyScribe", "plans, credits, annual grant", "https://help.happyscribe.com/en/articles/6906232-plans-and-pricing", D, BROWSER,
     "confirmed", "Automated fetch returned HTTP 403. Annual credits are granted at once for the year."),
    ("Descript", "plans, media hours, free export", "https://www.descript.com/pricing", D, FETCH, "confirmed",
     "Free export watermarked and 720p; annual totals not printed."),
    ("Rev", "plans, seats, annual invoices", "https://www.rev.com/pricing", D, FETCH, "confirmed",
     "Annual $305.90/$575.88 per seat; maximum seats 3/5."),
    ("Maestra", "PAYG and subscriptions", "https://maestra.ai/pricing", D, FETCH, "partly confirmed",
     "Subscription prices sit under the Yearly toggle; monthly prices not captured, so not costed."),
    ("Transkriptor", "plans, bulk offers, team", "https://transkriptor.com/pricing/", D, FETCH, "confirmed",
     "Unused minutes expire monthly; per-file limits not published."),
    ("Transcribethis.io", "plans, daily files, per-file limits, annual billing", "https://transcribethis.io/pricing", D, FETCH,
     "corrected", "Annual billing $99.99/$139.99 added (missing in the draft); vendor lists no minute pool and no overage charges."),
    ("Transcribe by Wreally", "licence and hourly rate", "https://transcribe.wreally.com/pricing", D, FETCH, "confirmed",
     "$20/year plus $6/hour ($0.10/min)."),
    ("GoTranscript", "AI per-minute rates", "https://gotranscript.com/cheap-automated-transcription-rates", D, FETCH,
     "partly confirmed", "$0.20/min confirmed; $0.02/min subscription terms are behind a login."),
    ("Temi", "price and trial", "https://www.temi.com/", D, BROWSER, "corrected source",
     "Help article returned no content; home page states $0.25 per audio minute and a free trial of one transcript under 45 minutes. "
     "Recheck 2026-12-05: the home page first redirects to a Rev promotion (/try-rev); its 'continue using Temi' link "
     "shows the same $0.25 per minute and one-transcript trial."),
    ("Simon Says", "PAYG, plans, overage rounding", "https://www.simonsaysai.com/pricing", D, FETCH, "corrected",
     "Overage is billed per hour, rounded to the minute (the draft said prorated per minute)."),
    ("ScreenApp", "free trial, plans, per-file caps", "https://screenapp.io/pricing", D, FETCH, "confirmed",
     "Free allowances are labelled 'to try'."),
    ("ElevenLabs", "speech-to-text minutes, annual prices, promotions", "https://elevenlabs.io/pricing", D, FETCH, "confirmed",
     "Free 12 min in the STT table conflicts with 10k credits at 330 credits/min; table value used."),
    ("Transcript LOL", "free and unlimited plans", "https://transcript.lol/pricing", D, FETCH, "confirmed",
     "Unlimited: 10 h / 5 GB per file; monthly price not captured."),
    ("TranscribeMe", "machine transcription rate", "https://www.transcribeme.com/machine-express/", D, FETCH, "confirmed",
     "$0.07 per audio minute; no speaker identification."),
    ("Riverside", "free transcription tool", "https://riverside.com/transcription", D, FETCH, "confirmed",
     "Unlimited free transcriptions, TXT/SRT; no file or minute limit published."),
    ("Clipchamp", "free autocaptions",
     "https://support.microsoft.com/en-us/clipchamp/feature-comparison-between-clipchamp-for-work-and-personal-versions", D, FETCH,
     "confirmed", "Free includes automatic transcript and SRT download; no caption usage limit stated."),
    ("Amberscript", "plans (EUR)", "https://www.amberscript.com/en/pricing/", D, FETCH, "confirmed",
     "EUR only: Starter EUR 19 (5 h), Pro EUR 29 (10 h), Power EUR 49 (25 h)."),
    ("Trint", "pricing", "https://trint.com/pricing", D, FETCH, "not available", "HTTP 404 on 2026-12-04."),
    ("VEED", "pricing", "https://www.veed.io/pricing", D, FETCH, "partly confirmed",
     "Prices not in fetched text; subtitles subject to 50 h/month fair use."),
    ("Fireflies.ai", "pricing", "https://fireflies.ai/pricing", D, FETCH, "partly confirmed",
     "Plan names visible; prices not in fetched text."),
]

MODELED = ["LongScribe", "TurboScribe", "UniScribe", "Notta", "Otter", "Sonix", "HappyScribe", "Descript", "Rev",
           "Maestra", "Transkriptor", "Transcribethis.io", "Transcribe by Wreally", "GoTranscript", "Temi", "Simon Says",
           "Transcript LOL", "ScreenApp", "ElevenLabs", "TranscribeMe", "Clipchamp", "Riverside"]
SCOPE = [(p, "yes", "modeled", "see data/plans.csv", "") for p in MODELED] + [
    ("Amberscript", "no", "EUR only", "prices published in EUR only; not converted", "https://www.amberscript.com/en/pricing/"),
    ("Trint", "no", "unresolved", "pricing page returned 404; Starter 7 files/month in terms", "https://www.trint.com/docs/terms-conditions"),
    ("VEED", "no", "unresolved", "prices not readable; paid subtitles 50 h/month fair use", "https://www.veed.io/pricing"),
    ("Kapwing", "no", "adjacent", "video editor bundle; standalone transcript export unresolved", "https://www.kapwing.com/help/subscription-faq/"),
    ("Zeemo", "no", "adjacent", "shared caption credits; transcript conversion unresolved", "https://zeemo.ai/pricing"),
    ("Fireflies.ai", "no", "adjacent", "meeting assistant; file-upload terms not verified", "https://fireflies.ai/pricing"),
    ("MeetGeek", "no", "adjacent", "meeting assistant; imported-file quotas unresolved", "https://meetgeek.ai/pricing"),
    ("AudioPen", "no", "out of scope", "rewrites notes; not a verbatim transcript", "https://www.audiopen.ai/pricing"),
]

LONGSCRIBE = [
    ("Free allowance", "1,000 minutes and 3 recordings per month", "FREE_MINUTES=1000, FREE_MONTHLY_JOBS=3; /api/platforms",
     "app/main.py; https://longscribe.com/api/platforms"),
    ("Premium", "$9.99/month, 5,000 minutes, 500 recordings", "NEW_PREMIUM_CENTS=999 checkout price; premium_price_label $9.99/mo",
     "app/premium_price_rollout.py; /api/platforms"),
    ("Premium Pro", "$14.99/month, 20,000 minutes, 2,000 recordings", "STRIPE_PREMIUM_PRO_* settings; /api/platforms",
     "app/main.py; /api/platforms"),
    ("High Accuracy", "$24.99/month, 2,000 separate minutes; top-up $12.99 per 1,000", "HIGH_ACCURACY_PRICE; high_accuracy_topup_* in /api/platforms",
     "app/high_accuracy_purchase.py; /api/platforms"),
    ("First-month offer", "$4.99 first month, then $9.99. A $5.00 Stripe coupon applied once, only to accounts that never paid for Premium; "
     "advertised only while the app validates the coupon", "premium_intro_offer module; /api/platforms returns intro_label $4.99, duration first_month",
     "app/premium_intro_offer.py; /api/platforms"),
    ("Legacy price", "Existing $4.99/month subscribers keep their rate while active; new subscriptions use $9.99",
     "accepted_premium_price_ids(); pricing FAQ", "app/premium_price_rollout.py; /pricing"),
    ("One-time top-up", "$10 for 10,000 minutes; never expires; spent only after the monthly allowance is used",
     "STRIPE_TOPUP_MINUTES=10000; wallet debit = usage beyond the allowance", "app/main.py (job settlement)"),
    ("Top-up and recording cap", "A Free account with a positive top-up balance has no recording cap (PR 1675, deployed 2026-12-04); "
     "paid plans keep 500 / 2,000", "account_monthly_jobs()", "app/main.py"),
    ("Accurate mode", "Premium and Premium Pro only; 3 plan minutes per audio minute; can draw on the top-up",
     "ASR_PROFILE_MINUTE_MULTIPLIERS; require_asr_profile_access()", "app/main.py"),
    ("Per-file size", "Free: 90 MB per direct upload; paid plans: chunked uploads up to 2 GiB",
     "EDGE_SAFE_UPLOAD_MAX_BYTES; PREMIUM_CHUNKED_UPLOAD_MAX_BYTES; chunked upload is paid-only", "app/main.py"),
    ("Per-file duration", "No explicit duration cap beyond the minute budget; a free first job over 180 minutes that the budget "
     "cannot cover gets a 30-minute preview", "FIRST_JOB_GRACE_MAX_DURATION_MINUTES=180; FIRST_JOB_PREVIEW_SECONDS=1800", "app/main.py"),
    ("Discrepancy found", "The pricing FAQ said recording limits still apply with a top-up; outdated for Free accounts since PR 1675. "
     "Corrected in the release that publishes this benchmark.", "pricing FAQ vs account_monthly_jobs()", "app/pricing_page.py"),
    ("Stripe", "No Stripe object was created or changed for this benchmark", "read-only review", "-"),
]

if __name__ == "__main__":
    write("data/sources.csv", ["provider", "field_group", "url", "observed_date", "method", "result", "note"], SOURCES)
    write("data/scope.csv", ["product", "in_usd_model", "status", "reason", "source"], SCOPE)
    write("data/longscribe_audit.csv", ["item", "value", "evidence", "location"], LONGSCRIBE)
    print(f"{len(SOURCES)} source rows, {len(SCOPE)} products in scope ledger, {len(LONGSCRIBE)} LongScribe audit rows")
