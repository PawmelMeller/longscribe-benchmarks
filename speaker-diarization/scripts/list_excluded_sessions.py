"""List every AMI / ICSI session id mentioned in earlier LongScribe benchmark material.

Usage: python list_excluded_sessions.py <dir> [<dir> ...] > data/excluded_sessions.txt
Scans text files (md, json, csv, py, txt, yaml) under the given directories. Matching is case-insensitive;
output is sorted, canonical case (AMI upper-case prefix, ICSI 'B' + lower-case).
"""
import pathlib
import re
import sys

PAT = re.compile(r"\b((?:IS|ES|TS|IN|IB|EN)\d{4}[a-d]?|B[a-z]{2}\d{3})\b", re.IGNORECASE)
EXT = {".md", ".json", ".csv", ".py", ".txt", ".yaml", ".yml", ".tsv"}


def canon(s: str) -> str:
    if s[0] in "bB" and len(s) == 6:
        return "B" + s[1:3].lower() + s[3:]
    return s[:6].upper() + s[6:].lower()


def main(dirs):
    sys.stdout.reconfigure(newline="\n")  # LF output on every OS (checksums)
    found = set()
    for d in dirs:
        for p in pathlib.Path(d).rglob("*"):
            if p.suffix.lower() in EXT and p.is_file() and "speaker-diarization" not in p.parts:
                try:
                    text = p.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                found.update(canon(m) for m in PAT.findall(text))
    for s in sorted(found):
        print(s)


if __name__ == "__main__":
    main(sys.argv[1:])
