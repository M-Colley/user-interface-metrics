#!/usr/bin/env python

"""
Tests for the 'AIM legacy segmentation' metric (m24).
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import pytest

from tests.common.constants import IDIFF_TOLERANCE
from tests.common.utils import load_expected_result, load_input

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.m24.m24_aim_legacy_segmentation import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "gui_type", "expected_results"],
    [
        # Expected images from AIM 2
        ("interfacemetrics_aalto.png", GUI_TYPE_DESKTOP, ["m24_0_interfacemetrics_aalto.png"]),
        ("uied_mobile.png", GUI_TYPE_MOBILE, ["m24_0_uied_mobile.png"]),
    ],
)
def test_aim_legacy_segmentation(
    input_value: str, gui_type: int, expected_results: list[Any]
) -> None:
    """
    Test AIM legacy segmentation (desktop and mobile GUIs).

    Args:
        input_value: GUI image file name
        gui_type: GUI type
        expected_results: Expected results (list of image file names)
    """
    result: list[int | float | str] | None = Metric.execute_metric(
        load_input(input_value),
        gui_type=gui_type,
    )

    assert result is not None
    assert isinstance(result[0], str)
    assert (
        image_utils.idiff(result[0], load_expected_result(expected_results[0])) <= IDIFF_TOLERANCE
    )


def test_aim_legacy_segmentation_blank() -> None:
    """Test that a blank GUI gives the unchanged image."""
    gui_image: str = load_input("white.png")

    result: list[int | float | str] | None = Metric.execute_metric(gui_image)

    assert result is not None
    assert image_utils.idiff(result[0], gui_image) == 0.0
