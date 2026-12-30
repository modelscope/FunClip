import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf


CLI = Path(__file__).resolve().parents[1] / "funclip" / "videoclipper.py"


@pytest.fixture
def recording(tmp_path):
    samples = np.repeat(np.array([2048, -4096], dtype=np.int16), 16000)
    source = tmp_path / "source.wav"
    sf.write(source, samples, 16000, subtype="PCM_16")
    state = tmp_path / "state"
    state.mkdir()
    spans = [[0, 1000], [1000, 2000]]
    for key, value in {
        "recog_res_raw": "early later",
        "timestamp": repr(spans),
        "sentences": repr([{"text": word, "timestamp": [span]}
                           for word, span in zip(["early", "later"], spans)]),
    }.items():
        (state / key).write_text(value, encoding="utf-8")
    return source, state, samples


def clip(source, state, text, *args):
    return subprocess.run(
        [sys.executable, str(CLI), "--stage", "2", "--lang", "en", "--file", str(source),
         "--output_dir", str(state), *(["--dest_text", text] if text is not None else []),
         *map(str, args)],
        capture_output=True, text=True, timeout=60,
    )


@pytest.fixture
def cue_sheet(tmp_path):
    srt = tmp_path / "input.srt"
    srt.write_text(
        "1\n00:00:00,250 --> 00:00:00,750\nFirst\n第一句\n\n"
        "5\n00:00:01,750 --> 00:00:02,500\nLast!\n\n"
        "9\n00:00:02,000 --> 00:00:02,300\nPast end\n",
        encoding="utf-8-sig",
    )
    return srt


def cut_cues(source, cue_sheet, keep, output):
    return subprocess.run(
        [sys.executable, str(CLI), "--stage", "2", "--file", str(source),
         "--srt_file", str(cue_sheet), "--keep_cues", keep, "--output_file", str(output)],
        capture_output=True, text=True, timeout=60,
    )


def test_srt_audio_reorders_repeats_and_clips_at_eof(recording, cue_sheet, tmp_path):
    source, _, samples = recording
    output = tmp_path / "edited.wav"
    result = cut_cues(source, cue_sheet, "5,1,5", output)
    assert result.returncode == 0, result.stderr
    exported, rate = sf.read(output, dtype="int16")
    assert rate == 16000
    np.testing.assert_array_equal(
        exported, np.concatenate([samples[28000:], samples[4000:12000], samples[28000:]]))
    assert output.with_suffix(".srt").read_text(encoding="utf-8").strip().split("\n\n") == [
        "1\n00:00:00,000 --> 00:00:00,250\nLast!",
        "2\n00:00:00,250 --> 00:00:00,750\nFirst\n第一句",
        "3\n00:00:00,750 --> 00:00:01,000\nLast!",
    ]


def test_srt_audio_rejects_cues_outside_recording(recording, cue_sheet, tmp_path):
    output = tmp_path / "edited.wav"
    result = cut_cues(recording[0], cue_sheet, "1,9", output)
    assert result.returncode != 0 and "outside" in result.stderr
    assert not output.exists() and not output.with_suffix(".srt").exists()


def test_srt_audio_preserves_input_subtitles(recording, cue_sheet):
    before = cue_sheet.read_bytes()
    output = cue_sheet.with_suffix(".wav")
    result = cut_cues(recording[0], cue_sheet, "1", output)
    assert result.returncode != 0 and "already exists" in result.stderr
    assert not output.exists() and cue_sheet.read_bytes() == before


def test_punctuation_keeps_its_timestamp_when_selecting_audio(tmp_path):
    source = tmp_path / "punctuation.wav"
    samples = np.repeat(np.array([2048, -4096, 8192], dtype=np.int16), 1600)
    sf.write(source, samples, 16000, subtype="PCM_16")
    (tmp_path / "recog_res_raw").write_text("我 ， 你", encoding="utf-8")
    (tmp_path / "timestamp").write_text("[[0, 100], [100, 200], [200, 300]]")
    sentences = [{"text": "我，你", "timestamp": [[0, 100], [100, 200], [200, 300]]}]
    (tmp_path / "sentences").write_text(repr(sentences), encoding="utf-8")

    result = clip(source, tmp_path, "你")
    assert result.returncode == 0, result.stderr
    exported, rate = sf.read(tmp_path / "result.wav", dtype="int16")
    assert rate == 16000
    np.testing.assert_array_equal(exported, samples[3200:])
    assert (tmp_path / "result.srt").read_text(encoding="utf-8").splitlines()[-1] == "你"


def test_selected_audio_and_subtitle(recording):
    source, state, samples = recording
    result = clip(source, state, "later")
    assert result.returncode == 0, result.stderr
    exported, rate = sf.read(state / "result.wav", dtype="int16")
    assert rate == 16000
    np.testing.assert_array_equal(exported, samples[16000:])
    assert (state / "result.srt").read_text().strip().splitlines() == [
        "1", "00:00:00,000 --> 00:00:01,000", "later"]


def test_trimmed_cues_start_at_their_own_audio_region(recording):
    source, state, samples = recording
    result = clip(source, state, "early#later", "--start_ost", 250)
    assert result.returncode == 0, result.stderr

    exported, rate = sf.read(state / "result.wav", dtype="int16")
    assert rate == 16000
    np.testing.assert_array_equal(exported, np.concatenate([samples[4000:16000], samples[20000:]]))
    assert (state / "result.srt").read_text().strip().split("\n\n") == [
        "1\n00:00:00,000 --> 00:00:00,750\nearly",
        "2\n00:00:00,750 --> 00:00:01,500\nlater",
    ]


@pytest.mark.parametrize(("key", "value"), [
    ("start_ost", "null"),
    ("end_ost", "1.5"),
    ("start_ost", "true"),
])
def test_invalid_yaml_offsets_are_rejected_before_clipping(recording, key, value):
    source, state, _ = recording
    config = state / "offsets.yml"
    config.write_text(f"{key}: {value}\n", encoding="utf-8")

    result = clip(source, state, "later", "--config", config)

    assert result.returncode == 2, result.stderr
    assert f"--{key}" in result.stderr and "integer" in result.stderr
    assert "Traceback" not in result.stderr
    assert not (state / "result.wav").exists()
    assert not (state / "result.srt").exists()


def test_explicit_integer_offset_overrides_yaml(recording):
    source, state, samples = recording
    config = state / "offsets.yml"
    config.write_text("start_ost: null\n", encoding="utf-8")

    result = clip(source, state, "later", "--config", config, "--start_ost", 250)

    assert result.returncode == 0, result.stderr
    exported, _ = sf.read(state / "result.wav", dtype="int16")
    np.testing.assert_array_equal(exported, samples[20000:])


@pytest.mark.parametrize(("query", "options"), [("absent", []), ("later", ["--start_ost", 3000])])
def test_empty_selection_produces_no_files(recording, query, options):
    source, state, _ = recording
    dest = state / "missing.wav"
    result = clip(source, state, query, "--output_file", dest, *options)
    assert result.returncode != 0, "a missing or empty selection was exported"
    assert "No " in result.stderr and "Traceback" not in result.stderr
    assert not dest.exists() and not dest.with_suffix(".srt").exists()


@pytest.mark.parametrize("suffix", [".wav", ".srt"])
def test_existing_output_is_preserved(recording, suffix):
    source, state, _ = recording
    dest = state / "selected.wav"
    existing = dest.with_suffix(suffix)
    existing.write_bytes(b"existing recording or subtitle")
    result = clip(source, state, "later", "--output_file", dest)
    assert result.returncode != 0 and "already exists" in result.stderr
    assert existing.read_bytes() == b"existing recording or subtitle"
    assert not dest.with_suffix(".wav" if suffix == ".srt" else ".srt").exists()


def test_default_output_cannot_replace_input(recording):
    source, state, _ = recording
    source = source.rename(state / "result.wav")
    before = source.read_bytes()
    result = clip(source, state, "later")
    assert result.returncode != 0 and "already exists" in result.stderr
    assert source.read_bytes() == before
    assert not (state / "result.srt").exists()


@pytest.mark.parametrize("query", [None, "", "  #，。!#[10,20]"])
def test_missing_selection_explains_what_to_supply(recording, query):
    source, state, _ = recording
    result = clip(source, state, query)
    assert result.returncode != 0
    assert "text or speaker" in result.stderr and "Traceback" not in result.stderr
    assert not (state / "result.wav").exists() and not (state / "result.srt").exists()


@pytest.mark.parametrize("text, speaker, missing", [
    ("early#latre#later", None, "No.2"), (None, "spk0#spk7#", "spk7"),
    ("early#later", None, None), (None, "spk0#spk1", None),
])
def test_partly_matched_selection_names_what_was_left_out(recording, text, speaker, missing):
    source, state, _ = recording
    (state / "sd_sentences").write_text(repr([
        {"spk": 0, "timestamp": [[0, 1000]]}, {"spk": 1, "timestamp": [[1000, 2000]]},
    ]), encoding="utf-8")
    result = clip(source, state, text, *(["--dest_spk", speaker] if speaker else []))
    assert result.returncode == 0, result.stderr
    assert "periods found" in result.stderr
    if missing:
        assert f"(not found and left out of the clip: {missing})" in result.stderr
    else:
        assert "left out" not in result.stderr


@pytest.mark.parametrize("query", [None, "later"])
def test_speaker_request_without_labels_never_exports_matching_text(recording, query):
    source, state, _ = recording
    result = clip(source, state, query, "--dest_spk", "spk0")
    assert result.returncode != 0
    assert "speaker labels" in result.stderr and "Traceback" not in result.stderr
    assert not (state / "result.wav").exists() and not (state / "result.srt").exists()


def test_wrong_speaker_prefix_does_not_export_another_speaker_or_text(recording):
    source, state, _ = recording
    (state / "sd_sentences").write_text(repr([
        {"spk": 0, "timestamp": [[0, 1000]]}, {"spk": 1, "timestamp": [[1000, 2000]]},
    ]), encoding="utf-8")
    result = clip(source, state, "later", "--dest_spk", "spp0")
    assert result.returncode != 0
    assert "No matching speaker" in result.stderr and "Traceback" not in result.stderr
    assert not (state / "result.wav").exists() and not (state / "result.srt").exists()


def test_wrong_prefix_does_not_add_audio_to_a_valid_speaker_selection(recording):
    source, state, samples = recording
    (state / "sd_sentences").write_text(repr([
        {"spk": 0, "timestamp": [[0, 1000]]}, {"spk": "S02", "timestamp": [[1000, 2000]]},
    ]), encoding="utf-8")
    result = clip(source, state, None, "--dest_spk", "spp0#spkS02")
    assert result.returncode == 0, result.stderr
    exported, _ = sf.read(state / "result.wav", dtype="int16")
    np.testing.assert_array_equal(exported, samples[16000:])
    assert (state / "result.srt").read_text().strip().endswith("later")


def test_speaker_labels_take_priority_over_matching_text(recording):
    source, state, samples = recording
    (state / "sd_sentences").write_text(repr([
        {"spk": 0, "timestamp": [[0, 1000]]}, {"spk": 1, "timestamp": [[1000, 2000]]},
    ]), encoding="utf-8")
    result = clip(source, state, "later", "--dest_spk", "spk0")
    assert result.returncode == 0, result.stderr
    exported, _ = sf.read(state / "result.wav", dtype="int16")
    np.testing.assert_array_equal(exported, samples[:16000])
    assert (state / "result.srt").read_text().strip().endswith("early")


def test_speaker_selection_skips_untimed_sentences(recording):
    source, state, samples = recording
    (state / "sd_sentences").write_text(repr([
        {"spk": 0, "timestamp": []},
        {"spk": 1},
        {"spk": 0, "timestamp": [[1000, 2000]]},
    ]), encoding="utf-8")

    result = clip(source, state, None, "--dest_spk", "spk0")
    assert result.returncode == 0, result.stderr
    exported, _ = sf.read(state / "result.wav", dtype="int16")
    np.testing.assert_array_equal(exported, samples[16000:])
    assert (state / "result.srt").read_text(encoding="utf-8").strip().endswith("later")


def test_empty_fragments_do_not_discard_a_valid_selection(recording):
    source, state, samples = recording
    result = clip(source, state, "#。#later##")
    assert result.returncode == 0, result.stderr
    exported, _ = sf.read(state / "result.wav", dtype="int16")
    np.testing.assert_array_equal(exported, samples[16000:])


def test_invalid_extension_cannot_create_an_audio_file(recording):
    source, state, _ = recording
    dest = state / "selected.flac"
    result = clip(source, state, "later", "--output_file", dest)
    assert result.returncode != 0 and ".wav" in result.stderr
    assert not dest.exists() and not dest.with_suffix(".srt").exists()
