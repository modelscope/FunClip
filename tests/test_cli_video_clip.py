import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from moviepy.editor import ColorClip, VideoFileClip, concatenate_videoclips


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
