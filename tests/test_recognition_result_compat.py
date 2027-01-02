import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "funclip"))

from videoclipper import VideoClipper


class DummyASRModel:
    def __init__(self, result):
        self.result = result

    def generate(self, *args, **kwargs):
        return [self.result]


class TestRecognitionResultCompat(unittest.TestCase):
    def _recognize(self, result, sd_switch="no"):
        clipper = VideoClipper(DummyASRModel(result))
        clipper.lang = "zh"
        audio = (16000, np.zeros(16000, dtype=np.float32))
        return clipper.recog(audio, sd_switch=sd_switch)

    def test_fun_asr_nano_result_without_sentence_info_or_raw_text_still_builds_state(self):
        text, srt, state = self._recognize(
            {
                "key": "utt",
                "text": "你好世界。",
                "text_tn": "你好世界",
                "timestamp": [[0, 500], [500, 1000]],
                "sentence_info": [],
            }
        )

        self.assertEqual(text, "你好世界。")
        self.assertEqual(state["recog_res_raw"], "你好世界")
        self.assertEqual(
            state["sentences"],
            [{"text": "你好世界。", "timestamp": [[0, 500], [500, 1000]]}],
        )
        self.assertIn("00:00:00,000 --> 00:00:01,000", srt)

    def test_none_sentence_timestamp_falls_back_to_top_level_timestamp(self):
        text, srt, state = self._recognize(
            {
                "key": "utt",
                "text": "测试文本",
                "raw_text": "测试文本",
                "timestamp": [[0, 1000]],
                "sentence_info": [{"text": "测试文本", "timestamp": None}],
            }
        )

        self.assertEqual(text, "测试文本")
        self.assertEqual(
            state["sentences"], [{"text": "测试文本", "timestamp": [[0, 1000]]}]
        )
        self.assertIn("测试文本", srt)

    def test_nano_token_seconds_drive_subtitles_and_audio_selection(self):
        tokens = [
            {"token": "你", "start_time": 0.06, "end_time": 0.24},
            {"token": "好", "start_time": 0.30, "end_time": 0.54},
        ]
        _, srt, state = self._recognize({"text": "你好", "timestamps": tokens})
        self.assertEqual(state["timestamp"], [[60, 240], [300, 540]])
        self.assertIn("00:00:00,060 --> 00:00:00,540\n你好", srt)
        self.assertEqual(tokens[1]["start_time"], 0.30)

        (_, audio), _, caption = VideoClipper(None).clip("好", 0, 0, state)
        self.assertEqual(len(audio), 3840)
        self.assertEqual(caption.splitlines(), ["1", "00:00:00,000 --> 00:00:00,240", "好"])

    def test_millisecond_pairs_keep_their_units_and_take_precedence(self):
        pairs = [[120, 480]]
        for timing in (
            {"timestamps": pairs},
            {"timestamp": pairs, "timestamps": [{"start_time": 0, "end_time": 1}]},
        ):
            _, _, state = self._recognize({"text": "好", **timing})
            self.assertEqual(state["timestamp"], pairs)

    def test_incomplete_nano_timing_keeps_text_without_shifting_tokens(self):
        tokens = [{"start_time": 0}, {"start_time": 0.30, "end_time": 0.54}]
        text, srt, state = self._recognize({"text": "你好", "timestamps": tokens})
        self.assertEqual((text, srt, state["timestamp"]), ("你好", "", []))

    def test_separately_timed_digits_do_not_shift_later_words(self):
        from utils.trans_utils import proc
        from utils.subtitle_utils import generate_srt_clip

        times = [[i * 100, i * 100 + 60] for i in range(6)]
        result = {
            "text": "<|en|><|withitn|>Buy 50 gold coins.",
            "words": ["Buy", "5", "0", "gold", "coins", "."],
            "timestamp": times,
        }
        _, _, state = self._recognize(result)
        self.assertEqual(state["timestamp"], [times[0], [100, 260], *times[3:]])
        self.assertEqual(len(result["timestamp"]), 6)
        for query, expected in [("buy", [[0, 960]]), ("50 gold", [[1600, 5760]]),
                                ("coins", [[6400, 7360]]), ("5", [])]:
            self.assertEqual(proc(state["recog_res_raw"], state["timestamp"], query), expected)
        srt, _, _ = generate_srt_clip(state["sentences"], 0.1, 0.36)
        self.assertIn("00:00:00,000 --> 00:00:00,260\n50 gold", srt)

    def test_digit_alignment_preserves_timed_speaker_sentences(self):
        times = [[i * 100, i * 100 + 60] for i in range(6)]
        sentences = [
            {"text": "共50元", "timestamp": times[:4], "spk": 0},
            {"text": "好。", "timestamp": times[4:], "spk": 1},
        ]
        _, srt, state = self._recognize({
            "text": "共50元好。", "words": list("共50元好。"),
            "timestamp": times, "sentence_info": sentences,
        }, sd_switch="yes")
        self.assertEqual(state["timestamp"], [times[0], [100, 260], *times[3:]])
        self.assertEqual(state["sd_sentences"][0]["timestamp"], [times[0], [100, 260], times[3]])
        self.assertEqual(state["sd_sentences"][1], sentences[1])
        self.assertIn("spk0: 共50元", srt)
        self.assertEqual(len(sentences[0]["timestamp"]), 4)

    def test_digit_alignment_requires_verbatim_fields_and_valid_times(self):
        times = [[0, 60], [80, 150], [200, 260]]
        for text, words, stamps in [
            ("1.25", ["1", ".", "2", "5"], [[0, 60], [80, 140], [150, 200], [210, 260]]),
            ("5 0 gold", ["5", "0", "gold"], times),
            ("50 gold", ["5", "1", "gold"], times),
            ("50 gold", ["5", "0", "silver"], times),
            ("50 gold", ["5", "0"], times),
            ("50 gold", None, times),
            ("50 gold", ["5", "0", "gold"], [[0, 90], *times[1:]]),
            ("50 gold", ["5", "0", "gold"], [*times[:2], [130, 260]]),
            ("50 gold", ["5", "0", "gold"], [[0, 50], [60], [130, 260]]),
            ("50 gold", ["50", "gold"], times[:2]),
        ]:
            with self.subTest(text=text, words=words, stamps=stamps):
                _, _, state = self._recognize({"text": text, "words": words, "timestamp": stamps})
                self.assertEqual(state["timestamp"], stamps)

    def test_sensevoice_rich_tags_are_removed_from_text_and_srt(self):
        text, srt, state = self._recognize(
            {
                "key": "utt",
                "text": "<|zh|><|NEUTRAL|><|Speech|><|woitn|>你好世界",
                "timestamp": [[0, 300], [300, 600], [600, 900], [900, 1200]],
                "sentence_info": [
                    {
                        "text": "<|zh|><|NEUTRAL|><|Speech|><|woitn|>你好世界",
                        "timestamp": [[0, 300], [300, 600], [600, 900], [900, 1200]],
                    }
                ],
            }
        )

        self.assertEqual(text, "你好世界")
        self.assertEqual(state["sentences"][0]["text"], "你好世界")
        self.assertNotIn("<|zh|>", state["recog_res_raw"])
        self.assertNotIn("<|zh|>", srt)

    def test_long_token_level_sentence_is_split_into_subtitle_chunks(self):
        long_text = "一二三四五六七八九十甲乙"
        timestamps = [[i * 1000, (i + 1) * 1000] for i in range(len(long_text))]

        _, srt, state = self._recognize(
            {
                "key": "utt",
                "text": long_text,
                "timestamp": timestamps,
                "sentence_info": [{"text": long_text, "timestamp": timestamps}],
            }
        )

        self.assertGreater(len(state["sentences"]), 1)
        self.assertIn("00:00:00,000 --> 00:00:08,000", srt)
        self.assertIn("00:00:08,000 --> 00:00:12,000", srt)

    def test_long_english_sentence_with_an_apostrophe_is_split_into_subtitle_chunks(self):
        words = "we don't know how many people will use this at home.".split()
        timestamps = [[i * 1000, (i + 1) * 1000] for i in range(len(words))]
        sentence = {"text": " ".join(words), "timestamp": timestamps}

        _, srt, state = self._recognize(
            {"key": "utt", **sentence, "sentence_info": [sentence]}
        )

        self.assertEqual([s["text"] for s in state["sentences"]], [words[:8], words[8:]])
        self.assertIn("00:00:00,000 --> 00:00:08,000\nwe don't know how many people will use\n", srt)
        self.assertIn("00:00:08,000 --> 00:00:11,000\nthis at home.\n", srt)

    def test_long_chinese_sentence_with_a_contraction_is_split_into_subtitle_chunks(self):
        words = ["我", "觉", "得", "i'm", "很", "好", "今", "天", "天", "气", "好"]
        timestamps = [[i * 1000, (i + 1) * 1000] for i in range(len(words))]
        sentence = {"text": "我觉得 i'm 很好今天天气好。", "timestamp": timestamps}

        _, srt, state = self._recognize({**sentence, "sentence_info": [sentence]})

        self.assertEqual([s["text"] for s in state["sentences"]], [words[:8], words[8:]])
        self.assertIn("00:00:08,000 --> 00:00:11,000\n天气好\n", srt)

    def test_timed_percentage_and_price_survive_caption_splitting(self):
        words = "save 50% today and pay just $12 for every item".split()
        times = [[i * 1000, (i + 1) * 1000] for i in range(len(words))]
        _, srt, state = self._recognize({"text": " ".join(words), "timestamp": times})
        self.assertEqual(state["sentences"][0]["text"], words[:8])
        self.assertIn("save 50% today and pay just $12 for", srt)

    def test_speaker_offsets_apply_once_per_utterance_across_caption_breaks(self):
        words = "we don't know how many people will use this at home.".split()
        for gap in (0, 500):
            with self.subTest(gap=gap):
                starts = [1000 * i + (gap if i >= 8 else 0) for i in range(len(words))]
                times = [[t, t + 1000] for t in starts]
                sentences = [
                    {"text": " ".join(words), "timestamp": times, "spk": 5},
                    {"text": "again", "timestamp": [[13000, 14000]], "spk": 5},
                ]
                result = {"text": sentences[0]["text"] + " again", "sentence_info": sentences}
                clipper = VideoClipper(DummyASRModel(result))
                clipper.lang = "en"
                samples = np.linspace(-1, 1, 15 * 16000)
                _, srt, state = clipper.recog((16000, samples), sd_switch="yes")
                self.assertEqual(srt.count("spk5:"), 3)
                for start, end in [(0, 100), (250, 0), (0, 0)]:
                    audio, _, _ = clipper.clip("", start, end, state, dest_spk="spk5")
                    expected = np.concatenate([
                        samples[start * 16:(11000 + gap + end) * 16],
                        samples[(13000 + start) * 16:(14000 + end) * 16],
                    ])
                    np.testing.assert_array_equal(audio[1], expected)
                self.assertEqual(state["sd_sentences"], sentences)

    def test_moss_result_preserves_speaker_segments_without_raw_markup(self):
        clipper = VideoClipper(
            DummyASRModel(
                {
                    "key": "utt",
                    "text": "Hello there General Kenobi",
                    "raw_text": (
                        "[0.00][S01]Hello there[1.20]"
                        "[1.25][S02]General Kenobi[2.80]"
                    ),
                    "timestamp": [[0, 1200], [1250, 2800]],
                    "sentence_info": [
                        {
                            "start": 0,
                            "end": 1200,
                            "text": "Hello there",
                            "spk": "S01",
                            "timestamp": [[0, 1200]],
                        },
                        {
                            "start": 1250,
                            "end": 2800,
                            "text": "General Kenobi",
                            "spk": "S02",
                            "timestamp": [[1250, 2800]],
                        },
                    ],
                }
            )
        )
        clipper.lang = "en"
        audio = (16000, np.zeros(48000, dtype=np.float32))

        text, srt, state = clipper.recog(audio, sd_switch="Yes")

        self.assertEqual(text, "Hello there General Kenobi")
        self.assertEqual(state["recog_res_raw"], "Hello there General Kenobi")
        self.assertNotIn("[S01]", srt)
        self.assertIn("spkS01", srt)
        self.assertIn("spkS02", srt)
        self.assertEqual(
            [item["spk"] for item in state["sd_sentences"]], ["S01", "S02"]
        )

        (_, clipped), message, _ = clipper.clip(
            "", 0, 0, state, dest_spk="spkS02"
        )
        self.assertEqual(len(clipped), 24800)
        self.assertIn("1 periods found", message)

        (_, unchanged), message, _ = clipper.clip(
            "General Kenobi", 0, 0, state
        )
        self.assertEqual(len(unchanged), len(audio[1]))
        self.assertIn("No period found", message)

    def test_moss_speaker_clipping_keeps_short_turns(self):
        text, srt, state = self._recognize(
            {
                "key": "utt",
                "text": "Yes",
                "raw_text": "[1.00][S02]Yes[1.40]",
                "timestamp": [[1000, 1400]],
                "sentence_info": [
                    {
                        "start": 1000,
                        "end": 1400,
                        "text": "Yes",
                        "spk": "S02",
                        "timestamp": [[1000, 1400]],
                    }
                ],
            },
            sd_switch="Yes",
        )

        state["audio_input"] = (16000, np.zeros(32000, dtype=np.float32))
        clipper = VideoClipper(DummyASRModel({}))
        (_, clipped), message, _ = clipper.clip(
            "", 0, 0, state, dest_spk="spkS02"
        )
        self.assertEqual(text, "Yes")
        self.assertIn("spkS02", srt)
        self.assertEqual(len(clipped), 6400)
        self.assertIn("1 periods found", message)

    def test_moss_truncated_final_segment_fails_instead_of_silently_dropping_it(self):
        with self.assertRaisesRegex(RuntimeError, "truncated MOSS transcript"):
            self._recognize(
                {
                    "key": "utt",
                    "text": "Complete turn",
                    "raw_text": (
                        "[0.00][S01]Complete turn[1.00]"
                        "[1.10][S02]This final turn has no end timestamp"
                    ),
                    "timestamp": [[0, 1000]],
                    "sentence_info": [
                        {
                            "start": 0,
                            "end": 1000,
                            "text": "Complete turn",
                            "spk": "S01",
                            "timestamp": [[0, 1000]],
                        }
                    ],
                }
            )


if __name__ == "__main__":
    unittest.main()
