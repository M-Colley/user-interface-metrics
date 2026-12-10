#!/usr/bin/env python

"""
Tests for the 'Subband entropy' metric (m7).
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

# pyrtools is a required dependency without wheels for some platforms
pytest.importorskip("pyrtools")

from uim.metrics.m7.m7_subband_entropy import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine"
__date__ = "2021-12-11"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("aalto.fi_website.png", [3.142879]),  # AIM 2: 3.143037
        ("myhelsinki.fi_website.png", [3.682396]),  # AIM 2: 3.682391
        ("wikipedia.org_website.png", [3.628087]),  # AIM 2: 3.627632
        ("black.png", [0]),
    ],
)
def test_subband_entropy_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test subband entropy (desktop GUIs).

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
