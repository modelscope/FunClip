from funclip.utils.subtitle_utils import generate_srt_clip


def test_word_ending_at_exact_clip_boundary_is_included():
    sentences = [{"text": "one", "timestamp": [[0, 1001]]}]
    srt, subs, next_index = generate_srt_clip(sentences, 0, 16016 / 16000)
    assert srt.splitlines() == ["1", "00:00:00,000 --> 00:00:01,001", "one"]
    assert subs == [((0.0, 1.001), "one")]
    assert next_index == 2


def test_source_start_preserves_integral_milliseconds():
    sentences = [{"text": "two", "timestamp": [[1001, 2001]]}]
    srt, _, _ = generate_srt_clip(sentences, 1.001, 2.001)
    assert srt.splitlines()[1] == "00:00:00,000 --> 00:00:01,000"


def test_output_position_of_16016_samples_is_exactly_1001_ms():
    sentences = [{"text": "two", "timestamp": [[4000, 5000]]}]
    srt, _, _ = generate_srt_clip(sentences, 4, 5, time_acc_ost=16016 / 16000)
    assert srt.splitlines()[1] == "00:00:01,001 --> 00:00:02,001"


def test_offset_of_one_sample_before_a_millisecond_is_not_rounded_up():
    sentences = [{"text": "two", "timestamp": [[4000, 5000]]}]
    srt, _, _ = generate_srt_clip(sentences, 4, 5, time_acc_ost=16015 / 16000)
    assert srt.splitlines()[1] == "00:00:01,000 --> 00:00:02,000"


def test_clip_ending_inside_first_word_has_no_finished_token():
    sentences = [{"text": "one", "timestamp": [[0, 1001]]}]
    assert generate_srt_clip(sentences, 0, 16015 / 16000) == ("", [], 1)
