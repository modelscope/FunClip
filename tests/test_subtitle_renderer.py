import hashlib
from pathlib import Path

import numpy as np
from moviepy.editor import ColorClip, CompositeVideoClip, VideoFileClip
from moviepy.video.tools.subtitles import SubtitlesClip
from PIL import ImageDraw, ImageFont

from funclip.subtitle_renderer import DEFAULT_FONT_PATH, make_text_clip


ROOT = Path(__file__).resolve().parents[1]
FONT_PATH = DEFAULT_FONT_PATH


def test_bundled_font_and_license_match_the_upstream_release():
    # Pinned unmodified files from notofonts/noto-cjk Sans2.004 (see font/README.md).
    for path, sha256 in (
        (FONT_PATH, "ca094f6b0001fb048ca39ddd797a0cdb0179e1e55c6561e111c49c3e6a61d7b7"),
        (FONT_PATH.with_name("OFL.txt"), "6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2"),
    ):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sha256


def test_default_chinese_subtitles_survive_video_encoding(tmp_path):
    font = ImageFont.truetype(str(FONT_PATH), 40)
    masks = [bytes(font.getmask(c)) for c in ("字", "幕", "\U0010ffff")]
    assert len(set(masks)) == 3  # Two distinct glyphs, neither the missing-glyph box.

    path = tmp_path / "subtitles.mp4"
    with ColorClip((192, 96), color=(0, 0, 0), duration=1) as background:
        with make_text_clip("字幕", font_size=40, color="red") as text:
            with CompositeVideoClip([background, text.set_duration(1).set_pos("center")]) as video:
                video.write_videofile(str(path), fps=4, codec="libx264", audio=False, logger=None)
    with VideoFileClip(str(path), audio=False) as video:
        frame = video.get_frame(0.5)
    red = (frame[:, :, 0] > 160) & (frame[:, :, 1] < 80) & (frame[:, :, 2] < 80)
    assert red[:, :96].sum() > 50 and red[:, 96:].sum() > 50


def _foreground_rgb(color):
    clip = make_text_clip("字幕 Test", FONT_PATH, 48, color)
    frame = clip.get_frame(0)
    mask = clip.mask.get_frame(0)

    assert mask.min() == 0
    assert mask.max() > 0.9
    return frame[mask > 0.5]


def test_subtitle_renderer_preserves_selected_colors():
    red = _foreground_rgb("red").mean(axis=0)
    green = _foreground_rgb("green").mean(axis=0)
    black = _foreground_rgb("black").mean(axis=0)
    white = _foreground_rgb("white").mean(axis=0)

    assert red[0] > 200 and red[1] < 40 and red[2] < 40
    assert green[1] > 100 and green[0] < 40 and green[2] < 40
    assert black.max() < 10
    assert white.min() > 240


def test_subtitle_renderer_rejects_invalid_font_size():
    assert make_text_clip("subtitle", FONT_PATH, 48.0, "white").size[0] > 0

    for value in (0, -1, 48.5, "48", True):
        try:
            make_text_clip("subtitle", FONT_PATH, value, "white")
        except (TypeError, ValueError):
            continue
        raise AssertionError(f"font size {value!r} should be rejected")


def _wrapped_lines(monkeypatch, text, max_width, font_size=32):
    drawn = []
    draw_text = ImageDraw.ImageDraw.multiline_text

    def record(self, xy, text, *args, **kwargs):
        drawn.append(text)
        return draw_text(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "multiline_text", record)
    clip = make_text_clip(text, FONT_PATH, font_size, "white", max_width=max_width)
    assert clip.size[0] <= max_width
    return drawn[0].split("\n")


def test_long_subtitles_wrap_inside_the_given_width(monkeypatch):
    chinese = "今天给大家分享人民日报推荐的八条理由告诉你人为什么要多读书"
    lines = _wrapped_lines(monkeypatch, chinese, 648)
    assert len(lines) == 2 and "".join(lines) == chinese

    english = "we wanted to give every person on the team a simple way to look at the data"
    lines = _wrapped_lines(monkeypatch, english, 648)
    assert len(lines) > 1 and " ".join(lines) == english

    mixed = "我们用 Transformers 训练了一个新的语音识别模型叫做 Paraformer 效果很好"
    lines = _wrapped_lines(monkeypatch, mixed, 400)
    assert "".join(lines).replace(" ", "") == mixed.replace(" ", "")
    assert sum("Transformers" in line for line in lines) == 1
    assert sum("Paraformer" in line for line in lines) == 1


def test_wrapping_keeps_punctuation_line_breaks_and_short_text(monkeypatch):
    # Nine characters fit, so a plain cut would start line two with the comma.
    lines = _wrapped_lines(monkeypatch, "一二三四五六七八九，十", 9 * 32 + 6)
    assert lines == ["一二三四五六七八", "九，十"]
    assert _wrapped_lines(monkeypatch, "第一行\n第二行", 648) == ["第一行", "第二行"]

    word = "https://example.com/a/very/long/address"
    lines = _wrapped_lines(monkeypatch, word, 200)
    assert len(lines) > 1 and "".join(lines) == word

    plain = make_text_clip("字幕 Test", FONT_PATH, 32, "white")
    wrapped = make_text_clip("字幕 Test", FONT_PATH, 32, "white", max_width=648)
    assert np.array_equal(plain.get_frame(0), wrapped.get_frame(0))


def test_selected_color_reaches_composited_video_frame():
    background = ColorClip((320, 120), color=(20, 20, 20), duration=1)
    subtitles = SubtitlesClip(
        [((0, 1), "字幕")],
        lambda text: make_text_clip(text, FONT_PATH, 48, "red"),
    ).set_pos(("center", "bottom"))
    frame = CompositeVideoClip([background, subtitles]).get_frame(0.5)

    red_pixels = (
        (frame[:, :, 0] > 180)
        & (frame[:, :, 1] < 60)
        & (frame[:, :, 2] < 60)
    )
    assert red_pixels.sum() > 100


def test_pillow_is_an_explicit_runtime_dependency():
    requirements = {
        line.strip().lower()
        for line in (ROOT / "requirements-local.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }

    assert "pillow" in requirements
