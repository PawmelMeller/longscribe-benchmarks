#!/usr/bin/env python3
"""Build the public longscribe.com page from report/free-tools-benchmark.html.

Usage: python scripts/build_published_page.py <shell.html> <out_dir>

<shell.html> is an existing longscribe.com research page (site header, footer
and base styles). The report body is moved into that shell unchanged apart
from publication metadata, so scripts/check_report_numbers.py can verify the
published page as well. Data files are copied next to index.html.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report" / "free-tools-benchmark.html"
SLUG = "free-ai-transcription-benchmark"
URL = f"https://longscribe.com/research/{SLUG}/"
REPO = "https://github.com/PawmelMeller/longscribe-benchmarks"
RELEASE = "free-ai-transcription-benchmark-2026-v1.0.0"
PUBLISHED = "2026-11-30"
TITLE = "Best Free AI Transcription Tools (2026): Tested and Compared"
H1 = "Free AI Transcription Tools Benchmark 2026"
DESCRIPTION = ("Compare free AI transcription tools on real audio in English, Spanish and Polish: measured word error "
               "rates, 23 and 60 minute recordings, verified free limits and exports, with open benchmark data.")

CSS = """
    .report .kicker { display:inline-block; margin-bottom:1rem; padding:.28rem .7rem; border:1px solid var(--line); border-radius:99px; font-size:.78rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
    .report .status { display:inline-block; margin-top:.4rem; font-size:.85rem; font-weight:600; color:var(--muted); }
    .report .subtitle { font:700 1.2rem "Manrope", sans-serif; color:var(--muted); margin:.2em 0 .8em; }
    .report section { margin-top:2.5rem; }
    .report section > h2 { padding-bottom:.45rem; border-bottom:1px solid var(--line); }
    .report h3 { font:700 1.08rem "Manrope", sans-serif; margin:1.4em 0 .3em; }
    .report .box { background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:1rem 1.2rem; box-shadow:var(--shadow); }
    .report section.box > h3:first-child { margin-top:0; }
    .report .box.disc { border-left:4px solid var(--coral); }
    .report .small { font-size:.92rem; } .report .muted { color:var(--muted); }
    .report .scroll { overflow-x:auto; margin:1rem 0 .7rem; border:1px solid var(--line); border-radius:12px; background:var(--surface); }
    .report table { border-collapse:collapse; width:100%; font-size:.93rem; font-variant-numeric:tabular-nums; }
    .report th, .report td { border-bottom:1px solid var(--line); padding:.6rem .8rem; text-align:left; vertical-align:top; }
    .report th { background:var(--surface-soft); font-size:.78rem; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); }
    .report tr:last-child td { border-bottom:0; }
    .report td.n, .report th.n { text-align:right; white-space:nowrap; }
    .report tr.sep td { background:var(--surface-soft); color:var(--muted); font-size:.78rem; font-weight:700; text-transform:uppercase; letter-spacing:.06em; }
    .report .tag { font-size:.78rem; font-weight:700; border-radius:99px; padding:.1rem .6rem; background:var(--surface-soft); border:1px solid var(--line); white-space:nowrap; }
    .report .tag.w, .report .tag.b { background:var(--coral-soft); }
    .report .bars { display:grid; gap:.55rem; margin:1rem 0; }
    .report .bar { display:grid; grid-template-columns:minmax(130px,220px) 1fr 4.2rem; gap:.75rem; align-items:center; font-size:.93rem; }
    .report .bar .t { height:.8rem; background:var(--surface-soft); border:1px solid var(--line); border-radius:99px; overflow:hidden; }
    .report .bar .t i { display:block; height:100%; background:var(--ink); border-radius:99px; }
    .report .bar.x .t i { background:var(--coral); } .report .bar.o .t i { background:var(--muted); opacity:.6; }
    .report .bar b { text-align:right; font-variant-numeric:tabular-nums; }
    .report .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:.8rem; }
    .report .grid .box h3 { margin:0; font:600 .9rem "DM Sans", sans-serif; color:var(--muted); }
    .report .big { font:800 2rem "Manrope", sans-serif; letter-spacing:-.01em; }
    .report code { font-size:.88em; overflow-wrap:anywhere; background:var(--surface-soft); border:1px solid var(--line); padding:.05em .35em; border-radius:5px; }
    .report ul { padding-left:1.2rem; } .report li + li { margin-top:.3rem; }
    nav[aria-label="On this page"] { position:sticky; top:0; z-index:5; background:color-mix(in srgb, var(--cream) 92%, transparent); backdrop-filter:blur(8px); border-bottom:1px solid var(--line); margin:1rem -.5rem 0; padding:.35rem .5rem; }
    nav[aria-label="On this page"] ul { display:flex; overflow-x:auto; gap:.3rem; list-style:none; padding:0; margin:0; }
    nav[aria-label="On this page"] a { display:block; white-space:nowrap; padding:.35rem .85rem; border-radius:99px; text-decoration:none; font-size:.9rem; font-weight:600; color:var(--muted); }
    @media (max-width:40rem) { .report .bar { grid-template-columns:1fr 3.6rem; } .report .bar .t { grid-column:1/-1; order:3; } }
"""

QUICK = """
<section id="quick-answers" aria-labelledby="quick-answers-h">
  <h2 id="quick-answers-h">Quick answers from our benchmark</h2>
  <div class="scroll"><table>
    <tr><th>Question</th><th>Measured result (tests 29 and 30 November 2026)</th></tr>
    <tr><td>Lowest word error rate on the 60 minute English recording?</td><td>Clipchamp: 7.0% WER, complete transcript</td></tr>
    <tr><td>Lowest word error rate on the 23 minute English recording?</td><td>Clipchamp: 22.1%, then TurboScribe 22.7% and Faster-Whisper small 23.3%</td></tr>
    <tr><td>Which free plan rejected a file just over 30 minutes?</td><td>Whisper Web rejected our 30:01 file and accepted 29:59</td></tr>
    <tr><td>What did TurboScribe do with a 30:01 file?</td><td>Accepted it and cut it at 30:00; only trailing silence was lost</td></tr>
    <tr><td>Did every free tool transcribe a full hour?</td><td>No. Riverside accepted the 60 minute file, but 52% of the reference words were missing</td></tr>
    <tr><td>How long do local tools take for 60 minutes?</td><td>10 to 49 minutes on a laptop CPU (AMD Ryzen 3 5300U, 4 threads)</td></tr>
  </table></div>
  <p class="small muted">LongScribe published this benchmark and is excluded from every ranking. Details, confidence intervals and limitations are in the sections below.</p>
</section>
"""

OWN = """
<section id="publisher-results" aria-labelledby="publisher-results-h">
  <h2 id="publisher-results-h">What this benchmark revealed about our own product</h2>
  <p>The benchmark exposed a defect in LongScribe's speech detection: it could skip quiet speech that sits next to louder audio, so parts of a recording never reached transcription. On the English test clip LongScribe returned 4 of 11 sentences (65.0% WER), and on the 60 minute file 61.9% WER with most words missing.</p>
  <p>After we found and fixed the cause, administrator-account checks on the same files gave 13.7% WER (English clip, all sentences present) and 12.5% on the 60 minute file (complete). These post-fix results are shown separately and are excluded from the ranking; the original results stay unchanged in the tables above (deviations D-022 to D-025).</p>
</section>
"""


def text_between(page: str, start: str, end: str) -> str:
    return page.split(start, 1)[1].split(end, 1)[0]


def main() -> int:
    shell_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    shell = shell_path.read_text(encoding="utf-8")
    report = REPORT.read_text(encoding="utf-8")
    body = text_between(report, "<main>", "</main>")
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', report, re.S).group(1))

    # --- publication edits on the report body ---
    reps = [
        ('<div class="kicker">Publisher-run benchmark &middot; Draft</div>', '<div class="kicker">Research &middot; Benchmark</div>'),
        ("<h1>Free AI Transcription Tools Benchmark 2026: Accuracy, Verified Free Limits and Export Restrictions</h1>",
         f'<h1>{H1}</h1>\n  <p class="subtitle">Accuracy, verified free limits and export restrictions</p>'),
        ('<span class="status">Results frozen 30 November 2026 &middot; not yet published</span>',
         f'<span class="status">Published <time datetime="{PUBLISHED}">30 November 2026</time> &middot; protocol v1.0.0 &middot; results frozen 30 November 2026</span>'),
        ("<li><b>Licence of this benchmark's own material:</b> pending owner approval before publication. Third-party audio, reference transcripts, product-generated transcripts and screenshots are excluded from any blanket licence.</li>",
         "<li><b>Licence:</b> original benchmark results, tables, this report and metadata are available under CC BY 4.0 to the extent that LongScribe holds the relevant rights; scoring code is MIT licensed. Third-party audio, reference transcripts, product-generated transcripts and screenshots are subject to their own rights and are not covered.</li>"),
    ]
    for old, new in reps:
        assert body.count(old) == 1, old[:60]
        body = body.replace(old, new)
    body = re.sub(r'<p class="small muted" style="margin-top:10px">Data and scripts:.*?</p>',
                  f'<p class="small muted" style="margin-top:10px">Data and scripts: <a href="{REPO}/tree/{RELEASE}/free-tools">public repository, release {RELEASE}</a>; downloads in <a href="#downloads">Downloads</a>. Tests ran on 29 and 30 November 2026.</p>',
                  body, flags=re.S)
    cite_old = re.search(r'<section id="cite">.*?</section>', body, re.S).group(0)
    downloads = f"""<section id="downloads" aria-labelledby="downloads-h">
  <h2 id="downloads-h">Downloads</h2>
  <ul>
    <li><a href="results.csv" download>results.csv</a> and <a href="results.json">results.json</a>: the 49 frozen runs with WER, S/D/I counts, completeness and ranking flags.</li>
    <li><a href="supplemental-longscribe.csv" download>supplemental-longscribe.csv</a>: LongScribe runs added after the freeze (D-022 to D-025), never ranked.</li>
    <li><a href="DEVIATIONS.md">DEVIATIONS.md</a>: every protocol deviation, D-001 to D-025. <a href="CITATION.cff" download>CITATION.cff</a>. <a href="checksums.sha256">checksums.sha256</a>.</li>
    <li><a href="{REPO}/tree/{RELEASE}/free-tools">Repository release {RELEASE}</a>: protocol, manifests, run records, scorer and checks.</li>
  </ul>
</section>

<section id="cite">
  <h2>Cite this benchmark</h2>
  <p class="small">LongScribe (2026). <i>Free AI Transcription Tools Benchmark 2026: Accuracy, Verified Free Limits and Export Restrictions.</i> Protocol v1.0.0, results frozen 30 November 2026 (tag <code>free-tools-results-frozen-20261130</code>), release {RELEASE}. {URL}</p>
</section>"""
    body = body.replace(cite_old, downloads)
    # quick answers after the disclosure box, own-product section before "Not tested"
    disc_end = re.search(r'<section class="box disc">.*?</section>', body, re.S).end()
    body = body[:disc_end] + "\n" + QUICK + body[disc_end:]
    nt = body.index("<section>\n  <h2>Not tested</h2>")
    body = body[:nt] + OWN + "\n" + body[nt:]
    onpage = """<nav aria-label="On this page"><ul>
  <li><a href="#quick-answers">Quick answers</a></li><li><a href="#test-b">23 min test</a></li><li><a href="#test-c">Long recordings</a></li>
  <li><a href="#test-a">Short clips</a></li><li><a href="#publisher-results">LongScribe</a></li><li><a href="#methodology">Method</a></li>
  <li><a href="#faq">FAQ</a></li><li><a href="#downloads">Data</a></li></ul></nav>"""
    body = body.replace("</header>", "</header>\n" + onpage, 1)
    for h2, anchor in (("Test B: a 23 minute English file", "test-b"), ("Test C: long recordings", "test-c"),
                       ("Test A: three short clips", "test-a"), ("Method and deviations", "methodology")):
        body = body.replace(f"<section>\n  <h2>{h2}</h2>", f'<section id="{anchor}">\n  <h2>{h2}</h2>', 1)

    # --- structured data ---
    graph = ld["@graph"]
    for node in graph:
        node["@id"] = URL + node["@id"]
        if node["@type"] == "Article":
            node.update({"@type": "TechArticle", "url": URL, "headline": TITLE, "datePublished": PUBLISHED,
                         "dateModified": PUBLISHED, "mainEntityOfPage": URL, "about": {"@id": URL + "#dataset"},
                         "license": "https://creativecommons.org/licenses/by/4.0/"})
        if node["@type"] == "Dataset":
            node.update({"url": URL, "datePublished": PUBLISHED, "isAccessibleForFree": True,
                         "license": "https://creativecommons.org/licenses/by/4.0/", "keywords": [
                             "speech recognition", "word error rate", "free transcription tools", "benchmark"],
                         "distribution": [
                             {"@type": "DataDownload", "name": "Frozen results CSV", "encodingFormat": "text/csv", "contentUrl": URL + "results.csv"},
                             {"@type": "DataDownload", "name": "Frozen results JSON", "encodingFormat": "application/json", "contentUrl": URL + "results.json"},
                             {"@type": "DataDownload", "name": "LongScribe supplemental results CSV", "encodingFormat": "text/csv", "contentUrl": URL + "supplemental-longscribe.csv"}]})
    ld_json = json.dumps(ld, indent=2, ensure_ascii=False)

    # --- shell ---
    head_end = shell.index("</head>")
    head = shell[:head_end]
    head = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{URL}">', head)
    head = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{DESCRIPTION}">', head)
    head = re.sub(r"<title>.*?</title>", f"<title>{TITLE}</title>", head)
    head = re.sub(r"<style>.*?</style>", "<style>\n" + CSS + "\n    .report { width: min(980px, calc(100% - 40px)); margin: 0 auto; padding: 44px 0 56px; position: relative; z-index: 1; font-size: 1.0625rem; line-height: 1.65; color: var(--ink); }\n    .report h1, .report h2 { font-family: \"Manrope\", sans-serif; font-weight: 800; color: var(--ink); }\n    .report h1 { margin: 0 0 .2em; font-size: clamp(2.1rem, 5.4vw, 3.4rem); line-height: 1.06; letter-spacing: -.035em; }\n    .report h2 { font-size: clamp(1.45rem, 3.4vw, 2rem); line-height: 1.2; margin: 0 0 .55em; letter-spacing: -.02em; }\n    .report p { max-width: 74ch; margin: .75em 0; }\n    .report a { color: var(--timestamp-ink); text-underline-offset: .18em; }\n  </style>", head, flags=re.S)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', '<script type="application/ld+json">\n' + ld_json + "\n  </script>", head, flags=re.S)
    site_header = text_between(shell, "<body>", '<main class="report">')
    footer = "  <footer" + text_between(shell, "<footer", "</footer>") + "</footer>"
    page = (head + "</head>\n<body>" + site_header + '<main class="report">\n<article>\n' + body.strip()
            + "\n</article>\n</main>\n" + footer + "\n</body>\n</html>\n")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(page, encoding="utf-8", newline="\n")

    # --- data files ---
    shutil.copyfile(ROOT / "results" / "final_results.csv", out_dir / "results.csv")
    shutil.copyfile(ROOT / "results" / "final_results.json", out_dir / "results.json")
    shutil.copyfile(ROOT / "DEVIATIONS.md", out_dir / "DEVIATIONS.md")
    rows = []
    for name, label in (("testA_longscribe_free_primary.csv", "D-022 Free, before fix"),
                        ("testA_longscribe_free_postfix_primary.csv", "D-023 Free, after first fix"),
                        ("testC_longscribe_admin_fast_postfix.csv", "D-024 admin, after first fix"),
                        ("testC_longscribe_admin_fast_vadfix.csv", "D-025 admin, after VAD fix")):
        with (ROOT / "results" / name).open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                test = r.get("test") or "A-" + r["lang"]
                wer = r.get("wer_pct") or round(float(r["wer"]) * 100, 1)
                rows.append({"test": test, "product": r["product"], "deviation": label, "ref_words": r["ref_words"],
                             "S": r["S"], "D": r["D"], "I": r["I"], "wer_pct": wer,
                             "ranked": "no"})
    with (out_dir / "supplemental-longscribe.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out_dir / "CITATION.cff").write_text(f"""cff-version: 1.2.0
message: "If you use these results, please cite this benchmark and credit the source corpora (FLEURS, LibriSpeech, AMI, ICSI)."
title: "Free AI Transcription Tools Benchmark 2026: Accuracy, Verified Free Limits and Export Restrictions"
type: dataset
authors:
  - name: LongScribe
version: "1.0.0"
date-released: "{PUBLISHED}"
url: "{URL}"
repository-code: "{REPO}"
license: CC-BY-4.0
abstract: >-
  Word error rates, completeness, free-plan limits and export behaviour of free AI transcription tools on
  English, Spanish and Polish recordings (FLEURS, public30) including 23 and 60 minute files. Protocol v1.0.0,
  results frozen 30 November 2026. LongScribe is the publisher and a participant; its results are never ranked.
keywords:
  - automatic speech recognition
  - word error rate
  - transcription benchmark
""", encoding="utf-8", newline="\n")
    sums = [f"{hashlib.sha256((out_dir / n).read_bytes()).hexdigest()}  {n}"
            for n in ("results.csv", "results.json", "supplemental-longscribe.csv", "DEVIATIONS.md", "CITATION.cff")]
    (out_dir / "checksums.sha256").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")
    print("wrote", out_dir, len(page), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
