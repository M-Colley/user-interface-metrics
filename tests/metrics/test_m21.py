#!/usr/bin/env python

"""
Tests for the 'Grid quality' metric (m21).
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
from uim.metrics.m21.m21_grid_quality import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def check_results(result: list[Any] | None, expected_results: list[Any]) -> None:
    """Compare counts exactly and coverages (indices 6 and 7) with a tolerance."""
    assert result is not None
    assert len(result) == len(expected_results)
    assert all(type(value) is int for i, value in enumerate(result) if i not in (6, 7))
    assert all(type(value) is float for i, value in enumerate(result) if i in (6, 7))
    assert result == pytest.approx(expected_results, abs=1e-4)


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.slow
@requires_ocr
@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("seg1.png", [12, 8, 26, 18, 5, 4, 0.2555, 0.2555, 5, 4]),
        ("seg2.png", [2, 2, 8, 8, 2, 2, 0.0, 0.0, 2, 2]),
        ("seg3.png", [4, 2, 16, 8, 3, 2, 0.0211, 0.0, 3, 2]),
        ("seg4.png", [2, 2, 6, 6, 1, 1, 0.5608, 0.5608, 1, 1]),
        # AIM 2 (PaddleOCR): [27, 21, 80, 62, 22, 17, 0.2086, 0.2086, 11, 9]
        (
            "interfacemetrics_aalto.png",
            [25, 19, 71, 54, 21, 15, 0.2072, 0.2072, 12, 11],
        ),
        ("black.png", [0, 0, 0, 0, 0, 0, 0.0, 0.0, 0, 0]),
    ],
)
@x86_64_reference
def test_grid_quality_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test Grid quality (desktop GUIs).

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

    check_results(result, expected_results)


@pytest.mark.parametrize(
    ["fixture", "expected_results"],
    [
        (
            "aalto.fi_website.desktop.json",
            [19, 16, 53, 43, 15, 12, 0.1336, 0.1336, 11, 8],
        ),
    ],
)
def test_grid_quality_segments_fixture(fixture: str, expected_results: list[Any]) -> None:
    """
    Test Grid quality on stored segments (no OCR needed).

    Args:
        fixture: Segmentation fixture file name
        expected_results: Expected results (list of measures)
    """
    result: list[int | float | str] | None = Metric.execute_metric(
        "",
        gui_segments=load_segments(fixture),
        gui_type=GUI_TYPE_DESKTOP,
    )

    check_results(result, expected_results)


def test_grid_quality_same_size_tolerance() -> None:
    """
    Blocks whose widths and heights differ by at most 4 px have the same
    size; sizes are grouped transitively.
    """

    def block(i: int, column: int, width: int, height: int) -> dict[str, Any]:
        return {
            "id": i,
            "width": width,
            "height": height,
            "position": {
                "column_min": column,
                "row_min": 0,
                "column_max": column + width,
                "row_max": height,
            },
        }

    segments = [
        block(0, 0, 10, 10),
        block(1, 20, 14, 10),  # same size as 0
        block(2, 40, 18, 10),  # same size as 1, so grouped with 0
        block(3, 60, 30, 10),  # unique size
    ]
    result = Metric.execute_metric(
        "", gui_segments={"segments": segments, "img_shape": (10, 100, 3)}
    )

    # 2 row and 7 column alignment points (58 and 60 lie within 2 px); the
    # 3 blocks of one size group cover (10 + 14 + 18) x 10 px of 100 x 10 px
    check_results(result, [4, 4, 9, 9, 2, 2, 0.42, 0.42, 1, 1])


def test_grid_quality_mobile() -> None:
    """Test that Grid quality rejects mobile GUIs."""
    gui_segments = load_segments("uied_mobile.mobile.json")

    with pytest.raises(ValueError):
        Metric.execute_metric("", gui_segments=gui_segments, gui_type=GUI_TYPE_MOBILE)


def test_grid_quality_requires_segments() -> None:
    """Test that Grid quality needs segments."""
    with pytest.raises(ValueError):
        Metric.execute_metric("", gui_segments=None)
