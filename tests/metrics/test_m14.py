#!/usr/bin/env python

"""
Tests for the 'LAB average and standard deviation' metric (m14).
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
from uim.metrics.m14.m14_lab_avg_std import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine"
__date__ = "2022-05-25"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


# RGB2Lab online converter for test: http://colormine.org/convert/rgb-to-lab
@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("black.png", [0, 0, 0, 0, 0, 0]),
        (
            "green.png",
            [87.735099, 0.0, -86.18303, 0.0, 83.179703, 0.0],
        ),
        (
            "white_50_black_50.png",
            [
                50.0,
                50.0,
                -0.0012274689310531883,
                0.0012274689310531883,
                0.002326710577027491,
                0.0023267105770274905,
            ],
        ),
    ],
)
def test_lab_avg_std_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test LAB average and standard deviation (desktop GUIs).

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
