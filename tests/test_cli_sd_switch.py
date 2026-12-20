import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "funclip"))

from videoclipper import VideoClipper, get_parser, main


class RecorderASR:
    def generate(self, data, **kwargs):
        self.return_spk_res = kwargs["return_spk_res"]
        return [{"text": "", "raw_text": "", "timestamp": [], "sentence_info": []}]


def _speaker_requested(sd_switch):
    model = RecorderASR()
    clipper = VideoClipper(model)
    clipper.lang = "zh"
    _, _, state = clipper.recog((16000, np.zeros(160)), sd_switch=sd_switch)
    return model.return_spk_res, "sd_sentences" in state


def test_cli_yes_enables_speaker_diarization():
    args = get_parser().parse_args([
        "--stage", "1",
        "--file", "placeholder.wav",
        "--sd_switch", "yes",
    ])
    assert _speaker_requested(args.sd_switch) == (True, True)


def test_cli_no_and_default_keep_speaker_diarization_disabled():
    parser = get_parser()
    explicit = parser.parse_args([
        "--stage", "1",
        "--file", "placeholder.wav",
        "--sd_switch", "no",
    ])
    default = parser.parse_args(["--stage", "1", "--file", "placeholder.wav"])
    assert _speaker_requested(explicit.sd_switch) == (False, False)
    assert _speaker_requested(default.sd_switch) == (False, False)


def test_existing_ui_case_variants_remain_supported():
    assert _speaker_requested("Yes") == (True, True)
    assert _speaker_requested("No") == (False, False)


def test_speaker_selection_uses_only_the_latest_recognition(tmp_path, monkeypatch):
    # Exercise both CLI stages with real WAV I/O and a deterministic ASR response.
    source = tmp_path / "talk.wav"
    samples = np.repeat(np.array([2048, -4096], dtype=np.int16), 16000)
    sf.write(source, samples, 16000, subtype="PCM_16")
    output = tmp_path / "state"
    args = ["--file", str(source), "--output_dir", str(output)]

    def generate(data, *, return_spk_res, **kwargs):
        spans = [[0, 1000], [1000, 2000]]
        sentences = [{"text": word, "timestamp": [span]}
                     for word, span in zip(["早", "晚"], spans)]
        if return_spk_res:
            for index, sentence in enumerate(sentences):
                sentence["spk"] = index
        return [{"text": "早晚", "raw_text": "早 晚", "timestamp": spans,
                 "sentence_info": sentences}]

    model = SimpleNamespace(generate=generate)
    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=lambda **kw: model))
    main(["--stage", "1", *args, "--sd_switch", "yes"])
    main(["--stage", "2", *args, "--dest_spk", "spk1"])
    selected, rate = sf.read(output / "result.wav", dtype="int16")
    assert rate == 16000
    np.testing.assert_array_equal(selected, samples[16000:])
    assert (output / "result.srt").read_text(encoding="utf-8").strip().splitlines() == [
        "1", "00:00:00,000 --> 00:00:01,000", "晚",
    ]

    # Reusing the directory without diarization must invalidate the old spans.
    main(["--stage", "1", *args, "--sd_switch", "no"])
    stale = output / "stale.wav"
    with pytest.raises(SystemExit, match="No speaker labels"):
        main(["--stage", "2", *args, "--dest_spk", "spk1", "--output_file", str(stale)])
    assert not stale.exists() and not stale.with_suffix(".srt").exists()


def test_disabled_switch_clears_labels_in_reused_state():
    clipper = VideoClipper(RecorderASR())
    clipper.lang = "zh"
    previous = {"sd_sentences": [{"spk": 1, "timestamp": [[0, 10]]}]}
    _, _, state = clipper.recog((16000, np.zeros(160)), sd_switch="No", state=previous)
    assert "sd_sentences" not in state
