import subprocess

from moviepy.config import get_setting


def write_rotated_copy(source, target, degrees):
    """Copy a video with a counterclockwise display rotation flag, like a phone."""
    ffmpeg = [get_setting("FFMPEG_BINARY"), "-y", "-loglevel", "error"]
    copy = ["-i", str(source), "-c", "copy"]
    modern = subprocess.run([*ffmpeg, "-display_rotation", str(degrees), *copy, str(target)],
                            capture_output=True)
    if modern.returncode:
        # Older FFmpeg has no -display_rotation; the rotate tag gives the same result.
        subprocess.run([*ffmpeg, *copy, "-metadata:s:v:0", f"rotate={degrees}", str(target)],
                       check=True)
