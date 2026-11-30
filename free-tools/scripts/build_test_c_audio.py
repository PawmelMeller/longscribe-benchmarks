"""Build Test C audio (long recordings) from FLEURS English (en_us test), real speech, no looping.

Usage: build_test_c_audio.py FLEURS_DIR OUT_DIR
FLEURS_DIR holds en_us/test.tsv and en_us/test.tar.gz. Whole utterances only, deterministic order
(sha256 of seed|file_name), each sentence id used at most once, 1 s gap between utterances, silence padding at the end
to reach the exact target length. Targets: 29:59, 30:01, 60:00. A 120:00 file is NOT built: the unique English
sentences in this split total about 58 min, and the tester's upload tool is limited to 10 MB per file.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import tarfile
import wave
from hashlib import sha256
from pathlib import Path

SEED = "free-tools-testc-2026-11-29"
SR = 16000
GAP_S = 1.0
TARGETS = [("testc-29m59s", 1799.0, "32k"), ("testc-30m01s", 1801.0, "32k"), ("testc-60m00s", 3600.0, "16k")]


def num_samples(row: list[str]) -> int:
    return next(int(x) for x in row[4:] if x.isdigit())


def decode(data: bytes) -> bytes:
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                          input=data, capture_output=True, check=True).stdout


def main(fleurs: str, out_dir: str) -> int:
    base = Path(fleurs) / "en_us"
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rows = [r for r in csv.reader((base / "test.tsv").open(encoding="utf-8"), delimiter="\t") if len(r) >= 7]
    ordered = sorted(rows, key=lambda r: sha256(f"{SEED}|{r[1]}".encode()).hexdigest())
    seen, chosen = set(), []
    for r in ordered:
        if r[0] in seen:
            continue
        seen.add(r[0])
        chosen.append(r)
    need = {r[1] for r in chosen}
    pcm_by_name: dict[str, bytes] = {}
    with tarfile.open(base / "test.tar.gz", "r:gz") as tar:
        for member in tar:
            name = Path(member.name).name
            if member.isfile() and name in need:
                pcm_by_name[name] = decode(tar.extractfile(member).read())
                if len(pcm_by_name) == len(need):
                    break
    gap = b"\x00\x00" * int(GAP_S * SR)
    manifest = {"seed": SEED, "source": "google/fleurs en_us test", "gap_seconds": GAP_S, "files": {}}
    for name, target, bitrate in TARGETS:
        pcm, used, total = bytearray(), [], 0.0
        for r in chosen:
            seg = pcm_by_name[r[1]]
            dur = len(seg) / 2 / SR + GAP_S
            if total + dur > target - 0.5:
                break
            pcm += seg + gap
            total += dur
            used.append({"id": r[0], "file_name": r[1], "raw_transcription": r[2]})
        pcm += b"\x00\x00" * int(round((target - total) * SR))
        wav_path = out / f"{name}.wav"
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
            w.writeframes(bytes(pcm))
        mp3 = out / f"{name}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-ac", "1", "-ar", str(SR), "-b:a", bitrate,
                        "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(mp3)], check=True)
        wav_path.unlink()
        manifest["files"][name] = {"target_seconds": target, "speech_plus_gaps_seconds": round(total, 2),
                                   "bitrate": bitrate, "bytes": mp3.stat().st_size,
                                   "sha256": sha256(mp3.read_bytes()).hexdigest(), "utterances": used}
        print(name, round(total, 1), "s speech+gaps,", len(used), "utterances,", mp3.stat().st_size, "bytes", flush=True)
    (out / "test_c_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
