"""Build Test A audio: selected FLEURS utterances joined with 1 s gaps, encoded as MP3 mono 16 kHz 128 kbit/s.

Usage: build_test_a_audio.py MANIFEST.json ARCHIVE_DIR OUT_DIR
ARCHIVE_DIR holds <fleurs_config>/test.tar.gz. Output: OUT_DIR/test-a-<lang>.mp3, references/<lang>.txt and
checksums.sha256. Source archives are untrusted downloads: only wav members named in the manifest are read,
in memory, never extracted to disk.
"""
from __future__ import annotations

import io
import json
import subprocess
import sys
import tarfile
import wave
from hashlib import sha256
from pathlib import Path


def read_wav(handle: bytes) -> tuple[bytes, tuple[int, int, int]]:
    # FLEURS wavs are 32-bit float (WAVE format 3), which the wave module cannot read: decode with ffmpeg.
    result = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1",
                             "-ar", "16000", "pipe:1"], input=handle, capture_output=True, check=True)
    return result.stdout, (1, 2, 16000)


def main(manifest_path: str, archive_dir: str, out_dir: str) -> int:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    (out / "references").mkdir(parents=True, exist_ok=True)
    sums = []
    for lang, info in manifest["languages"].items():
        wanted = {u["file_name"] for u in info["utterances"]}
        found: dict[str, bytes] = {}
        with tarfile.open(Path(archive_dir) / info["fleurs_config"] / "test.tar.gz", "r:gz") as tar:
            for member in tar:
                name = Path(member.name).name
                if member.isfile() and name in wanted:
                    found[name] = tar.extractfile(member).read()
                    if len(found) == len(wanted):
                        break
        missing = wanted - set(found)
        if missing:
            raise SystemExit(f"{lang}: {len(missing)} utterances missing from archive")
        pcm, fmt = bytearray(), None
        for utt in info["utterances"]:
            frames, this_fmt = read_wav(found[utt["file_name"]])
            if fmt is None:
                fmt = this_fmt
            if this_fmt != fmt or fmt != (1, 2, 16000):
                raise SystemExit(f"{lang}: unexpected wav format {this_fmt}")
            pcm += frames + b"\x00" * (fmt[1] * fmt[2] * int(info["gap_seconds"]))
        wav_path = out / f"test-a-{lang}.wav"
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
            w.writeframes(bytes(pcm))
        mp3_path = out / f"test-a-{lang}.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-ac", "1", "-ar", "16000",
                        "-b:a", "128k", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
                        str(mp3_path)], check=True)
        wav_path.unlink()
        (out / "references" / f"{lang}.txt").write_text(info["reference_text"], encoding="utf-8")
        sums.append(f"{sha256(mp3_path.read_bytes()).hexdigest()}  test-a-{lang}.mp3")
        print(lang, "ok", len(pcm) / 32000, "s")
    (out / "checksums.sha256").write_text("\n".join(sums) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:4]))
