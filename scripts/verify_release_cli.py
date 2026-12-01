"""Exercise the stage-2 CLI in both archives produced by build_release_assets.py."""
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
CASE = TEST.as_posix() + "::CLIClipTests::test_stage_two_exports_the_selected_video_and_subtitle"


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
            if (root / TEST).read_bytes() != (ROOT / TEST).read_bytes():
                raise ValueError(f"Packaged CLI regression differs from checkout in {artifact.name}")
            print(f"Testing stage-2 export from {artifact.name}", flush=True)
            subprocess.run([sys.executable, "-I", "-m", "pytest", "-q", CASE],
                           cwd=root, env=env, check=True, timeout=180)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path, help="directory of freshly built release assets")
    verify(parser.parse_args().dist)
