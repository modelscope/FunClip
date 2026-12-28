"""Pillow-backed subtitle text rendering for MoviePy 1.x."""

import re
from math import ceil, floor
from pathlib import Path
from numbers import Real

import numpy as np
from moviepy.editor import ImageClip
from PIL import Image, ImageColor, ImageDraw, ImageFont


DEFAULT_FONT_PATH = (
    Path(__file__).resolve().parents[1] / "font" / "NotoSansCJKsc-Medium.otf"
)


# Chinese, Japanese and Korean text can break between any two characters, except
# before closing punctuation. Other text only breaks at spaces.
_CJK = r"\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af"
_CLOSING = r"，。！？、；：）》」』”’…,.!?;:)\]"
_WRAP_UNIT = re.compile(
    rf"\s+|[{_CJK}][{_CLOSING}]*|[^\s{_CJK}]+"
)


def _wrap_line(line, font, max_width):
    """Break one line so that each part is at most max_width pixels wide."""
    parts, current = [], ""
    for unit in _WRAP_UNIT.findall(line):
        if font.getlength((current + unit).rstrip()) <= max_width:
            current += unit
            continue
        if current.strip():
            parts.append(current.strip())
        current = unit.lstrip()
        # A single word can be wider than the frame. Cut it where it no longer fits.
        while font.getlength(current) > max_width and len(current) > 1:
            end = 1
            while font.getlength(current[: end + 1]) <= max_width:
                end += 1
            parts.append(current[:end])
            current = current[end:]
    if current.strip():
        parts.append(current.strip())
    return parts or [""]


def make_text_clip(
    text,
    font_path=DEFAULT_FONT_PATH,
    font_size=32,
    color="white",
    max_width=None,
):
    """Render transparent subtitle text without ImageMagick.

    Lines wider than max_width pixels are wrapped. The default keeps them whole.
    """
    if isinstance(font_size, bool) or not isinstance(font_size, Real):
        raise TypeError("font_size must be a number")
    if font_size <= 0 or not float(font_size).is_integer():
        raise ValueError("font_size must be a positive integer")
    font_size = int(font_size)

    font_path = Path(font_path)
    if not font_path.is_file():
        raise FileNotFoundError(f"subtitle font not found: {font_path}")

    try:
        fill = ImageColor.getrgb(str(color))[:3]
    except ValueError as error:
        raise ValueError(f"unsupported subtitle color: {color!r}") from error

    text = str(text)
    font = ImageFont.truetype(str(font_path), font_size)
    spacing = max(1, font_size // 5)
    padding = max(2, font_size // 12)
    if max_width is not None:
        room = max(1, max_width - 2 * padding)
        text = "\n".join(
            part for line in text.split("\n") for part in _wrap_line(line, font, room)
        )
    probe = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    draw = ImageDraw.Draw(probe)
    left, top, right, bottom = draw.multiline_textbbox(
        (0, 0), text, font=font, spacing=spacing, align="center"
    )
    # Centering can place a line between two pixels.
    left, top, right, bottom = floor(left), floor(top), ceil(right), ceil(bottom)
    width = max(1, right - left + 2 * padding)
    height = max(1, bottom - top + 2 * padding)

    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.multiline_text(
        (padding - left, padding - top),
        text,
        font=font,
        fill=(*fill, 255),
        spacing=spacing,
        align="center",
    )
    return ImageClip(np.asarray(image), transparent=True)
