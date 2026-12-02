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
         "--output_dir", str(state), "--dest_text", text, *map(str, args)],
        capture_output=True, text=True, timeout=60,
    )


def test_selected_audio_and_subtitle(recording):
    source, state, samples = recording
    result = clip(source, state, "later")
    assert result.returncode == 0, result.stderr
    exported, rate = sf.read(state / "result.wav", dtype="int16")
    assert rate == 16000
    np.testing.assert_array_equal(exported, samples[16000:])
    assert (state / "result.srt").read_text().strip().splitlines() == [
        "1", "00:00:00,000 --> 00:00:01,000", "later"]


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


def test_invalid_extension_cannot_create_an_audio_file(recording):
    source, state, _ = recording
    dest = state / "selected.flac"
    result = clip(source, state, "later", "--output_file", dest)
    assert result.returncode != 0 and ".wav" in result.stderr
    assert not dest.exists() and not dest.with_suffix(".srt").exists()
