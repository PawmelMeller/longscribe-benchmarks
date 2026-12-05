"""Unit tests for metrics and parsers (PROTOCOL.md section 6). Run: python -m pytest -q speaker-diarization/tests"""
import importlib.util
import math
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))

import parse_exports as pe  # noqa: E402
import sdb_metrics as m  # noqa: E402

HAVE_PYANNOTE = importlib.util.find_spec("pyannote") is not None and importlib.util.find_spec("pyannote.metrics") is not None
HAVE_MEETEVAL = importlib.util.find_spec("meeteval") is not None
UEM = (0.0, 20.0)

REF = [
    {"speaker": "A", "start": 0.0, "end": 5.0, "text": "hello there how are you"},
    {"speaker": "B", "start": 5.0, "end": 10.0, "text": "fine thanks and you"},
    {"speaker": "A", "start": 10.0, "end": 15.0, "text": "very well indeed thank you"},
    {"speaker": "C", "start": 15.0, "end": 20.0, "text": "good morning everyone"},
]


def rename(segs, mp):
    return [{**s, "speaker": mp.get(s["speaker"], s["speaker"])} for s in segs]


def both_der(ref, hyp, collar=0.0, skip_overlap=False):
    ind = m.der_independent(ref, hyp, UEM)
    if HAVE_PYANNOTE and collar == 0.0 and not skip_overlap:
        lib = m.der_pyannote(ref, hyp, UEM)
        assert lib["der"] == pytest.approx(ind["der"], abs=1e-3)
    return ind


def cp(ref, hyp):
    r = m.cpwer_independent(m.speaker_streams(ref), m.speaker_streams(hyp))
    if HAVE_MEETEVAL:
        assert m.cpwer_meeteval(ref, hyp)["errors"] == r["errors"]
    return r


def test_perfect():
    assert both_der(REF, REF)["der"] == 0
    assert cp(REF, REF)["cpwer"] == 0


def test_label_swap_is_free():
    hyp = rename(REF, {"A": "SPEAKER_02", "B": "SPEAKER_00", "C": "x"})
    assert both_der(REF, hyp)["der"] == 0
    assert cp(REF, hyp)["cpwer"] == 0


def test_merge_two_speakers():
    hyp = rename(REF, {"C": "A"})
    d = both_der(REF, hyp)
    assert d["confusion"] == pytest.approx(5.0, abs=0.01)
    assert d["der"] == pytest.approx(0.25, abs=1e-3)
    assert cp(REF, hyp)["errors"] == 6  # 3 C words inserted into A's stream + 3 deleted from C


def test_split_one_speaker():
    hyp = [dict(s) for s in REF]
    hyp[2]["speaker"] = "A2"
    d = both_der(REF, hyp)
    assert d["confusion"] == pytest.approx(5.0, abs=0.01)
    assert m.speaker_count(hyp) == 4


def test_overlap_missed_when_single_speaker():
    ref = REF + [{"speaker": "B", "start": 12.0, "end": 14.0, "text": "yes"}]
    d = both_der(ref, REF)
    assert d["missed"] == pytest.approx(2.0, abs=0.01)
    if HAVE_PYANNOTE:
        so = m.der_pyannote(ref, REF, UEM, skip_overlap=True)
        assert so["missed"] == pytest.approx(0.0, abs=1e-6)


def test_missing_segment():
    d = both_der(REF, REF[:3])
    assert d["missed"] == pytest.approx(5.0, abs=0.01)
    assert cp(REF, REF[:3])["errors"] == 3


def test_shifted_timestamps_and_collar():
    hyp = [{**s, "start": s["start"] + 0.2, "end": s["end"] + 0.2} for s in REF]
    d = both_der(REF, hyp)
    assert d["der"] > 0
    if HAVE_PYANNOTE:
        with_collar = m.der_pyannote(REF, hyp, UEM, collar=0.5)
        assert with_collar["der"] < d["der"]


def test_empty_export():
    d = m.der_independent(REF, [], UEM)
    assert d["der"] == pytest.approx(1.0)
    r = m.cpwer_independent(m.speaker_streams(REF), {})
    assert r["cpwer"] == pytest.approx(1.0)
    parsed = pe.parse_text("", 20.0)
    assert parsed["segments"] == []


def test_duplicated_utterance_counts_insertions():
    hyp = REF + [dict(REF[1])]
    assert cp(REF, hyp)["errors"] == 4


def test_wrong_speaker_count():
    hyp = rename(REF, {"B": "A", "C": "A"})
    assert m.speaker_count(hyp) == 1
    assert m.speaker_count(REF) == 3


def test_unknown_labels_are_a_separate_speaker():
    lab = pe.clean_label("Unknown speaker")
    assert lab == pe.UNKNOWN_LABEL
    hyp = [dict(s) for s in REF]
    hyp[3]["speaker"] = lab
    assert both_der(REF, hyp)["der"] == 0  # unknown maps to C one-to-one
    hyp[1]["speaker"] = lab               # now unknown covers B and C
    assert both_der(REF, hyp)["confusion"] == pytest.approx(5.0, abs=0.01)


def test_incomplete_transcript_deletions():
    hyp = [dict(s) for s in REF]
    hyp[0]["text"] = "hello there"
    assert cp(REF, hyp)["errors"] == 3


def test_no_labels_all_words_one_speaker():
    hyp = [{**s, "speaker": None} for s in REF]
    r = cp(REF, hyp)
    assert r["errors"] == 2 * (4 + 3)  # B and C words deleted from their streams and inserted into the one stream
    assert math.isnan(m.label_coverage([])) and m.label_coverage(hyp) == 0


def test_normalization():
    assert m.normalize("It’s a well-known fact & “OK”!") == ["it's", "a", "well", "known", "fact",
                                                                       "and", "ok"]


# --------------------------------------------------------------------------------------------------- parsers

def test_parse_srt_with_labels_carried():
    srt = ("1\n00:00:00,000 --> 00:00:02,500\nSpeaker 1: Hello there.\n\n"
           "2\n00:00:02,500 --> 00:00:04,000\nHow are you?\n\n"
           "3\n00:00:04,000 --> 00:00:06,000\n[Speaker 2] Fine.\n")
    h = pe.parse_subtitles(srt, "srt")
    assert h["tier"] == "T2"
    assert [s["speaker"] for s in h["segments"]] == ["Speaker 1", "Speaker 1", "Speaker 2"]
    assert h["segments"][1]["start"] == 2.5


def test_parse_vtt_voice_tags():
    vtt = "WEBVTT\n\n00:00.000 --> 00:01.500\n<v Alice>Hi there</v>\n\n00:01.500 --> 00:03.000\n<v Bob>Hey</v>\n"
    h = pe.parse_subtitles(vtt, "vtt")
    assert [s["speaker"] for s in h["segments"]] == ["Alice", "Bob"]
    assert h["segments"][0]["text"] == "Hi there"


def test_parse_srt_without_labels_is_t4():
    h = pe.parse_subtitles("1\n00:00:00,000 --> 00:00:01,000\nhello\n", "srt")
    assert h["tier"] == "T4"


def test_parse_txt_paragraph_headers_with_times():
    txt = ("Speaker 1 (00:00)\nHello there how are you\n\nSpeaker 2 (00:05)\nFine thanks\n\n"
           "(Transcribed by TurboScribe.ai. Go Unlimited to remove this message.)\n")
    h = pe.parse_text(txt, 20.0)
    assert h["tier"] == "T2"
    assert [(s["speaker"], s["start"], s["end"]) for s in h["segments"]] == [("Speaker 1", 0.0, 5.0),
                                                                             ("Speaker 2", 5.0, 20.0)]
    assert "turboscribe" not in " ".join(s["text"].lower() for s in h["segments"])


def test_parse_txt_ts_then_label():
    h = pe.parse_text("[00:00:01] Speaker A: hi\n[00:00:03] Speaker B: hello\n", 10.0)
    assert [(s["speaker"], s["start"]) for s in h["segments"]] == [("Speaker A", 1.0), ("Speaker B", 3.0)]


def test_parse_txt_labels_without_times_is_t3():
    h = pe.parse_text("Speaker 1: hi there\nSpeaker 2: hello\n", 10.0)
    assert h["tier"] == "T3"
    assert all(s["start"] is None for s in h["segments"])


def test_parse_txt_no_labels_is_t4():
    h = pe.parse_text("just some words\nand more words\n", 10.0)
    assert h["tier"] == "T4"


def test_parse_json_words_and_rttm():
    js = '{"words": [{"type": "word", "text": "hi", "start": 0.1, "end": 0.3, "speaker_id": "speaker_0"}]}'
    h = pe.parse_json(js)
    assert h["tier"] == "T1" and h["segments"][0]["speaker"] == "speaker_0"
    r = pe.parse_rttm("SPEAKER rec 1 0.50 1.25 <NA> <NA> SPEAKER_00 <NA> <NA>\n")
    assert r["segments"][0]["end"] == pytest.approx(1.75)


def test_parse_label_colon_bracket_timestamp_and_header_lines():
    # layout seen in a stored trial export during the parser pilot (synthetic text here)
    txt = ("my-file.mp3\n\n(Transcribed by Sonix.ai - Remove this message by upgrading your Sonix account)\n\n"
           "Speaker 1: [00:00:01] first words here\n\nSpeaker 2: [00:00:04] second words\n")
    h = pe.parse_text(txt, 10.0)
    assert h["tier"] == "T2"
    assert [(s["speaker"], s["start"]) for s in h["segments"]] == [("Speaker 1", 1.0), ("Speaker 2", 4.0)]


def test_promo_lines_in_other_languages_and_srt_cues_removed():
    txt = "(Ztranskrybowane przez TurboScribe. Przejdz na Nielimitowany, aby usunac te wiadomosc.)\n\nhello world\n"
    h = pe.parse_text(txt, 10.0)
    assert " ".join(s["text"] for s in h["segments"]) == "hello world"
    srt = ("1\n00:00:00,300 --> 00:00:02,000\n(Transcribed by TurboScribe.ai. Go Unlimited to remove this message.)\n\n"
           "2\n00:00:02,000 --> 00:00:03,000\nSpeaker 1: hi\n")
    hs = pe.parse_subtitles(srt, "srt")
    assert len(hs["segments"]) == 1 and hs["segments"][0]["speaker"] == "Speaker 1"


def test_signal_rule_rejects_silent_block(tmp_path):
    """Rule 3.4.4a (amendment 1.1.0): a window with a digitally silent 10 s block is rejected."""
    import wave

    import numpy as np

    import build_dataset as bd
    sr = 16000
    rng = np.random.default_rng(0)
    x = (rng.standard_normal(sr * 60) * 3000).astype("<i2")
    x[sr * 35:] = 0  # silent from 35 s
    (tmp_path / "signals").mkdir()
    with wave.open(str(tmp_path / "signals" / "Bxx001.interaction.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(x.tobytes())
    ok, _ = bd.signal_ok(tmp_path, {"source": "ICSI", "session": "Bxx001", "start": 0.0, "end": 30.0})
    bad, why = bd.signal_ok(tmp_path, {"source": "ICSI", "session": "Bxx001", "start": 10.0, "end": 55.0})
    assert ok and not bad and "40.0 s" in why
