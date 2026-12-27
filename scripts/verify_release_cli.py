"""Exercise the stage-2 CLI and subtitle renderer from both built archives."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
TEST = Path("tests/test_cli_video_clip.py")
AUDIO = Path("tests/test_cli_audio_clip.py")
SUBTITLES = Path("tests/test_subtitle_renderer.py")
AUDIO_REGRESSIONS = (
    Path("tests/test_audio_normalization.py"),
    Path("tests/test_audio_clip_subtitle_timeline.py"),
    Path("tests/test_subtitle_boundaries.py"),
)
VIDEO_CASES = [
    TEST.as_posix() + "::CLIClipTests::test_stage_two_exports_the_selected_video_and_subtitle",
    TEST.as_posix() + "::CLIClipTests::test_srt_cues_use_ids_in_requested_order_without_recognition_state",
]


def verify(dist):
    prefix = "FunClip-" + (ROOT / "VERSION").read_text().strip()
    artifacts = [dist / (prefix + ext) for ext in (".tar.gz", ".zip")]
    lines = []
    for artifact in artifacts:
        with artifact.open("rb") as stream:
            lines.append(f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {artifact.name}")
    if (dist / "SHA256SUMS").read_text().splitlines() != lines:
        raise ValueError("SHA256SUMS does not match the two built archives")

    env = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    env.pop("PYTHONPATH", None)
    for artifact in artifacts:
        with tempfile.TemporaryDirectory() as tmp:
            if artifact.suffix == ".zip":
                with zipfile.ZipFile(artifact) as archive:
                    archive.extractall(tmp)
            else:
                with tarfile.open(artifact, "r:gz") as archive:
                    archive.extractall(tmp, filter="data")
            root = Path(tmp) / prefix
            for test in (TEST, AUDIO, SUBTITLES, *AUDIO_REGRESSIONS):
                packaged = root / test
                if not packaged.is_file() or packaged.read_bytes() != (ROOT / test).read_bytes():
                    raise ValueError(f"{test} differs from checkout in {artifact.name}")
            print(f"Testing stage-2 export and subtitle rendering from {artifact.name}", flush=True)
            subprocess.run([sys.executable, "-I", "-m", "pytest", "-q", "-o", "pythonpath=.",
                            *VIDEO_CASES, AUDIO.as_posix() + "::test_selected_audio_and_subtitle", SUBTITLES.as_posix(),
                            *(test.as_posix() for test in AUDIO_REGRESSIONS)],
                           cwd=root, env=env, check=True, timeout=180)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path, help="directory of freshly built release assets")
    verify(parser.parse_args().dist)
