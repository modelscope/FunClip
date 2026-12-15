import os
import subprocess
import sys
import textwrap
from pathlib import Path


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
    result = subprocess.run(
        [sys.executable, "-X", "utf8=0", "-c", CHILD],
        cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
