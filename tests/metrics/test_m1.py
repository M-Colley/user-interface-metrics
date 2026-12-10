#!/usr/bin/env python

"""
Tests for the 'PNG file size' metric (m1).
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
from uim.metrics.m1.m1_png_file_size import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Markku Laine"
__date__ = "2021-12-11"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("aalto.fi_website.png", [691443]),  # AIM 2 (file as uploaded): 898817
        ("myhelsinki.fi_website.png", [1140339]),  # AIM 2: 1410433
        ("wikipedia.org_website.png", [316975]),  # AIM 2: 352787
    ],
)
def test_png_file_size_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test PNG file size (desktop GUIs).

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
        assert isinstance(actual, int)
        # zlib-ng compresses differently across platforms and processors (up to 1.7 % here)
        assert actual == pytest.approx(expected, rel=0.03)
