#!/usr/bin/env python

"""
Tests for the 'White space' metric (m22).
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import pytest

from tests.segmentation.utils import (
    load_segments,
    requires_ocr,
    segment_input,
    x86_64_reference,
)

# First-party modules
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.m22.m22_white_space import Metric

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
    ["input_value", "expected_results"],
    [
        # AIM 2 (PaddleOCR): 0.2663, 0.884, 0.3033, 1.0
        ("aalto.fi_website.png", [0.2649]),
        ("myhelsinki.fi_website.png", [0.8728]),
        ("wikipedia.org_website.png", [0.2761]),  # rapidocr 3.9.2: 0.2485
        ("black.png", [1.0]),
    ],
)
@x86_64_reference
def test_white_space_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test White space (desktop GUIs).

    Args:
        input_value: GUI image file name
        expected_results: Expected results (list of measures)
    """
    gui_segments: dict[str, Any] = segment_input(input_value, GUI_TYPE_DESKTOP)

    result: list[int | float | str] | None = Metric.execute_metric(
        "",
        gui_segments=gui_segments,
        gui_type=GUI_TYPE_DESKTOP,
    )

    assert result is not None
    assert isinstance(result[0], float)
    assert result == pytest.approx(expected_results, abs=1e-4)


@pytest.mark.parametrize(
    ["gui_segments", "expected_results"],
    [
        (load_segments("aalto.fi_website.desktop.json"), [0.2649]),
        ({"segments": [], "img_shape": [20, 10, 3]}, [1.0]),
        (
            {
                "segments": [
                    # Left half, and an overlapping box
                    {"position": {"column_min": 0, "row_min": 0, "column_max": 5, "row_max": 20}},
                    {"position": {"column_min": 0, "row_min": 5, "column_max": 5, "row_max": 10}},
                ],
                "img_shape": [20, 10, 3],
            },
            [0.5],
        ),
        (
            {
                # Negative coordinates are clipped to the image
                "segments": [
                    {"position": {"column_min": -3, "row_min": -2, "column_max": 5, "row_max": 10}}
                ],
                "img_shape": [20, 10, 3],
            },
            [0.75],
        ),
    ],
)
def test_white_space_segments(gui_segments: dict[str, Any], expected_results: list[Any]) -> None:
    """
    Test White space on stored and synthetic segments (no OCR needed).

    Args:
        gui_segments: GUI segments
        expected_results: Expected results (list of measures)
    """
    result: list[int | float | str] | None = Metric.execute_metric(
        "", gui_segments=gui_segments, gui_type=GUI_TYPE_DESKTOP
    )

    assert result is not None
    assert result == pytest.approx(expected_results, abs=1e-4)


def test_white_space_mobile() -> None:
    """Test that White space rejects mobile GUIs."""
    with pytest.raises(ValueError):
        Metric.execute_metric(
            "", gui_segments=load_segments("uied_mobile.mobile.json"), gui_type=GUI_TYPE_MOBILE
        )
