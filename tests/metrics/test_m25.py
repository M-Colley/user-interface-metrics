#!/usr/bin/env python

"""
Tests for the 'UIED segmentation' metric (m25).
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
from tests.segmentation.utils import (
    load_segments,
    requires_ocr,
    segment_input,
    without_visualization,
    x86_64_reference,
)

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.m25.m25_uied_segmentation import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.slow
@requires_ocr
@pytest.mark.parametrize(
    ["input_value", "gui_type", "expected_results"],
    [
        ("interfacemetrics_aalto.png", GUI_TYPE_DESKTOP, ["m25_0_interfacemetrics_aalto.png"]),
        ("uied_mobile.png", GUI_TYPE_MOBILE, ["m25_0_uied_mobile.png"]),
    ],
)
@x86_64_reference
def test_uied_segmentation(input_value: str, gui_type: int, expected_results: list[Any]) -> None:
    """
    Test UIED segmentation (desktop and mobile GUIs).

    Args:
        input_value: GUI image file name
        gui_type: GUI type
        expected_results: Expected results (list of image file names)
    """
    gui_image: str = load_input(input_value)
    gui_segments: dict[str, Any] = segment_input(input_value, gui_type)

    result: list[int | float | str] | None = Metric.execute_metric(
        gui_image,
        gui_segments=gui_segments,
        gui_type=gui_type,
    )

    assert result is not None
    assert isinstance(result[0], str)
    assert (
        image_utils.idiff(result[0], load_expected_result(expected_results[0])) <= IDIFF_TOLERANCE
    )

    # Without the visualization, the metric draws the same boxes
    result_drawn = Metric.execute_metric(
        gui_image, gui_segments=without_visualization(gui_segments), gui_type=gui_type
    )
    assert result_drawn is not None
    assert image_utils.idiff(result_drawn[0], result[0]) == 0.0


@pytest.mark.parametrize(
    ["input_value", "fixture", "gui_type"],
    [
        ("aalto.fi_website.png", "aalto.fi_website.desktop.json", GUI_TYPE_DESKTOP),
        ("uied_mobile.png", "uied_mobile.mobile.json", GUI_TYPE_MOBILE),
    ],
)
def test_uied_segmentation_segments_fixture(input_value: str, fixture: str, gui_type: int) -> None:
    """
    Test UIED segmentation on stored segments without visualization (no OCR
    needed).

    Args:
        input_value: GUI image file name
        fixture: Segmentation fixture file name
        gui_type: GUI type
    """
    gui_image: str = load_input(input_value)

    result: list[int | float | str] | None = Metric.execute_metric(
        gui_image, gui_segments=load_segments(fixture), gui_type=gui_type
    )

    assert result is not None
    assert isinstance(result[0], str)
    drawn = image_utils.base64_to_data(result[0])
    original = image_utils.base64_to_data(gui_image)
    assert drawn.shape == original.shape
    assert (drawn != original).any()
