#!/usr/bin/env python

"""
Tests for the 'PNG file size' metric (m1).
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import io
import pathlib
from typing import Any

# Third-party modules
import numpy as np
import pytest
from PIL import Image

from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR

# First-party modules
from uim.common import image_utils
from uim.metrics.m1.m1_png_file_size import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Markku Laine"
__date__ = "2026-12-11"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.2"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("aalto.fi_website.png", [679117]),  # AIM 2 (file as uploaded): 898817
        ("myhelsinki.fi_website.png", [1129821]),  # AIM 2: 1410433
        ("wikipedia.org_website.png", [299328]),  # AIM 2: 352787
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
        # Exact: libdeflate and the fixed filter selection give the same bytes on every platform
        assert actual == expected


@pytest.mark.parametrize(
    "input_value",
    ["aalto.fi_website.png", "myhelsinki.fi_website.png", "wikipedia.org_website.png"],
)
def test_png_decodes_to_original_pixels(input_value: str) -> None:
    """
    Test that the deterministic PNG encoding is lossless.

    Args:
        input_value: GUI image file name
    """
    gui_image_png_base64: str = image_utils.read_image(
        pathlib.Path(DATA_TESTS_INPUT_VALUES_DIR) / input_value
    )
    pixels: np.ndarray = image_utils.base64_to_data(gui_image_png_base64)

    png: bytes = image_utils.deterministic_png_bytes(pixels)

    decoded = np.array(Image.open(io.BytesIO(png)).convert("RGB"))
    assert np.array_equal(decoded, pixels)
