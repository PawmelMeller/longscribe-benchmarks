import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/free_tools_bench.py"
spec = importlib.util.spec_from_file_location("free_tools_bench", SCRIPT)
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)


def _rows(n=40, seconds=10):
    return [
        {"id": str(i), "file_name": f"{i}.wav", "raw_transcription": f"zdanie numer {i}",
         "num_samples": seconds * bench.SAMPLE_RATE}
        for i in range(n)
    ]


def test_selection_is_deterministic_and_whole_utterances():
    a = bench.select_utterances(_rows(), "pl_pl", "seed")
    b = bench.select_utterances(list(reversed(_rows())), "pl_pl", "seed")
    assert [r["id"] for r in a] == [r["id"] for r in b]
    assert sum(r["num_samples"] for r in a) / bench.SAMPLE_RATE >= 120
    assert len(a) == 12  # 12 x 10 s, stops once 120 s is reached


def test_selection_changes_with_seed_and_skips_repeated_ids():
    assert [r["id"] for r in bench.select_utterances(_rows(), "pl_pl", "s1")] != [
        r["id"] for r in bench.select_utterances(_rows(), "pl_pl", "s2")
    ]
    rows = _rows(30) + [dict(r, file_name="dup-" + r["file_name"]) for r in _rows(30)]
    picked = bench.select_utterances(rows, "pl_pl", "seed")
    assert len({r["id"] for r in picked}) == len(picked)


def test_selection_fails_when_not_enough_speech():
    with pytest.raises(ValueError):
        bench.select_utterances(_rows(5), "pl_pl", "seed")


def test_scoring_keeps_diacritics():
    exact = bench.score_pair("Zażółć gęślą jaźń", "zażółć gęślą jaźń!")
    assert exact["wer"]["errors"] == 0
    stripped = bench.score_pair("Zażółć gęślą jaźń", "zazolc gesla jazn")
    assert stripped["wer"]["errors"] == 3


def test_pooled_rate_and_bootstrap():
    stats = [bench.score_pair("a b c d", "a b c d")["wer"], bench.score_pair("a b c d", "a b x d")["wer"]]
    assert bench.pooled_rate(stats) == pytest.approx(1 / 8)
    low, high = bench.bootstrap_ci(stats, iterations=500)
    assert 0 <= low <= high <= 0.25
    with pytest.raises(ValueError):
        bench.bootstrap_ci(stats[:1])
