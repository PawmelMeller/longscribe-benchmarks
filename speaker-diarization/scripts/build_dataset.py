"""Deterministic selection and construction of the Speaker Diarization Benchmark 2026 recordings.

Implements PROTOCOL.md section 3. Two stages:

  python build_dataset.py select --data <DATA> --out <speaker-diarization/data>
      reads the pinned annotation archives (unpacked under <DATA>/ann) and LibriSpeech dev tarballs
      (<DATA>/downloads), writes data/selection.json and data/selection_log.txt. Needs the meeting mix of each window
      about to be chosen under <DATA>/signals (rule 3.4.4a signal check).

  python build_dataset.py build --data <DATA> --out <speaker-diarization/data> --audio-out <DIR>
      needs the meeting WAVs listed in selection.json under <DATA>/signals; writes the 16 kHz mono WAV test files,
      reference.rttm / .stm / .json, uem.uem, dataset_manifest.csv/.json.

Downloaded archives and audio are untrusted input: audio is decoded only by ffmpeg through pipes, tar members are
extracted with tarfile's 'data' filter.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import pathlib
import random
import re
import subprocess
import tarfile
import wave
from collections import defaultdict

import numpy as np

SEED = "longscribe-speaker-diarization-2026-v1"
SR = 16000
WIN = 210.0
FRAME = 320  # 20 ms at 16 kHz

WAVE1 = [
    # id, type, bucket/speakers, profile
    ("C2-1", "C", 2, {"interjections": 4, "quiet_speaker_db": -6.0}),
    ("C3-1", "C", 3, {"overlap_rate": 0.2, "returning_speaker": True}),
    ("C6-1", "C", 6, {"pink_noise_snr_db": 15.0, "interjections": 2}),
    ("N2-1", "N", "2", {}),
    ("N4-1", "N", "4", {}),
    ("N56-2", "N", "5-6", {}),  # N56-1 withdrawn (amendment 1.1.0); see DEVIATIONS.md D-6
]
AMI_TEST = ["EN2002a", "EN2002b", "EN2002c", "EN2002d", "ES2004a", "ES2004b", "ES2004c", "ES2004d",
            "IS1009a", "IS1009b", "IS1009c", "IS1009d", "TS3003a", "TS3003b", "TS3003c", "TS3003d"]


def h(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()


def sha256_file(p: pathlib.Path) -> str:
    d = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            d.update(chunk)
    return d.hexdigest()


def decode(data: bytes, fmt: str | None = None) -> np.ndarray:
    """Decode audio bytes with ffmpeg (pipe in, pipe out) to float32 mono 16 kHz."""
    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if fmt:
        cmd += ["-f", fmt]
    cmd += ["-i", "pipe:0", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-acodec", "pcm_s16le", "pipe:1"]
    out = subprocess.run(cmd, input=data, capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype="<i2").astype(np.float32) / 32768.0


def decode_file(p: pathlib.Path) -> np.ndarray:
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "s16le",
           "-acodec", "pcm_s16le", "pipe:1"]
    out = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype="<i2").astype(np.float32) / 32768.0


def dbfs(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if len(x) else 0.0
    return 20 * math.log10(r) if r > 0 else -200.0


def trim(x: np.ndarray, thr_db: float = -45.0) -> tuple[int, int]:
    n = len(x) // FRAME
    if n == 0:
        return 0, len(x)
    fr = x[: n * FRAME].reshape(n, FRAME).astype(np.float64)
    rms = np.sqrt(np.mean(fr * fr, axis=1))
    loud = np.where(20 * np.log10(np.maximum(rms, 1e-10)) >= thr_db)[0]
    if len(loud) == 0:
        return 0, 0
    return int(loud[0] * FRAME), int(min(len(x), (loud[-1] + 1) * FRAME))


def write_wav(p: pathlib.Path, x: np.ndarray) -> None:
    pcm = np.clip(np.round(x * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ----------------------------------------------------------------------------------------------- LibriSpeech (C)

class Libri:
    def __init__(self, downloads: pathlib.Path):
        self.members: dict[str, tuple[pathlib.Path, str]] = {}
        self.text: dict[str, str] = {}
        self.speakers: dict[str, dict] = {}
        self.archives = {}
        for name in ("dev-clean.tar.gz", "dev-other.tar.gz"):
            p = downloads / name
            self.archives[name] = sha256_file(p)
            with tarfile.open(p, "r:gz") as t:
                for m in t:
                    if not m.isfile():
                        continue
                    if m.name.endswith(".flac"):
                        uid = pathlib.PurePosixPath(m.name).stem
                        self.members[uid] = (p, m.name)
                    elif m.name.endswith(".trans.txt"):
                        for line in t.extractfile(m).read().decode("utf-8").splitlines():
                            uid, _, txt = line.partition(" ")
                            self.text[uid] = txt.strip()
                    elif m.name.endswith("SPEAKERS.TXT") and not self.speakers:
                        for line in t.extractfile(m).read().decode("utf-8").splitlines():
                            if line.startswith(";") or "|" not in line:
                                continue
                            f = [c.strip() for c in line.split("|")]
                            self.speakers[f[0]] = {"sex": f[1], "subset": f[2]}
        self.by_speaker: dict[str, list[str]] = defaultdict(list)
        for uid in self.members:
            self.by_speaker[uid.split("-")[0]].append(uid)
        self._cache: dict[str, np.ndarray] = {}
        self._tars: dict[pathlib.Path, dict[str, bytes]] = {}

    def dev_speakers(self) -> list[str]:
        return sorted(self.by_speaker, key=lambda s: h(SEED, "spk", s))

    def audio(self, uid: str) -> np.ndarray:
        if uid not in self._cache:
            p, member = self.members[uid]
            with tarfile.open(p, "r:gz") as t:
                data = t.extractfile(member).read()
            x = decode(data, "flac")
            a, b = trim(x)
            y = x[a:b]
            r = dbfs(y)
            self._cache[uid] = (y * (10 ** ((-26.0 - r) / 20))).astype(np.float32)
        return self._cache[uid]

    def preload(self, speakers: list[str]) -> None:
        want = {u for s in speakers for u in self.by_speaker[s]}
        by_tar = defaultdict(list)
        for u in want:
            if u not in self._cache:
                by_tar[self.members[u][0]].append(u)
        for p, uids in by_tar.items():
            names = {self.members[u][1]: u for u in uids}
            with tarfile.open(p, "r:gz") as t:
                for m in t:
                    if m.name in names:
                        x = decode(t.extractfile(m).read(), "flac")
                        a, b = trim(x)
                        y = x[a:b]
                        r = dbfs(y)
                        self._cache[names[m.name]] = (y * (10 ** ((-26.0 - r) / 20))).astype(np.float32)


def allocate_speakers(lib: Libri, plan: list[tuple[str, int]]) -> dict[str, list[str]]:
    order = lib.dev_speakers()
    used: set[str] = set()
    out = {}
    for rid, k in plan:
        avail = [s for s in order if s not in used]
        pick = avail[:k]
        sexes = {lib.speakers[s]["sex"] for s in pick}
        if k >= 2 and len(sexes) == 1:
            other = next(s for s in avail[k:] if lib.speakers[s]["sex"] not in sexes)
            pick = pick[:-1] + [other]
        used.update(pick)
        out[rid] = pick
    return out


def build_controlled(lib: Libri, rid: str, spks: list[str], prof: dict, log: list[str]):
    rng = random.Random(int(h(SEED, rid)[:16], 16))
    lib.preload(spks)
    dur = {u: len(lib.audio(u)) / SR for s in spks for u in lib.by_speaker[s]}
    queues, shorts = {}, {}
    for s in spks:
        ranked = sorted(lib.by_speaker[s], key=lambda u: h(SEED, "utt", u))
        queues[s] = [u for u in ranked if 2.5 < dur[u] <= 12.0]
        sh = [u for u in ranked if 0 < dur[u] <= 2.5]
        shorts[s] = sh if sh else [u for u in ranked if 0 < dur[u] <= 3.5]
    n_int = prof.get("interjections", 0)
    int_pos = set(rng.sample(range(2, 20), n_int)) if n_int else set()
    returning = rng.choice(spks) if prof.get("returning_speaker") else None
    quiet = rng.choice(spks) if prof.get("quiet_speaker_db") else None
    turns = []
    t_end, prev, first_r, returned = 0.0, None, None, False
    i = 0
    while True:
        t_now = t_end
        cands = [s for s in spks if s != prev]
        if returning is not None and first_r is not None:
            if first_r + 10 <= t_now < first_r + 70:
                cands = [s for s in cands if s != returning] or cands
            elif t_now >= first_r + 70 and not returned and returning in cands:
                cands = [returning]
        spk = rng.choice(cands)
        short = i in int_pos and shorts[spk]
        pool = shorts[spk] if short else queues[spk]
        if not pool:
            raise SystemExit(f"{rid}: speaker {spk} ran out of utterances")
        uid = pool.pop(0)
        d = dur[uid]
        gap = rng.uniform(0.2, 0.8)
        start = 0.5 if not turns else t_end + gap
        if turns and prof.get("overlap_rate") and rng.random() < prof["overlap_rate"]:
            ov = rng.uniform(0.5, 1.5)
            start = max(turns[-1]["start"] + 1.0, turns[-1]["end"] - ov)
        if start + d > 215.0:
            break
        turns.append({"speaker": spk, "utt": uid, "start": start, "end": start + d, "short": bool(short)})
        if returning is not None and spk == returning:
            if first_r is None:
                first_r = start
            elif start >= first_r + 70:
                returned = True
        t_end = max(t_end, start + d)
        prev = spk
        i += 1
    # snap to samples
    total = int(round((t_end + 0.5) * SR))
    mix = np.zeros(total, dtype=np.float64)
    speech_mask = np.zeros(total, dtype=bool)
    for tr in turns:
        x = lib.audio(tr["utt"]).astype(np.float64)
        if quiet is not None and tr["speaker"] == quiet:
            x = x * 10 ** (prof["quiet_speaker_db"] / 20)
        a = int(round(tr["start"] * SR))
        tr["start_sample"], tr["end_sample"] = a, a + len(x)
        mix[a:a + len(x)] += x
        speech_mask[a:a + len(x)] = True
    if prof.get("pink_noise_snr_db") is not None:
        noise = pink_noise(total, int(h(SEED, rid, "noise")[:8], 16))
        sp = float(np.sqrt(np.mean(mix[speech_mask] ** 2)))
        nr = float(np.sqrt(np.mean(noise ** 2)))
        mix = mix + noise * (sp / nr) * 10 ** (-prof["pink_noise_snr_db"] / 20)
    peak = float(np.max(np.abs(mix)))
    lim = 10 ** (-1 / 20)
    if peak > lim:
        mix *= lim / peak
    info = {
        "speakers": spks, "returning_speaker": returning, "quiet_speaker": quiet,
        "interjection_turn_indices": sorted(int_pos), "n_turns": len(turns),
        "n_short_turns": sum(t["short"] for t in turns),
        "n_overlapping_turn_changes": sum(1 for a, b in zip(turns, turns[1:]) if b["start"] < a["end"]),
    }
    if returning is not None and not returned:
        raise SystemExit(f"{rid}: returning speaker did not return")
    log.append(f"{rid}: speakers {spks}; {info}")
    return mix.astype(np.float32), turns, info


def pink_noise(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    rows = 16
    arr = rng.standard_normal((rows, n))
    out = np.zeros(n)
    for r in range(rows):
        step = 2 ** r
        held = np.repeat(arr[r, : (n + step - 1) // step], step)[:n]
        out += held
    out += rng.standard_normal(n)
    return out / (rows + 1)


# ------------------------------------------------------------------------------------------- meetings (N)

def parse_ami(ann: pathlib.Path, meeting: str) -> tuple[list[dict], float, dict]:
    meetings = (ann / "ami" / "corpusResources" / "meetings.xml").read_text(encoding="latin-1")
    m = re.search(r'<meeting [^>]*observation="%s"[^>]*duration="([\d.]+)"[^>]*>(.*?)</meeting>' % meeting,
                  meetings, re.S)
    duration = float(m.group(1))
    agents = {}
    for sp in re.findall(r"<speaker [^>]*>", m.group(2)):
        at = dict(re.findall(r'([\w:-]+)="([^"]*)"', sp))
        agents[at["nxt_agent"]] = at["global_name"]
    words = []
    for p in sorted((ann / "ami" / "words").glob(f"{meeting}.*.words.xml")):
        agent = p.name.split(".")[1]
        for w in re.finditer(r"<w ([^>]*)>([^<]*)</w>", p.read_text(encoding="latin-1")):
            attrs = dict(re.findall(r'([\w:-]+)="([^"]*)"', w.group(1)))
            if attrs.get("punc") == "true" or attrs.get("trunc") == "true":
                continue
            if not attrs.get("starttime") or not attrs.get("endtime"):
                continue
            words.append({"speaker": agents[agent], "start": float(attrs["starttime"]),
                          "end": float(attrs["endtime"]), "word": w.group(2)})
    return words, duration, agents


def parse_icsi(ann: pathlib.Path, meeting: str) -> tuple[list[dict], float, dict]:
    base = ann / "icsi" / "ICSI"
    words = []
    agents = {}
    for segp in sorted((base / "Segments").glob(f"{meeting}.*.segs.xml")):
        ch = segp.name.split(".")[1]
        wtext = (base / "Words" / f"{meeting}.{ch}.words.xml").read_text(encoding="latin-1")
        elems = []
        for e in re.finditer(r'<(\w+)\s([^>]*?)(?:/>|>([^<]*)</\1>)', wtext):
            eid = re.search(r'nite:id="([^"]+)"', e.group(2))
            if eid:
                elems.append((e.group(1), eid.group(1), e.group(2), e.group(3) or ""))
        idx = {e[1]: i for i, e in enumerate(elems)}
        for seg in re.finditer(r"<segment ([^>]*)>(.*?)</segment>", segp.read_text(encoding="latin-1"), re.S):
            sat = dict(re.findall(r'([\w:-]+)="([^"]*)"', seg.group(1)))
            s0, s1, part = sat.get("starttime"), sat.get("endtime"), sat.get("participant")
            if not s0 or not s1 or not part:
                continue
            agents[ch] = part
            span = []
            for a, b in re.findall(r'#id\(([^)]+)\)(?:\.\.id\(([^)]+)\))?', seg.group(2)):
                if a in idx and (b or a) in idx:
                    span.extend(elems[idx[a]: idx[b or a] + 1])
            seg_words = []
            for tag, _id, attrs, txt in span:
                if tag != "w":
                    continue
                at = dict(re.findall(r'([\w:-]+)="([^"]*)"', attrs))
                if at.get("c") != "W" or at.get("trunc") == "true":
                    continue
                st = float(at["starttime"]) if at.get("starttime") else None
                en = float(at["endtime"]) if at.get("endtime") else None
                seg_words.append([st, en, txt])
            interpolate(seg_words, float(s0), float(s1))
            for st, en, txt in seg_words:
                words.append({"speaker": part, "start": st, "end": en, "word": txt})
    duration = max((w["end"] for w in words), default=0.0)
    return words, duration, agents


def interpolate(ws: list[list], seg_start: float, seg_end: float) -> None:
    """Fill missing start/end in place, by character count between timed neighbours (PROTOCOL 3.4.3)."""
    n = len(ws)
    i = 0
    while i < n:
        if ws[i][0] is not None and ws[i][1] is not None:
            i += 1
            continue
        j = i
        while j < n and (ws[j][0] is None or ws[j][1] is None):
            j += 1
        left = ws[i - 1][1] if i > 0 else seg_start
        right = ws[j][0] if j < n else seg_end
        if right < left:
            right = left
        chars = [max(1, len(ws[k][2])) for k in range(i, j)]
        tot = sum(chars)
        t = left
        for k, c in zip(range(i, j), chars):
            d = (right - left) * c / tot
            ws[k][0], ws[k][1] = t, t + d
            t += d
        i = j


def merge_intervals(iv: list[tuple[float, float]], gap: float = 0.25) -> list[tuple[float, float]]:
    out = []
    for a, b in sorted(iv):
        if out and a - out[-1][1] <= gap:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def speaker_segments(words: list[dict]) -> dict[str, list[tuple[float, float]]]:
    per = defaultdict(list)
    for w in words:
        per[w["speaker"]].append((w["start"], w["end"]))
    return {s: merge_intervals(v) for s, v in per.items()}


def quiet_point(segs_all: list[tuple[float, float]], nominal: float) -> float | None:
    near = [(s, e) for s, e in segs_all if e > nominal - 10.5 and s < nominal + 10.5]
    for k in sorted(range(-1000, 1001), key=lambda k: (abs(k), k)):
        p = nominal + k * 0.01
        a, b = p - 0.15, p + 0.15
        if all(e <= a or s >= b for s, e in near):
            return round(p, 2)
    return None


def bucket_of(n: int) -> str | None:
    return {2: "2", 3: "3", 4: "4", 5: "5-6", 6: "5-6"}.get(n)


def candidate_windows(source: str, meeting: str, words, duration) -> list[dict]:
    segs = speaker_segments(words)
    allseg = sorted(x for v in segs.values() for x in v)
    out = []
    start = 60.0
    while start + WIN <= duration - 5:
        a = quiet_point(allseg, start)
        b = quiet_point(allseg, start + WIN) if a is not None else None
        if a is not None and b is not None and b > a + 120:
            inw = [w for w in words if w["start"] >= a and w["end"] <= b]
            crossing = [w for w in words if w["start"] < a < w["end"] or w["start"] < b < w["end"]]
            spk_time = defaultdict(float)
            for s, v in segs.items():
                for x, y in v:
                    spk_time[s] += max(0.0, min(y, b) - max(x, a))
            union = merge_intervals([(max(x, a), min(y, b)) for x, y in allseg if y > a and x < b], gap=0.0)
            cov = sum(y - x for x, y in union) / (b - a)
            spk = sorted({w["speaker"] for w in inw})
            n5 = sum(1 for s in spk if spk_time[s] >= 5.0)
            bk = bucket_of(len(spk))
            if not crossing and cov >= 0.70 and bk:
                out.append({"source": source, "session": meeting, "start": a, "end": b, "n_speakers": len(spk),
                            "n_speakers_5s": n5, "bucket": bk, "coverage": round(cov, 4), "speakers": spk,
                            "rank": h(SEED, "win", meeting, int(round(a * 1000)))})
        start += 30.0
    return out


SIGNAL_BLOCK_S = 10.0
SIGNAL_MIN_DBFS = -60.0


def signal_path(data: pathlib.Path, c: dict) -> pathlib.Path:
    return data / "signals" / (f"{c['session']}.Mix-Headset.wav" if c["source"] == "AMI"
                               else f"{c['session']}.interaction.wav")


def signal_ok(data: pathlib.Path, c: dict) -> tuple[bool, str]:
    """Rule 3.4.4a (amendment 1.1.0): every 10 s block of the window in the source mix must have an RMS level of at
    least -60 dBFS, so the reference never describes speech that the audio does not contain. Added after the source
    file of N56-1 (Btr001.interaction.wav) was found to be digital silence from about 3675 s while the annotation
    continues. Checked only for the window about to be chosen; needs that meeting's mix under <DATA>/signals."""
    p = signal_path(data, c)
    if not p.exists():
        raise SystemExit(f"rule 3.4.4a needs {p.name} under {p.parent} (download it, then run select again)")
    with wave.open(str(p), "rb") as w:
        sr, nch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        assert sw == 2, p
        worst = 0.0
        t = c["start"]
        while t < c["end"] - 1e-6:
            dur = min(SIGNAL_BLOCK_S, c["end"] - t)
            w.setpos(int(round(t * sr)))
            x = np.frombuffer(w.readframes(int(round(dur * sr))), dtype="<i2").astype(np.float64)
            if nch > 1:
                x = x.reshape(-1, nch).mean(axis=1)
            rms = math.sqrt(float(np.mean(x * x))) if x.size else 0.0
            db = 20 * math.log10(max(rms, 1.0) / 32768.0)
            worst = min(worst, db)
            if db < SIGNAL_MIN_DBFS:
                return False, f"block at {t:.1f} s has {db:.1f} dBFS"
            t += SIGNAL_BLOCK_S
    return True, f"quietest block {worst:.1f} dBFS"


def select(args) -> None:
    data = pathlib.Path(args.data)
    out = pathlib.Path(args.out)
    ann = data / "ann"
    excluded = set((out / "excluded_sessions.txt").read_text().split())
    log = [f"seed {SEED}", f"excluded sessions: {len(excluded)}"]
    # N candidates
    cands = []
    ami = [m for m in AMI_TEST if m not in excluded]
    icsi_all = sorted({p.name.split(".")[0] for p in (ann / "icsi" / "ICSI" / "Words").glob("*.words.xml")})
    icsi = [m for m in icsi_all if m not in excluded]
    log.append(f"eligible AMI test meetings: {ami}")
    log.append(f"eligible ICSI meetings ({len(icsi)}): {icsi}")
    for m in ami:
        w, d, _ = parse_ami(ann, m)
        cands += candidate_windows("AMI", m, w, d)
    for m in icsi:
        w, d, _ = parse_icsi(ann, m)
        cands += candidate_windows("ICSI", m, w, d)
    by_b = defaultdict(list)
    for c in cands:
        by_b[c["bucket"]].append(c)
    for b in ("2", "3", "4", "5-6"):
        log.append(f"bucket {b}: {len(by_b[b])} eligible windows in {len({c['session'] for c in by_b[b]})} sessions")
    chosen = {}
    used_s, used_p = set(), set()
    order = ["2", "3", "4", "5-6"]
    for rid, typ, bk, prof in WAVE1:
        if typ != "N":
            continue
        b = bk
        while True:
            pool = sorted(by_b[b], key=lambda c: c["rank"])
            pick = None
            for c in pool:
                if c["session"] in used_s or set(c["speakers"]) & used_p:
                    continue
                ok, why = signal_ok(data, c)  # amendment 1.1.0, rule 3.4.4a
                if not ok:
                    log.append(f"{rid}: {c['source']} {c['session']} {c['start']:.2f}-{c['end']:.2f} "
                               f"rejected by rule 3.4.4a ({why})")
                    continue
                pick = c
                break
            if pick or b == "5-6":
                break
            log.append(f"{rid}: no eligible window in bucket {b}; substituting next larger bucket (rule 3.4.7)")
            b = order[order.index(b) + 1]
        if not pick:
            raise SystemExit(f"{rid}: no window")
        used_s.add(pick["session"])
        used_p.update(pick["speakers"])
        chosen[rid] = pick
        log.append(f"{rid}: {pick['source']} {pick['session']} {pick['start']:.2f}-{pick['end']:.2f} "
                   f"speakers={pick['n_speakers']} (>=5 s: {pick['n_speakers_5s']}) coverage={pick['coverage']}")
    # C speakers
    lib = Libri(data / "downloads")
    plan = [(rid, bk) for rid, typ, bk, _ in WAVE1 if typ == "C"]
    alloc = allocate_speakers(lib, plan)
    for rid, s in alloc.items():
        log.append(f"{rid}: LibriSpeech dev speakers {s} sexes {[lib.speakers[x]['sex'] for x in s]}")
    sel = {"seed": SEED, "natural": chosen, "controlled_speakers": alloc,
           "librispeech_archives": lib.archives,
           "annotation_archives": {p.name: sha256_file(p) for p in (data / "downloads").glob("*.zip")},
           "candidate_counts": {b: len(v) for b, v in by_b.items()}}
    (out / "selection.json").write_text(json.dumps(sel, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                        newline="\n")
    (out / "selection_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(log))


def norm_words(s: str) -> str:
    return " ".join(s.split())


def build(args) -> None:
    data = pathlib.Path(args.data)
    out = pathlib.Path(args.out)
    aud = pathlib.Path(args.audio_out)
    aud.mkdir(parents=True, exist_ok=True)
    sel = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    lib = Libri(data / "downloads")
    ann = data / "ann"
    rttm, stm, uem, manifest, refjson, log = [], [], [], [], {}, []
    for rid, typ, bk, prof in WAVE1:
        if typ == "C":
            spks = sel["controlled_speakers"][rid]
            x, turns, info = build_controlled(lib, rid, spks, prof, log)
            lab = {s: f"spk{i + 1}" for i, s in enumerate(spks)}
            segs = []
            for t in turns:
                s, e = t["start_sample"] / SR, t["end_sample"] / SR
                segs.append({"speaker": lab[t["speaker"]], "start": round(s, 4), "end": round(e, 4),
                             "text": lib.text[t["utt"]], "source": f"LibriSpeech {t['utt']}"})
            words_n = sum(len(lib.text[t["utt"]].split()) for t in turns)
            sources = {"corpus": "LibriSpeech dev-clean/dev-other (OpenSLR SLR12)",
                       "utterances": [t["utt"] for t in turns], "speaker_map": lab, **info,
                       "profile": prof}
        else:
            c = sel["natural"][rid]
            parse = parse_ami if c["source"] == "AMI" else parse_icsi
            words, _, _ = parse(ann, c["session"])
            a, b = c["start"], c["end"]
            inw = sorted((w for w in words if w["start"] >= a and w["end"] <= b),
                         key=lambda w: (w["start"], w["speaker"]))
            order = []
            for w in inw:
                if w["speaker"] not in order:
                    order.append(w["speaker"])
            lab = {s: f"spk{i + 1}" for i, s in enumerate(order)}
            sig = data / "signals" / (f"{c['session']}.Mix-Headset.wav" if c["source"] == "AMI"
                                      else f"{c['session']}.interaction.wav")
            full = decode_file(sig)
            x = full[int(round(a * SR)): int(round(b * SR))].copy()
            per = speaker_segments([{**w, "start": w["start"] - a, "end": w["end"] - a} for w in inw])
            segs = []
            for s, ivs in per.items():
                for x0, x1 in ivs:
                    txt = " ".join(w["word"] for w in inw if w["speaker"] == s
                                   and w["start"] - a >= x0 - 1e-6 and w["end"] - a <= x1 + 1e-6)
                    segs.append({"speaker": lab[s], "start": round(x0, 4), "end": round(x1, 4), "text": txt})
            segs.sort(key=lambda g: (g["start"], g["speaker"]))
            refjson.setdefault("_words", {})[rid] = [
                {"speaker": lab[w["speaker"]], "start": round(w["start"] - a, 4), "end": round(w["end"] - a, 4),
                 "word": w["word"]} for w in inw]
            words_n = len(inw)
            sources = {"corpus": c["source"], "session": c["session"], "window_start": a, "window_end": b,
                       "signal": sig.name, "signal_sha256": sha256_file(sig), "speaker_map": lab,
                       "n_speakers_5s": c["n_speakers_5s"], "coverage": c["coverage"]}
            info = {}
        fn = f"sdb26-{rid}.wav"
        write_wav(aud / fn, x)
        dur = len(x) / SR
        n_spk = len({g["speaker"] for g in segs})
        speech = merge_intervals([(g["start"], g["end"]) for g in segs], gap=0.0)
        speech_s = sum(e - s for s, e in speech)
        ov = overlap_seconds(segs)
        for g in segs:
            rttm.append(f"SPEAKER {rid} 1 {g['start']:.3f} {g['end'] - g['start']:.3f} <NA> <NA> {g['speaker']} "
                        f"<NA> <NA>")
            stm.append(f"{rid} 1 {g['speaker']} {g['start']:.3f} {g['end']:.3f} {norm_words(g['text'])}")
        uem.append(f"{rid} 1 0.000 {dur:.3f}")
        refjson[rid] = segs
        manifest.append({"recording_id": rid, "type": typ, "type_label": (
            "controlled synthetic mixture of real speech" if typ == "C" else "natural meeting excerpt"),
            "bucket": str(bk), "n_speakers": n_spk, "duration_s": round(dur, 3),
            "speech_s": round(speech_s, 3), "overlap_s": round(ov, 3), "n_ref_words": words_n,
            "file": fn, "sha256": sha256_file(aud / fn), "sources": sources})
    (out / "reference.rttm").write_text("\n".join(rttm) + "\n", encoding="utf-8", newline="\n")
    (out / "uem.uem").write_text("\n".join(uem) + "\n", encoding="utf-8", newline="\n")
    # Full text references (incl. AMI/ICSI meeting text) go to the private directory; the public copy keeps
    # meeting segments without text (SOURCE_LICENCES.md: meeting text is not redistributed).
    priv = pathlib.Path(args.private_out)
    priv.mkdir(parents=True, exist_ok=True)
    (priv / "reference.stm").write_text("\n".join(stm) + "\n", encoding="utf-8", newline="\n")
    (priv / "reference.json").write_text(json.dumps(refjson, indent=1, ensure_ascii=False) + "\n",
                                         encoding="utf-8", newline="\n")
    pub = {rid: ([{**g, "text": None} for g in segs] if rid.startswith("N") else segs)
           for rid, segs in refjson.items() if rid != "_words"}
    (out / "reference.public.json").write_text(json.dumps(pub, indent=1, ensure_ascii=False) + "\n",
                                               encoding="utf-8", newline="\n")
    (out / "reference.public.stm").write_text("\n".join(x for x in stm if x.startswith("C")) + "\n",
                                              encoding="utf-8", newline="\n")
    (priv / "SHA256SUMS").write_text("".join(f"{sha256_file(priv / n)}  {n}\n" for n in
                                             ("reference.stm", "reference.json")), encoding="utf-8", newline="\n")
    (out / "dataset_manifest.json").write_text(json.dumps({"seed": SEED, "recordings": manifest}, indent=1) + "\n",
                                               encoding="utf-8", newline="\n")
    with open(out / "dataset_manifest.csv", "w", newline="", encoding="utf-8") as f:
        cols = ["recording_id", "type", "type_label", "bucket", "n_speakers", "duration_s", "speech_s",
                "overlap_s", "n_ref_words", "file", "sha256", "source_summary"]
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for m in manifest:
            s = m["sources"]
            summ = (f"{s['corpus']} {s['session']} {s['window_start']:.2f}-{s['window_end']:.2f}"
                    if m["type"] == "N" else f"LibriSpeech dev speakers {','.join(s['speakers'])}")
            w.writerow({**{k: m[k] for k in cols if k in m}, "source_summary": summ})
    (out / "build_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8", newline="\n")
    for m in manifest:
        print(m["recording_id"], m["n_speakers"], m["duration_s"], m["speech_s"], m["overlap_s"], m["n_ref_words"],
              m["sha256"][:12])


def overlap_seconds(segs: list[dict]) -> float:
    ev = []
    for g in segs:
        ev.append((g["start"], 1))
        ev.append((g["end"], -1))
    ev.sort(key=lambda e: (e[0], e[1]))
    cur, last, tot = 0, 0.0, 0.0
    for t, d in ev:
        if cur >= 2:
            tot += t - last
        cur += d
        last = t
    return tot


def build_pilot(args) -> None:
    """PROTOCOL 12: pilot file P-1 from the three LibriSpeech dev speakers ranked LAST; never compared."""
    data = pathlib.Path(args.data)
    aud = pathlib.Path(args.audio_out)
    aud.mkdir(parents=True, exist_ok=True)
    lib = Libri(data / "downloads")
    spks = lib.dev_speakers()[-3:]
    log: list[str] = []
    x, turns, info = build_controlled(lib, "P-1", spks, {"overlap_rate": 0.2, "interjections": 2}, log)
    write_wav(aud / "sdb26-P-1.wav", x)
    lab = {s: f"spk{i + 1}" for i, s in enumerate(spks)}
    segs = [{"speaker": lab[t["speaker"]], "start": round(t["start_sample"] / SR, 4),
             "end": round(t["end_sample"] / SR, 4), "text": lib.text[t["utt"]]} for t in turns]
    out = pathlib.Path(args.out) / "pilot"
    out.mkdir(parents=True, exist_ok=True)
    (out / "P-1.reference.json").write_text(json.dumps({"P-1": segs, "speakers": spks, "info": info,
                                                        "duration_s": len(x) / SR,
                                                        "sha256": sha256_file(aud / "sdb26-P-1.wav")}, indent=1)
                                            + "\n", encoding="utf-8", newline="\n")
    print("\n".join(log))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["select", "build", "pilot"])
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--audio-out")
    ap.add_argument("--private-out", default=None)
    a = ap.parse_args()
    {"select": select, "build": build, "pilot": build_pilot}[a.stage](a)


if __name__ == "__main__":
    main()
