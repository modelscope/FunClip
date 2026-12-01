import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from moviepy.editor import ColorClip, VideoFileClip, concatenate_videoclips


CLI = Path(__file__).resolve().parents[1] / "funclip" / "videoclipper.py"


class CLIClipTests(unittest.TestCase):
    def test_stage_two_exports_the_selected_video_and_subtitle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "input.mp4"
            parts = [ColorClip((64, 48), color=c, duration=1) for c in [(230, 20, 20), (20, 20, 230)]]
            with concatenate_videoclips(parts) as video:
                video.write_videofile(str(source), fps=10, audio=False, logger=None)
            for lang, words, opts in [
                ("zh", ["早", "晚"], []),
                ("en", ["early", "later"], ["--lang", "en"]),
            ]:
                with self.subTest(lang=lang):
                    state = root / lang
                    state.mkdir()
                    spans = [[0, 1000], [1000, 2000]]
                    for name, value in {
                        "recog_res_raw": " ".join(words),
                        "timestamp": repr(spans),
                        "sentences": repr([{"text": w, "timestamp": [t]} for w, t in zip(words, spans)]),
                    }.items():
                        (state / name).write_text(value, encoding="utf-8")
                    proc = subprocess.run(
                        [sys.executable, str(CLI), "--stage", "2", "--file", str(source),
                         "--output_dir", str(state), "--output_file", str(state / "result.mp4"),
                         "--dest_text", words[1], *opts],
                        env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
                        capture_output=True, text=True, encoding="utf-8", timeout=60,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    clips = list(state.glob("*.mp4"))
                    self.assertEqual(len(clips), 1, clips)
                    with VideoFileClip(str(clips[0])) as result:
                        self.assertAlmostEqual(result.duration, 1.0, delta=0.1)
                        red, _, blue = result.get_frame(0.5).mean(axis=(0, 1))
                        self.assertGreater(blue - red, 150, "expected the blue second half")
                    srt = (state / "result.srt").read_text(encoding="utf-8")
                    self.assertIn("00:00:00,000 --> 00:00:01,000", srt)
                    self.assertEqual(srt.strip().splitlines()[-1].strip(), words[1])
