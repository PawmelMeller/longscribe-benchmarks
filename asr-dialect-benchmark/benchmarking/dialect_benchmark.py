"""Dialect ASR benchmark: Whisper (DeepInfra as in production, or Groq) versus ElevenLabs Scribe.

Offline-first. ``plan`` and ``report`` never touch the network. ``run`` calls the
providers only for clips that are not already cached, and refuses to start when
the estimated cost exceeds ``--max-cost-usd``. API keys come from the
environment (DEEPINFRA_API_KEY, GROQ_API_KEY, ELEVENLABS_API_KEY) and are never printed or stored.

Method (protocol: PROTOCOL.md):
* identical audio and normalization for every model;
* WER/CER are summed per (corpus, dialect), never averaged per clip;
* failed requests count as an empty hypothesis and are reported, not dropped;
* silence clips (empty reference) are scored separately as a hallucination test;
* paired cluster bootstrap over speakers, Holm correction across comparisons.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import time
import unicodedata
import wave
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from benchmarking.transcription_metrics import (
    character_error_stats,
    word_error_stats,
)

PROTOCOL_VERSION = "dialect-bench-v1"

GROUP_DIALECT = "dialect"
GROUP_CONTROL = "control"
GROUP_SILENCE = "silence"
GROUPS = (GROUP_DIALECT, GROUP_CONTROL, GROUP_SILENCE)

# Strong-advantage criteria (fixed before looking at any result).
MIN_RELATIVE_REDUCTION = 0.20
MIN_ABSOLUTE_POINTS = 0.02
BOOTSTRAP_ITERATIONS = 10_000
BOOTSTRAP_SEED = 20261229
ALPHA = 0.05


@dataclass(frozen=True)
class ModelSpec:
    key: str
    provider: str  # "groq", "deepinfra" or "elevenlabs"
    model_id: str
    price_per_hour_usd: float
    min_billed_seconds: float = 0.0


# Prices as quoted by the providers on 2026-12-29 (verify before a big run).
# Groq bills a minimum of 10 seconds per request.
MODELS: dict[str, ModelSpec] = {
    "whisper-turbo": ModelSpec("whisper-turbo", "groq", "whisper-large-v3-turbo", 0.040, 10.0),
    "whisper-v3": ModelSpec("whisper-v3", "groq", "whisper-large-v3", 0.111, 10.0),
    "scribe-v2": ModelSpec("scribe-v2", "elevenlabs", "scribe_v2", 0.20),
    "scribe-v3": ModelSpec("scribe-v3", "elevenlabs", "scribe_v3", 0.20),
    # The path LongScribe Standard actually uses in production. The large-v3
    # price is a conservative placeholder: confirm it on the DeepInfra model page.
    "di-whisper-turbo": ModelSpec("di-whisper-turbo", "deepinfra", "openai/whisper-large-v3-turbo", 0.012),
    "di-whisper-v3": ModelSpec("di-whisper-v3", "deepinfra", "openai/whisper-large-v3", 0.05),
}

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
SCRIBE_URL = "https://api.elevenlabs.io/v1/speech-to-text"
DEEPINFRA_URL = "https://api.deepinfra.com/v1/openai/audio/transcriptions"
ENV_KEY_FOR_PROVIDER = {
    "groq": "GROQ_API_KEY",
    "elevenlabs": "ELEVENLABS_API_KEY",
    "deepinfra": "DEEPINFRA_API_KEY",
}

LANGUAGE_MODES = ("forced", "auto")


class BenchmarkError(ValueError):
    """Invalid manifest, configuration or run request."""


# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Clip:
    clip_id: str
    audio: Path
    reference: str
    corpus: str
    dialect: str
    group: str
    speaker: str
    language: str
    duration_s: float
    language_by_provider: Mapping[str, str] = field(default_factory=dict)

    @property
    def stratum(self) -> str:
        return f"{self.corpus}/{self.dialect}"


def _wav_duration(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as handle:
            rate = handle.getframerate()
            return handle.getnframes() / rate if rate else None
    except (wave.Error, EOFError, OSError):
        return None


def load_manifest(path: str | Path) -> list[Clip]:
    """Read a JSONL manifest. Audio paths are relative to the manifest folder."""
    manifest_path = Path(path)
    base = manifest_path.parent
    clips: list[Clip] = []
    seen: set[str] = set()
    for line_no, raw in enumerate(manifest_path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BenchmarkError(f"{manifest_path.name}:{line_no}: invalid JSON ({exc})") from exc
        for name in ("id", "audio", "corpus", "dialect", "group", "speaker", "language"):
            if not str(row.get(name, "")).strip():
                raise BenchmarkError(f"{manifest_path.name}:{line_no}: missing '{name}'")
        if row["group"] not in GROUPS:
            raise BenchmarkError(f"{manifest_path.name}:{line_no}: group must be one of {GROUPS}")
        clip_id = str(row["id"])
        if clip_id in seen:
            raise BenchmarkError(f"{manifest_path.name}:{line_no}: duplicate id {clip_id}")
        seen.add(clip_id)
        reference = str(row.get("reference", "") or "")
        if row["group"] == GROUP_SILENCE:
            if reference.strip():
                raise BenchmarkError(f"{manifest_path.name}:{line_no}: silence clips need an empty reference")
        elif not reference.strip():
            raise BenchmarkError(f"{manifest_path.name}:{line_no}: dialect/control clips need a reference")
        audio = (base / str(row["audio"])).resolve()
        duration = row.get("duration_s")
        if duration is None:
            duration = _wav_duration(audio)
        if duration is None or float(duration) <= 0:
            raise BenchmarkError(f"{manifest_path.name}:{line_no}: duration_s missing and not readable from WAV")
        clips.append(
            Clip(
                clip_id=clip_id,
                audio=audio,
                reference=reference,
                corpus=str(row["corpus"]),
                dialect=str(row["dialect"]),
                group=str(row["group"]),
                speaker=str(row["speaker"]),
                language=str(row["language"]),
                duration_s=float(duration),
                language_by_provider=dict(row.get("language_by_provider") or {}),
            )
        )
    if not clips:
        raise BenchmarkError(f"{manifest_path.name}: no clips")
    return clips


# --------------------------------------------------------------------------
# Cost plan
# --------------------------------------------------------------------------


def estimate_cost_usd(clips: Sequence[Clip], model: ModelSpec) -> float:
    total = 0.0
    for clip in clips:
        billed = max(clip.duration_s, model.min_billed_seconds)
        total += billed / 3600.0 * model.price_per_hour_usd
    return total


def build_plan(
    clips: Sequence[Clip],
    model_keys: Sequence[str],
    modes: Sequence[str],
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """Cost estimate. Cached clips cost nothing when a cache directory is given."""
    unknown = [key for key in model_keys if key not in MODELS]
    if unknown:
        raise BenchmarkError(f"unknown model(s): {', '.join(unknown)}")
    bad_modes = [mode for mode in modes if mode not in LANGUAGE_MODES]
    if bad_modes:
        raise BenchmarkError(f"unknown language mode(s): {', '.join(bad_modes)}")
    per_model: dict[str, dict[str, Any]] = {}
    total = 0.0
    for key in model_keys:
        model = MODELS[key]
        todo: list[Clip] = []
        for mode in modes:
            for clip in clips:
                if cache_dir is not None and cache_path(cache_dir, model, clip, mode).exists():
                    continue
                todo.append(clip)
        cost = estimate_cost_usd(todo, model)
        per_model[key] = {
            "requests": len(todo),
            "audio_minutes": round(sum(c.duration_s for c in todo) / 60.0, 2),
            "estimated_usd": round(cost, 4),
        }
        total += cost
    return {
        "protocol": PROTOCOL_VERSION,
        "clips": len(clips),
        "strata": sorted({clip.stratum for clip in clips}),
        "speakers": len({(clip.corpus, clip.speaker) for clip in clips}),
        "models": per_model,
        "estimated_total_usd": round(total, 4),
    }


# --------------------------------------------------------------------------
# Cache and providers
# --------------------------------------------------------------------------


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()[:20]


def request_language(clip: Clip, model: ModelSpec, mode: str) -> str | None:
    if mode == "auto":
        return None
    return clip.language_by_provider.get(model.provider) or clip.language


def cache_path(cache_dir: Path, model: ModelSpec, clip: Clip, mode: str) -> Path:
    language = request_language(clip, model, mode) or "auto"
    key = f"{_file_digest(clip.audio)}-{mode}-{language}"
    return cache_dir / model.key / f"{key}.json"


class ProviderError(RuntimeError):
    pass


def _post_with_retry(post: Callable[..., Any], url: str, attempts: int = 3, **kwargs: Any) -> Any:
    last: Any = None
    for attempt in range(1, attempts + 1):
        last = post(url, **kwargs)
        status = getattr(last, "status_code", 0)
        if status not in (429, 500, 502, 503, 504) or attempt == attempts:
            return last
        time.sleep(2.0 * attempt)
    return last


def transcribe_clip(
    clip: Clip,
    model: ModelSpec,
    mode: str,
    api_key: str,
    post: Callable[..., Any],
    timeout: float = 300.0,
) -> dict[str, Any]:
    """One API call with fixed settings. Never logs or returns the key."""
    language = request_language(clip, model, mode)
    started = time.perf_counter()
    with clip.audio.open("rb") as audio:
        files = {"file": (clip.audio.name, audio, "application/octet-stream")}
        if model.provider == "groq":
            data = {"model": model.model_id, "response_format": "verbose_json", "temperature": "0"}
            if language:
                data["language"] = language
            response = _post_with_retry(
                post,
                GROQ_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                data=data,
                files=files,
                timeout=timeout,
            )
        elif model.provider == "deepinfra":
            data = {"model": model.model_id, "response_format": "verbose_json", "temperature": "0"}
            if language:
                data["language"] = language
            response = _post_with_retry(
                post,
                DEEPINFRA_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                data=data,
                files=files,
                timeout=timeout,
            )
        elif model.provider == "elevenlabs":
            data = {
                "model_id": model.model_id,
                "tag_audio_events": "false",
                "diarize": "false",
                "no_verbatim": "false",
            }
            if language:
                data["language_code"] = language
            response = _post_with_retry(
                post,
                SCRIBE_URL,
                headers={"xi-api-key": api_key},
                data=data,
                files=files,
                timeout=timeout,
            )
        else:
            raise BenchmarkError(f"unknown provider {model.provider}")
    elapsed = round(time.perf_counter() - started, 2)
    status = getattr(response, "status_code", 0)
    if status != 200:
        # Keep only a short, key-free error excerpt.
        body = str(getattr(response, "text", ""))[:200]
        return {"ok": False, "status": status, "error": body, "text": "", "request_s": elapsed}
    payload = response.json()
    return {
        "ok": True,
        "status": 200,
        "text": str(payload.get("text", "") or ""),
        "detected_language": payload.get("language") or payload.get("language_code"),
        "request_s": elapsed,
    }


def run_benchmark(
    clips: Sequence[Clip],
    model_keys: Sequence[str],
    modes: Sequence[str],
    cache_dir: Path,
    max_cost_usd: float,
    env: Mapping[str, str],
    post: Callable[..., Any],
    log: Callable[[str], None] = print,
) -> dict[str, int]:
    """Fill the cache. Refuses to start above the budget or without keys."""
    plan = build_plan(clips, model_keys, modes, cache_dir)
    if plan["estimated_total_usd"] > max_cost_usd:
        raise BenchmarkError(
            f"estimated cost ${plan['estimated_total_usd']:.4f} exceeds --max-cost-usd "
            f"${max_cost_usd:.4f}; nothing was sent"
        )
    for key in model_keys:
        env_name = ENV_KEY_FOR_PROVIDER[MODELS[key].provider]
        if not str(env.get(env_name, "")).strip():
            raise BenchmarkError(f"{env_name} is not set (needed for {key}); nothing was sent")
    done = skipped = failed = 0
    for key in model_keys:
        model = MODELS[key]
        api_key = str(env[ENV_KEY_FOR_PROVIDER[model.provider]]).strip()
        for mode in modes:
            for clip in clips:
                path = cache_path(cache_dir, model, clip, mode)
                if path.exists():
                    skipped += 1
                    continue
                result = transcribe_clip(clip, model, mode, api_key, post)
                result.update({"model": key, "mode": mode, "clip": clip.clip_id})
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
                if result["ok"]:
                    done += 1
                else:
                    failed += 1
                    log(f"FAILED {key} {mode} {clip.clip_id}: HTTP {result['status']}")
    return {"requested": done + failed, "ok": done, "failed": failed, "cached": skipped}


# --------------------------------------------------------------------------
# Text cleaning and scoring
# --------------------------------------------------------------------------

_ANNOTATION_RE = re.compile(r"\[[^\]]*\]|<[^>]*>")
_ARABIC_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي"})


def clean_text(text: str, language: str) -> str:
    """Per-language cleanup applied to references AND hypotheses before scoring.

    Annotation tags in [] or <> are removed. Arabic: diacritics and tatweel are
    removed and alef variants / alef maqsura unified (nothing else).
    """
    value = unicodedata.normalize("NFC", str(text))
    value = _ANNOTATION_RE.sub(" ", value)
    if language.lower().startswith("ar"):
        value = "".join(ch for ch in value if unicodedata.category(ch) != "Mn" and ch != "\u0640")
        value = value.translate(_ARABIC_ALEF)
    return value


@dataclass(frozen=True)
class ClipScore:
    clip_id: str
    stratum: str
    group: str
    speaker_key: str
    ref_words: int
    word_errors: int
    insertions: int
    ref_chars: int
    char_errors: int
    hyp_words: int
    duration_s: float
    failed: bool


def score_clip(clip: Clip, hypothesis: str, failed: bool = False) -> ClipScore:
    reference = clean_text(clip.reference, clip.language)
    hypothesis = clean_text(hypothesis, clip.language)
    words = word_error_stats(reference, hypothesis)
    chars = character_error_stats(reference, hypothesis)
    hyp_words = len(hypothesis.split()) if hypothesis.strip() else 0
    return ClipScore(
        clip_id=clip.clip_id,
        stratum=clip.stratum,
        group=clip.group,
        speaker_key=f"{clip.corpus}:{clip.speaker}",
        ref_words=words.reference_units,
        word_errors=words.errors,
        insertions=words.insertions,
        ref_chars=chars.reference_units,
        char_errors=chars.errors,
        hyp_words=hyp_words,
        duration_s=clip.duration_s,
        failed=failed,
    )


def load_hypothesis(cache_dir: Path, model: ModelSpec, clip: Clip, mode: str) -> tuple[str, bool, bool]:
    """Return (text, failed, missing). Missing results are an empty hypothesis."""
    path = cache_path(cache_dir, model, clip, mode)
    if not path.exists():
        return "", True, True
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("ok"):
        return "", True, False
    return str(data.get("text", "")), False, False


def _rate(errors: int, total: int) -> float | None:
    return errors / total if total else None


def aggregate(scores: Iterable[ClipScore]) -> dict[str, Any]:
    items = list(scores)
    ref_words = sum(s.ref_words for s in items)
    ref_chars = sum(s.ref_chars for s in items)
    return {
        "clips": len(items),
        "speakers": len({s.speaker_key for s in items}),
        "reference_words": ref_words,
        "wer": _rate(sum(s.word_errors for s in items), ref_words),
        "cer": _rate(sum(s.char_errors for s in items), ref_chars),
        "insertion_rate": _rate(sum(s.insertions for s in items), ref_words),
        "failed_clips": sum(1 for s in items if s.failed),
    }


def silence_summary(scores: Iterable[ClipScore]) -> dict[str, Any]:
    items = list(scores)
    minutes = sum(s.duration_s for s in items) / 60.0
    return {
        "clips": len(items),
        "clips_with_text": sum(1 for s in items if s.hyp_words > 0),
        "output_rate": _rate(sum(1 for s in items if s.hyp_words > 0), len(items)),
        "words_per_minute": (sum(s.hyp_words for s in items) / minutes) if minutes else None,
        "failed_clips": sum(1 for s in items if s.failed),
    }


# --------------------------------------------------------------------------
# Statistics
# --------------------------------------------------------------------------


def _by_speaker(base: Sequence[ClipScore], challenger: Sequence[ClipScore]) -> dict[str, list[int]]:
    """speaker -> [base_errors, challenger_errors, reference_words]."""
    cells: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for b, c in zip(base, challenger):
        if b.clip_id != c.clip_id:
            raise BenchmarkError("paired comparison needs identical clip order")
        cell = cells[b.speaker_key]
        cell[0] += b.word_errors
        cell[1] += c.word_errors
        cell[2] += b.ref_words
    return cells


def _wer_pair(cells: Iterable[Sequence[int]]) -> tuple[float, float] | None:
    rows = list(cells)
    total = sum(r[2] for r in rows)
    if total <= 0:
        return None
    return sum(r[0] for r in rows) / total, sum(r[1] for r in rows) / total


def paired_speaker_bootstrap(
    base: Sequence[ClipScore],
    challenger: Sequence[ClipScore],
    iterations: int = BOOTSTRAP_ITERATIONS,
    seed: int = BOOTSTRAP_SEED,
) -> dict[str, Any]:
    """Compare two models on the same clips, resampling whole speakers.

    ``base`` is the reference model (e.g. Whisper); a positive difference means
    the challenger (e.g. Scribe) has the lower WER.
    """
    cells = _by_speaker(base, challenger)
    speakers = list(cells)
    point = _wer_pair(cells.values())
    if point is None or not speakers:
        raise BenchmarkError("no reference words to compare")
    base_wer, chal_wer = point
    rng = random.Random(seed)
    diffs: list[float] = []
    for _ in range(iterations):
        sample = [cells[speakers[rng.randrange(len(speakers))]] for _ in speakers]
        pair = _wer_pair(sample)
        if pair is not None:
            diffs.append(pair[0] - pair[1])
    diffs.sort()
    low = diffs[int(0.025 * (len(diffs) - 1))]
    high = diffs[int(0.975 * (len(diffs) - 1))]
    not_better = sum(1 for d in diffs if d <= 0)
    p_value = min(1.0, 2.0 * min(not_better, len(diffs) - not_better) / len(diffs))
    # Robustness: drop the two speakers that contribute most of the improvement.
    ranked = sorted(speakers, key=lambda s: cells[s][0] - cells[s][1], reverse=True)
    rest = _wer_pair(cells[s] for s in speakers if s not in ranked[:2])
    rel_without_top2 = None
    if rest is not None and rest[0] > 0:
        rel_without_top2 = (rest[0] - rest[1]) / rest[0]
    return {
        "baseline_wer": base_wer,
        "challenger_wer": chal_wer,
        "absolute_points": base_wer - chal_wer,
        "relative_reduction": (base_wer - chal_wer) / base_wer if base_wer > 0 else None,
        "ci95_difference": [low, high],
        "p_value": p_value,
        "speakers": len(speakers),
        "relative_reduction_without_top2_speakers": rel_without_top2,
    }


def holm_adjust(p_values: Sequence[float]) -> list[float]:
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        value = min(1.0, (len(p_values) - rank) * p_values[index])
        running = max(running, value)
        adjusted[index] = running
    return adjusted


def is_strong_advantage(result: Mapping[str, Any]) -> bool:
    rel = result.get("relative_reduction")
    rel_top2 = result.get("relative_reduction_without_top2_speakers")
    low, _high = result["ci95_difference"]
    return bool(
        rel is not None
        and rel >= MIN_RELATIVE_REDUCTION
        and result["absolute_points"] >= MIN_ABSOLUTE_POINTS
        and low > 0
        and rel_top2 is not None
        and rel_top2 >= MIN_RELATIVE_REDUCTION
    )


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------


def build_report(
    clips: Sequence[Clip],
    model_keys: Sequence[str],
    mode: str,
    cache_dir: Path,
    baselines: Sequence[str],
    iterations: int = BOOTSTRAP_ITERATIONS,
) -> dict[str, Any]:
    scores: dict[str, list[ClipScore]] = {}
    missing = 0
    for key in model_keys:
        model = MODELS[key]
        rows: list[ClipScore] = []
        for clip in clips:
            text, failed, was_missing = load_hypothesis(cache_dir, model, clip, mode)
            missing += int(was_missing)
            rows.append(score_clip(clip, text, failed))
        scores[key] = rows
    strata = sorted({c.stratum for c in clips if c.group in (GROUP_DIALECT, GROUP_CONTROL)})
    per_model: dict[str, Any] = {}
    for key in model_keys:
        per_model[key] = {
            stratum: aggregate(
                s for s in scores[key] if s.stratum == stratum and s.group != GROUP_SILENCE
            )
            for stratum in strata
        }
        silence = [s for s in scores[key] if s.group == GROUP_SILENCE]
        if silence:
            per_model[key]["_silence"] = silence_summary(silence)
    comparisons: list[dict[str, Any]] = []
    for base_key in baselines:
        if base_key not in scores:
            continue
        for chal_key in model_keys:
            if chal_key == base_key:
                continue
            for stratum in strata:
                idx = [i for i, c in enumerate(clips) if c.stratum == stratum and c.group != GROUP_SILENCE]
                base_rows = [scores[base_key][i] for i in idx]
                chal_rows = [scores[chal_key][i] for i in idx]
                try:
                    result = paired_speaker_bootstrap(base_rows, chal_rows, iterations)
                except BenchmarkError:
                    continue
                result.update({"baseline": base_key, "challenger": chal_key, "stratum": stratum})
                comparisons.append(result)
    adjusted = holm_adjust([c["p_value"] for c in comparisons])
    for comparison, p_adj in zip(comparisons, adjusted):
        comparison["p_holm"] = p_adj
        comparison["strong_advantage"] = is_strong_advantage(comparison) and p_adj < ALPHA
    return {
        "protocol": PROTOCOL_VERSION,
        "language_mode": mode,
        "models": list(model_keys),
        "missing_results": missing,
        "per_model": per_model,
        "comparisons": comparisons,
        "criteria": {
            "min_relative_reduction": MIN_RELATIVE_REDUCTION,
            "min_absolute_points": MIN_ABSOLUTE_POINTS,
            "bootstrap_iterations": iterations,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "holm_alpha": ALPHA,
        },
    }


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def render_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        f"# Dialect ASR benchmark ({report['protocol']}, language mode: {report['language_mode']})",
        "",
        "Exploratory first round. Public corpora may have been seen in training by any model. "
        "WER is summed per stratum, not averaged per clip.",
        "",
    ]
    if report["missing_results"]:
        lines += [f"WARNING: {report['missing_results']} results are missing and count as empty.", ""]
    lines += ["| Model | Stratum | Clips | Speakers | WER | CER | Insertions | Failed |", "|---|---|---|---|---|---|---|---|"]
    for model, strata in report["per_model"].items():
        for stratum, agg in strata.items():
            if stratum == "_silence":
                continue
            lines.append(
                f"| {model} | {stratum} | {agg['clips']} | {agg['speakers']} | {_pct(agg['wer'])} | "
                f"{_pct(agg['cer'])} | {_pct(agg['insertion_rate'])} | {agg['failed_clips']} |"
            )
    silence_rows = [(m, s["_silence"]) for m, s in report["per_model"].items() if "_silence" in s]
    if silence_rows:
        lines += ["", "## Silence and noise (hallucination test)", "", "| Model | Clips | With text | Words/min | Failed |", "|---|---|---|---|---|"]
        for model, s in silence_rows:
            wpm = "n/a" if s["words_per_minute"] is None else f"{s['words_per_minute']:.2f}"
            lines.append(f"| {model} | {s['clips']} | {_pct(s['output_rate'])} | {wpm} | {s['failed_clips']} |")
    if report["comparisons"]:
        lines += [
            "",
            "## Paired comparisons (speaker bootstrap, Holm-adjusted)",
            "",
            "| Baseline | Challenger | Stratum | WER base | WER chal | Rel. reduction | Abs. points | 95% CI of difference | p (Holm) | Without top 2 speakers | Strong? |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for c in report["comparisons"]:
            low, high = c["ci95_difference"]
            lines.append(
                f"| {c['baseline']} | {c['challenger']} | {c['stratum']} | {_pct(c['baseline_wer'])} | "
                f"{_pct(c['challenger_wer'])} | {_pct(c['relative_reduction'])} | "
                f"{c['absolute_points'] * 100:.1f} pp | [{low * 100:.1f}, {high * 100:.1f}] pp | "
                f"{c['p_holm']:.3f} | {_pct(c['relative_reduction_without_top2_speakers'])} | "
                f"{'YES' if c['strong_advantage'] else 'no'} |"
            )
    lines += [
        "",
        "Strong advantage requires: relative WER reduction >= 20%, >= 2 percentage points, "
        "95% CI of the difference above zero, Holm-adjusted p < 0.05, and still >= 20% after "
        "removing the two speakers that contribute most of the gain.",
        "",
    ]
    return "\n".join(lines)
