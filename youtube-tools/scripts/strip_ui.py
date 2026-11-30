#!/usr/bin/env python3
"""Derive a text-only hypothesis from a copied-text or TXT export (amendment v1.1.0).

Removes only lines that carry no spoken words: header comment lines starting with '#', bare timestamps
(e.g. '0:04', '00:00:02.399', '[00:01:02]'), spoken-time labels shown by YouTube's panel (e.g. '4 sekundy',
'1 minuta i 3 sekundy'), and leading timestamps at the start of a text line. Word text is never changed.

Usage: python strip_ui.py <export> <hypothesis.txt>
"""
from __future__ import annotations

import re
import sys

TS = r"\[?\(?\d{1,2}(?::\d{2}){1,2}(?:[.,]\d{1,3})?\)?\]?"
ONLY_TS = re.compile(rf"^\s*{TS}(?:\s*(?:-->|-|–)\s*{TS})?\s*$")
LEAD_TS = re.compile(rf"^\s*{TS}\s+")
TIME_LABEL = re.compile(r"^\s*(\d+\s+(godzin\w*|minut\w*|sekund\w*)(\s+i\s+)?)+\s*$", re.IGNORECASE)


def strip(text: str) -> str:
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith("#") or ONLY_TS.match(line) or TIME_LABEL.match(line) or not line.strip():
            continue
        out.append(LEAD_TS.sub("", line).strip())
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, encoding="utf-8-sig").read()
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(strip(text))
