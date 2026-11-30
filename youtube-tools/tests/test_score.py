"""Synthetic tests for the YouTube benchmark scorer and dataset helpers (run before any product result exists)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import build_dataset as bd  # noqa: E402
import score  # noqa: E402

VIDEO_EN = {"video_id": "ytb26-c01", "language": "en", "caption_state": "none", "duration_s": 100.0}
VIDEO_PL = {"video_id": "ytb26-c10", "language": "pl", "caption_state": "none", "duration_s": 100.0}
NONE = {"manual": [], "auto": []}


def _run(tmp_path: Path, text: str, name: str = "out.txt", **extra) -> tuple[dict, Path]:
    raw = tmp_path / name
    raw.write_text(text, encoding="utf-8")
    run = {"product": "X", "product_key": "x", "category": "A", "video_id": "ytb26-c01", "outcome": "completed",
           "account": "none", "raw_file": name, **extra}
    return run, raw


def test_perfect_transcript_scores_zero(tmp_path):
    run, raw = _run(tmp_path, "Hello, world. It's twenty five past.")
    row = score.score_run(run, raw, "HELLO WORLD IT IS TWENTY FIVE PAST", VIDEO_EN)
    assert row["wer"] == 0.0 and row["complete"] and not row["loop_flag"]


def test_english_normalizer_maps_numbers_and_contractions(tmp_path):
    run, raw = _run(tmp_path, "it's 25 past")
    row = score.score_run(run, raw, "IT IS TWENTY FIVE PAST", VIDEO_EN)
    assert row["wer"] == 0.0
    assert row["wer_asr_text_v1"] > 0  # secondary normalizer keeps digits vs words apart


def test_truncated_output_is_partial(tmp_path):
    words = [f"k{a}{b}" for a in "abcdefghij" for b in "abcdefghij"]  # 100 alphabetic tokens
    ref = " ".join(words)
    run, raw = _run(tmp_path, " ".join(words[:70]))
    row = score.score_run(run, raw, ref, VIDEO_EN)
    assert row["D"] == 30 and row["deletion_share"] == 0.3 and not row["complete"]


def test_srt_time_coverage_marks_partial(tmp_path):
    srt = "1\n00:00:00,000 --> 00:00:50,000\nhello world\n"
    run, raw = _run(tmp_path, srt, name="out.srt")
    row = score.score_run(run, raw, "hello world", VIDEO_EN)
    assert row["time_coverage"] == 0.5 and not row["complete"]


def test_repetition_loop_is_flagged(tmp_path):
    run, raw = _run(tmp_path, "start " + "and then " * 10 + "end")
    row = score.score_run(run, raw, "start and then end", VIDEO_EN)
    assert row["longest_repeat_run"] >= 8 and row["loop_flag"]


def test_polish_keeps_diacritics(tmp_path):
    run, raw = _run(tmp_path, "Zażółć gęślą jaźń.")
    row = score.score_run(run, raw, "zazolc gesla jazn", VIDEO_PL)
    assert row["wer"] == 1.0


def test_empty_output_is_all_deletions(tmp_path):
    run, raw = _run(tmp_path, "   ")
    row = score.score_run(run, raw, "red green blue", VIDEO_EN)
    assert row["D"] == 3 and row["wer"] == 1.0 and not row["complete"]


def test_caption_state_gate():
    assert score.caption_ok({"caption_state_before": NONE, "caption_state_after": NONE}, "none")
    assert not score.caption_ok({"caption_state_before": NONE, "caption_state_after": {"manual": [], "auto": ["en"]}}, "none")
    assert not score.caption_ok({"caption_state_before": NONE}, "none")
    assert score.caption_ok({}, "auto")


def test_bootstrap_is_deterministic_and_paired():
    rows = lambda wer_errors: {f"v{i}": {"S": e, "D": 0, "I": 0, "N": 100} for i, e in enumerate(wer_errors)}
    data = {"a": rows([5, 6, 7, 5]), "b": rows([10, 12, 9, 11])}
    one, two = score.bootstrap(data, ["v0", "v1", "v2", "v3"]), score.bootstrap(data, ["v0", "v1", "v2", "v3"])
    assert one == two
    lo, hi = one["paired_diff_ci95"]["a - b"]
    assert hi < 0  # a is better on every video


def test_srt_builder_round_trips_through_cue_parser():
    pieces = [bd.Piece(0.0, 4.0, "one two three"), bd.Piece(4.5, 9.0, "four five")]
    cues = score.parse_cues(bd.to_srt(pieces, max_words=2))
    assert " ".join(c[2] for c in cues) == "one two three four five"
    assert cues[-1][1] == 9.0


def test_ami_segment_boundaries_fall_in_gaps():
    words = [(float(t), t + 0.8, "A", "w") for t in range(0, 1000)]  # 0.2 s gaps everywhere
    words += [(1000.0 + 2 * k, 1000.0 + 2 * k + 1.0, "A", "w") for k in range(400)]  # 1 s gaps later
    start, end = bd.ami_segment(sorted(words), target=100, slot=0, min_gap=0.4)
    assert start >= 1000 and end - start >= 100
    assert all(not (s < start < e) and not (s < end < e) for s, e, _, _ in words)


def test_excluded_sets_cover_previous_benchmarks():
    assert "1089-134686" in bd.EXCLUDED_LS_CHAPTERS and "IS1000a" in bd.EXCLUDED_AMI
    ami_meetings = {p["meeting"] for _, _, src, p, _, _ in bd.PLAN if src == "ami"}
    assert not ami_meetings & bd.EXCLUDED_AMI
