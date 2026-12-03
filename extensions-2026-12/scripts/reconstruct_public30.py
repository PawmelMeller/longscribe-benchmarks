#!/usr/bin/env python3
"""Rebuild the public30 test set from the publishers' own sources and verify every SHA-256 in the manifest.

Standalone: Python standard library plus the `ffmpeg` executable (FLAC decoding and the optional MP3 step).
No LongScribe code is needed. Sources:
  - LibriSpeech test-clean / test-other tarballs (OpenSLR SLR12)
  - AMI Mix-Headset WAVs and ICSI interaction WAVs (University of Edinburgh), fetched as exact HTTP byte ranges
  - AMI manual annotations 1.6.2 and ICSI core NXT 1.0 (University of Edinburgh)

Usage:
  python reconstruct_public30.py --manifest dataset_manifest.public30.json --cache CACHE --out OUT [--mp3]

CACHE may already hold test-clean.tar.gz, test-other.tar.gz, ami_public_manual_1.6.2.zip and ICSI_core_NXT.zip
(each is hash-checked); missing files are downloaded. OUT receives clips/, references/, the combined WAV and
verification.json. Exit code 0 only if every required artefact matches its manifest hash.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SAMPLE_RATE = 16000
GAP_SECONDS = 2.0
TURN_GAP_SECONDS = 1.0
UA = "public30-reconstruction/1.0 (benchmark reproduction)"
ALLOWED_HOSTS = {"www.openslr.org", "openslr.org", "us.openslr.org", "groups.inf.ed.ac.uk"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _open(req: Request, attempts: int = 6):
    for i in range(attempts):
        try:
            return urlopen(req, timeout=120)
        except HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == attempts - 1:
                raise
        except (TimeoutError, URLError):
            if i == attempts - 1:
                raise
        time.sleep(5 * 2 ** i)
    raise AssertionError


def download(url: str, dest: Path, expect_sha: str) -> Path:
    if dest.is_file() and file_sha(dest) == expect_sha:
        return dest
    host = url.split("/")[2]
    if host not in ALLOWED_HOSTS:
        raise SystemExit(f"refusing non-publisher host {host}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with _open(Request(url, headers={"User-Agent": UA})) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    if file_sha(tmp) != expect_sha:
        tmp.unlink()
        raise SystemExit(f"downloaded file hash mismatch: {url}")
    tmp.replace(dest)
    return dest


def fetch_range(url: str, lo: int, hi: int, etag: str | None) -> tuple[bytes, str | None]:
    host = url.split("/")[2]
    if host not in ALLOWED_HOSTS:
        raise SystemExit(f"refusing non-publisher host {host}")
    headers = {"Range": f"bytes={lo}-{hi}", "Accept-Encoding": "identity", "User-Agent": UA}
    with _open(Request(url, headers=headers)) as r:
        if r.status != 206:
            raise ValueError(f"no HTTP 206 for {url}")
        data = r.read(hi - lo + 2)
        if len(data) != hi - lo + 1:
            raise ValueError(f"range length {len(data)} != {hi - lo + 1} for {url}")
        return data, r.headers.get("ETag")


def wav_bytes(pcm: bytes) -> bytes:
    return (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt "
            + struct.pack("<IHHIIHH", 16, 1, 1, SAMPLE_RATE, SAMPLE_RATE * 2, 2, 16)
            + b"data" + struct.pack("<I", len(pcm)) + pcm)


def flac_to_pcm(flac: bytes) -> bytes:
    return subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar",
                           str(SAMPLE_RATE), "pipe:1"], input=flac, check=True, capture_output=True).stdout


# --- reference construction (identical rules to protocol v3.1, Addenda A and B) ---

def spelled_letters(token: str) -> str:
    return token.replace("_", "") if re.fullmatch(r"(?:[A-Za-z]_)+", token) else token


def nxt_words(zf: zipfile.ZipFile, corpus: str, meeting: str, start: float, end: float) -> list[dict]:
    prefix = f"words/{meeting}." if corpus == "ami_corpus" else f"ICSI/Words/{meeting}."
    members = sorted(n for n in zf.namelist() if n.startswith(prefix) and n.endswith(".words.xml"))
    inside = []
    for member in members:
        speaker = Path(member).name.split(".")[1]
        for node in ET.fromstring(zf.read(member)).iter():
            if node.tag.rsplit("}", 1)[-1] != "w":
                continue
            try:
                a, b = float(node.attrib["starttime"]), float(node.attrib["endtime"])
            except (KeyError, ValueError):
                continue
            token = (node.text or "").strip()
            if not token or not a < b or node.attrib.get("punc") == "true":
                continue
            if start <= a and b <= end:
                if node.attrib.get("trunc") == "true" or token.endswith("-"):
                    continue
                inside.append({"speaker": speaker, "start": round(a - start, 3), "end": round(b - start, 3),
                               "word": token})
    inside.sort(key=lambda r: (r["start"], r["end"], r["speaker"]))
    return inside


def turn_ordered_reference(words: list[dict]) -> str:
    turns, open_turn = [], {}
    for w in sorted(words, key=lambda r: (r["start"], r["end"])):
        t = open_turn.get(w["speaker"])
        if t is not None and w["start"] - t["end"] < TURN_GAP_SECONDS:
            t["words"].append(spelled_letters(w["word"]))
            t["end"] = max(t["end"], w["end"])
            continue
        t = {"speaker": w["speaker"], "start": w["start"], "end": w["end"], "words": [spelled_letters(w["word"])]}
        turns.append(t)
        open_turn[w["speaker"]] = t
    turns.sort(key=lambda t: (t["start"], t["speaker"]))
    return " ".join(" ".join(t["words"]) for t in turns)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--mp3", action="store_true", help="also encode the upload MP3 and compare its hash")
    a = ap.parse_args()
    man = json.loads(a.manifest.read_text(encoding="utf-8"))
    a.cache.mkdir(parents=True, exist_ok=True)
    (a.out / "clips").mkdir(parents=True, exist_ok=True)
    (a.out / "references").mkdir(parents=True, exist_ok=True)
    src = man["source_archives"]
    report = {"manifest_sha256": file_sha(a.manifest), "checks": []}

    def check(kind: str, name: str, got: str, want: str, required: bool = True):
        ok = got == want
        report["checks"].append({"kind": kind, "name": name, "ok": ok, "required": required})
        print(f"{'OK ' if ok else 'BAD'} {kind:10s} {name}")
        return ok

    archives = {}
    for key, fname in (("ami_manual_annotations_1.6.2", "ami_public_manual_1.6.2.zip"),
                       ("icsi_core_nxt_1.0", "ICSI_core_NXT.zip")):
        p = download(src[key]["url"], a.cache / fname, src[key]["sha256"])
        archives[key] = zipfile.ZipFile(p)
    libri = {}
    for key, fname in (("librispeech_test_clean", "test-clean.tar.gz"), ("librispeech_test_other", "test-other.tar.gz")):
        libri[key] = download(src[key]["url"], a.cache / fname, src[key]["sha256"])

    # LibriSpeech members (one streaming pass per tarball).
    need = {c["source_member"]: c for c in man["clips"] if c["group"].startswith("librispeech")}
    trans_need = {str(Path(m).parent / f"{Path(m).parent.parent.name}-{Path(m).parent.name}.trans.txt").replace("\\", "/")
                  for m in need}
    found, trans = {}, {}
    for key, tgz in libri.items():
        with tarfile.open(tgz, "r:gz") as tf:
            for m in tf:
                if m.name in need:
                    found[m.name] = tf.extractfile(m).read()
                elif m.name in trans_need:
                    trans[m.name] = tf.extractfile(m).read().decode("utf-8")

    pcms = []
    gap = b"\x00\x00" * int(GAP_SECONDS * SAMPLE_RATE)
    for c in man["clips"]:
        if c["group"].startswith("librispeech"):
            flac = found[c["source_member"]]
            check("flac", c["clip_id"], sha(flac), c["source_flac_sha256"])
            pcm = flac_to_pcm(flac)
            tpath = str(Path(c["source_member"]).parent / (Path(c["source_member"]).parent.parent.name + "-" +
                                                         Path(c["source_member"]).parent.name + ".trans.txt")).replace("\\", "/")
            refs = dict(line.partition(" ")[::2] for line in trans[tpath].splitlines())
            ref_text = refs[c["source_id"]]
        else:
            lo, hi = c["source_byte_range"]
            pcm, etag = fetch_range(c["source_audio_url"], lo, hi, c.get("source_etag"))
            if etag != c.get("source_etag"):
                report["checks"].append({"kind": "etag", "name": c["clip_id"], "ok": False, "required": False,
                                         "note": f"server ETag {etag} differs from recorded {c.get('source_etag')}"})
            zf = archives["ami_manual_annotations_1.6.2" if c["group"] == "ami_corpus" else "icsi_core_nxt_1.0"]
            ref_text = turn_ordered_reference(nxt_words(zf, c["group"], c["session"], c["source_start_s"],
                                                        c["source_end_s"]))
        wav = wav_bytes(pcm)
        (a.out / "clips" / f"{c['clip_id']}.wav").write_bytes(wav)
        check("clip_wav", c["clip_id"], sha(wav), c["clip_wav_sha256"])
        ref_bytes = (ref_text.strip() + "\n").encode("utf-8")
        (a.out / "references" / Path(c["reference_file"]).name).write_bytes(ref_bytes)
        check("reference", c["clip_id"], sha(ref_bytes), c["reference_sha256"])
        pcms.append(pcm)

    combined = gap.join(pcms)
    cw = wav_bytes(combined)
    cpath = a.out / man["combined_wav"]["file"]
    cpath.write_bytes(cw)
    check("combined", cpath.name, sha(cw), man["combined_wav"]["sha256"])

    if a.mp3:
        mp3 = a.out / man["upload_file"]["file"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(cpath), "-c:a", "libmp3lame", "-b:a", "48k",
                        "-ac", "1", "-ar", "16000", "-map_metadata", "-1", "-fflags", "+bitexact",
                        "-flags:a", "+bitexact", str(mp3)], check=True)
        ver = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
        check("mp3", f"{mp3.name} ({ver})", file_sha(mp3), man["upload_file"]["sha256"], required=False)

    required_ok = all(c["ok"] for c in report["checks"] if c["required"])
    report["required_ok"] = required_ok
    report["summary"] = {k: sum(1 for c in report["checks"] if c["kind"] == k and c["ok"]) for k in
                         {c["kind"] for c in report["checks"]}}
    (a.out / "verification.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print("ALL REQUIRED ARTEFACTS VERIFIED" if required_ok else "VERIFICATION FAILED")
    return 0 if required_ok else 1


if __name__ == "__main__":
    sys.exit(main())
