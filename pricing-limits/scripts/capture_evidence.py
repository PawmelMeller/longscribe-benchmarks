"""Capture today's copy of every public pricing source and check plan prices against it.

Writes two published ledgers and one local, unpublished archive:

- evidence/capture_manifest.csv: one row per URL: capture time (UTC), HTTP status, final URL,
  byte count and SHA-256 of the raw response and of its extracted text.
- evidence/price_checks.csv: one row per priced plan: whether each printed price string used in
  data/plans.csv occurs in the captured text of its source, with a short excerpt.
- evidence-local/ (git-ignored): the raw responses and extracted text the hashes refer to. They
  are third-party pages and are not redistributed; the hashes let anyone holding a copy check it.

A capture shows what the server returned at capture time, from one egress location, without
login or cookies. It is not evidence of what a page said on an earlier date, and pages rendered
by JavaScript may return text that lacks prices; those rows say so instead of guessing.
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path

from plan_names import pick, provider_names

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "evidence-local"
OUT = ROOT / "evidence"
USER_AGENT = ("Mozilla/5.0 (compatible; LongScribeBenchmarkEvidence/1.2; "
              "+https://longscribe.com/research/ai-transcription-pricing-benchmark/)")
EGRESS = "PL (Cloudflare trace loc=PL, colo WAW)"


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"style", "noscript", "svg"}:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in {"style", "noscript", "svg"} and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def extract_text(raw: bytes) -> str:
    parser = _Text()
    parser.feed(raw.decode("utf-8", "replace"))
    return re.sub(r"\s+", " ", " ".join(parser.parts))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def urls() -> list[str]:
    found: list[str] = []
    with (ROOT / "data" / "sources.csv").open(encoding="utf-8") as handle:
        found += [row["url"] for row in csv.DictReader(handle)]
    with (ROOT / "data" / "plans.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            found += [row["source"], row["source_2"]]
    return sorted({u for u in found if u.startswith("https://")})


def slug(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:16]


def fetch(url: str) -> dict:
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT, "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"})
    captured = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            return {"captured_at_utc": captured, "http_status": response.status,
                    "final_url": response.geturl(), "raw": response.read()}
    except urllib.error.HTTPError as exc:
        return {"captured_at_utc": captured, "http_status": exc.code, "final_url": url, "raw": exc.read() or b""}
    except Exception as exc:  # network failure is recorded, not hidden
        return {"captured_at_utc": captured, "http_status": 0, "final_url": url,
                "raw": b"", "error": type(exc).__name__}


def price_patterns(value: str) -> list[str]:
    """Printed forms of a price: 9.99 -> '9.99'; 120.0 -> '$120', '120 USD', '120.00'."""
    amount = Decimal(value)
    if amount <= 0:
        return []
    if amount == amount.to_integral():
        whole = str(int(amount))
        return [rf"\$\s?{whole}(?![\d.,])", rf"\$\s?{whole}\.00\b", rf"\b{whole}(\.00)?\s?(USD|US\$)"]
    forms = {format(amount.normalize(), "f"), format(amount.quantize(Decimal("0.01")), "f")}
    if amount.quantize(Decimal("0.01")) != amount:  # derived values such as 8.1658 are never printed
        return [rf"(?<![\d.]){re.escape(format(amount.quantize(Decimal('0.01')), 'f'))}(?!\d)"]
    return [rf"(?<![\d.]){re.escape(form)}(?!\d)" for form in sorted(forms, key=len, reverse=True)]


# A plan price is never a per-unit or pack price: "$10/500 min", "$10 per 500 extra minutes", "$10/hr" (1.4.2).
PACK_AFTER = re.compile(r"\s?(?:/|per)\s?(?:[\d,.]+\s?k?\s?)?(?:extra\s+|additional\s+)?"
                        r"(?:min|mins|minutes?|hr|hrs|hours?)\b", re.I)


def is_pack_price(text: str, match: re.Match) -> bool:
    return bool(PACK_AFTER.match(text, match.end()))


def check(text: str, value: str, plan: str | None = None, names: dict | None = None) -> tuple[str, str]:
    """Is the price printed? The excerpt comes from the occurrence printed for `plan` if there is one (1.4.2)."""
    matches = [m for pattern in price_patterns(value) for m in re.finditer(pattern, text) if not is_pack_price(text, m)]
    match = pick(text, matches, plan, names)
    if match:
        start, end = max(0, match.start() - 45), min(len(text), match.end() + 45)
        return "found", text[start:end].strip()
    return "not_found", ""


def load_offline() -> dict[str, str]:
    """Re-run the price checks from the stored local copies without fetching again."""
    texts = {}
    with (OUT / "capture_manifest.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            text = (ROOT / row["local_copy"] / "text.txt").read_text(encoding="utf-8")
            if sha(text.encode("utf-8")) != row["text_sha256"]:
                raise SystemExit(f"local copy does not match manifest: {row['url']}")
            texts[row["url"]] = text if 200 <= int(row["http_status"]) < 300 else ""
    return texts


def browser_confirmations() -> dict[tuple, dict]:
    path = OUT / "browser_checks.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as handle:
        return {(r["provider"], r["plan"], r["billing"], r["field"]): r for r in csv.DictReader(handle)}


def main() -> int:
    LOCAL.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    offline = "--offline" in sys.argv
    texts: dict[str, str] = load_offline() if offline else {}
    manifest = []
    for url in ([] if offline else urls()):
        result = fetch(url)
        raw = result["raw"]
        text = extract_text(raw) if raw else ""
        folder = LOCAL / slug(url)
        folder.mkdir(exist_ok=True)
        (folder / "raw.bin").write_bytes(raw)
        (folder / "text.txt").write_text(text, encoding="utf-8", newline="\n")
        texts[url] = text if 200 <= result["http_status"] < 300 else ""
        manifest.append({
            "url": url, "captured_at_utc": result["captured_at_utc"], "http_status": result["http_status"],
            "final_url": result["final_url"], "raw_bytes": len(raw), "raw_sha256": sha(raw),
            "text_chars": len(text), "text_sha256": sha(text.encode("utf-8")),
            "local_copy": f"evidence-local/{slug(url)}/", "method": "HTTP GET, no login, no cookies, Accept-Language en-US",
            "egress": EGRESS, "error": result.get("error", ""),
        })
        print(result["http_status"], len(raw), url, file=sys.stderr)

    checks = []
    browser = browser_confirmations()
    with (ROOT / "data" / "plans.csv").open(encoding="utf-8") as handle:
        plan_rows = list(csv.DictReader(handle))
    names = provider_names(plan_rows)
    for row in plan_rows:
        sources = [u for u in (row["source"], row["source_2"]) if u.startswith("https://")]
        results = {}
        for field in ("monthly_usd", "upfront_usd"):
            value = row[field]
            if not value or Decimal(value) <= 0:
                continue
            status, excerpt, where = "no_capture", "", ""
            for url in sources:
                if texts.get(url):
                    status, excerpt = check(texts[url], value, row["plan"], names[row["provider"]])
                    where = url
                    if status == "found":
                        break
            results[field] = [status, excerpt, where]
        # An annual row prints either the invoice or a monthly equivalent; the other is derived.
        monthly, upfront = results.get("monthly_usd"), results.get("upfront_usd")
        if row["billing"] == "annual" and monthly and upfront:
            if monthly[0] == "not_found" and upfront[0] == "found":
                monthly[0] = "derived_upfront_div_12"
            elif upfront[0] == "not_found" and monthly[0] == "found":
                upfront[0] = "derived_12x_printed_monthly_equivalent"
        for field, (status, excerpt, where) in results.items():
            if status == "not_found":
                status = "not_in_static_html"
            confirmed = browser.get((row["provider"], row["plan"], row["billing"], field))
            if status in {"not_in_static_html", "no_capture"} and confirmed:
                status, excerpt, where = "found_in_rendered_page", confirmed["excerpt"], confirmed["url"]
            checks.append({"provider": row["provider"], "plan": row["plan"], "billing": row["billing"],
                           "field": field, "value_usd": row[field], "result": status,
                           "checked_url": where, "excerpt": excerpt})
    if manifest:
        with (OUT / "capture_manifest.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(manifest[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(manifest)
    with (OUT / "price_checks.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(checks[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(checks)
    counts: dict[str, int] = {}
    for row in checks:
        counts[row["result"]] = counts.get(row["result"], 0) + 1
    print(f"{len(manifest) or len(texts)} URLs {'re-checked offline' if offline else 'captured'}; price checks: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
