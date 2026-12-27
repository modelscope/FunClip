import os
import subprocess
import sys
import textwrap
from pathlib import Path
import pytest


ROOT = Path(__file__).resolve().parents[1]

# Stage 1 of the CLI saves the transcript next to the video and stage 2 reads it back.
# A Windows install with a non-CJK ANSI code page (cp1252) raised UnicodeEncodeError
# on the first Chinese transcript, because open() used the locale encoding.
CHILD = textwrap.dedent(
    """
    import sys, tempfile
    from funclip.utils.trans_utils import write_state, load_state

    state = {
        "recog_res_raw": "你好 世界 hello",
        "timestamp": [[0, 400], [400, 800], [800, 1200]],
        "sentences": [{"text": "你好世界", "timestamp": [[0, 400], [400, 800]], "spk": 0}],
        "sd_sentences": [{"text": "你好世界", "timestamp": [[0, 400], [400, 800]], "spk": 0}],
    }
    with tempfile.TemporaryDirectory() as out:
        write_state(out, state)
        loaded = load_state(out)
    assert loaded == state, loaded
    """
)


def test_state_round_trip_with_non_utf8_locale_encoding():
    env = dict(os.environ)
    # Force an ASCII locale encoding regardless of the platform default.
    env.update(PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C", PYTHONPATH=str(ROOT))
    if sys.platform == "win32":
        env.pop("LC_ALL")
    # Under an ASCII locale Linux can reject non-ASCII argv before -c runs.
    # Escape the source literals only. The child still writes Chinese text.
    command = CHILD.encode("ascii", "backslashreplace").decode("ascii")
    result = subprocess.run(
        [sys.executable, "-X", "utf8=0", "-c", command],
        cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr


# Output directories written by earlier versions on a Chinese Windows are in GBK.
def test_load_state_reads_files_written_in_the_locale_code_page(tmp_path, monkeypatch):
    import locale
    from funclip.utils import trans_utils

    monkeypatch.setattr(locale, "getpreferredencoding", lambda do_setlocale=True: "gbk")
    text = "你好 世界 hello"
    sentences = [{"text": "你好世界", "timestamp": [[0, 400]], "spk": 0}]
    (tmp_path / "recog_res_raw").write_bytes(text.encode("gbk"))
    (tmp_path / "timestamp").write_bytes(b"[[0, 400]]")
    (tmp_path / "sentences").write_bytes(str(sentences).encode("gbk"))

    state = trans_utils.load_state(str(tmp_path))

    assert state["recog_res_raw"] == text
    assert state["sentences"] == sentences


@pytest.mark.parametrize("filename", ["timestamp", "sentences", "sd_sentences"])
def test_load_state_rejects_executable_state(filename, tmp_path, monkeypatch):
    from funclip.utils.trans_utils import load_state

    marker = tmp_path / "marker"
    monkeypatch.setenv("FUNCLIP_MARKER", str(marker))
    (tmp_path / "recog_res_raw").write_text("hello", encoding="utf-8")
    (tmp_path / "timestamp").write_text("[[0, 100]]", encoding="utf-8")
    (tmp_path / "sentences").write_text("[{'text': 'hello', 'timestamp': [[0, 100]]}]", encoding="utf-8")
    (tmp_path / "sd_sentences").write_text("[{'spk': 0, 'timestamp': [[0, 100]]}]", encoding="utf-8")
    (tmp_path / filename).write_text(
        '(__import__("pathlib").Path(__import__("os").environ["FUNCLIP_MARKER"]).touch(), [[0, 100]])[1]',
        encoding="utf-8",
    )

    with pytest.raises((ValueError, SyntaxError)):
        load_state(str(tmp_path))
    assert not marker.exists()
