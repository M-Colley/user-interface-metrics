#!/usr/bin/env python

"""
Tests for the 'Color harmony' metric (m20).
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import pathlib
from typing import Any

# Third-party modules
import pytest

from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR, IDIFF_TOLERANCE
from tests.common.utils import load_expected_result

# First-party modules
from uim.common import image_utils
from uim.metrics.m20.m20_color_harmony import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine"
__date__ = "2022-06-29"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

# The hue histogram plot depends on the Matplotlib version (text rendering and
# anti-aliasing). The expected plot was rendered by v3.0 of the metric with
# Matplotlib 3.11.2. The plot of v2.0 differs from it by idiff 0.022.
PLOT_IDIFF_TOLERANCE: float = 0.01


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("red.png", [0.0]),
        (
            "aim_bad_harmony.png",
            [
                1246.757656,
                load_expected_result("m20_1_aim_bad_harmony.png"),
                load_expected_result("m20_2_aim_bad_harmony.png"),
            ],
        ),
    ],
)
def test_color_harmony_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test Color harmony (desktop GUIs).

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
    assert len(result) == 3
    assert isinstance(result[0], float)
    assert isinstance(result[1], str)
    assert isinstance(result[2], str)
    # Floating-point results differ between CPU architectures (1.1e-5 relative on ARM64)
    assert result[0] == pytest.approx(expected_results[0], rel=1e-4)

    if len(expected_results) == 3:
        assert image_utils.idiff(result[1], expected_results[1]) <= IDIFF_TOLERANCE
        assert image_utils.idiff(result[2], expected_results[2]) <= PLOT_IDIFF_TOLERANCE


def test_color_harmony_output_shapes() -> None:
    """
    Test that the harmonized image keeps the input size and the plot is
    1280 x 800 pixels.
    """
    gui_image_png_base64: str = image_utils.read_image(
        pathlib.Path(DATA_TESTS_INPUT_VALUES_DIR) / "aim_bad_harmony.png"
    )
    result = Metric.execute_metric(gui_image_png_base64)

    assert result is not None
    assert image_utils.image_size(result[1]) == image_utils.image_size(gui_image_png_base64)
    assert image_utils.image_size(result[2]) == (1280, 800)
