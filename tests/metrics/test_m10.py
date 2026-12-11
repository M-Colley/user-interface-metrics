#!/usr/bin/env python

"""
Tests for the 'Color preference' metric (m10).
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import base64
import io
import pathlib
from typing import Any

# Third-party modules
import numpy as np
import pandas as pd
import pytest
from PIL import Image
from skimage import color as skcolor

from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR

# First-party modules
from uim.common import image_utils
from uim.metrics.m10.m10_wave import TABLE_FILE, WHITE_XYY, Metric, load_table

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-11"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.0"


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def _png_base64(rgb: tuple[int, int, int]) -> str:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), rgb).save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("aalto.fi_website.png", [0.625150]),
        ("myhelsinki.fi_website.png", [0.699190]),
        ("wikipedia.org_website.png", [0.726461]),
        ("blue_light.png", [1.0]),
        ("olive.png", [0.495707]),
        ("olive_blue.png", [0.747719]),
        ("white.png", [0.705032]),
    ],
)
def test_wave_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test the color preference metric (desktop GUIs).

    Args:
        input_value: GUI image file name
        expected_results: Expected results (list of measures)
    """
    # Build GUI image file path
    gui_image_filepath: pathlib.Path = pathlib.Path(DATA_TESTS_INPUT_VALUES_DIR) / input_value

    # Read GUI image (PNG)
    gui_image_png_base64: str = image_utils.read_image(gui_image_filepath)

    # Execute metric
    result: list[int | float | str] | None = Metric.execute_metric(gui_image_png_base64)

    # Test result
    assert result is not None
    assert len(result) == len(expected_results)
    for actual, expected in zip(result, expected_results, strict=True):
        assert isinstance(actual, float)
        assert actual == pytest.approx(expected, rel=1e-5, abs=1e-12)


def test_table_scores() -> None:
    """32 chromatic colors; Dark Yellow scores 0 and Saturated Blue scores 1."""
    codes, lab, ratings = load_table()
    assert len(set(codes)) == 32
    assert lab.shape == (32, 3)
    scores = dict(zip(codes, Metric._SCORES, strict=True))
    assert scores["DY"] == 0.0
    assert scores["SB"] == 1.0


def test_white_matches_munsell_values() -> None:
    """The display white agrees with the luminances and Munsell values of Table S1."""
    table = pd.read_csv(TABLE_FILE)
    v = table["munsell_value"].to_numpy(dtype=float)
    # ASTM D1535: luminance factor (percent) of a Munsell value
    y_rel = 1.1914 * v - 0.22533 * v**2 + 0.23352 * v**3 - 0.020484 * v**4 + 0.00081939 * v**5
    implied_white = table["Y_cd_m2"].to_numpy() / (y_rel / 100.0)
    assert np.median(implied_white) == pytest.approx(WHITE_XYY[2], abs=0.5)


def test_srgb_renderings_map_to_themselves() -> None:
    """The 8-bit sRGB rendering of each table color maps to that color."""
    codes, lab, _ = load_table()
    rgb = np.rint(np.clip(skcolor.lab2rgb(lab[None])[0], 0.0, 1.0) * 255).astype(int)
    scores = dict(zip(codes, Metric._SCORES, strict=True))
    for code, color in zip(codes, rgb, strict=True):
        result = Metric.execute_metric(_png_base64(tuple(color.tolist())))
        assert result == [pytest.approx(scores[code], abs=1e-12)], code
