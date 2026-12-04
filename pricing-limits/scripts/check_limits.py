"""Check every published limit in data/plans.csv against the captured text of its sources (1.3.0).

Prices were checked in 1.2.0 (evidence/price_checks.csv). This does the same for the limits the
model uses: monthly allowance, per-file duration and size, file counts and overage blocks. It
reads the local source copies listed in evidence/capture_manifest.csv (verified against their
SHA-256) and looks for the printed forms of each number next to its unit.

Results:
- found: the number and unit occur in the captured static HTML (excerpt included);
- found_in_rendered_page: confirmed in the browser-rendered page (evidence/browser_checks.csv);
- own_code: a LongScribe fact taken from its code and configuration, not from a public page;
- not_in_static_html: not found in the static capture. The value was read from the vendor's
  page or help article on the observation date, but this check cannot confirm it;
- no_capture: the source could not be captured (HTTP error).
Only values the model uses are checked; a limit recorded as "not published" has nothing to find.

Output: evidence/limit_checks.csv.
"""
from __future__ import annotations

import csv
import hashlib
import re
from decimal import Decimal
from pathlib import Path

from capture_evidence import price_patterns
from plan_names import pick, provider_names

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("quota_minutes", "max_file_minutes", "max_file_mb", "files_month", "files_day", "files_lifetime",
          "overage_block_minutes", "overage_block_usd")
# Up to 40 characters of words may sit between a number and its unit ("45 AI transcription minutes").
MINUTE_UNIT = r"[^\d.$]{0,40}?\b(?:min|mins|minutes|minute)\b"
HOUR_UNIT = r"[^\d.$]{0,40}?\b(?:h|hr|hrs|hour|hours)\b"
PER_MINUTE = r"(?:per\s+(?:audio\s+)?minute|/\s?min\b|/\s?minute)"
PER_HOUR = r"(?:per\s+(?:additional\s+)?hour|/\s?hr\b|/\s?hour)"
FILE_WORD = r"\b(?:files?|recordings?|uploads?|transcriptions?|videos?|audios?|imports?|transcripts?)\b"
FILE_UNIT = r"[^.\d]{0,30}?" + FILE_WORD
# "Transcriptions per month: 50" (label, colon, number) is tried first, so the number is not read as the
# count of the label printed before it ("AI chats per month: 50 Transcriptions per month: 50") (1.4.2).
FILE_LABEL_FIRST = FILE_WORD + r"[^.\d:]{0,30}?:\s?"


def number_forms(n: int) -> list[str]:
    forms = {str(n), f"{n:,}", f"{n:,}".replace(",", " "), f"{n:,}".replace(",", ".")}
    if n >= 1000 and n % 1000 == 0:
        forms.add(f"{n // 1000}k")
        forms.add(f"{n // 1000}K")
    return sorted(forms, key=len, reverse=True)


def num_re(forms: list[str]) -> str:
    return r"(?<![\d.,])(?:" + "|".join(re.escape(f) for f in forms) + r")(?![\d,])"


# A match counts only if words that tie the number to the field occur within 60 characters.
CONTEXT = {
    "quota_minutes": r"month|/\s?mo\b|year|/\s?yr\b|annual|credit|allowance|included|per user|limited use",
    "max_file_minutes": r"per (?:file|recording|upload|video|transcription|audio|meeting|conversation)|max|maximum|up ?to|limit|length|each",
    "max_file_mb": r"max|size|up to|per (?:file|upload)|upload|file",
    "files_month": r"month|/\s?mo\b",
    "files_day": r"day|daily",
    "files_lifetime": r"try|trial|total|lifetime|free",
    "overage_block_minutes": r"",
    "overage_block_usd": r"min|minute|hour|/\s?hr\b|extra|additional|per",
}


def patterns(field: str, value: str, p: dict) -> list[str]:
    v = Decimal(value)
    if field == "overage_block_usd":
        return price_patterns(value)
    if field == "max_file_mb":
        sizes = {v, v / Decimal("1.048576"), v / 1000, v / Decimal("1048.576"), v / 1024}
        out = []
        for size in sizes:
            for q in (Decimal("1"), Decimal("0.1")):
                r = size.quantize(q)
                if abs(r - size) <= Decimal("0.05") * max(size, Decimal("0.01")):
                    text = format(r.normalize(), "f")
                    out.append(rf"(?<![\d.]){re.escape(text)}\s?(?:MB|GB|Mb|Gb|megabytes|gigabytes)\b")
        return out
    n = int(v)
    if field == "overage_block_minutes":
        # The block is checked together with its price: "$0.20/min", "$7.50 per additional hour",
        # "$10 per 10,000 minutes", "$10/500 min".
        prices = price_patterns(p["overage_block_usd"])
        if n == 1:
            return [pp + r"\s?" + PER_MINUTE for pp in prices]
        if n == 60:
            return [pp + r"\s?" + PER_HOUR for pp in prices]
        return [pp + r"[^\d$]{0,12}" + num_re(number_forms(n)) + MINUTE_UNIT for pp in prices]
    if field in ("files_month", "files_day", "files_lifetime"):
        return [FILE_LABEL_FIRST + num_re(number_forms(n)), num_re(number_forms(n)) + FILE_UNIT]
    out = [num_re(number_forms(n)) + MINUTE_UNIT]
    if n % 60 == 0:
        out.append(num_re(number_forms(n // 60)) + HOUR_UNIT)
    elif n > 60:  # "1 hours 31 minutes"
        out.append(r"(?#exact)" + num_re([str(n // 60)]) + r"\s?(?:h|hr|hrs|hours?)\s+" + num_re([str(n % 60)])
                   + r"\s?(?:min|mins|minutes?)\b")
    return out


def find(text: str, field: str, value: str, p: dict, names: dict | None = None):
    """A qualifying match, in pattern order: the first one printed for the row's own plan if there is
    one (1.4.2), else the first match of the first pattern that has one."""
    context = CONTEXT[field]
    matches = []
    for pat in patterns(field, value, p):
        for m in re.finditer(pat, text, re.I):
            window = text[max(0, m.start() - 60):m.end() + 60]
            if not context or pat.startswith("(?#exact)") or re.search(context, window, re.I):
                matches.append(m)
    return pick(text, matches, p["plan"], names)


def load_texts() -> dict[str, str]:
    texts = {}
    with (ROOT / "evidence" / "capture_manifest.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            path = ROOT / row["local_copy"] / "text.txt"
            if not path.exists():
                raise SystemExit("local source copies are needed: run scripts/capture_evidence.py first")
            text = path.read_text(encoding="utf-8")
            if hashlib.sha256(text.encode("utf-8")).hexdigest() != row["text_sha256"]:
                raise SystemExit(f"local copy does not match manifest: {row['url']}")
            texts[row["url"]] = text if 200 <= int(row["http_status"]) < 300 else ""
    return texts


def browser_confirmations() -> dict[tuple, dict]:
    path = ROOT / "evidence" / "browser_checks.csv"
    with path.open(encoding="utf-8") as handle:
        return {(r["provider"], r["plan"], r["billing"], r["field"]): r for r in csv.DictReader(handle)}


def main() -> None:
    texts = load_texts()
    browser = browser_confirmations()
    rows = []
    with (ROOT / "data" / "plans.csv").open(encoding="utf-8") as handle:
        plans = list(csv.DictReader(handle))
    names = provider_names(plans)
    for p in plans:
        sources = [u for u in (p["source"], p["source_2"]) if u.startswith("https://")]
        for field in FIELDS:
            value = p[field]
            if value == "" or (field != "overage_block_usd" and Decimal(value) == 0):
                continue
            result, excerpt, where = "no_capture", "", ""
            for url in sources:
                text = texts.get(url, "")
                if not text:
                    continue
                result, where = "not_in_static_html", url
                match = find(text, field, value, p, names[p["provider"]])
                if match:
                    start, end = max(0, match.start() - 45), min(len(text), match.end() + 45)
                    result, excerpt = "found", text[start:end].strip()
                    break
            confirmed = browser.get((p["provider"], p["plan"], p["billing"], field))
            if result != "found" and confirmed:
                kind = ("found_in_public_archive" if confirmed["how"].startswith("Internet Archive")
                        else "found_in_rendered_page")
                result, excerpt, where = kind, confirmed["excerpt"], confirmed["url"]
            if result != "found" and p["provider"] == "LongScribe" and p["evidence"] == "own_code_and_production":
                result = "own_code"
            rows.append(dict(provider=p["provider"], plan=p["plan"], billing=p["billing"], field=field,
                             value=value, result=result, checked_url=where, excerpt=excerpt))
    with (ROOT / "evidence" / "limit_checks.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    print(f"limit_checks.csv: {len(rows)} limit fields; {counts}")
    tax_statements(plans, texts)


TAX = re.compile(r"(?:exclud\w*|excl\.?|plus|before|not includ\w*|includ\w*|inclusive of|\+)\s{0,3}"
                 r"(?:all\s+|applicable\s+|local\s+|any\s+)*(?:sales\s+)?(?:tax(?:es)?|VAT|GST)\b"
                 r"|(?:tax(?:es)?|VAT|GST)\s+(?:may\s+apply|not\s+included|included|extra|excluded|apply)", re.I)


def tax_statements(plans: list[dict], texts: dict[str, str]) -> None:
    """What each provider's captured sources say about tax (1.3.0). Prices in the model are list
    prices as displayed; this records whether the page says they include or exclude tax."""
    out = []
    for provider in sorted({p["provider"] for p in plans}, key=str.lower):
        urls = sorted({u for p in plans if p["provider"] == provider for u in (p["source"], p["source_2"])
                       if u.startswith("https://")})
        hit = None
        for url in urls:
            m = TAX.search(texts.get(url, ""))
            if m:
                text = texts[url]
                hit = (url, text[max(0, m.start() - 60):m.end() + 40].strip())
                break
        captured = any(texts.get(u) for u in urls)
        out.append(dict(provider=provider, tax_statement_in_static_html="yes" if hit else ("no" if captured else "no_capture"),
                        checked_url=hit[0] if hit else "", excerpt=hit[1] if hit else ""))
    with (ROOT / "evidence" / "tax_statements.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(out[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    print(f"tax_statements.csv: {sum(r['tax_statement_in_static_html'] == 'yes' for r in out)}/{len(out)} providers state tax terms")


if __name__ == "__main__":
    main()
