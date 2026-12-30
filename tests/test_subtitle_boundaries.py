from funclip.utils.subtitle_utils import SubtitleIndex, generate_srt, generate_srt_clip


def test_subtitle_index_keeps_overlapping_turns_and_bounds_the_scan():
    long_turn = {"text": "a b", "timestamp": [[0, 1000], [1000, 2000]]}
    short_turn = {"text": "c", "timestamp": [[250, 500]]}
    later = {"text": "d", "timestamp": [[2000, 3000]]}
    sentences = [long_turn, {"text": "untimed"}, short_turn, later]
    index = SubtitleIndex(sentences)
    assert index.candidates(1000, 2000) == [long_turn, short_turn]
    assert index.candidates(2000, 3000) == [later]
    for start, end in [(1, 2), (0, 1), (2, 3), (0.5, 2), (3, 4)]:
        assert generate_srt_clip(index, start, end) == generate_srt_clip(sentences, start, end)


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


def test_empty_speaker_segment_does_not_consume_a_cue_number():
    sentences = [
        {"text": "你。", "spk": 0, "timestamp": [[0, 100]]},
        {"text": "。", "raw_text": "", "spk": 1, "timestamp": [[100, 220]]},
        {"text": "Hi!", "spk": 2, "timestamp": [[220, 500]]},
    ]
    assert generate_srt(sentences) == (
        "1\n00:00:00,000 --> 00:00:00,100\nspk0: 你\n\n"
        "2\n00:00:00,220 --> 00:00:00,500\nspk2: Hi!\n\n"
    )
    srt, subs, next_index = generate_srt_clip(sentences, 0, 0.5, begin_index=3)
    assert srt == (
        "4\n00:00:00,000 --> 00:00:00,100\n你\n\n"
        "5\n00:00:00,220 --> 00:00:00,500\nHi\n"
    )
    assert subs == [((0.0, 0.1), "你"), ((0.22, 0.5), "Hi")]
    assert next_index == 6


def test_nonpositive_cues_do_not_consume_subtitle_numbers_or_overlay_slots():
    sentences = [
        {"text": "first", "timestamp": [[0, 200]]},
        {"text": "zero", "spk": 1, "timestamp": [[200, 200]]},
        {"text": "backwards", "timestamp": [[350, 300]]},
        {"text": "last", "timestamp": [[400, 600]]},
    ]
    assert generate_srt(sentences) == (
        "1\n00:00:00,000 --> 00:00:00,200\nfirst\n\n"
        "2\n00:00:00,400 --> 00:00:00,600\nlast\n\n"
    )
    srt, subs, next_index = generate_srt_clip(sentences, 0, 0.6, begin_index=2)
    assert srt == (
        "3\n00:00:00,000 --> 00:00:00,200\nfirst\n\n"
        "4\n00:00:00,400 --> 00:00:00,600\nlast\n"
    )
    assert subs == [((0.0, 0.2), "first"), ((0.4, 0.6), "last")]
    assert next_index == 5


def test_a_zero_length_token_does_not_discard_a_valid_sentence():
    sentences = [{"text": "hi there", "timestamp": [[0, 0], [0, 250]]}]
    assert generate_srt(sentences) == "1\n00:00:00,000 --> 00:00:00,250\nhi there\n\n"


def test_cue_with_identical_exported_milliseconds_is_omitted():
    sentences = [{"text": "short", "timestamp": [[10.1, 10.9]]}]
    assert generate_srt(sentences) == ""
    assert generate_srt_clip(sentences, 0, 0.1) == ("", [], 1)


def test_only_blank_or_punctuation_cues_produce_no_subtitles():
    sentences = [
        {"text": "  ", "timestamp": [[0, 100]]},
        {"text": ["。"], "timestamp": [[100, 200]]},
        {"text": "？", "timestamp": [[200, 300]], "spk": 0},
    ]
    assert generate_srt(sentences) == ""
    assert generate_srt_clip(sentences, 0, 0.3, begin_index=3) == ("", [], 4)


def test_clipping_away_the_words_leaves_no_punctuation_only_overlay():
    sentences = [
        {"text": ["你", "，"], "timestamp": [[0, 100], [100, 200]]},
        {"text": ["!", "OK"], "timestamp": [[200, 300], [300, 400]]},
    ]
    assert generate_srt_clip(sentences, 0.1, 0.3) == ("", [], 1)


def test_srt_selection_uses_ids_and_keeps_the_whole_caption():
    from funclip.utils.subtitle_utils import select_srt_cues

    data = ("1\r\n00:00:00,001 --> 00:00:01,001\r\nFirst!\r\n\r\n"
            "23\r\n01:02:03,999 --> 01:02:04,100\r\n第三句。\r\nLast line")
    assert select_srt_cues(data, "23, 1") == [
        (3723999, 3724100, "第三句。\nLast line"),
        (1, 1001, "First!"),
    ]


def test_srt_selection_accepts_runs_of_blank_lines_between_cues():
    from funclip.utils.subtitle_utils import select_srt_cues

    first = "1\n00:00:00,000 --> 00:00:00,250\nFirst\n第一句"
    last = "7\n00:00:00,500 --> 00:00:00,750\nLast"
    for gap in ("\n\n\n\n", "\n \n\t\n \n", "\r\n" * 5):
        assert select_srt_cues(first + gap + last, "7,1") == [
            (500, 750, "Last"),
            (0, 250, "First\n第一句"),
        ]


def test_srt_selection_rejects_ambiguous_or_incomplete_cues():
    import pytest
    from funclip.utils.subtitle_utils import select_srt_cues

    valid = "1\n00:00:00,010 --> 00:00:00,050\nHello"
    for data in ("", "WEBVTT", valid + "\n\n" + valid, valid.rsplit("\n", 1)[0],
                 valid.replace("050", "010"), valid.replace("010", "110"),
                 valid.replace("00,010", "60,010"), valid.replace(",010", ".010"),
                 valid + "\n2\n00:00:00,200 --> 00:00:00,300\nMissing separator"):
        with pytest.raises(ValueError):
            select_srt_cues(data, "1")
    for selection in ("", "0", "-1", "1,2", "1,", "1-2", "all"):
        with pytest.raises(ValueError):
            select_srt_cues(valid, selection)


def test_clip_recovers_the_whole_timed_word_in_short_captions():
    for text, word in [("save 50% today", "50%"), ("pay $12 now", "$12"), ("we don't know .", "don't")]:
        times = [[i * 1000, (i + 1) * 1000] for i in range(len(text.split()))]
        srt, subs, _ = generate_srt_clip([{"text": text, "timestamp": times}], 1, 2)
        assert subs == [((0.0, 1.0), word)]
        assert srt.splitlines()[2] == word


def test_contraction_in_a_chinese_caption_keeps_later_words_in_sync():
    # FunASR times "i'm" once and closes the sentence with unspaced punctuation.
    text = "我觉得 i'm 很好，谢谢。"
    times = [[i * 1000, (i + 1) * 1000] for i in range(8)]
    for start, end, words in [(3, 4, "i'm"), (4, 6, "很好"), (6, 8, "谢谢")]:
        _, subs, _ = generate_srt_clip([{"text": text, "timestamp": times}], start, end)
        assert subs == [((0.0, end - start), words)]


def test_chinese_captions_keep_timed_percentages_and_prices():
    for value in ("50%", "９％", "$12", "¥12", "￥12", "€12", "£12"):
        for space in ("", " "):
            text = f"金额{space}{value}{space}，谢谢。"
            times = [[i * 1000, (i + 1) * 1000] for i in range(5)]
            sentence = {"text": text, "timestamp": times}
            srt, subs, _ = generate_srt_clip([sentence], 2, 3)
            assert subs == [((0.0, 1.0), value)]
            assert srt.splitlines()[2] == value
            assert generate_srt_clip([sentence], 3, 5)[1] == [((0.0, 2.0), "谢谢")]


def test_chinese_captions_leave_ordinary_punctuation_untimed():
    sentence = {"text": "你说：“好！”", "timestamp": [[0, 1000], [1000, 2000], [2000, 3000]]}
    assert generate_srt_clip([sentence], 2, 3)[1] == [((0.0, 1.0), "好")]
