"""Static SEO, structured-data and accessibility checks of report/index.html (added in 1.4.0).

Checks what can be verified from the HTML alone. It does not replace a screen-reader test, a
colour-contrast audit of the live site or search-engine indexing; those are listed as not checked.
Output: results/page_checks.csv (check, result, detail). Exits non-zero if any check fails.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import build
from package import SITE_FILES

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = "https://longscribe.com/research/ai-transcription-pricing-benchmark/"


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.ids: list[str] = []
        self.headings: list[int] = []
        self.links: list[tuple[str, str]] = []
        self.imgs_without_alt = 0
        self.tables = self.tables_labelled = 0
        self.th = self.th_scoped = 0
        self.html_lang = ""
        self.meta: dict[str, str] = {}
        self.canonical = ""
        self.title = ""
        self.ld: list[str] = []
        self._in = ""
        self._buf = ""
        self._link_href = None
        self._link_label = ""
        self._link_text = ""
        self.empty_links = 0
        self.buttons_without_name = 0
        self.inputs = self.inputs_labelled = 0
        self.label_for: set[str] = set()
        self.input_ids: list[str] = []
        self.in_label = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "html":
            self.html_lang = a.get("lang", "")
        if tag == "meta" and a.get("name"):
            self.meta[a["name"]] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if tag in ("title", "script") or re.fullmatch(r"h[1-6]", tag):
            self._in, self._buf = tag + ("|ld" if a.get("type") == "application/ld+json" else ""), ""
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag == "img" and not a.get("alt") and a.get("alt") != "":
            self.imgs_without_alt += 1
        if tag == "table":
            self.tables += 1
            self.tables_labelled += bool(a.get("aria-label") or a.get("aria-labelledby"))
        if tag == "caption":
            self.tables_labelled += 1
        if tag == "th":
            self.th += 1
            self.th_scoped += bool(a.get("scope"))
        if tag == "a" and a.get("href") is not None:
            self._link_href, self._link_label, self._link_text = a["href"], a.get("aria-label", ""), ""
        if tag == "button":
            self._in, self._buf = "button|" + (a.get("aria-label") or ""), ""
        if tag == "label":
            self.in_label += 1
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden",):
            self.inputs += 1
            if a.get("aria-label") or a.get("aria-labelledby") or self.in_label:
                self.inputs_labelled += 1
            elif a.get("id"):
                self.input_ids.append(a["id"])
        if tag == "label" and a.get("for"):
            self.label_for.add(a["for"])

    def handle_endtag(self, tag):
        if tag == "label":
            self.in_label -= 1
        if tag == "a" and self._link_href is not None:
            if not (self._link_text.strip() or self._link_label):
                self.empty_links += 1
            self.links.append((self._link_href, self._link_text.strip()))
            self._link_href = None
        if self._in.startswith("button") and tag == "button":
            if not (self._buf.strip() or self._in.split("|", 1)[1]):
                self.buttons_without_name += 1
            self._in = ""
        if self._in.startswith(tag):
            if tag == "title":
                self.title = self._buf.strip()
            if self._in == "script|ld":
                self.ld.append(self._buf)
            self._in = ""

    def handle_data(self, data):
        if self._in:
            self._buf += data
        if self._link_href is not None:
            self._link_text += data


def main() -> int:
    html = (ROOT / "report" / "index.html").read_text(encoding="utf-8")
    p = Page()
    p.feed(html)
    checks = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append(dict(check=name, result="pass" if ok else "fail", detail=detail))

    check("html lang attribute", p.html_lang == "en", p.html_lang)
    check("title length 30-70 characters", 30 <= len(p.title) <= 70, f"{len(p.title)}: {p.title}")
    desc = p.meta.get("description", "")
    check("meta description 70-170 characters", 70 <= len(desc) <= 170, str(len(desc)))
    check("canonical URL", p.canonical == CANONICAL, p.canonical)
    check("not noindex", "noindex" not in p.meta.get("robots", "").lower(), p.meta.get("robots", ""))
    check("viewport meta", "width=device-width" in p.meta.get("viewport", ""), p.meta.get("viewport", ""))
    check("exactly one h1", p.headings.count(1) == 1, str(p.headings.count(1)))
    skips = [f"h{a}->h{b}" for a, b in zip(p.headings, p.headings[1:]) if b > a + 1]
    check("no skipped heading levels", not skips, ", ".join(skips))
    dupes = sorted({i for i in p.ids if p.ids.count(i) > 1})
    check("unique ids", not dupes, ", ".join(dupes))
    anchors = [h[1:] for h, _ in p.links if h.startswith("#") and len(h) > 1]
    missing = sorted({a for a in anchors if a not in p.ids})
    check("in-page links resolve", not missing, ", ".join(missing))
    check("links have accessible text", p.empty_links == 0, str(p.empty_links))
    check("buttons have accessible names", p.buttons_without_name == 0, str(p.buttons_without_name))
    unlabelled = p.inputs - p.inputs_labelled - sum(1 for i in p.input_ids if i in p.label_for)
    check("form controls labelled", unlabelled == 0, f"{p.inputs} controls, {unlabelled} unlabelled")
    check("images have alt text", p.imgs_without_alt == 0, str(p.imgs_without_alt))
    check("tables have a caption or label", p.tables_labelled >= p.tables, f"{p.tables_labelled}/{p.tables}")
    check("table headers have scope", p.th == p.th_scoped, f"{p.th_scoped}/{p.th}")
    site_names = set(SITE_FILES.values()) | {"SHA256SUMS"}
    local = sorted({re.sub(r"\?v=.*$", "", h) for h, _ in p.links
                    if not re.match(r"(https?:|mailto:|#|/)", h)})
    check("every linked download is exported", all(h in site_names for h in local),
          ", ".join(h for h in local if h not in site_names))
    unversioned = [h for h, _ in p.links if h in site_names and h != "SHA256SUMS"]
    check("downloads carry ?v=<version> (CDN cache)", not unversioned, ", ".join(unversioned[:5]))
    graph = {}
    try:
        for block in p.ld:
            for item in json.loads(block).get("@graph", []):
                graph[item["@type"]] = item
        ld_ok = True
    except (ValueError, KeyError):
        ld_ok = False
    check("JSON-LD parses", ld_ok)
    need = {"TechArticle", "Dataset", "FAQPage", "BreadcrumbList"}
    check("JSON-LD types", need <= set(graph), ", ".join(sorted(set(graph))))
    ds = graph.get("Dataset", {})
    check("Dataset version matches release", ds.get("version") == build.VERSION, str(ds.get("version")))
    check("Dataset license", "creativecommons.org/licenses/by/4.0" in json.dumps(ds.get("license", "")), "")
    dist = [d.get("contentUrl", "") for d in ds.get("distribution", [])]
    check("Dataset distribution files exported", all(u.rsplit("/", 1)[-1].split("?")[0] in site_names for u in dist),
          f"{len(dist)} files")
    faq = graph.get("FAQPage", {}).get("mainEntity", [])
    check("FAQ answers present", bool(faq) and all(q.get("acceptedAnswer", {}).get("text") for q in faq), str(len(faq)))
    for name in ("not checked: colour contrast on the live site", "not checked: screen-reader walkthrough",
                 "not checked: search-engine indexing and rich-result eligibility"):
        checks.append(dict(check=name, result="not_checked", detail="see the release's site checklist"))
    with (ROOT / "results" / "page_checks.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["check", "result", "detail"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(checks)
    failed = [c for c in checks if c["result"] == "fail"]
    print(f"page_checks.csv: {sum(c['result'] == 'pass' for c in checks)} pass, {len(failed)} fail")
    for c in failed:
        print("  FAIL", c["check"], c["detail"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
