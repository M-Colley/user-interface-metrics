#!/usr/bin/env python

"""
Tests for the 'HSV average and standard deviation' metric (m16).
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import pathlib
from typing import Any

# Third-party modules
import pytest

from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR

# First-party modules
from uim.common import image_utils
from uim.metrics.m16.m16_hsv_avg_std import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine"
__date__ = "2022-05-26"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("black.png", [0, 0, 0, 0, 0]),
        (
            "white_50_black_50.png",
            [0.0, 0.0, 0.0, 0.5, 0.5],
        ),
        ("red.png", [0.0, 1.0, 0.0, 1.0, 0.0]),
        # m16 v2.1 converts hue codes to degrees with 360 / 255 instead of
        # 359 / 255. Hue averages before the fix: blue 239.333333, green
        # 119.666667, green_50_blue_50 179.5, aalto.fi 26.772276.
        ("blue.png", [240.0, 1.0, 0.0, 1.0, 0.0]),
        ("green.png", [120.0, 1.0, 0.0, 1.0, 0.0]),
        ("green_50_blue_50.png", [180.0, 1.0, 0.0, 1.0, 0.0]),
        (
            "aalto.fi_website.png",
            [
                26.673013453898513,
                0.3502244791666667,
                0.3364966628294536,
                0.767209459252451,
                0.2866245459987683,
            ],
        ),
    ],
)
def test_hsv_avg_std_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test HSV average and standard deviation (desktop GUIs).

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
        assert actual == pytest.approx(expected, rel=1e-6, abs=1e-12)
