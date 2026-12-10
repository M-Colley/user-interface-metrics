#!/usr/bin/env python

"""
Tests for the 'Distinct RGB values per dynamic cluster' metric (m19).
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
from uim.metrics.m19.m19_distinct_rgb_values_per_dynamic_cluster import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine"
__date__ = "2022-06-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        # No dynamic cluster: the ratio is undefined (AIM 2: 0)
        ("white_50_black_50.png", [None]),
        ("red_with_6_yellow_pixels.png", [None]),
        # m12 v3.0 no longer counts the least frequent color twice
        # (18.061033 before the fix)
        ("aalto.fi_website.png", [18.056338028169016]),
        ("wikipedia.org_website.png", [12.380435]),
    ],
)
def test_distinct_rgb_dynamic_clusters_desktop(
    input_value: str, expected_results: list[Any]
) -> None:
    """
    Test Distinct RGB values per dynamic cluster metric (desktop GUIs).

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
        if expected is None:
            assert actual is None
            continue
        assert isinstance(actual, float)
        assert actual == pytest.approx(expected, rel=1e-6, abs=1e-12)
