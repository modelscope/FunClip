"""Start the real FunClip UI and upload a bundled clip without running ASR."""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from moviepy.config import get_setting

ROOT = Path(__file__).resolve().parents[1]
CLIP = ROOT / "docs" / "chapters" / "chapters.mp4"


def check_ui(server, client, uploads):
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError(f"FunClip exited during startup (code {server.returncode})")
        try:
            response = client.get("/")
            break
        except httpx.ConnectError:
            time.sleep(0.5)
    else:
        raise TimeoutError("FunClip did not start within 180 seconds")

    response.raise_for_status()
    if "gradio_config" not in response.text:
        raise RuntimeError("Missing Gradio UI configuration")

    print("FunClip home page loaded", flush=True)
    data = CLIP.read_bytes()
    upload = client.post("/upload", files={"files": (CLIP.name, data, "video/mp4")})
    upload.raise_for_status()
    (saved,) = upload.json()
    path = Path(saved).resolve()
    if not path.is_relative_to(Path(uploads).resolve()) or path.read_bytes() != data:
        raise RuntimeError("Gradio did not save the uploaded clip intact")

    print(f"Uploaded and verified {len(data)} bytes", flush=True)
    # Exercise the same FFmpeg executable as VideoClipper, including bundled builds.
    probe = [get_setting("FFMPEG_BINARY"), "-nostdin", "-v", "error", "-i", str(path)]
    streams = ["-map", "0:v:0", "-map", "0:a:0", "-t", "0.1", "-f", "null", "-"]
    subprocess.run(probe + streams, check=True, timeout=15)
    print("Decoded video and audio with FFmpeg", flush=True)

    # Check that the UI still responds on a new connection after the upload.
    config = client.get("/config").raise_for_status().json()
    labels = [c["props"].get("label") or "" for c in config["components"]]
    for name in ("Video Input", "Audio Input"):
        if not any(name in label for label in labels):
            raise RuntimeError(f"Missing FunClip control: {name}")
    print("Reconnected and found both upload controls", flush=True)


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    with (
        tempfile.TemporaryDirectory() as workdir,
        tempfile.TemporaryDirectory() as uploads,
        httpx.Client(
            base_url=f"http://127.0.0.1:{port}",
            headers={"Connection": "close"},
            timeout=15,
            trust_env=False,
        ) as client,
    ):
        # MOSS only contacts its service when transcribing. Skip the remote gallery.
        env = dict(
            os.environ,
            GRADIO_TEMP_DIR=uploads,
            GRADIO_ANALYTICS_ENABLED="False",
            HF_HUB_OFFLINE="1",
            FUNASR_MODELSCOPE_LOCAL_ONLY="1",
            NO_PROXY="127.0.0.1,localhost",
            no_proxy="127.0.0.1,localhost",
        )
        # Start outside the checkout, as an IDE or desktop shortcut might.
        launcher = ROOT / "funclip" / "launch.py"
        command = [sys.executable, "-u", str(launcher), "--model", "moss"]
        command.extend(["--no-examples", "--port", str(port)])
        server = subprocess.Popen(command, cwd=workdir, env=env)
        try:
            check_ui(server, client, uploads)
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == "__main__":
    main()
