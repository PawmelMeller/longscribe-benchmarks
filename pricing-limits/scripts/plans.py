"""Plan inputs for the AI Transcription Pricing & Free Limits Benchmark 2026.

One record per plan and billing cadence. Every value comes from the vendor's own
public page (URL in `source`) as observed on OBSERVED, or, for LongScribe only,
from its source code and production configuration (see data/longscribe_audit.csv).
A field left as None means "not published / not verified", never "unlimited".

Units: USD, minutes of audio. `monthly_usd` is the monthly charge for monthly
plans and the advertised monthly equivalent (annual invoice / 12) for annual
plans; `upfront_usd` is what one invoice costs.
"""
from __future__ import annotations

OBSERVED = "2026-12-04"

# Fields of one plan record, in output order.
FIELDS = [
    "provider", "plan", "billing", "commitment_months", "monthly_usd", "upfront_usd",
    "quota_minutes", "quota_period", "quota_kind", "max_file_minutes", "max_file_mb",
    "files_month", "files_day", "files_lifetime", "overage_block_minutes", "overage_block_usd",
    "overage_rounding", "overage_terms", "minute_pool", "per_user", "evidence", "source", "source_2",
    "observed_date", "notes",
]

# billing: free | trial | monthly | annual | usage | unresolved
# quota_period: month | year | one_time | none (metered or no pool) | unpublished
# minute_pool: published | none_published (vendor advertises no minute cap) |
#   bounded_by_file_limits (no pool, but published per-file and per-day limits bound usage) | not_applicable
# overage_rounding: whole_block (buy whole packs) | prorated (rate x minutes, whole-minute workloads)
# evidence: vendor_page | vendor_page_derived | own_code_and_production | vendor_page_partial

PLANS: list[dict] = []


def add(provider, plan, billing, monthly_usd, upfront_usd, quota_minutes, quota_period, source,
        notes="", *, quota_kind="transcription", max_file_minutes=None, max_file_mb=None,
        files_month=None, files_day=None, files_lifetime=None, block_minutes=None,
        block_usd=None, overage_rounding=None, overage_terms="", minute_pool=None, per_user=False,
        evidence="vendor_page", source_2=""):
    commitment = {"annual": 12, "monthly": 1}.get(billing, 0)
    if minute_pool is None:
        minute_pool = "published" if quota_minutes is not None else "not_applicable"
    PLANS.append(dict(
        provider=provider, plan=plan, billing=billing, commitment_months=commitment,
        monthly_usd=monthly_usd, upfront_usd=upfront_usd, quota_minutes=quota_minutes,
        quota_period=quota_period, quota_kind=quota_kind, max_file_minutes=max_file_minutes,
        max_file_mb=max_file_mb, files_month=files_month, files_day=files_day,
        files_lifetime=files_lifetime, overage_block_minutes=block_minutes,
        overage_block_usd=block_usd,
        overage_rounding=overage_rounding or ("whole_block" if block_minutes else ""),
        overage_terms=overage_terms, minute_pool=minute_pool,
        per_user=per_user, evidence=evidence, source=source, source_2=source_2,
        observed_date=OBSERVED, notes=notes,
    ))


MIB = 1.048576  # MB per MiB
GIB = 1073.741824  # MB per GiB

# --- LongScribe (publisher; verified from code at main 011dac5e and the live /api/platforms) ---
ls = "https://longscribe.com/pricing"
ls_api = "https://longscribe.com/api/platforms"
add("LongScribe", "Free", "free", 0, 0, 1000, "month", ls,
    "3 recordings/month. Direct uploads are capped at 90 MB per file (larger uploads are a paid feature); "
    "no per-file duration cap in code beyond the minute budget.",
    files_month=3, max_file_mb=90 * MIB, evidence="own_code_and_production", source_2=ls_api)
add("LongScribe", "Free + one-time top-up", "usage", 0, 0, 1000, "month", ls,
    "Free plan plus the $10 pack of 10,000 non-expiring minutes, bought without a subscription. Since "
    "2026-12-04 (PR 1675) a free account with a positive top-up balance is not limited to 3 recordings; "
    "the 90 MB upload cap still applies.",
    max_file_mb=90 * MIB, block_minutes=10000, block_usd=10,
    overage_terms="$10 per 10,000 minutes, one-time, does not expire; spent only after the monthly allowance",
    evidence="own_code_and_production", source_2=ls_api)
for name, price, quota, jobs in [("Premium", 9.99, 5000, 500), ("Premium Pro", 14.99, 20000, 2000)]:
    add("LongScribe", name, "monthly", price, price, quota, "month", ls,
        f"{jobs} recordings/month. Chunked uploads up to 2 GiB per file; no per-file duration cap in code. "
        "Top-up packs are spent only after the monthly allowance and do not expire.",
        files_month=jobs, max_file_mb=2 * GIB, block_minutes=10000, block_usd=10,
        overage_terms="$10 per 10,000 minutes, one-time, does not expire",
        evidence="own_code_and_production", source_2=ls_api)
    add("LongScribe", f"{name} (Accurate mode)", "monthly", price, price, quota, "month", ls,
        "Accurate mode (Premium and Premium Pro only) consumes 3 plan minutes per audio minute; "
        "reported as a separate tier, not compared with standard-mode plans.",
        files_month=jobs, max_file_mb=2 * GIB, block_minutes=10000, block_usd=10,
        overage_terms="$10 per 10,000 minutes, one-time, does not expire; Accurate consumes 3x",
        evidence="own_code_and_production", source_2=ls_api)
add("LongScribe", "High Accuracy", "monthly", 24.99, 24.99, 2000, "month", ls,
    "Separate accuracy-first pipeline with its own balance; High Accuracy top-up $12.99 per 1,000 minutes. "
    "Reported as a separate tier.",
    block_minutes=1000, block_usd=12.99, overage_terms="$12.99 per 1,000 High Accuracy minutes",
    evidence="own_code_and_production", source_2=ls_api)

# --- TurboScribe (pricing page rendered in a browser 2026-12-04) ---
ts = "https://turboscribe.ai/pricing"
add("TurboScribe", "Free", "free", 0, 0, None, "none", ts,
    "3 files per day, up to 30 minutes each, one at a time, lower priority. No monthly minute pool.",
    max_file_minutes=30, files_day=3, minute_pool="bounded_by_file_limits")
add("TurboScribe", "Unlimited", "monthly", 20, 20, None, "none", ts,
    "Unlimited transcription for one person; files up to 10 hours / 5 GB; 50 uploads at a time. "
    "No published fair-use minute cap; throughput not tested.",
    max_file_minutes=600, max_file_mb=5000, minute_pool="none_published")
add("TurboScribe", "Unlimited", "annual", 10, 120, None, "none", ts,
    "$120 billed annually. Same limits as monthly.",
    max_file_minutes=600, max_file_mb=5000, minute_pool="none_published")

# --- UniScribe ---
un = "https://www.uniscribe.co/pricing"
add("UniScribe", "Free", "free", 0, 0, 120, "month", un,
    "120 minutes/month, 30 minutes per file, 3 files per day, one file at a time.",
    max_file_minutes=30, files_day=3)
for name, m, a, q, b, bp in [("Basic", 10, 6, 1200, 500, 10), ("Standard", 20, 12, 3000, 1000, 15),
                             ("Pro", 30, 18, 6000, 3000, 20)]:
    for billing, price, up in [("monthly", m, m), ("annual", a, a * 12)]:
        add("UniScribe", name, billing, price, up, q, "month", un,
            "Files up to 5 hours / 5 GB. Overage packs valid 90 days; modeled as bought in the month of need.",
            max_file_minutes=300, max_file_mb=5000, block_minutes=b, block_usd=bp,
            overage_terms=f"${bp} per {b} minutes, valid 90 days")

# --- Notta (monthly prices read from the Monthly toggle in a browser) ---
no = "https://www.notta.ai/en/pricing"
add("Notta", "Free", "free", 0, 0, 120, "month", no,
    "Only the first 3 minutes of each recording are available; 50 uploads/month; transcript export is a paid feature.",
    max_file_minutes=3, files_month=50)
add("Notta", "Pro", "monthly", 13.49, 13.49, 1800, "month", no,
    "1,800 minutes/month, 100 file uploads/month, up to 5 hours per recording. No priced overage.",
    max_file_minutes=300, files_month=100)
add("Notta", "Pro", "annual", round(97.99 / 12, 4), 97.99, 1800, "month", no,
    "$97.99 billed annually ($8.17/month).", max_file_minutes=300, files_month=100)
for billing, price, up in [("monthly", 27.99, 27.99), ("annual", round(199.99 / 12, 4), 199.99)]:
    add("Notta", "Business", billing, price, up, None, "unpublished", no,
        "Per seat; 200 uploads/month; minimum seat count and minute terms not confirmed; not costed.",
        max_file_minutes=300, files_month=200, per_user=True)

# --- Otter (imports are the relevant quota for saved files) ---
ot = "https://otter.ai/pricing"
add("Otter", "Basic", "free", 0, 0, 300, "month", ot,
    "300 minutes/month, 30 minutes per conversation, 3 file imports per user, lifetime.",
    max_file_minutes=30, files_lifetime=3)
add("Otter", "Pro", "monthly", 16.99, 16.99, 1200, "month", ot,
    "1,200 minutes, up to 90 minutes per conversation, 10 imports/month; per user. No priced overage.",
    max_file_minutes=90, files_month=10, per_user=True)
add("Otter", "Pro", "annual", 8.33, round(8.33 * 12, 2), 1200, "month", ot,
    "$8.33/user/month billed annually; the annual invoice is not printed (derived as 12 x $8.33).",
    max_file_minutes=90, files_month=10, per_user=True, evidence="vendor_page_derived")
add("Otter", "Business", "monthly", 30, 30, 6000, "month", ot,
    "6,000 import minutes per user, up to 4 hours per conversation, unlimited imports. No priced overage.",
    max_file_minutes=240, per_user=True)
add("Otter", "Business", "annual", 19.99, round(19.99 * 12, 2), 6000, "month", ot,
    "$19.99/user/month billed annually; annual invoice derived.",
    max_file_minutes=240, per_user=True, evidence="vendor_page_derived")

# --- Sonix (annual hours apply to the whole year per the pricing page) ---
so = "https://sonix.ai/pricing"
add("Sonix", "Free trial", "trial", 0, 0, 30, "one_time", so, "30 free minutes for a new account; not recurring.")
add("Sonix", "Pay As You Go", "usage", 0, 0, 0, "none", so,
    "$10 per audio hour, prorated to the second; workloads use whole minutes.",
    block_minutes=60, block_usd=10, overage_rounding="prorated", overage_terms="$10/hour, per second")
for name, price, hours in [("Core", 25, 5), ("Advanced", 50, 20), ("Pro", 80, 40)]:
    add("Sonix", name, "monthly", price, price, hours * 60, "month", so,
        f"{hours} transcription hours/month; extra hours $10/hour prorated to the second; per seat.",
        block_minutes=60, block_usd=10, overage_rounding="prorated", overage_terms="$10/hour, per second", per_user=True)
    add("Sonix", name, "annual", round(price * 11 / 12, 4), price * 11, hours * 60 * 12, "year", so,
        f"${price * 11} billed annually (one month free); {hours * 12} hours apply to the whole year.",
        block_minutes=60, block_usd=10, overage_rounding="prorated", overage_terms="$10/hour, per second", per_user=True)

# --- HappyScribe (help centre, rendered in a browser) ---
hs = "https://help.happyscribe.com/en/articles/6906232-plans-and-pricing"
add("HappyScribe", "Free", "trial", 0, 0, 10, "one_time", hs,
    "10-minute free trial of AI transcription; meeting recordings are separate.")
for name, annual, monthly, q in [("Basic", 8.5, 17, 120), ("Pro", 19, 29, 600), ("Business", 59, 89, 6000)]:
    add("HappyScribe", name, "monthly", monthly, monthly, q, "month", hs,
        f"{q} AI minutes/month; extra credits $0.20/min; credits do not carry over.",
        block_minutes=1, block_usd=0.2, overage_rounding="prorated", overage_terms="$0.20/min")
    add("HappyScribe", name, "annual", annual, annual * 12, q * 12, "year", hs,
        f"{q * 12} AI minutes granted at once for the year; extra credits $0.20/min.",
        block_minutes=1, block_usd=0.2, overage_rounding="prorated", overage_terms="$0.20/min")

# --- Descript ---
de = "https://www.descript.com/pricing"
add("Descript", "Free", "free", 0, 0, 60, "month", de,
    "60 media minutes/month (imported or recorded media); free video export is watermarked and 720p.",
    quota_kind="media")
for name, annual, monthly, hours in [("Hobbyist", 16, 24, 10), ("Creator", 24, 35, 30), ("Business", 50, 65, 40)]:
    for billing, price, up in [("monthly", monthly, monthly), ("annual", annual, annual * 12)]:
        add("Descript", name, billing, price, up, hours * 60, "month", de,
            f"{hours} media hours/month per editor; media minutes are not a dedicated transcription balance; "
            "top-ups not priced here." + (" Annual invoice derived as 12 x monthly equivalent." if billing == "annual" else ""),
            quota_kind="media", per_user=True,
            evidence="vendor_page_derived" if billing == "annual" else "vendor_page")

# --- Rev ---
re_ = "https://www.rev.com/pricing"
add("Rev", "Free", "free", 0, 0, 45, "month", re_, "45 AI transcription minutes/month, English only.")
for name, annual, monthly, q, invoice, lang in [("Essentials", 25.49, 29.99, 5000, 305.90, "English and Spanish"),
                                                ("Pro", 47.99, 59.99, 10000, 575.88, "37+ languages")]:
    add("Rev", name, "monthly", monthly, monthly, q, "month", re_,
        f"Per seat; {q:,} AI minutes/user/month; {lang}. No priced AI overage.", per_user=True)
    add("Rev", name, "annual", round(invoice / 12, 4), invoice, q, "month", re_,
        f"${invoice} billed annually per seat; {lang}.", per_user=True)

# --- Maestra ---
ma = "https://maestra.ai/pricing"
add("Maestra", "Pay As You Go", "usage", 0, 0, 0, "none", ma,
    "$12 per 60 credits (60 transcription minutes); modeled as 60-credit purchases.",
    block_minutes=60, block_usd=12, overage_terms="$12 per 60 minutes")
for name, price, q in [("Lite", 23, 180), ("Basic", 39, 360), ("Premium", 79, 900)]:
    add("Maestra", name, "unresolved", price, None, q, "month", ma,
        "Displayed under the Yearly toggle (links carry annual=true); monthly-billing prices not captured. Not costed.")

# --- Transkriptor ---
tr = "https://transkriptor.com/pricing/"
add("Transkriptor", "Lite", "monthly", 9.99, 9.99, 300, "month", tr,
    "300 minutes/month; unused minutes expire monthly; per-file limits not published.")
add("Transkriptor", "Pro", "monthly", 19.99, 19.99, 2400, "month", tr, "2,400 minutes/month.")
add("Transkriptor", "Pro", "annual", round(99.99 / 12, 4), 99.99, 2400, "month", tr, "$99.99 billed annually.")
for hours, price in [(100, 60), (250, 150), (500, 300), (1000, 600)]:
    add("Transkriptor", f"Bulk {hours}h", "monthly", price, price, hours * 60, "month", tr,
        "Published bulk offer; eligibility and per-file limits not published.")
    add("Transkriptor", f"Bulk {hours}h", "annual", price / 2, price * 6, hours * 60, "month", tr,
        f"${price * 6} billed annually (50% off); eligibility and per-file limits not published.")
for billing, price, up in [("monthly", 30, 30), ("annual", 20, 240)]:
    add("Transkriptor", "Team", billing, price, up, 3000, "month", tr,
        "Per seat; minimum seats unresolved; not costed as a single-user plan.", per_user=True)

# --- Transcribethis.io (limits are files/day, size, duration and storage; no minute pool) ---
ti = "https://transcribethis.io/pricing"
add("Transcribethis.io", "Free", "free", 0, 0, None, "none", ti,
    "3 files/day; only the first 5 minutes of a file are transcribed; 50 MB per file.",
    max_file_minutes=5, max_file_mb=50, files_day=3, minute_pool="bounded_by_file_limits")
for name, monthly, annual_invoice, per_day, hours, size in [("Standard", 19.99, 99.99, 20, 5, 2000),
                                                           ("Premium", 29.99, 139.99, None, 8, 5000)]:
    for billing, price, up in [("monthly", monthly, monthly), ("annual", round(annual_invoice / 12, 4), annual_invoice)]:
        add("Transcribethis.io", name, billing, price, up, None, "none", ti,
            f"{'%d files/day' % per_day if per_day else 'Unlimited files/day'}; up to {hours} hours and "
            f"{size // 1000} GB per file; vendor lists no minute pool and no overage charges; fair use not stated."
            + (" Annual card names this plan differently (Pro/Business)." if billing == "annual" else ""),
            max_file_minutes=hours * 60, max_file_mb=size, files_day=per_day, minute_pool="none_published")

# --- Per-minute and other published plans ---
add("Transcribe by Wreally", "Automatic", "annual", round(20 / 12, 4), 20, 0, "none",
    "https://transcribe.wreally.com/pricing",
    "$20/year licence plus $6 per audio hour ($0.10/min); 1-minute free previews are not full transcripts.",
    block_minutes=60, block_usd=6, overage_rounding="prorated", overage_terms="$6/hour")
add("GoTranscript", "AI Pay As You Go", "usage", 0, 0, 0, "none",
    "https://gotranscript.com/cheap-automated-transcription-rates",
    "$0.20 per minute.", block_minutes=1, block_usd=0.20, overage_rounding="prorated", overage_terms="$0.20/min")
add("GoTranscript", "AI Subscription", "unresolved", None, None, None, "unpublished",
    "https://gotranscript.com/cheap-automated-transcription-rates",
    "Advertises $0.02/min; base fee and commitment are behind a login. Not costed.")
add("Temi", "Pay As You Go", "usage", 0, 0, 0, "none", "https://www.temi.com/",
    "$0.25 per audio minute, no subscription or minimum; free trial is one transcript under 45 minutes.",
    block_minutes=1, block_usd=0.25, overage_rounding="prorated", overage_terms="$0.25/min")
ss = "https://www.simonsaysai.com/pricing"
add("Simon Says", "Pay As You Go", "usage", 0, 0, 0, "none", ss,
    "$0.25 per minute of file duration ($15/hour).", block_minutes=1, block_usd=0.25, overage_rounding="prorated", overage_terms="$0.25/min")
for name, monthly, annual, hours, rate in [("Starter", 20, 15, 2, 7.50), ("Pro", 40, 33, 4, 6.50), ("Pro+", 150, 125, 30, 4.00)]:
    add("Simon Says", name, "monthly", monthly, monthly, hours * 60, "month", ss,
        f"{hours} hours credit/month per user; extra ${rate:.2f}/hour, rounded to the minute.",
        block_minutes=60, block_usd=rate, overage_rounding="prorated", overage_terms=f"${rate:.2f}/hour, rounded to the minute", per_user=True)
    add("Simon Says", name, "annual", annual, annual * 12, hours * 60 * 12, "year", ss,
        f"{hours * 12} hours credit/year per user; whether credits are granted upfront is not stated; "
        f"extra ${rate:.2f}/hour.", block_minutes=60, block_usd=rate, overage_rounding="prorated",
        overage_terms=f"${rate:.2f}/hour, rounded to the minute", per_user=True)
tl = "https://transcript.lol/pricing"
add("Transcript LOL", "Free", "free", 0, 0, None, "none", tl,
    "2 transcripts per day, up to 20 minutes per file, one file at a time.",
    max_file_minutes=20, files_day=2, minute_pool="bounded_by_file_limits")
add("Transcript LOL", "Unlimited", "annual", 10, 120, None, "none", tl,
    "$120 billed annually; files up to 10 hours / 5 GB; terms reserve action on 'excessive or abnormal usage' "
    "with no numeric cap. Monthly-billing price not captured.",
    max_file_minutes=600, max_file_mb=5000, minute_pool="none_published")
sc = "https://screenapp.io/pricing"
add("ScreenApp", "Free", "trial", 0, 0, None, "one_time", sc,
    "2 transcriptions and 3 uploads 'to try', up to 45 minutes per recording.",
    max_file_minutes=45, files_lifetime=2)
for name, monthly, annual, cap, n in [("Pro", 30, 19, 120, 50), ("Max", 69, 34, 180, None)]:
    for billing, price, up in [("monthly", monthly, monthly), ("annual", annual, annual * 12)]:
        add("ScreenApp", name, billing, price, up, None, "none", sc,
            f"{'%d transcriptions/month' % n if n else 'Unlimited transcriptions'}; up to {cap // 60} hours per file; "
            "no published minute pool.", max_file_minutes=cap, files_month=n, minute_pool="none_published")
el = "https://elevenlabs.io/speech-to-text"
for name, price, mins in [("Free", 0, 12), ("Starter", 6, 91), ("Creator", 22, 367), ("Pro", 99, 1818)]:
    add("ElevenLabs", name, "free" if price == 0 else "monthly", price, price, mins, "month", el,
        "Speech-to-text minutes from the plan's shared credits (vendor table); assumes no other credit use; "
        "extra-hour rates are marked approximate and are not modeled.")
for name, invoice, mins in [("Starter", 60, 91), ("Creator", 220, 367), ("Pro", 990, 1818)]:
    add("ElevenLabs", name, "annual", round(invoice / 12, 4), invoice, mins, "month", "https://elevenlabs.io/pricing",
        f"${invoice} billed yearly; assumes the monthly plan's speech-to-text allowance each month.",
        source_2=el)  # 1.3.0: the allowance itself is printed on the speech-to-text page
add("TranscribeMe", "Machine transcription", "usage", 0, 0, 0, "none", "https://www.transcribeme.com/machine-express/",
    "$0.07 per audio minute; no speaker identification; file and billing-increment limits not published.",
    block_minutes=1, block_usd=0.07, overage_rounding="prorated", overage_terms="$0.07/min")
add("Clipchamp", "Free autocaptions", "free", 0, 0, None, "unpublished",
    "https://support.microsoft.com/en-us/clipchamp/feature-comparison-between-clipchamp-for-work-and-personal-versions",
    "Free plan includes automatic transcript and SRT download; no published capacity. Not costed.")
add("Riverside", "Free transcription tool", "free", 0, 0, None, "none", "https://riverside.com/transcription",
    "Advertises unlimited free transcriptions with TXT/SRT export; no published file or minute limit; "
    "multi-speaker audio gets one speaker label.", minute_pool="none_published")
