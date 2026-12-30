"""Offline tests for the dialect ASR benchmark. No network, no API keys."""

import json
import wave

import pytest

from benchmarking import dialect_benchmark as bench


def _wav(path, seconds=1.0, rate=8000):
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * int(rate * seconds))


def _manifest(tmp_path, rows):
    for index, row in enumerate(rows):
        # Distinct lengths give distinct bytes (the cache is keyed by audio content).
        _wav(tmp_path / row["audio"], row.get("_seconds", 12.0) + 0.05 * index)
    path = tmp_path / "manifest.jsonl"
    path.write_text(
        "\n".join(json.dumps({k: v for k, v in r.items() if not k.startswith("_")}) for r in rows),
        encoding="utf-8",
    )
    return path


def _row(i, speaker, group="dialect", reference="vi starter nå", dialect="nord", language="no"):
    return {
        "id": f"c{i}",
        "audio": f"c{i}.wav",
        "reference": reference if group != "silence" else "",
        "corpus": "demo",
        "dialect": dialect,
        "group": group,
        "speaker": speaker,
        "language": language,
    }


def test_manifest_reads_wav_duration_and_validates(tmp_path):
    path = _manifest(tmp_path, [_row(1, "a")])
    clip = bench.load_manifest(path)[0]
    assert clip.duration_s == pytest.approx(12.0)
    assert clip.stratum == "demo/nord"


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r.update(group="weird"),
        lambda r: r.update(reference=""),
        lambda r: r.pop("speaker"),
    ],
)
def test_manifest_rejects_bad_rows(tmp_path, mutate):
    row = _row(1, "a")
    mutate(row)
    path = _manifest(tmp_path, [row])
    with pytest.raises(bench.BenchmarkError):
        bench.load_manifest(path)


def test_silence_clip_must_have_empty_reference(tmp_path):
    row = _row(1, "a", group="silence")
    row["reference"] = "text"
    path = _manifest(tmp_path, [row])
    with pytest.raises(bench.BenchmarkError):
        bench.load_manifest(path)


def test_cost_uses_provider_minimum_billing(tmp_path):
    clips = bench.load_manifest(_manifest(tmp_path, [dict(_row(1, "a"), _seconds=3.0)]))
    turbo = bench.estimate_cost_usd(clips, bench.MODELS["whisper-turbo"])
    scribe = bench.estimate_cost_usd(clips, bench.MODELS["scribe-v2"])
    assert turbo == pytest.approx(10 / 3600 * 0.040)  # billed as 10 s
    assert scribe == pytest.approx(3 / 3600 * 0.20)  # no minimum


def test_wer_is_summed_not_averaged():
    clip_a = bench.Clip("a", None, "one two three four five six seven eight nine ten", "c", "d", "dialect", "s1", "en", 10)
    clip_b = bench.Clip("b", None, "one", "c", "d", "dialect", "s2", "en", 10)
    rows = [bench.score_clip(clip_a, clip_a.reference), bench.score_clip(clip_b, "wrong")]
    agg = bench.aggregate(rows)
    assert agg["wer"] == pytest.approx(1 / 11)  # not the 50% a per-clip mean would give


def test_arabic_cleaning_removes_marks_and_unifies_alef():
    assert bench.clean_text("أَحْمَد", "ar") == bench.clean_text("احمد", "ar")
    assert bench.clean_text("[laughs] hello <noise>", "en").split() == ["hello"]


def test_failed_request_counts_as_empty_hypothesis():
    clip = bench.Clip("a", None, "one two three", "c", "d", "dialect", "s", "en", 5)
    score = bench.score_clip(clip, "", failed=True)
    assert score.word_errors == 3 and score.failed


def test_silence_summary_counts_hallucinated_text():
    quiet = bench.Clip("q", None, "", "c", "d", "silence", "s", "en", 30)
    rows = [bench.score_clip(quiet, "Teksting av someone"), bench.score_clip(quiet, "")]
    summary = bench.silence_summary(rows)
    assert summary["output_rate"] == pytest.approx(0.5)
    assert summary["words_per_minute"] == pytest.approx(3 / 1.0)


def _paired(n_speakers, base_errors, chal_errors, words=20):
    base, chal = [], []
    for i in range(n_speakers):
        for tag, errors, bucket in (("b", base_errors, base), ("c", chal_errors, chal)):
            bucket.append(
                bench.ClipScore(f"x{i}", "c/d", "dialect", f"c:s{i}", words, errors, 0, 100, errors, 0, 10, False)
            )
    return base, chal


def test_bootstrap_detects_a_clear_advantage_and_is_deterministic():
    base, chal = _paired(15, 8, 3)
    first = bench.paired_speaker_bootstrap(base, chal, iterations=2000)
    second = bench.paired_speaker_bootstrap(base, chal, iterations=2000)
    assert first == second
    assert first["relative_reduction"] == pytest.approx(5 / 8)
    assert first["ci95_difference"][0] > 0
    assert bench.is_strong_advantage(first)


def test_bootstrap_does_not_flag_identical_models():
    base, chal = _paired(15, 5, 5)
    result = bench.paired_speaker_bootstrap(base, chal, iterations=2000)
    assert not bench.is_strong_advantage(result)
    assert result["absolute_points"] == 0


def test_gain_driven_by_two_speakers_is_not_a_strong_advantage():
    base, chal = _paired(15, 5, 5)
    for i in (0, 1):
        chal[i] = bench.ClipScore(f"x{i}", "c/d", "dialect", f"c:s{i}", 20, 0, 0, 100, 0, 0, 10, False)
        base[i] = bench.ClipScore(f"x{i}", "c/d", "dialect", f"c:s{i}", 20, 20, 0, 100, 20, 0, 10, False)
    result = bench.paired_speaker_bootstrap(base, chal, iterations=2000)
    assert result["relative_reduction_without_top2_speakers"] == pytest.approx(0.0)
    assert not bench.is_strong_advantage(result)


def test_holm_adjustment_is_monotone_and_capped():
    adjusted = bench.holm_adjust([0.01, 0.04, 0.03])
    assert adjusted == pytest.approx([0.03, 0.06, 0.06])
    assert all(0 <= p <= 1 for p in bench.holm_adjust([0.6, 0.9]))


class _Resp:
    def __init__(self, status, payload):
        self.status_code, self._payload, self.text = status, payload, json.dumps(payload)

    def json(self):
        return self._payload


def test_run_uses_cache_enforces_budget_and_never_leaks_the_key(tmp_path, capsys):
    rows = [_row(1, "a"), _row(2, "b")]
    clips = bench.load_manifest(_manifest(tmp_path, rows))
    cache = tmp_path / "cache"
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs["headers"], kwargs["data"]))
        return _Resp(200, {"text": "vi starter nå", "language": "no"})

    env = {"GROQ_API_KEY": "gsk_SECRET", "ELEVENLABS_API_KEY": "xi_SECRET"}
    models = ["whisper-turbo", "scribe-v3"]

    with pytest.raises(bench.BenchmarkError):  # budget guard, nothing sent
        bench.run_benchmark(clips, models, ["forced"], cache, 0.0000001, env, fake_post)
    assert calls == []

    with pytest.raises(bench.BenchmarkError):  # missing key, nothing sent
        bench.run_benchmark(clips, models, ["forced"], cache, 5, {"GROQ_API_KEY": "x"}, fake_post)
    assert calls == []

    summary = bench.run_benchmark(clips, models, ["forced"], cache, 5, env, fake_post)
    assert summary == {"requested": 4, "ok": 4, "failed": 0, "cached": 0}
    groq = [c for c in calls if "groq" in c[0]][0]
    assert groq[2]["temperature"] == "0" and groq[2]["language"] == "no"
    scribe = [c for c in calls if "elevenlabs" in c[0]][0]
    assert scribe[2]["model_id"] == "scribe_v3" and scribe[2]["diarize"] == "false"

    again = bench.run_benchmark(clips, models, ["forced"], cache, 5, env, fake_post)
    assert again["requested"] == 0 and again["cached"] == 4
    assert len(calls) == 4  # cache prevented any second payment
    assert not any("SECRET" in p.read_text(encoding="utf-8") for p in cache.rglob("*.json"))
    assert "SECRET" not in capsys.readouterr().out


def test_failed_response_is_recorded_not_dropped(tmp_path):
    clips = bench.load_manifest(_manifest(tmp_path, [_row(1, "a")]))
    cache = tmp_path / "cache"

    def fail(url, **kwargs):
        return _Resp(400, {"detail": "bad audio"})

    summary = bench.run_benchmark(clips, ["scribe-v2"], ["forced"], cache, 5, {"ELEVENLABS_API_KEY": "k"}, fail, log=lambda m: None)
    assert summary["failed"] == 1
    text, failed, missing = bench.load_hypothesis(cache, bench.MODELS["scribe-v2"], clips[0], "forced")
    assert (text, failed, missing) == ("", True, False)


def test_report_end_to_end_with_fake_results(tmp_path):
    rows = []
    for i in range(12):
        rows.append(_row(i, f"s{i}", reference="en to tre fire fem seks syv åtte ni ti"))
    rows.append(_row(99, "q", group="silence"))
    clips = bench.load_manifest(_manifest(tmp_path, rows))
    cache = tmp_path / "cache"
    reference = "en to tre fire fem seks syv åtte ni ti"

    def fake_post(url, **kwargs):
        if "groq" in url:
            return _Resp(200, {"text": "en to tre fire fem seks syv ni ti Teksting av Nicolai Winther"})
        return _Resp(200, {"text": reference})

    bench.run_benchmark(clips, ["whisper-turbo", "scribe-v2"], ["forced"], cache, 5,
                        {"GROQ_API_KEY": "g", "ELEVENLABS_API_KEY": "e"}, fake_post)
    report = bench.build_report(clips, ["whisper-turbo", "scribe-v2"], "forced", cache, ["whisper-turbo"], iterations=500)
    assert report["missing_results"] == 0
    comparison = report["comparisons"][0]
    assert comparison["challenger"] == "scribe-v2" and comparison["strong_advantage"]
    assert report["per_model"]["whisper-turbo"]["_silence"]["output_rate"] == 1.0
    markdown = bench.render_markdown(report)
    assert "scribe-v2" in markdown and "YES" in markdown


def test_deepinfra_request_matches_production_shape(tmp_path):
    clips = bench.load_manifest(_manifest(tmp_path, [_row(1, "a")]))
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs["headers"], kwargs["data"]))
        return _Resp(200, {"text": "vi starter nå"})

    summary = bench.run_benchmark(
        clips, ["di-whisper-turbo", "di-whisper-v3"], ["forced"], tmp_path / "cache", 1,
        {"DEEPINFRA_API_KEY": "di_SECRET"}, fake_post,
    )
    assert summary["ok"] == 2
    url, headers, data = calls[0]
    assert url == "https://api.deepinfra.com/v1/openai/audio/transcriptions"
    assert headers == {"Authorization": "Bearer di_SECRET"}
    assert data["model"] == "openai/whisper-large-v3-turbo"
    assert data["language"] == "no" and data["temperature"] == "0"
    assert calls[1][2]["model"] == "openai/whisper-large-v3"
