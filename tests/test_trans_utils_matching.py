import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "funclip"))

from utils.trans_utils import extract_timestamps, pre_proc, proc
from videoclipper import VideoClipper


def test_clip_plan_timestamps_allow_whole_seconds_on_either_side():
    plan = (
        "1. [00:00:00-00:00:09,500] First highlight\n"
        "2. [01:02:03,015 - 01:02:05] Later\n"
        "3. [00:00:00-00:00:01] Replay"
    )
    assert extract_timestamps(plan) == [[0, 9500], [3723015, 3725000], [0, 1000]]


def test_two_digit_clip_fractions_match_the_same_three_digit_boundaries():
    plan = "[00:00:00,25-00:00:00,750] [00:00:01,050-00:00:01,10]"
    ranges = extract_timestamps(plan)
    assert ranges == [[250, 750], [1050, 1100]]

    samples = np.arange(32000, dtype=np.int16)
    state = {"audio_input": (16000, samples), "sentences": []}
    (_, audio), _, _ = VideoClipper(None).clip(
        "", 0, 0, state, timestamp_list=[[start * 16, end * 16] for start, end in ranges]
    )
    np.testing.assert_array_equal(audio, np.concatenate([samples[4000:12000], samples[16800:17600]]))


def test_clip_plan_skips_invalid_ranges_without_losing_a_valid_selection():
    plan = (
        "[00:00:09-00:00:07] [00:00:00-00:00:00] "
        "[00:60:00,000-01:02:00,000] [00:00:01,000-00:00:61,999] "
        "[00:00:00,-00:00:02] [00:00:04,000-00:00:09,500]"
    )
    assert extract_timestamps(plan) == [[4000, 9500]]


def test_proc_matches_contiguous_chinese_using_token_timestamps():
    raw = "嗯那么今天我们就简"
    timestamps = [
        [230, 290], [590, 650], [710, 770],
        [890, 950], [1010, 1070], [1250, 1310],
        [1430, 1490], [1610, 1670], [1970, 2030],
    ]

    assert proc(raw, timestamps, pre_proc(raw[:8])) == [[3680, 26720]]
    assert proc(raw, timestamps, pre_proc("简")) == [[31520, 32480]]


def test_proc_preserves_ascii_case_insensitive_matching():
    timestamps = [[0, 100], [100, 200]]
    assert proc("Hello WORLD", timestamps, "hello world") == [[0, 3200]]


def test_clip_reuses_alignment_only_within_one_selection(monkeypatch):
    from utils import trans_utils

    calls = []
    original = trans_utils._timestamp_layouts

    def track(raw, tokens, count):
        calls.append(raw)
        return original(raw, tokens, count)

    monkeypatch.setattr(trans_utils, "_timestamp_layouts", track)
    samples = np.arange(6400, dtype=np.float64)
    state = {
        "audio_input": (16000, samples),
        "recog_res_raw": "left right left",
        "timestamp": [[0, 100], [100, 200], [200, 300]],
        "sentences": [],
    }
    clipper = VideoClipper(None)
    (_, result), message, _ = clipper.clip("right[1,2]#left#missing#right", 0, 0, state)
    np.testing.assert_array_equal(result, np.concatenate([
        samples[1616:3232], samples[:1600], samples[3200:4800], samples[1600:3200]
    ]))
    assert "No.3" in message
    assert calls == ["left right left"]

    state["recog_res_raw"] = "right left left"
    (_, result), _, _ = clipper.clip("right", 0, 0, state)
    np.testing.assert_array_equal(result, samples[:1600])
    assert calls == ["left right left", "right left left"]


def test_proc_keeps_repeated_matches_non_overlapping():
    timestamps = [[0, 100], [100, 200], [200, 300], [300, 400]]
    expected = [[0, 3200], [3200, 6400]]

    assert proc("哈哈哈哈", timestamps, pre_proc("哈哈")) == expected
    assert proc("哈 哈 哈 哈", timestamps, pre_proc("哈哈")) == expected


def test_clip_does_not_duplicate_audio_for_repeated_matches():
    timestamps = [[0, 100], [100, 200], [200, 300], [300, 400]]
    state = {
        "audio_input": (16000, np.arange(6400, dtype=np.float64)),
        "recog_res_raw": "哈 哈 哈 哈",
        "timestamp": timestamps,
        "sentences": [],
    }
    clipper = VideoClipper(None)

    (_, audio), _, _ = clipper.clip("哈哈", 0, 0, state)

    assert len(audio) == 6400
    np.testing.assert_array_equal(audio, state["audio_input"][1])


@pytest.mark.parametrize("raw, count, query, expected", [
    ("我 ， 你", 3, "你", [[3200, 4800]]),
    ("我 ， 你", 2, "你", [[1600, 3200]]),
    ("我，你", 3, "你", [[3200, 4800]]),
    ("我，你", 2, "我你", [[0, 3200]]),
    ("北京 上海 OK", 3, "ok", [[3200, 4800]]),
    ("北京 上海 OK", 3, "北京上海", [[0, 3200]]),
    ("北京 上海 OK", 3, "京上", []),
    ("北京 上海 OK", 5, "京上", [[1600, 4800]]),
    ("北京 ， OK", 3, "京", []),  # ambiguous token vs field timing
    ("北京 ， OK", 3, "OK", [[3200, 4800]]),
    ("AI模型。", 3, "模型", [[1600, 4800]]),
    ("Hello   WORLD", 2, "world", [[1600, 3200]]),
    ("125 1.25.", 2, "1.25", [[1600, 3200]]),
    ("125 1.25.", 2, "125", [[0, 1600]]),
    ("花125元花1.25元", 6, "1.25元", [[6400, 9600]]),
    ("3.14% 314%", 2, "3.14%", [[0, 1600]]),
    ("the theme", 2, "he", []),
    ("我你他", 2, "你", []),
    ("我你", 2, "，。", []),
])
def test_matching_requires_unambiguous_timestamp_boundaries(raw, count, query, expected):
    timestamps = [[i * 100, (i + 1) * 100] for i in range(count)]
    assert proc(raw, timestamps, pre_proc(query)) == expected
