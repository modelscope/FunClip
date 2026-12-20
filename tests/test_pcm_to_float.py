import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "funclip"))

from utils.trans_utils import convert_pcm_to_float


def test_int8_is_signed():
    data = np.array([-128, -64, 0, 64, 127], dtype=np.int8)
    np.testing.assert_allclose(
        convert_pcm_to_float(data), [-1.0, -0.5, 0.0, 0.5, 127 / 128]
    )


def test_uint8_is_unsigned_with_128_midpoint():
    data = np.array([0, 64, 128, 192, 255], dtype=np.uint8)
    np.testing.assert_allclose(
        convert_pcm_to_float(data), [-1.0, -0.5, 0.0, 0.5, 127 / 128]
    )


def test_int16_unchanged():
    data = np.array([-32768, 0, 16384], dtype=np.int16)
    np.testing.assert_allclose(convert_pcm_to_float(data), [-1.0, 0.0, 0.5])


def test_unsupported_dtype_raises():
    with pytest.raises(ValueError):
        convert_pcm_to_float(np.array([1], dtype=np.uint16))
