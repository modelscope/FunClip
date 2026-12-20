import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "funclip"))

from utils.trans_utils import pre_proc, proc
from videoclipper import VideoClipper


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
    ("the theme", 2, "he", []),
    ("我你他", 2, "你", []),
    ("我你", 2, "，。", []),
])
def test_matching_requires_unambiguous_timestamp_boundaries(raw, count, query, expected):
    timestamps = [[i * 100, (i + 1) * 100] for i in range(count)]
    assert proc(raw, timestamps, pre_proc(query)) == expected
