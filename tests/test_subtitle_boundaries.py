from funclip.utils.subtitle_utils import generate_srt, generate_srt_clip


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


def test_clip_preserves_han_characters_after_an_english_word():
    sentences = [{"text": "AI模型", "timestamp": [[0, 500], [500, 750], [750, 1000]]}]
    srt, subs, _ = generate_srt_clip(sentences, 0.5, 1)
    assert srt.splitlines() == ["1", "00:00:00,000 --> 00:00:00,500", "模型"]
    assert subs == [((0.0, 0.5), "模型")]


def test_clip_ending_before_han_character_keeps_only_the_preceding_word():
    sentences = [{"text": "café-2版", "timestamp": [[0, 500], [500, 750]]}]
    _, subs, _ = generate_srt_clip(sentences, 0, 0.5)
    assert subs == [((0.0, 0.5), "café-2")]


def test_clip_starting_inside_a_word_keeps_the_cue_in_the_output_region():
    sentences = [{"text": "one", "timestamp": [[1000, 2000]]}]
    srt, subs, _ = generate_srt_clip(sentences, 1.25, 2, time_acc_ost=0.75)
    assert srt.splitlines()[1] == "00:00:00,750 --> 00:00:01,500"
    assert subs == [((0.75, 1.5), "one")]


def test_speaker_labeled_cues_are_separated_by_blank_lines():
    sentences = [
        {"text": "one", "timestamp": [[0, 1000]], "spk": 0},
        {"text": "two", "timestamp": [[1000, 2000]], "spk": 1},
    ]
    assert generate_srt(sentences) == (
        "1\n00:00:00,000 --> 00:00:01,000\nspk0: one\n\n"
        "2\n00:00:01,000 --> 00:00:02,000\nspk1: two\n\n"
    )


def test_missing_timestamp_and_null_speaker_do_not_add_a_gap_or_label():
    sentences = [
        {"text": "unknown", "timestamp": [], "spk": 0},
        {"text": "one", "timestamp": [[0, 1000]], "spk": None},
    ]
    assert generate_srt(sentences) == "1\n00:00:00,000 --> 00:00:01,000\none\n\n"


def test_speaker_label_preserves_tokenized_caption_text():
    sentence = {"text": ["AI", "模", "型"], "timestamp": [[0, 500], [500, 750], [750, 1000]], "spk": "S01"}
    assert generate_srt([sentence]).splitlines()[2] == "spkS01: AI模型"


def test_timed_punctuation_keeps_the_following_character_in_sync():
    sentences = [{"text": "我，你", "timestamp": [[0, 100], [100, 200], [200, 300]]}]
    _, subs, _ = generate_srt_clip(sentences, 0.2, 0.3)
    assert subs == [((0.0, 0.1), "你")]


def test_whole_word_timestamps_keep_mixed_caption_boundaries():
    sentences = [{"text": "北京 上海 OK", "timestamp": [[0, 100], [100, 200], [200, 300]]}]
    _, subs, _ = generate_srt_clip(sentences, 0.1, 0.3)
    assert subs == [((0.0, 0.2), "上海 OK")]
