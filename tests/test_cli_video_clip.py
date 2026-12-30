import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from moviepy.editor import ColorClip, VideoFileClip, concatenate_videoclips

from rotated_video import write_rotated_copy


CLI = Path(__file__).resolve().parents[1] / "funclip" / "videoclipper.py"


class CLIClipTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "input.mp4"
        parts = [ColorClip((64, 48), color=c, duration=1) for c in [(230, 20, 20), (20, 20, 230)]]
        with concatenate_videoclips(parts) as video:
            video.write_videofile(str(self.source), fps=10, audio=False, logger=None)

    def clip(self, state, words, query, *opts, sentences=None):
        state.mkdir(exist_ok=True)
        spans = [[0, 1000], [1000, 2000]]
        for name, value in {
            "recog_res_raw": " ".join(words),
            "timestamp": repr(spans),
            "sentences": repr([{"text": w, "timestamp": [t]} for w, t in zip(words, spans)]
                              if sentences is None else sentences),
        }.items():
            (state / name).write_text(value, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(CLI), "--stage", "2", "--file", str(self.source),
             "--output_dir", str(state), "--dest_text", query, *map(str, opts)],
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
            capture_output=True, text=True, encoding="utf-8", timeout=60,
        )

    def assert_export(self, path, subtitle, word):
        with VideoFileClip(str(path)) as result:
            self.assertAlmostEqual(result.duration, 1.0, delta=0.1)
            red, _, blue = result.get_frame(0.5).mean(axis=(0, 1))
            self.assertGreater(blue - red, 150, "expected the blue second half")
        text = subtitle.read_text(encoding="utf-8")
        self.assertIn("00:00:00,000 --> 00:00:01,000", text)
        self.assertEqual(text.strip().splitlines()[-1].strip(), word)

    def test_stage_two_exports_the_selected_video_and_subtitle(self):
        for lang, words, opts in [
            ("zh", ["早", "晚"], []),
            ("en", ["early", "later"], ["--lang", "en"]),
        ]:
            with self.subTest(lang=lang):
                dest = self.root / lang
                dest.mkdir()
                video = dest / "selected clip.v2.mp4"
                proc = self.clip(self.root / "state", words, words[1], "--output_file", video, *opts)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(set(dest.iterdir()), {video, video.with_suffix(".srt")})
                self.assert_export(video, video.with_suffix(".srt"), words[1])

    def clip_cues(self, output, keep):
        subtitle = self.root / "双语 captions.srt"
        data = (
            "1\r\n00:00:00,200 --> 00:00:00,800\r\n红色，开始。\r\nRed: first!\r\n\r\n"
            "2\r\n00:00:00,800 --> 00:00:01,200\r\nSkip this.\r\n\r\n"
            "7\r\n00:00:01,300 --> 00:00:01,700\r\nBlue, last?\r\n蓝色，结束！\r\n"
        ).encode("utf-8-sig")
        subtitle.write_bytes(data)
        proc = subprocess.run(
            [sys.executable, str(CLI), "--stage", "2", "--file", str(self.source),
             "--srt_file", str(subtitle), "--keep_cues", keep, "--output_file", str(output)],
            cwd=self.root, env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
            capture_output=True, text=True, encoding="utf-8", timeout=60,
        )
        self.assertEqual(subtitle.read_bytes(), data)
        self.assertNotIn("unrecognized arguments", proc.stderr)
        return proc

    def test_srt_cues_use_ids_in_requested_order_without_recognition_state(self):
        output = self.root / "selected cues.mp4"
        proc = self.clip_cues(output, "7,1")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with VideoFileClip(str(output)) as video:
            self.assertAlmostEqual(video.duration, 1.0, delta=0.06)
            for t, channel in ((0.2, 2), (0.5, 0), (0.9, 0)):
                rgb = video.get_frame(t).mean(axis=(0, 1))
                self.assertGreater(rgb[channel] - rgb[2 - channel], 150, t)
        cues = output.with_suffix(".srt").read_text(encoding="utf-8-sig")
        self.assertEqual(cues.strip().split("\n\n"), [
            "1\n00:00:00,000 --> 00:00:00,400\nBlue, last?\n蓝色，结束！",
            "2\n00:00:00,400 --> 00:00:01,000\n红色，开始。\nRed: first!",
        ])

    def test_missing_srt_cue_does_not_export_a_partial_selection(self):
        dest = self.root / "export"
        dest.mkdir()
        proc = self.clip_cues(dest / "missing.mp4", "1,99")
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(list(dest.iterdir()), [])

    def test_srt_cues_preserve_existing_video_or_subtitle(self):
        for suffix in (".mp4", ".srt"):
            with self.subTest(suffix=suffix):
                dest = self.root / suffix[1:]
                dest.mkdir()
                output = dest / "chosen.mp4"
                existing = output.with_suffix(suffix)
                existing.write_bytes(b"existing user output")
                proc = self.clip_cues(output, "1,7")
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(existing.read_bytes(), b"existing user output")
                self.assertEqual(list(dest.iterdir()), [existing])

    def test_padded_ranges_keep_the_caption_delay_after_concatenation(self):
        output = self.root / "padded.mp4"
        proc = self.clip(self.root / "state", ["red", "blue"], "blue#blue",
                         "--lang", "en", "--start_ost", -500, "--output_file", output,
                         sentences=[{"text": "blue", "timestamp": [[1000, 2000]]}])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with VideoFileClip(str(output)) as rendered:
            self.assertAlmostEqual(rendered.duration, 3, delta=0.06)
            for t, channel in [(0.2, 0), (0.8, 2), (1.7, 0), (2.3, 2)]:
                rgb = rendered.get_frame(t).mean(axis=(0, 1))
                self.assertGreater(rgb[channel] - rgb[2 - channel], 150)
        self.assertEqual(output.with_suffix(".srt").read_text().strip().split("\n\n"), [
            "1\n00:00:00,500 --> 00:00:01,500\nblue",
            "2\n00:00:02,000 --> 00:00:03,000\nblue",
        ])

    def test_trimmed_range_keeps_caption_within_video(self):
        output = self.root / "trimmed.mp4"
        proc = self.clip(self.root / "state", ["red", "blue"], "blue",
                         "--lang", "en", "--start_ost", 250, "--end_ost", -250,
                         "--output_file", output)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with VideoFileClip(str(output)) as rendered:
            self.assertAlmostEqual(rendered.duration, 0.5, delta=0.06)
        self.assertEqual(output.with_suffix(".srt").read_text().strip(),
                         "1\n00:00:00,000 --> 00:00:00,500\nblue")

    def test_burn_in_preserves_uncaptioned_lead_on_each_range(self):
        with patch.object(sys, "path", [str(CLI.parent), *sys.path]):
            from videoclipper import VideoClipper
        clipper = VideoClipper(None)
        clipper.lang = "en"
        def marker(text, **kwargs):
            return ColorClip((16, 12), color=(0, 255, 0))
        with VideoFileClip(str(self.source)) as video, patch("videoclipper.make_text_clip", marker):
            state = {"sentences": [{"text": "blue", "timestamp": [[1250, 2000]]}],
                     "video": video, "video_filename": str(self.source),
                     "clip_video_file": str(self.root / "burn.mp4")}
            path, _, _ = clipper.video_clip("", -500, 0, state, add_sub=True,
                                            timestamp_list=[[1000, 2000], [1000, 2000]])
        with VideoFileClip(path) as rendered:
            for t, visible in [(0.6, False), (0.9, True), (2.1, False), (2.4, True)]:
                self.assertEqual(rendered.get_frame(t)[42, 32, 1] > 180, visible, t)

    def test_burned_in_long_captions_stay_inside_the_frame(self):
        with patch.object(sys, "path", [str(CLI.parent), *sys.path]):
            from videoclipper import VideoClipper
        chinese = "今天给大家分享人民日报推荐的八条理由告诉你人为什么要多读书"
        english = "we wanted to give every person on the team a simple way to look at the data"
        for lang, text, size in [("zh", chinese, (720, 1280)), ("en", english, (640, 360))]:
            with self.subTest(lang=lang):
                clipper = VideoClipper(None)
                clipper.lang = lang
                words = list(text) if lang == "zh" else text.split()
                spans = [[i * 1000 / len(words), (i + 1) * 1000 / len(words)] for i in range(len(words))]
                with ColorClip(size, color=(0, 0, 0), duration=1) as video:
                    video.fps = 5
                    state = {"sentences": [{"text": text, "timestamp": spans}],
                             "video": video, "video_filename": "input.mp4",
                             "clip_video_file": str(self.root / f"{lang}.mp4")}
                    path, _, srt = clipper.video_clip("", 0, 0, state, add_sub=True,
                                                      timestamp_list=[[0, 1000]])
                with VideoFileClip(path) as rendered:
                    lit = (rendered.get_frame(0.5).min(axis=2) > 128).any(axis=0).nonzero()[0]
                self.assertGreater(lit.min(), size[0] * 0.04)
                self.assertLess(lit.max(), size[0] * 0.96)
                # Players wrap the exported file themselves.
                self.assertEqual(srt.strip().splitlines()[-1], text)

    def test_portrait_phone_video_is_not_squashed_to_landscape(self):
        output = self.root / "portrait.mp4"
        for rotation, size in [(90, [48, 64]), (-90, [48, 64]), (180, [64, 48])]:
            with self.subTest(rotation=rotation):
                output.unlink(missing_ok=True)
                output.with_suffix(".srt").unlink(missing_ok=True)
                phone = self.root / f"phone{rotation}.mp4"
                write_rotated_copy(self.source, phone, rotation)
                with patch.object(self, "source", phone):
                    proc = self.clip(self.root / "state", ["red", "blue"], "blue",
                                     "--lang", "en", "--output_file", output)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assert_export(output, output.with_suffix(".srt"), "blue")
                with VideoFileClip(str(output)) as rendered:
                    self.assertEqual(rendered.size, size)

    def test_offsets_clamp_to_source_and_empty_crop_publishes_nothing(self):
        output = self.root / "bounded.mp4"
        proc = self.clip(self.root / "state", ["red", "blue"], "blue", "--lang", "en",
                         "--start_ost", -5000, "--end_ost", 5000, "--output_file", output)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with VideoFileClip(str(output)) as rendered:
            self.assertAlmostEqual(rendered.duration, 2, delta=0.06)
        self.assertEqual(output.with_suffix(".srt").read_text().strip(),
                         "1\n00:00:01,000 --> 00:00:02,000\nblue")
        empty = self.root / "empty.mp4"
        proc = self.clip(self.root / "state", ["red", "blue"], "blue", "--lang", "en",
                         "--start_ost", 1500, "--output_file", empty)
        self.assertNotEqual(proc.returncode, 0)
        self.assertFalse(empty.exists() or empty.with_suffix(".srt").exists())

    def test_no_match_fails_without_creating_a_subtitle_or_video(self):
        dest = self.root / "export"
        dest.mkdir()
        proc = self.clip(self.root / "state", ["早", "晚"], "雪", "--output_file", dest / "missing.mp4")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("No period found", proc.stderr)
        self.assertEqual(list(dest.iterdir()), [])

    def test_uncaptioned_middle_selection_retains_video_and_subtitle_gap(self):
        output = self.root / "three-ranges.mp4"
        proc = self.clip(self.root / "state", ["red", "blue"], "red#blue#red",
                         "--lang", "en", "--output_file", output,
                         sentences=[{"text": "first", "timestamp": [[0, 500]]},
                                    {"text": "second", "timestamp": [[500, 1000]]}])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with VideoFileClip(str(output)) as rendered:
            self.assertAlmostEqual(rendered.duration, 3, delta=0.1)
            for t, channel in ((0.5, 0), (1.5, 2), (2.5, 0)):
                rgb = rendered.get_frame(t).mean(axis=(0, 1))
                self.assertGreater(rgb[channel] - rgb[2 - channel], 150)
        cues = output.with_suffix(".srt").read_text(encoding="utf-8")
        self.assertEqual(cues.strip().split("\n\n"), [
            "1\n00:00:00,000 --> 00:00:00,500\nfirst",
            "2\n00:00:00,500 --> 00:00:01,000\nsecond",
            "3\n00:00:02,000 --> 00:00:02,500\nfirst",
            "4\n00:00:02,500 --> 00:00:03,000\nsecond",
        ])

    def test_out_of_order_turns_follow_the_rendered_video(self):
        output = self.root / "reordered.mp4"
        proc = self.clip(self.root / "state", ["red", "blue"], "blue#red#blue",
                         "--lang", "en", "--output_file", output,
                         sentences=[{"text": "blue", "timestamp": [[1000, 2000]]},
                                    {"text": "red", "timestamp": [[0, 1000]]}])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        with VideoFileClip(str(output)) as rendered:
            channels = [rendered.get_frame(t)[0, 0].argmax() for t in (0.5, 1.5, 2.5)]
            self.assertEqual(channels, [2, 0, 2])
        self.assertEqual(output.with_suffix(".srt").read_text(encoding="utf-8").strip().split("\n\n"), [
            "1\n00:00:00,000 --> 00:00:01,000\nblue",
            "2\n00:00:01,000 --> 00:00:02,000\nred",
            "3\n00:00:02,000 --> 00:00:03,000\nblue",
        ])

    def test_burn_in_with_no_cues_keeps_both_selected_ranges(self):
        with patch.object(sys, "path", [str(CLI.parent), *sys.path]):
            from videoclipper import VideoClipper
        clipper = VideoClipper(None)
        clipper.lang = "en"
        with VideoFileClip(str(self.source)) as video:
            state = {"sentences": [], "video": video, "video_filename": str(self.source),
                     "clip_video_file": str(self.root / "burn.mp4")}
            path, _, srt = clipper.video_clip("", 0, 0, state, add_sub=True,
                                              timestamp_list=[[1000, 2000], [0, 1000]])
        self.assertEqual(srt, "")
        with VideoFileClip(path) as rendered:
            self.assertAlmostEqual(rendered.duration, 2, delta=0.1)
            for t, channel in ((0.5, 2), (1.5, 0)):
                rgb = rendered.get_frame(t).mean(axis=(0, 1))
                self.assertGreater(rgb[channel] - rgb[2 - channel], 150)

    def test_existing_explicit_artifacts_are_not_replaced(self):
        for suffix in [".mp4", ".srt"]:
            with self.subTest(suffix=suffix):
                dest = self.root / suffix[1:]
                dest.mkdir()
                video = dest / "chosen.mp4"
                existing = video.with_suffix(suffix)
                existing.write_bytes(b"existing user output")
                proc = self.clip(self.root / "state", ["早", "晚"], "晚", "--output_file", video)
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(existing.read_bytes(), b"existing user output")
                self.assertEqual(list(dest.iterdir()), [existing])

    def test_missing_speaker_labels_do_not_render_the_matching_text(self):
        dest = self.root / "export"
        dest.mkdir()
        proc = self.clip(self.root / "state", ["early", "later"], "later",
                         "--dest_spk", "spk0", "--output_file", dest / "wrong.mp4")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("speaker labels", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(list(dest.iterdir()), [])

    def test_default_paths_still_work_without_output_file(self):
        proc = self.clip(self.root / "state", ["早", "晚"], "晚")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assert_export(self.root / "input_clip_no0.mp4", self.root / "input_clip.srt", "晚")
