"""Run the local open-source reference class on the wave-1 recordings (PROTOCOL.md sections 4, 8, 10).

  python run_local.py pyannote --model pyannote/speaker-diarization-community-1 --name pyannote-community-1 \
      --audio <dir with sdb26-*.wav> --runs <speaker-diarization/runs> [--config auto|known_count]
  python run_local.py whisperx --audio ... --runs ... [--whisper-model large-v3] [--config auto|known_count]

Defaults only; on CPU. Writes runs/<name>/<config>/<recording>/attempt-01/{run.json, output.rttm|output.json}.
An existing attempt directory is never overwritten (a new attempt number is created only by --repeat-reason).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import pathlib
import platform
import time

ORDER = ["N4-1", "C2-1", "N56-2", "C3-1", "N2-1", "C6-1"]  # N56-1 withdrawn, replaced in place (amendment 1.1.0)


RESUME = False


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def attempt_dir(runs: pathlib.Path, name: str, config: str, rid: str, repeat_reason: str | None) -> pathlib.Path:
    base = runs / name / config / rid
    n = 1
    while (base / f"attempt-{n:02d}").exists():
        n += 1
    if n > 1 and not repeat_reason:
        if RESUME:
            return None  # first attempt exists: skip, never overwrite
        raise SystemExit(f"{base} already has attempts; repeats need --repeat-reason (technical failure only)")
    d = base / f"attempt-{n:02d}"
    d.mkdir(parents=True)
    return d


def known_counts(data: pathlib.Path) -> dict[str, int]:
    m = json.loads((data / "dataset_manifest.json").read_text(encoding="utf-8"))
    return {r["recording_id"]: r["n_speakers"] for r in m["recordings"]}


def load_wav(path: pathlib.Path):
    """16 kHz mono 16-bit PCM WAV -> {'waveform': (1, n) float tensor, 'sample_rate'} (pyannote in-memory input).
    Used because torchcodec cannot load FFmpeg on the Windows run machine (found in the P-1 pilot)."""
    import wave

    import numpy as np
    import torch
    with wave.open(str(path), "rb") as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    return {"waveform": torch.from_numpy(x).unsqueeze(0), "sample_rate": sr}


def write_rttm(path: pathlib.Path, rid: str, turns) -> None:
    lines = [f"SPEAKER {rid} 1 {s:.3f} {e - s:.3f} <NA> <NA> {lab} <NA> <NA>" for s, e, lab in turns]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8", newline="\n")


def run_pyannote(a) -> None:
    import pyannote.audio
    import torch
    from pyannote.audio import Pipeline
    pipe = Pipeline.from_pretrained(a.model)
    counts = known_counts(pathlib.Path(a.data)) if a.config == "known_count" else {}
    torch.manual_seed(0)
    for rid in (a.recordings or ORDER):
        wav = pathlib.Path(a.audio) / f"sdb26-{rid}.wav"
        d = attempt_dir(pathlib.Path(a.runs), a.name, a.config, rid, a.repeat_reason)
        if d is None:
            print(rid, "skipped (attempt-01 exists)", flush=True)
            continue
        kw = {"num_speakers": counts[rid]} if a.config == "known_count" else {}
        t0 = time.time()
        started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        try:
            out = pipe(load_wav(wav), **kw)
            ann = getattr(out, "speaker_diarization", out)
            turns = [(seg.start, seg.end, lab) for seg, _, lab in ann.itertracks(yield_label=True)]
            write_rttm(d / "output.rttm", rid, turns)
            outcome, err = "completed", None
        except Exception as e:  # noqa: BLE001  (recorded, never hidden)
            outcome, err, turns = "failed_processing", repr(e), []
        rec = {
            "product": a.name, "model": a.model, "access_class": "local_open_source", "config": a.config,
            "settings": kw or "defaults (automatic number of speakers)", "recording": rid,
            "input_file": wav.name, "input_sha256": sha(wav), "started_utc": started,
            "runtime_s": round(time.time() - t0, 2), "outcome": outcome, "error": err,
            "export_files": {"output.rttm": sha(d / "output.rttm")} if outcome == "completed" else {},
            "tier": "T1", "labels_origin": "pipeline output", "times_origin": "pipeline output",
            "software": {"pyannote.audio": pyannote.audio.__version__, "torch": torch.__version__,
                         "python": platform.python_version(), "device": "cpu"},
            "repeat_reason": a.repeat_reason,
        }
        (d / "run.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(rid, outcome, rec["runtime_s"], len(turns), flush=True)


def run_whisperx(a) -> None:
    import whisperx
    from whisperx.diarize import DiarizationPipeline
    counts = known_counts(pathlib.Path(a.data)) if a.config == "known_count" else {}
    model = whisperx.load_model(a.whisper_model, "cpu", compute_type="int8", language="en")
    diar = DiarizationPipeline(device="cpu")
    for rid in (a.recordings or ORDER):
        wav = pathlib.Path(a.audio) / f"sdb26-{rid}.wav"
        d = attempt_dir(pathlib.Path(a.runs), a.name, a.config, rid, a.repeat_reason)
        if d is None:
            print(rid, "skipped (attempt-01 exists)", flush=True)
            continue
        t0 = time.time()
        started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        kw = {"num_speakers": counts[rid]} if a.config == "known_count" else {}
        try:
            audio = whisperx.load_audio(str(wav))
            res = model.transcribe(audio, batch_size=8)
            am, meta = whisperx.load_align_model(language_code="en", device="cpu")
            res = whisperx.align(res["segments"], am, meta, audio, "cpu", return_char_alignments=False)
            dseg = diar(audio, **kw)
            res = whisperx.assign_word_speakers(dseg, res)
            segs = [{"speaker": s.get("speaker"), "start": s.get("start"), "end": s.get("end"),
                     "text": s.get("text", "").strip()} for s in res["segments"]]
            (d / "output.json").write_text(json.dumps({"segments": segs}, indent=1, ensure_ascii=False) + "\n",
                                           encoding="utf-8", newline="\n")
            outcome, err = "completed", None
        except Exception as e:  # noqa: BLE001
            outcome, err = "failed_processing", repr(e)
        rec = {
            "product": a.name, "model": f"whisperx {a.whisper_model} int8 + default diarization pipeline (pyannote/speaker-diarization-community-1)",
            "access_class": "local_open_source", "config": a.config,
            "settings": kw or "defaults (language en, automatic number of speakers)", "recording": rid,
            "input_file": wav.name, "input_sha256": sha(wav), "started_utc": started,
            "runtime_s": round(time.time() - t0, 2), "outcome": outcome, "error": err,
            "export_files": {"output.json": sha(d / "output.json")} if outcome == "completed" else {},
            "tier": "T1", "labels_origin": "pipeline output", "times_origin": "pipeline output (segment level)",
            "software": {**{k: importlib.metadata.version(k) for k in ("whisperx", "pyannote.audio", "faster-whisper",
                                                                        "ctranslate2", "torch")},
                         "python": platform.python_version(), "device": "cpu"},
            "repeat_reason": a.repeat_reason,
        }
        (d / "run.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(rid, outcome, rec["runtime_s"], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tool", choices=["pyannote", "whisperx"])
    ap.add_argument("--model", default="pyannote/speaker-diarization-community-1")
    ap.add_argument("--name", default=None)
    ap.add_argument("--whisper-model", default="large-v3")
    ap.add_argument("--audio", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--config", default="auto", choices=["auto", "known_count"])
    ap.add_argument("--repeat-reason")
    ap.add_argument("--resume", action="store_true", help="skip recordings that already have a first attempt")
    ap.add_argument("--recordings", nargs="*", help="pilot only: e.g. P-1 (default: the wave-1 queue order)")
    a = ap.parse_args()
    a.name = a.name or a.tool
    global RESUME
    RESUME = a.resume
    run_pyannote(a) if a.tool == "pyannote" else run_whisperx(a)


if __name__ == "__main__":
    main()
