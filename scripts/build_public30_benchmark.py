#!/usr/bin/env python3
"""Build the public30 benchmark set (protocol v3.1, PROTOCOL_PUBLIC30.md).

Deterministic selection from official publisher sources, byte-exact audio,
publisher references, one combined WAV with 2.0 s silence gaps, and a manifest
with SHA-256 for every artifact. No transcription product is called here.

Usage:
  python scripts/build_public30_benchmark.py --cache .benchmark-cache/public30
(expects src/ with the two NXT zips and LibriSpeech test-clean/test-other
extracted under src/LibriSpeech/).
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.acquire_v3_icsi_http_byte_range_20261111 import (  # noqa: E402
    fetch_verified_range,
)
from scripts.acquire_v3_next12_ami_icsi_exact_ranges_20261113 import (  # noqa: E402
    BYTES_PER_SECOND, probe_original_wav_206,
)

SEED = "longscribe-public30-2026-11-28"
SAMPLE_RATE = 16000
GAP_SECONDS = 2.0
AMI_ZIP = ("ami_public_manual_1.6.2.zip",
           "b56e5babb2496b8795deeeda7e71178d7fbc9963f94276cf2a3f4b56ebbc9f9d",
           "https://groups.inf.ed.ac.uk/ami/AMICorpusAnnotations/ami_public_manual_1.6.2.zip")
ICSI_ZIP = ("ICSI_core_NXT.zip",
            "cf4860245b9ca9c9ed11a66e5a74cfea2a99a686a52f7580aa0a6bc2225895a9",
            "https://groups.inf.ed.ac.uk/ami/ICSICorpusAnnotations/ICSI_core_NXT.zip")
INTAKE = ROOT / "benchmarks/transcription/v3/research_intake_priority_100plus30_20261110.json"
OUT_DIR = ROOT / "benchmarks/transcription/v3/public30"
PER_GROUP = {"librispeech_test_clean": 5, "librispeech_test_other": 5,
             "ami_corpus": 10, "icsi_meeting_corpus": 10}
LIBRI_MIN_S, LIBRI_MAX_S = 12.0, 35.0
MIN_WINDOW_WORDS = 50
SESSION_RE = re.compile(r"\b((?:ES|IS|TS|EN|IB|IN)\d{4}[a-e]?|B[a-z]{2}\d{3})\b")
LIBRI_UTT_RE = re.compile(r"\b(\d{2,4})-\d{4,6}-\d{4}\b")
LICENCE = "CC BY 4.0"


def h(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def file_sha(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def exclusion_sets() -> tuple[set[str], set[str], list[str]]:
    """S0: sessions/speakers named in earlier LongScribe benchmark/research files."""
    files = [p for p in (
        list(ROOT.glob("benchmarks/transcription/**/*"))
        + list(ROOT.glob("scripts/*v3*")) + list(ROOT.glob("scripts/*benchmark*"))
        + list(ROOT.glob("tests/*v3*")))
        if p.is_file() and p.suffix in {".json", ".md", ".py", ".txt", ".csv", ".html"}
        and p.name != INTAKE.name and "public30" not in p.as_posix()]
    sessions: set[str] = set()
    speakers: set[str] = set()
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        sessions |= set(SESSION_RE.findall(text))
        speakers |= set(LIBRI_UTT_RE.findall(text))
    return sessions, speakers, sorted(p.relative_to(ROOT).as_posix() for p in files)


def nxt_words(zf: zipfile.ZipFile, corpus: str, meeting: str, start: float,
              end: float) -> tuple[list[dict], list[dict], int]:
    prefix = f"words/{meeting}." if corpus == "ami_corpus" else f"ICSI/Words/{meeting}."
    members = sorted(n for n in zf.namelist()
                     if n.startswith(prefix) and n.endswith(".words.xml"))
    if not members:
        raise ValueError(f"no NXT words for {meeting}")
    inside, edge, dropped_partial = [], [], 0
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
            row = {"speaker": speaker, "start": round(a - start, 3),
                   "end": round(b - start, 3), "word": token}
            if start <= a and b <= end:
                if node.attrib.get("trunc") == "true" or token.endswith("-"):
                    dropped_partial += 1
                    continue
                inside.append(row)
            elif a < end and b > start:
                edge.append(row)
    inside.sort(key=lambda r: (r["start"], r["end"], r["speaker"]))
    return inside, edge, dropped_partial


def _retry(fn, attempts: int = 6):
    """Retry transient publisher errors (HTTP 429/5xx, timeouts) with backoff."""
    for i in range(attempts):
        try:
            return fn()
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or i == attempts - 1:
                raise
        except (TimeoutError, URLError):
            if i == attempts - 1:
                raise
        time.sleep(5 * 2 ** i)
    raise AssertionError("unreachable")


def spelled_letters(token: str) -> str:
    """AMI writes spelled-out letters as L_C_D_; join them to LCD."""
    return token.replace("_", "") if re.fullmatch(r"(?:[A-Za-z]_)+", token) else token


TURN_GAP_SECONDS = 1.0


def turn_ordered_reference(words: list[dict]) -> str:
    """Group each speaker's words into turns (gap < 1.0 s), order turns by start.

    Word-by-word time ordering interleaves overlapping speakers, which no
    single-stream transcript can reproduce. Turn order follows the standard
    utterance-level references used for AMI/ICSI scoring.
    """
    turns: list[dict] = []
    open_turn: dict[str, dict] = {}
    for w in sorted(words, key=lambda r: (r["start"], r["end"])):
        t = open_turn.get(w["speaker"])
        if t is not None and w["start"] - t["end"] < TURN_GAP_SECONDS:
            t["words"].append(spelled_letters(w["word"]))
            t["end"] = max(t["end"], w["end"])
            continue
        t = {"speaker": w["speaker"], "start": w["start"], "end": w["end"],
             "words": [spelled_letters(w["word"])]}
        turns.append(t)
        open_turn[w["speaker"]] = t
    turns.sort(key=lambda t: (t["start"], t["speaker"]))
    return " ".join(" ".join(t["words"]) for t in turns)


def wav_bytes(pcm: bytes) -> bytes:
    return (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt "
            + struct.pack("<IHHIIHH", 16, 1, 1, SAMPLE_RATE, SAMPLE_RATE * 2, 2, 16)
            + b"data" + struct.pack("<I", len(pcm)) + pcm)


def meeting_clips(cache: Path, excluded_sessions: set[str], log: list[dict]) -> list[dict]:
    intake = json.loads(INTAKE.read_text(encoding="utf-8"))
    archives = {}
    for corpus, (name, digest, url) in (("ami_corpus", AMI_ZIP), ("icsi_meeting_corpus", ICSI_ZIP)):
        path = cache / "src" / name
        if file_sha(path) != digest:
            raise ValueError(f"{name} SHA-256 mismatch")
        archives[corpus] = (zipfile.ZipFile(path), name, digest, url)
    picked: list[dict] = []
    for corpus in ("ami_corpus", "icsi_meeting_corpus"):
        rows = [r for r in intake["rows"] if r["corpus"] == corpus]
        rows.sort(key=lambda r: h(f"{SEED}|{r['proposal_id']}"))
        zf, zname, zdigest, zurl = archives[corpus]
        used: set[str] = set()
        for r in rows:
            if len([p for p in picked if p["group"] == corpus]) == PER_GROUP[corpus]:
                break
            pid, meeting = r["proposal_id"], r["session"]
            if meeting in excluded_sessions:
                log.append({"candidate": pid, "skipped": "S0_seen_in_earlier_research"})
                continue
            if meeting in used:
                log.append({"candidate": pid, "skipped": "session_already_selected"})
                continue
            words, edge, partial = nxt_words(zf, corpus, meeting, r["start"], r["end"])
            if len(words) < MIN_WINDOW_WORDS:
                log.append({"candidate": pid, "skipped": f"only_{len(words)}_publisher_words"})
                continue
            url = (f"https://groups.inf.ed.ac.uk/ami/AMICorpusMirror/amicorpus/HeadsetAudio/{meeting}.Mix-Headset.wav"
                   if corpus == "ami_corpus"
                   else f"https://groups.inf.ed.ac.uk/ami/ICSIsignals/NXT/{meeting}.interaction.wav")
            try:
                _first, total, etag, layout = _retry(lambda: probe_original_wav_206(url))
                seconds = r["end"] - r["start"]
                lo = layout["pcm_start_offset"] + r["start"] * BYTES_PER_SECOND
                hi = lo + seconds * BYTES_PER_SECOND - 1
                if hi >= layout["pcm_start_offset"] + layout["data_length"]:
                    raise ValueError("window beyond end of source audio")
                pcm, etag2 = _retry(lambda: fetch_verified_range(
                    url, lo, hi, total=total, match_etag=etag))
                if etag2 != etag or len(pcm) != seconds * BYTES_PER_SECOND:
                    raise ValueError("source changed during fetch")
            except Exception as exc:  # logged, then next candidate (protocol rule)
                log.append({"candidate": pid, "skipped": f"audio_fetch_failed: {exc}"})
                continue
            used.add(meeting)
            picked.append({
                "group": corpus, "source_id": pid, "session": meeting,
                "source_start_s": r["start"], "source_end_s": r["end"],
                "source_audio_url": url, "source_etag": etag,
                "source_byte_range": [lo, hi], "pcm": pcm,
                "reference": turn_ordered_reference(words),
                "reference_words_raw": len(words),
                "edge_words_not_scored": len(edge),
                "partial_words_not_scored": partial,
                "speakers_in_reference": sorted({w["speaker"] for w in words}),
                "annotation_archive": zname, "annotation_archive_sha256": zdigest,
                "annotation_archive_url": zurl,
            })
    return picked


def flac_seconds(path: Path) -> float:
    data = path.read_bytes()[:42]
    if data[:4] != b"fLaC":
        raise ValueError(f"not FLAC: {path}")
    info = int.from_bytes(data[18:26], "big")
    rate = info >> 44
    samples = info & ((1 << 36) - 1)
    return samples / rate


def libri_clips(cache: Path, excluded_speakers: set[str], log: list[dict]) -> list[dict]:
    picked: list[dict] = []
    for subset, group in (("test-clean", "librispeech_test_clean"),
                          ("test-other", "librispeech_test_other")):
        base = cache / "src" / "LibriSpeech" / subset
        speakers = sorted(p.name for p in base.iterdir() if p.is_dir())
        speakers.sort(key=lambda s: h(f"{SEED}|{subset}|{s}"))
        for spk in speakers:
            if len([p for p in picked if p["group"] == group]) == PER_GROUP[group]:
                break
            if spk in excluded_speakers:
                log.append({"candidate": f"{subset}/{spk}", "skipped": "S0_seen_in_earlier_research"})
                continue
            refs: dict[str, str] = {}
            for trans in (base / spk).glob("*/*.trans.txt"):
                for line in trans.read_text(encoding="utf-8").splitlines():
                    utt, _, text = line.partition(" ")
                    refs[utt] = text
            utts = sorted(refs, key=lambda u: h(f"{SEED}|{u}"))
            choice = None
            for utt in utts:
                flac = base / spk / utt.split("-")[1] / f"{utt}.flac"
                if LIBRI_MIN_S <= flac_seconds(flac) <= LIBRI_MAX_S:
                    choice = (utt, flac)
                    break
            if choice is None:
                log.append({"candidate": f"{subset}/{spk}", "skipped": "no_utterance_12_to_35s"})
                continue
            utt, flac = choice
            pcm = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(flac), "-f", "s16le", "-ac", "1",
                 "-ar", str(SAMPLE_RATE), "-"], check=True, capture_output=True).stdout
            picked.append({
                "group": group, "source_id": utt, "session": f"speaker-{spk}",
                "source_audio_url": f"https://www.openslr.org/resources/12/{subset}.tar.gz",
                "source_member": f"LibriSpeech/{subset}/{spk}/{utt.split('-')[1]}/{utt}.flac",
                "source_flac_sha256": file_sha(flac), "pcm": pcm,
                "reference": refs[utt], "reference_words_raw": len(refs[utt].split()),
                "edge_words_not_scored": 0, "partial_words_not_scored": 0,
                "speakers_in_reference": [spk],
            })
    return picked


def rebuild_references(cache: Path) -> int:
    """Regenerate meeting references from the pinned NXT zips for the frozen clips."""
    path = OUT_DIR / "dataset_manifest.public30.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    zips = {}
    for corpus, (name, digest, _url) in (("ami_corpus", AMI_ZIP), ("icsi_meeting_corpus", ICSI_ZIP)):
        if file_sha(cache / "src" / name) != digest:
            raise ValueError(f"{name} SHA-256 mismatch")
        zips[corpus] = zipfile.ZipFile(cache / "src" / name)
    for clip in manifest["clips"]:
        if clip["group"] not in zips:
            continue
        words, _edge, _partial = nxt_words(zips[clip["group"]], clip["group"], clip["session"],
                                           clip["source_start_s"], clip["source_end_s"])
        ref_path = OUT_DIR / clip["reference_file"]
        ref_path.write_text(turn_ordered_reference(words) + "\n", encoding="utf-8", newline="\n")
        clip["reference_sha256"] = file_sha(ref_path)
        clip["reference_order"] = f"speaker turns (gap < {TURN_GAP_SECONDS} s) ordered by start"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--rebuild-references", action="store_true")
    args = ap.parse_args()
    cache = args.cache.resolve()
    if args.rebuild_references:
        return rebuild_references(cache)
    sessions, speakers, scanned = exclusion_sets()
    log: list[dict] = []
    clips = libri_clips(cache, speakers, log) + meeting_clips(cache, sessions, log)
    order = list(PER_GROUP)
    for group in order:
        n = len([c for c in clips if c["group"] == group])
        if n != PER_GROUP[group]:
            raise SystemExit(f"{group}: {n}/{PER_GROUP[group]} clips; see log")
    clips.sort(key=lambda c: order.index(c["group"]))  # stable: keeps selection order

    build = cache / "build"
    (build / "clips").mkdir(parents=True, exist_ok=True)
    refs_dir = OUT_DIR / "references"
    refs_dir.mkdir(parents=True, exist_ok=True)
    gap = b"\x00\x00" * int(GAP_SECONDS * SAMPLE_RATE)
    combined = bytearray()
    entries = []
    for i, c in enumerate(clips, 1):
        clip_id = f"{i:02d}-{c['group'].split('_')[0]}-{c['source_id']}"
        if combined:
            combined += gap
        start = len(combined) / 2 / SAMPLE_RATE
        combined += c["pcm"]
        end = len(combined) / 2 / SAMPLE_RATE
        wav = wav_bytes(c["pcm"])
        (build / "clips" / f"{clip_id}.wav").write_bytes(wav)
        ref_path = refs_dir / f"{clip_id}.txt"
        ref_path.write_text(c["reference"].strip() + "\n", encoding="utf-8", newline="\n")
        entry = {k: v for k, v in c.items() if k not in {"pcm", "reference"}}
        entry.update({
            "clip_id": clip_id, "order": i,
            "combined_start_s": round(start, 4), "combined_end_s": round(end, 4),
            "duration_s": round(len(c["pcm"]) / 2 / SAMPLE_RATE, 4),
            "clip_wav_sha256": sha256(wav).hexdigest(),
            "reference_file": f"references/{clip_id}.txt",
            "reference_sha256": file_sha(ref_path),
            "licence": LICENCE,
        })
        entries.append(entry)
    combined_wav = wav_bytes(bytes(combined))
    combined_path = build / "longscribe-public30-combined.wav"
    combined_path.write_bytes(combined_wav)
    manifest = {
        "benchmark": "LongScribe Reproducible Public-Corpus Transcription Benchmark (public30)",
        "protocol": "PROTOCOL_PUBLIC30.md (v3.1)",
        "selection_seed": SEED,
        "status": "frozen",
        "built": "2026-11-28",
        "combined_wav": {
            "file": combined_path.name, "sha256": sha256(combined_wav).hexdigest(),
            "bytes": len(combined_wav), "duration_s": round(len(combined) / 2 / SAMPLE_RATE, 4),
            "format": "WAV PCM16 mono 16 kHz", "gap_seconds": GAP_SECONDS,
        },
        "clip_count": len(entries),
        "s0_excluded_sessions": sorted(sessions),
        "s0_excluded_librispeech_speakers": sorted(speakers, key=int),
        "s0_scanned_files_count": len(scanned),
        "selection_log": log,
        "clips": entries,
    }
    out = OUT_DIR / "dataset_manifest.public30.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps({"clips": len(entries), "duration_s": manifest["combined_wav"]["duration_s"],
                      "combined_sha256": manifest["combined_wav"]["sha256"],
                      "skips": len(log)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
