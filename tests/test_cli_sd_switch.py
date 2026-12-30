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


@pytest.mark.parametrize("value, requested", [("yes", True), ("no", False), ("'yes'", True)])
def test_config_speaker_switch_matches_the_command_line(tmp_path, value, requested):
    # YAML loads an unquoted yes or no as a boolean.
    config = tmp_path / "options.yml"
    config.write_text(f"sd_switch: {value}\n", encoding="utf-8")
    args = get_parser().parse_args(["--stage", "1", "--file", "talk.wav", "--config", str(config)])
    assert args.sd_switch == ("yes" if requested else "no")
    assert _speaker_requested(args.sd_switch) == (requested, requested)


@pytest.mark.parametrize("content", [
    b"sd_switch: [yes", b"- sd_switch: yes", b"", b"\xff", None,
    b"sd_switch: 2025-02-31",
])
def test_invalid_config_reports_the_path_as_a_cli_error(tmp_path, capsys, content):
    config = tmp_path / "speaker options.yml"
    if content is None:
        config.mkdir()
    else:
        config.write_bytes(content)

    with pytest.raises(SystemExit) as exc:
        get_parser().parse_args(["--stage", "1", "--file", "talk.wav", "--config", str(config)])
    assert exc.value.code == 2
    assert str(config) in capsys.readouterr().err


def test_overlong_config_path_reports_a_cli_error(tmp_path, capsys):
    config = tmp_path / ("x" * 300 + ".yml")
    with pytest.raises(SystemExit) as exc:
        get_parser().parse_args(["--stage", "1", "--file", "talk.wav", "--config", str(config)])
    assert exc.value.code == 2
    assert str(config) in capsys.readouterr().err


def test_existing_ui_case_variants_remain_supported():
    assert _speaker_requested("Yes") == (True, True)
    assert _speaker_requested("No") == (False, False)


@pytest.mark.parametrize("source", ["talk.wav", "talk.mp4"])
@pytest.mark.parametrize("partial", [False, True])
def test_stage_two_requires_recognition_state(tmp_path, source, partial):
    state_dir = tmp_path / "state"
    if partial:
        state_dir.mkdir()
        (state_dir / "recog_res_raw").write_text("hello", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"--stage 1.*--output_dir"):
        main(["--stage", "2", "--file", source, "--output_dir", str(state_dir),
              "--dest_text", "hello"])
    assert state_dir.exists() == partial


def test_speaker_selection_uses_only_the_latest_recognition(tmp_path, monkeypatch):
    # Exercise both CLI stages with real WAV I/O and a deterministic ASR response.
    source = tmp_path / "talk.wav"
    samples = np.repeat(np.array([2048, -4096], dtype=np.int16), 16000)
    sf.write(source, samples, 16000, subtype="PCM_16")
    output = tmp_path / "nested" / "state"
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


def test_invalid_config_switch_cannot_erase_saved_speaker_labels(tmp_path, monkeypatch, capsys):
    source = tmp_path / "talk.wav"
    sf.write(source, np.zeros(1600), 16000)
    config = tmp_path / "options.yml"
    config.write_text("sd_switch: yse\n", encoding="utf-8")
    labels = tmp_path / "sd_sentences"
    labels.write_text("[{'spk': 1, 'timestamp': [[0, 100]]}]", encoding="utf-8")
    saved = labels.read_bytes()
    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=lambda **kw: RecorderASR()))
    args = ["--stage", "1", "--file", str(source), "--output_dir", str(tmp_path),
            "--config", str(config)]

    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2
    assert "--sd_switch" in capsys.readouterr().err
    assert labels.read_bytes() == saved

    # An explicit switch still takes precedence over the bad default.
    main([*args, "--sd_switch", "no"])
    assert not labels.exists()


def test_disabled_switch_clears_labels_in_reused_state():
    clipper = VideoClipper(RecorderASR())
    clipper.lang = "zh"
    previous = {"sd_sentences": [{"spk": 1, "timestamp": [[0, 10]]}]}
    _, _, state = clipper.recog((16000, np.zeros(160)), sd_switch="No", state=previous)
    assert "sd_sentences" not in state


@pytest.mark.parametrize("lang", ["zh", "en"])
@pytest.mark.parametrize("count", [None, 2])
def test_stage_one_passes_only_explicit_speaker_count(tmp_path, monkeypatch, lang, count):
    source = tmp_path / "talk.wav"
    sf.write(source, np.zeros(1600), 16000)
    options = {}

    def create(**kwargs):
        options.update(kwargs)
        return RecorderASR()

    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=create))
    args = ["--stage", "1", "--file", str(source), "--lang", lang,
            "--output_dir", str(tmp_path / "state"), "--sd_switch", "yes"]
    if count is not None:
        args.extend(["--preset_spk_num", str(count)])
    main(args)
    assert "spk_model" in options
    assert options["disable_update"] is True
    if count is None:
        assert "preset_spk_num" not in options
    else:
        assert options["preset_spk_num"] == count


@pytest.mark.parametrize("stage, switch, count", [
    ("1", "yes", "0"), ("1", "yes", "-1"), ("1", "no", "2"), ("2", "yes", "2"),
])
def test_reject_speaker_count_before_loading_models(tmp_path, capsys, stage, switch, count):
    output = tmp_path / "state"
    with pytest.raises(SystemExit) as exc:
        main(["--stage", stage, "--file", "talk.wav", "--sd_switch", switch,
              "--preset_spk_num", count, "--output_dir", str(output)])
    assert exc.value.code == 2
    assert "--preset_spk_num requires" in capsys.readouterr().err
    assert not output.exists()


def test_config_rejects_boolean_speaker_count(tmp_path, capsys):
    config = tmp_path / "options.yml"
    config.write_text("preset_spk_num: true\n", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        main(["--stage", "1", "--file", "talk.wav", "--sd_switch", "yes",
              "--config", str(config), "--output_dir", str(tmp_path / "state")])
    assert exc.value.code == 2
    assert "--preset_spk_num requires" in capsys.readouterr().err
