"""Deterministic builder for the YouTube Transcription Tools Benchmark controlled dataset.

Builds 18 ranked videos + 2 pilot videos from CC BY 4.0 corpora with human reference transcripts:
LibriSpeech (test-clean / test-other) and FLEURS dev split (revision pinned below). Every chapter used by earlier
LongScribe benchmarks is excluded. AMI meeting audio is deliberately NOT used for YouTube uploads (participant
privacy and personality rights are outside CC BY and were not reviewed; same decision as public30). The AMI
helpers remain for file-based experiments and are covered by tests.

Output per video: <id>.mp4 (static title card + audio), <id>.ref.txt (reference, UTF-8),
<id>.srt (reference captions, only uploaded for caption_state=human), and dataset_manifest.json/csv.

Usage:
  python build_dataset.py --downloads <dir with corpora> --out <output dir>

No network access. Selection depends only on the corpora bytes and the seed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import random
import re
import subprocess
import tarfile
import wave
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

SEED = "youtube-tools-2026-11-30"
SAMPLE_RATE = 16000
FLEURS_REVISION = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
GAP_S = 0.5  # silence inserted between concatenated utterances (LibriSpeech, FLEURS)

# LibriSpeech chapters containing any utterance used by benchmark v1 (2026-09) or public30 (2026-11-28).
EXCLUDED_LS_CHAPTERS = {
    "1089-134686", "1188-133604", "121-121726", "1221-135766", "1284-1180",
    "1998-29455", "4350-9170", "4852-28319", "5683-32879", "6432-63722",
    "672-122797", "7021-79730", "7975-280085", "8555-284447", "908-31957",
}
# AMI meetings used by v1, the v3 research runs or public30. None of the meetings below are in this set.
EXCLUDED_AMI = {
    "IS1000a", "ES2004a", "ES2007a", "ES2008a", "EN2009b", "ES2002b", "ES2011a", "ES2011d", "ES2015a",
    "ES2015c", "ES2016b", "IS1001a", "IS1001c", "IS1003a", "IS1004b", "TS3003c", "TS3004b", "TS3006c",
    "TS3009c", "TS3012d", "ES2003b", "ES2006d", "ES2011b", "ES2014c", "ES2016c", "IB4010", "IN1014",
    "IS1000b", "IS1009b", "TS3012a",
}

# (video_id, caption_state, source, params, target_seconds, purpose)
PLAN = [
    # No caption track (main accuracy set: c01-c04, c08-c10; long videos: c05-c07)
    ("c01", "none", "librispeech", {"split": "test-other"}, 600, "ranked"),
    ("c02", "none", "librispeech", {"split": "test-clean"}, 600, "ranked"),
    ("c03", "none", "librispeech", {"split": "test-other"}, 600, "ranked"),
    ("c04", "none", "librispeech", {"split": "test-clean"}, 600, "ranked"),
    ("c05", "none", "librispeech", {"split": "test-other"}, 1800, "ranked"),
    ("c06", "none", "librispeech", {"split": "test-other"}, 3600, "ranked"),
    ("c07", "none", "librispeech", {"split": "test-clean"}, 7200, "ranked"),
    ("c08", "none", "fleurs", {"lang": "es_419"}, 600, "ranked"),
    ("c09", "none", "fleurs", {"lang": "pl_pl"}, 600, "ranked"),
    ("c10", "none", "fleurs", {"lang": "de_de"}, 600, "ranked"),
    # YouTube automatic captions only
    ("b01", "auto", "librispeech", {"split": "test-clean"}, 600, "ranked"),
    ("b02", "auto", "librispeech", {"split": "test-other"}, 600, "ranked"),
    ("b03", "auto", "fleurs", {"lang": "es_419"}, 600, "ranked"),
    ("b04", "auto", "fleurs", {"lang": "de_de"}, 600, "ranked"),
    # Human captions (the corpus reference uploaded as a caption track)
    ("a01", "human", "librispeech", {"split": "test-clean"}, 600, "ranked"),
    ("a02", "human", "librispeech", {"split": "test-other"}, 600, "ranked"),
    ("a03", "human", "fleurs", {"lang": "pl_pl"}, 600, "ranked"),
    ("a04", "human", "fleurs", {"lang": "es_419"}, 600, "ranked"),
    # Pilot only
    ("p01", "none", "librispeech", {"split": "test-other"}, 180, "pilot"),
    ("p02", "none", "librispeech", {"split": "test-clean"}, 180, "pilot"),
]

KIND = {
    "librispeech": "read speech (audiobook), one or more speakers in sequence",
    "ami": "meeting, 4 speakers, spontaneous, overlapping speech",
    "fleurs": "read sentences, one or more speakers in sequence",
}
LANG = {"librispeech": "en", "ami": "en", "es_419": "es", "pl_pl": "pl", "de_de": "de"}


@dataclass
class Piece:
    start: float  # position in the output audio
    end: float
    text: str


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def seeded_order(keys: list[str], salt: str) -> list[str]:
    return sorted(keys, key=lambda k: hashlib.sha256(f"{SEED}|{salt}|{k}".encode()).hexdigest())


def decode_to_pcm(data: bytes) -> bytes:
    """Decode any audio bytes to 16 kHz mono s16le with ffmpeg."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "pipe:1"],
        input=data, capture_output=True, check=True,
    )
    return proc.stdout


def silence(seconds: float) -> bytes:
    return b"\x00\x00" * int(round(seconds * SAMPLE_RATE))


# ---------------------------------------------------------------- LibriSpeech
class LibriPool:
    def __init__(self, tar_path: Path, split: str):
        self.split = split
        self.chapters: dict[str, list[tuple[str, str]]] = {}  # chapter -> [(utt_id, text)]
        self.audio_members: dict[str, str] = {}
        self.tar_path = tar_path
        with tarfile.open(tar_path) as tar:
            for m in tar.getmembers():
                if m.name.endswith(".trans.txt"):
                    for line in tar.extractfile(m).read().decode("utf-8").splitlines():
                        utt, text = line.split(" ", 1)
                        chapter = "-".join(utt.split("-")[:2])
                        self.chapters.setdefault(chapter, []).append((utt, text))
                elif m.name.endswith(".flac"):
                    self.audio_members[Path(m.name).stem] = m.name
        for c in self.chapters.values():
            c.sort()
        self.order = [c for c in seeded_order(list(self.chapters), split) if c not in EXCLUDED_LS_CHAPTERS]
        self.cursor = 0

    def take(self, target: float) -> tuple[bytes, list[Piece], list[str]]:
        """Take whole chapters in seeded order; stop at the utterance that reaches the target."""
        pcm = bytearray()
        pieces: list[Piece] = []
        used: list[str] = []
        with tarfile.open(self.tar_path) as tar:
            while self.cursor < len(self.order):
                chapter = self.order[self.cursor]
                self.cursor += 1
                used.append(chapter)
                for utt, text in self.chapters[chapter]:
                    if pieces:
                        pcm += silence(GAP_S)
                    start = len(pcm) / 2 / SAMPLE_RATE
                    pcm += decode_to_pcm(tar.extractfile(self.audio_members[utt]).read())
                    pieces.append(Piece(start, len(pcm) / 2 / SAMPLE_RATE, text))
                    if pieces[-1].end >= target:
                        return bytes(pcm), pieces, used
        raise RuntimeError(f"LibriSpeech {self.split} exhausted")


# ---------------------------------------------------------------- FLEURS
class FleursPool:
    def __init__(self, tar_path: Path, tsv_path: Path, lang: str):
        self.lang = lang
        rows = {}
        with tsv_path.open(encoding="utf-8", newline="") as f:
            for rec in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                sid, fname, raw = rec[0], rec[1], rec[2]
                rows.setdefault(sid, []).append((fname, raw))
        # one recording per sentence id: the first file name in sorted order
        self.sentences = {sid: sorted(v)[0] for sid, v in rows.items()}
        self.order = seeded_order(list(self.sentences), lang)
        self.cursor = 0
        self.tar_path = tar_path
        with tarfile.open(tar_path) as tar:
            self.members = {Path(m.name).name: m.name for m in tar.getmembers() if m.isfile()}

    def take(self, target: float) -> tuple[bytes, list[Piece], list[str]]:
        pcm = bytearray()
        pieces: list[Piece] = []
        used: list[str] = []
        with tarfile.open(self.tar_path) as tar:
            while self.cursor < len(self.order):
                sid = self.order[self.cursor]
                self.cursor += 1
                fname, raw = self.sentences[sid]
                if fname not in self.members:
                    continue
                if pieces:
                    pcm += silence(GAP_S)
                start = len(pcm) / 2 / SAMPLE_RATE
                pcm += decode_to_pcm(tar.extractfile(self.members[fname]).read())
                pieces.append(Piece(start, len(pcm) / 2 / SAMPLE_RATE, raw))
                used.append(f"{sid}:{fname}")
                if pieces[-1].end >= target:
                    return bytes(pcm), pieces, used
        raise RuntimeError(f"FLEURS {self.lang} exhausted")


# ---------------------------------------------------------------- AMI
NITE_ID = "{http://nite.sourceforge.net/}id"


def _segment_starts(archive: zipfile.ZipFile, meeting: str, agent: str, order: dict[str, int]) -> dict[int, tuple[float, int]]:
    """Map word element position -> (segment transcriber_start, segment position) from AMI segments XML."""
    name = f"segments/{meeting}.{agent}.segments.xml"
    if name not in archive.namelist():
        return {}
    out: dict[int, tuple[float, int]] = {}
    root = ET.fromstring(archive.read(name))
    for seg_pos, seg in enumerate(el for el in root.iter() if el.tag.rsplit("}", 1)[-1] == "segment"):
        seg_start = float(seg.attrib["transcriber_start"])
        for child in seg:
            href = child.attrib.get("href", "")
            ids = re.findall(r"id\(([^)]+)\)", href)
            if not ids or ids[0] not in order:
                continue
            first, last = order[ids[0]], order[ids[-1]] if ids[-1] in order else order[ids[0]]
            for pos in range(first, last + 1):
                out[pos] = (seg_start, seg_pos)
    return out


def load_ami_words(annotation_zip: Path, meeting: str) -> list[tuple]:
    """Words as (start, end, agent, text, segment_start, position); punctuation tokens dropped.

    segment_start/position come from the official AMI segmentation, so a reference can be ordered by speaker
    utterance (segment start) instead of interleaving overlapping speakers word by word.
    """
    words = []
    with zipfile.ZipFile(annotation_zip) as archive:
        names = [n for n in archive.namelist() if f"words/{meeting}." in n and n.endswith(".words.xml")]
        if not names:
            raise RuntimeError(f"no AMI words for {meeting}")
        for name in sorted(names):
            agent = name.split("/")[-1].split(".")[1]
            root = ET.fromstring(archive.read(name))
            elements = [el for el in root if NITE_ID in el.attrib]
            order = {el.attrib[NITE_ID]: i for i, el in enumerate(elements)}
            segs = _segment_starts(archive, meeting, agent, order)
            for pos, el in enumerate(elements):
                if el.tag.rsplit("}", 1)[-1] != "w":
                    continue
                text = (el.text or "").strip()
                if not text or el.attrib.get("punc") == "true":
                    continue
                try:
                    s, e = float(el.attrib["starttime"]), float(el.attrib["endtime"])
                except (KeyError, ValueError):
                    continue
                if e > s:
                    seg_start, seg_pos = segs.get(pos, (s, -1))
                    words.append((s, e, agent, text, seg_start, seg_pos, pos))
    words.sort()
    return words


def ami_segment(words, target: float, slot: int, min_gap: float = 0.4) -> tuple[float, float]:
    """Pick [start, end) on silence gaps (no word straddles a boundary).

    Slot k searches from 120 s + k*(target+60 s): the first 2 minutes of a meeting are skipped (set-up).
    """
    def gap_points():
        latest_end = 0.0
        for s, e, *_ in words:
            if s - latest_end >= min_gap:
                yield (latest_end + s) / 2
            latest_end = max(latest_end, e)

    points = list(gap_points())
    origin = 120.0 + slot * (target + 60.0)
    start = next(p for p in points if p >= origin)
    end = next((p for p in points if p >= start + target), None)
    if end is None:
        raise RuntimeError("meeting too short for requested segment")
    return start, end


def build_ami(downloads: Path, meeting: str, stream: str, target: float, slot: int):
    words = load_ami_words(downloads / "ami_public_manual_1.6.2.zip", meeting)
    start, end = ami_segment(words, target, slot)
    wav = downloads / f"{meeting}.{stream}.wav"
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(wav),
         "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "pipe:1"], capture_output=True, check=True,
    ).stdout
    inside = [w for w in words if w[0] >= start and w[1] <= end]
    # Reference order: official AMI segments by start time (agent, then word position, break ties).
    inside.sort(key=lambda w: (w[4], w[2], w[5], w[6]))
    pieces: list[Piece] = []
    group: list[tuple] = []
    for w in inside + [None]:
        if group and (w is None or (w[2], w[5], w[4]) != (group[0][2], group[0][5], group[0][4])):
            pieces.append(Piece(group[0][0] - start, group[-1][1] - start, " ".join(x[3] for x in group)))
            group = []
        if w is not None:
            group.append(w)
    agents = sorted({w[2] for w in inside})
    source = {
        "corpus": "AMI Meeting Corpus", "license": "CC BY 4.0", "meeting": meeting, "stream": stream,
        "source_start_s": round(start, 3), "source_end_s": round(end, 3),
        "source_audio_sha256": sha256_file(wav),
        "url": f"https://groups.inf.ed.ac.uk/ami/AMICorpusMirror/amicorpus/{meeting}/audio/{meeting}.{stream}.wav",
        "reference": "AMI manual word annotations 1.6.2 (words/*.words.xml), punctuation tokens dropped, "
                     "words fully inside the clip, grouped and ordered by official AMI segment (speaker utterance) start time",
    }
    return pcm, pieces, source, len(agents)


# ---------------------------------------------------------------- output
def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def to_srt(pieces: list[Piece], max_words: int = 12) -> str:
    """Reference captions. Long utterances are split evenly in time into cues of <= max_words."""
    cues = []
    # group consecutive pieces (AMI words) or split long ones (utterances)
    buf: list[Piece] = []
    for p in pieces:
        words = p.text.split()
        if len(words) > 1:
            if buf:
                cues.append(buf)
                buf = []
            n = max(1, -(-len(words) // max_words))
            step = (p.end - p.start) / n
            for i in range(n):
                chunk = " ".join(words[i * max_words:(i + 1) * max_words])
                cues.append([Piece(p.start + i * step, p.start + (i + 1) * step, chunk)])
        else:
            buf.append(p)
            if len(buf) >= max_words or (len(buf) > 1 and buf[-1].start - buf[-2].end > 1.0):
                cues.append(buf)
                buf = []
    if buf:
        cues.append(buf)
    out = []
    for i, cue in enumerate(cues, 1):
        out.append(f"{i}\n{srt_time(cue[0].start)} --> {srt_time(cue[-1].end)}\n{' '.join(p.text for p in cue)}\n")
    return "\n".join(out)


def make_video(pcm: bytes, out_mp4: Path, title: str, credit: str) -> None:
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’")

    font = "C\\:/Windows/Fonts/arial.ttf"
    vf = (
        f"drawtext=fontfile='{font}':text='YouTube transcription benchmark 2026':fontcolor=white:fontsize=34:"
        f"x=(w-text_w)/2:y=120,"
        f"drawtext=fontfile='{font}':text='{esc(title)}':fontcolor=white:fontsize=30:x=(w-text_w)/2:y=175,"
        f"drawtext=fontfile='{font}':text='{esc(credit)}':fontcolor=0xbbbbbb:fontsize=18:x=(w-text_w)/2:y=250"
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x1b2430:s=854x480:r=1",
         "-f", "s16le", "-ar", str(SAMPLE_RATE), "-ac", "1", "-i", "pipe:0",
         "-vf", vf, "-c:v", "libx264", "-tune", "stillimage", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out_mp4)],
        input=pcm, check=True,
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--downloads", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", nargs="*", help="build only these ids (pools still advance in plan order)")
    args = ap.parse_args(argv)
    d, out = args.downloads, args.out
    out.mkdir(parents=True, exist_ok=True)

    libri = {s: LibriPool(d / f"{s}.tar.gz", s) for s in ("test-clean", "test-other")}
    fleurs = {
        l: FleursPool(d / "fleurs" / l / "dev.tar.gz", d / "fleurs" / l / "dev.tsv", l)
        for l in ("es_419", "pl_pl", "de_de")
    }
    rows = []
    for vid, state, src, params, target, purpose in PLAN:
        build = not args.only or vid in args.only
        if src == "librispeech":
            pcm, pieces, used = libri[params["split"]].take(target)
            speakers = len({c.split("-")[0] for c in used})
            source = {"corpus": "LibriSpeech ASR corpus", "license": "CC BY 4.0", "split": params["split"],
                      "chapters": used, "url": f"https://www.openslr.org/resources/12/{params['split']}.tar.gz",
                      "reference": "LibriSpeech *.trans.txt, utterances in chapter order",
                      "source_audio_sha256": sha256_file(d / f"{params['split']}.tar.gz")}
            lang = "en"
        elif src == "fleurs":
            pcm, pieces, used = fleurs[params["lang"]].take(target)
            speakers = None  # FLEURS gives no speaker ids
            source = {"corpus": "FLEURS", "license": "CC BY 4.0", "split": "dev", "lang": params["lang"],
                      "revision": FLEURS_REVISION, "utterances": used,
                      "url": f"https://huggingface.co/datasets/google/fleurs/tree/{FLEURS_REVISION}/data/{params['lang']}",
                      "reference": "FLEURS raw_transcription",
                      "source_audio_sha256": sha256_file(d / "fleurs" / params["lang"] / "dev.tar.gz")}
            lang = LANG[params["lang"]]
        else:
            if params["meeting"] in EXCLUDED_AMI:
                raise RuntimeError(f"{params['meeting']} was used by an earlier benchmark")
            pcm, pieces, source, speakers = build_ami(d, params["meeting"], params["stream"], target, params["slot"])
            lang = "en"
        reference = " ".join(p.text for p in pieces)
        duration = len(pcm) / 2 / SAMPLE_RATE
        row = {
            "video_id": f"ytb26-{vid}", "purpose": purpose, "caption_state": state, "language": lang,
            "duration_s": round(duration, 2), "kind": KIND[src], "speakers": speakers,
            "reference_words": len(reference.split()), "source": source,
        }
        if build:
            ref_path = out / f"ytb26-{vid}.ref.txt"
            # newline="\n": hashes must not depend on the OS (Windows text mode would write CRLF)
            ref_path.write_text(reference + "\n", encoding="utf-8", newline="\n")
            srt_path = out / f"ytb26-{vid}.srt"
            srt_path.write_text(to_srt(pieces), encoding="utf-8", newline="\n")
            mp4 = out / f"ytb26-{vid}.mp4"
            corpus = source["corpus"]
            make_video(pcm, mp4, f"LongScribe test video ytb26-{vid}",
                       f"Audio: {corpus} ({source['license']}). Test material, not original content.")
            row.update({"reference_sha256": sha256_file(ref_path), "srt_sha256": sha256_file(srt_path),
                        "mp4_sha256": sha256_file(mp4), "pcm_sha256": hashlib.sha256(pcm).hexdigest()})
        rows.append(row)
        print(vid, round(duration / 60, 1), "min", row["reference_words"], "words", flush=True)

    (out / "dataset_manifest.json").write_text(
        json.dumps({"dataset": "ytb26-controlled", "seed": SEED, "videos": rows}, indent=2, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
