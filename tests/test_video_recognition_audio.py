import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch

import numpy as np
from moviepy.editor import AudioClip, ColorClip

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "funclip"))
from rotated_video import write_rotated_copy
from videoclipper import VideoClipper, main


class RecognitionAudioTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root)
        self.source = self.root / "source" / "interview.mp4"
        self.source.parent.mkdir()
        with AudioClip(lambda t: 0.2 * np.sin(2 * np.pi * 440 * t), duration=0.5, fps=44100) as tone:
            with ColorClip((32, 24), color=(20, 60, 90), duration=0.5).set_audio(tone) as clip:
                clip.write_videofile(str(self.source), fps=10, codec="libx264", audio_codec="aac",
                                     logger=None)
        self.model = Mock()
        self.model.generate.return_value = [{"text": "hello", "timestamp": [[0, 500]]}]
        self.clipper = VideoClipper(self.model)
        self.clipper.lang = "en"

    def sidecar(self, directory):
        wav = directory / "interview.wav"
        with wave.open(str(wav), "wb") as output:
            output.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            output.writeframes(b"\x00\x00" * 160)
        return wav, wav.read_bytes()

    def check_recognition(self, output_dir=None):
        sidecar, original = self.sidecar(output_dir or self.source.parent)
        _, _, state = self.clipper.video_recog(str(self.source), output_dir=output_dir)
        self.addCleanup(state["video"].close)
        self.assertTrue(sidecar.is_file(), "recognition deleted the existing recording")
        self.assertEqual(sidecar.read_bytes(), original)
        self.assertEqual(state["video"].get_frame(0).shape[:2], (24, 32))
        self.model.generate.assert_called_once()
        audio = self.model.generate.call_args.args[0]
        self.assertEqual(state["audio_input"][0], 16000)
        self.assertTrue(np.isfinite(audio).all())
        peak_hz = np.fft.rfftfreq(len(audio), 1 / 16000)[abs(np.fft.rfft(audio)).argmax()]
        self.assertAlmostEqual(peak_hz, 440, delta=5)

    def test_keeps_same_named_recording_next_to_video(self):
        self.check_recognition()

    def test_keeps_same_named_recording_in_output_directory(self):
        out = self.root / "selected output"
        out.mkdir()
        self.check_recognition(out)

    def silent_video(self):
        path = self.root / "silent.mp4"
        with ColorClip((32, 24), color=(20, 60, 90), duration=0.5) as clip:
            clip.write_videofile(str(path), fps=10, codec="libx264", audio=False, logger=None)
        return path

    def test_video_without_audio_raises_an_ordinary_error(self):
        # A SystemExit raised in a Gradio worker stops the server for everyone.
        with self.assertRaisesRegex(Exception, "no audio track"):
            self.clipper.video_recog(str(self.silent_video()))
        self.model.generate.assert_not_called()

    def test_cli_reports_a_video_without_audio_and_fails(self):
        source = self.silent_video()
        funasr = ModuleType("funasr")
        funasr.AutoModel = Mock(return_value=self.model)
        with patch.dict(sys.modules, {"funasr": funasr}):
            with self.assertRaisesRegex(SystemExit, "no audio track"):
                main(["--stage", "1", "--file", str(source), "--output_dir", str(self.root / "out")])
        self.assertEqual(list((self.root / "out").iterdir()), [])

    def test_portrait_phone_video_keeps_its_displayed_size(self):
        phone = self.root / "phone.mp4"
        write_rotated_copy(self.source, phone, 90)
        _, _, state = self.clipper.video_recog(str(phone))
        self.addCleanup(state["video"].close)
        self.assertEqual(state["video"].get_frame(0).shape[:2], (32, 24))

    def test_video_stays_open_when_the_size_probe_cannot_start(self):
        with patch("videoclipper.subprocess.run", side_effect=OSError("cannot start")):
            self.check_recognition()

    def test_decode_failure_discards_only_its_temporary_audio(self):
        wav, original = self.sidecar(self.source.parent)
        extracted = []

        def fail(path, *, sr):
            extracted.append(Path(path).resolve())
            self.assertTrue(extracted[0].is_file())
            raise RuntimeError("audio read failed")

        with patch("videoclipper.librosa.load", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "audio read failed"):
                self.clipper.video_recog(str(self.source))
        self.assertEqual(wav.read_bytes(), original)
        self.assertFalse(extracted[0].exists())
        self.model.generate.assert_not_called()
