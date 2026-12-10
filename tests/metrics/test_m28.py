#!/usr/bin/env python

"""
Tests for the 'Layout aesthetics (Ngo et al.)' metric (m28).

Expected values are derived by hand from the equations of Ngo et al. (AMCS
2000 and 2001) for synthetic layouts. Result order: balance, equilibrium, symmetry,
sequence, cohesion, unity, proportion, simplicity, density, regularity,
economy, homogeneity, rhythm, order and complexity.
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import json
import math
from typing import Any

# Third-party modules
import numpy as np
import pytest
from PIL import Image

from tests.common.constants import DATA_DIR

# First-party modules
from uim.common import image_utils
from uim.metrics.m28 import ngo_measures as ngo
from uim.metrics.m28.m28_layout_aesthetics import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def element(
    element_id: int, x0: int, y0: int, x1: int, y1: int, parent: int | None = None
) -> dict[str, Any]:
    """Segment dictionary in the format of uim.segmentation."""
    seg: dict[str, Any] = {
        "id": element_id,
        "class": "Block",
        "subclass": None,
        "height": y1 - y0,
        "width": x1 - x0,
        "position": {"column_min": x0, "row_min": y0, "column_max": x1, "row_max": y1},
    }
    if parent is not None:
        seg["parent"] = parent
    return seg


def run(width: int, height: int, segments: list[dict[str, Any]]) -> list[Any]:
    """Execute the metric on a white image with the given segments."""
    gui_image = image_utils.to_png_image_base64(Image.new("RGB", (width, height), "white"))
    gui_segments = {"segments": segments, "img_shape": [height, width, 3], "img_b64": gui_image}
    return Metric.execute_metric(gui_image, gui_segments=gui_segments)


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


def test_single_centered_square() -> None:
    """A 50 x 50 square centered in a 100 x 100 frame is ideal except for density (25 % covered)."""
    # RM: 0.5 (was 1.0): Eq. 24 of Ngo et al. (2000) gives RM_alignment = 0 for one object
    expected = [1.0] * 8 + [0.5, 0.5] + [1.0] * 3
    expected.append(sum(expected) / 13)
    assert run(100, 100, [element(0, 25, 25, 75, 75)]) == pytest.approx(expected)


def test_children_are_ignored() -> None:
    """Children of a top-level element do not change the result."""
    segments = [
        element(0, 25, 25, 75, 75),
        element(1, 30, 30, 40, 70, parent=0),
        element(2, 50, 30, 70, 35, parent=0),
    ]
    assert run(100, 100, segments) == pytest.approx(run(100, 100, segments[:1]))


def test_object_in_upper_left_quadrant() -> None:
    """One object filling the upper-left quadrant of a 200 x 100 frame."""
    # BM: w_L = 5000 * 50, w_R = 0, w_T = 5000 * 25, w_B = 0 -> 1 - (1 + 1) / 2 = 0
    # EM: EM_x = 2 * (50 - 100) / 200 = -0.5, EM_y = 2 * (25 - 50) / 100 = -0.5 -> 0.5
    # SYM: normalized quadrant values (1, 0, 0, 0) -> each component 0.5 -> 0.5
    # SQM: UL has the largest weight, ties in reading order -> 1
    # CM, UM, PM (ratio 1/2), SMM, ECM: 1; DM: 1 - 2 |0.5 - 0.25| = 0.5
    # RM: 0.5 (was 1.0): RM_alignment = 0 for one object (Eq. 24 of Ngo et al. 2000)
    # HM: floor(1/4)! ^ 4 / 1! = 1 (was Gamma(1.25)^4 = 0.9; see p. 421 of Ngo et al. 2000)
    # RHM: 1 - 0.5 = 0.5
    expected = [0.0, 0.5, 0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 0.5, 0.5, 1.0, 1.0, 0.5]
    expected.append(sum(expected) / 13)
    assert run(200, 100, [element(0, 0, 0, 100, 50)]) == pytest.approx(expected)


def test_full_width_header_is_split_at_vertical_axis() -> None:
    """A 200 x 20 header at the top of a 200 x 100 frame is split into two mirrored parts."""
    result = run(200, 100, [element(0, 0, 0, 200, 20)])
    # BM: left and right equal, all weight on top -> 1 - (0 + 1) / 2
    assert result[0] == pytest.approx(0.5)
    # EM: EM_x = 0, EM_y = 2 * (10 - 50) / 100 = -0.8 -> 1 - 0.8 / 2
    assert result[1] == pytest.approx(0.6)
    # SYM: vertical component 0, horizontal and radial components 1 -> 1 - 2 / 3
    assert result[2] == pytest.approx(1.0 / 3.0)
    # HM: the object is assigned whole to the quadrant of its center (UR): counts (0, 1, 0, 0)
    # -> 1 (was Gamma(1.25)^4 / Gamma(1.5)^2 = 0.86 with area shares (0.5, 0.5, 0, 0))
    assert result[11] == pytest.approx(1.0)
    # PM: object ratio 0.1 -> 1 - 0.4 / 0.5 = 0.2; layout is the object -> (0.2 + 0.2) / 2
    assert result[6] == pytest.approx(0.2)
    # CM: layout ratio 0.1 against frame ratio 0.5 -> 0.2; object equals layout -> 1
    assert result[4] == pytest.approx((0.2 + 1.0) / 2.0)


def test_regular_grid_of_four_squares() -> None:
    """Four 30 x 30 squares at x, y in {10, 60} in a 100 x 100 frame."""
    segments = [
        element(i, x, y, x + 30, y + 30)
        for i, (x, y) in enumerate([(10, 10), (60, 10), (10, 60), (60, 60)])
    ]
    # UM: form 1, space 1 - (6400 - 3600) / (10000 - 3600) = 0.5625 -> 0.78125
    # SMM: 3 / (2 + 2 + 4); DM: 1 - 2 |0.5 - 0.36| = 0.72
    # RM: alignment 1 - 4 / 8 = 0.5, one spacing (50 px) -> spacing 1 -> 0.75
    expected = [1.0, 1.0, 1.0, 1.0, 1.0, 0.78125, 1.0, 0.375, 0.72, 0.75, 1.0, 1.0, 1.0]
    expected.append(sum(expected) / 13)
    assert run(100, 100, segments) == pytest.approx(expected)


def test_alignment_tolerance() -> None:
    """Starting points and sizes within 2 px count once."""
    segments = [element(0, 10, 10, 40, 40), element(1, 12, 60, 43, 91)]
    result = run(100, 100, segments)
    # One column (10, 12), two rows (10, 60), one size class -> SMM = 3 / (1 + 2 + 2)
    assert result[7] == pytest.approx(0.6)
    assert result[10] == pytest.approx(1.0)


def test_golden_rectangle_proportion() -> None:
    """An object with the golden ratio scores 1 on object proportion."""
    phi = (1 + math.sqrt(5)) / 2
    assert ngo.proportion(np.array([phi]), np.array([1.0]), phi, 1.0) == pytest.approx(1.0)


def test_sequence_reversed_order() -> None:
    """Areas that reverse the reading order give the minimum sequence 0."""
    # w = q * A = (4 * 1, 3 * 10, 2 * 100, 1 * 1000) -> ranks (1, 2, 3, 4)
    assert ngo.sequence(np.array([1.0, 10.0, 100.0, 1000.0]), np.arange(4)) == pytest.approx(0.0)


def test_homogeneity_even_distribution() -> None:
    """Equal object counts in all quadrants give homogeneity 1."""
    assert ngo.homogeneity(np.array([3.0, 3.0, 3.0, 3.0])) == pytest.approx(1.0)
    # n = 4 in one quadrant: W = 1, W_max = 4! / 1 = 24
    assert ngo.homogeneity(np.array([4.0, 0.0, 0.0, 0.0])) == pytest.approx(1.0 / 24.0)


def test_homogeneity_rounds_down() -> None:
    """Integer counts and floor(n/4), as on p. 421 of Ngo et al. (2000)."""
    # n = 5: floor(5/4)! ^ 4 / (2! 1! 1! 1!) = 1 / 2 (the gamma function gave 0.82)
    assert ngo.homogeneity(np.array([2, 1, 1, 1])) == pytest.approx(0.5)
    # n = 3: floor(3/4) = 0 -> 1 / (1! 1! 1! 0!) = 1
    assert ngo.homogeneity(np.array([1, 1, 1, 0])) == pytest.approx(1.0)


def test_regularity_single_object_and_spacing_bound() -> None:
    """RM = 0.5 for n = 1; RM_spacing is bounded to [0, 1]."""
    assert ngo.regularity(1, 1, 0, 1) == pytest.approx(0.5)
    # n = 3, aligned in one column, no spacing: RM_spacing = 1 (not above 1), RM_alignment = 1 - 4/6
    assert ngo.regularity(1, 3, 0, 3) == pytest.approx((1 - 4 / 6 + 1.0) / 2.0)


def test_no_objects() -> None:
    """Without top-level objects with an area, all results are undefined."""
    assert run(100, 100, []) == [None] * 14
    assert run(100, 100, [element(0, 120, 10, 150, 40), element(1, 5, 5, 5, 40)]) == [None] * 14


def test_values_in_unit_interval() -> None:
    """Random overlapping layouts keep every measure in [0, 1]."""
    rng = np.random.default_rng(0)
    for _ in range(20):
        xy = rng.integers(0, 380, size=(12, 2))
        wh = rng.integers(1, 200, size=(12, 2))
        segments = [
            element(i, x, y, x + w, y + h)
            for i, ((x, y), (w, h)) in enumerate(zip(xy, wh, strict=True))
        ]
        result = np.array(run(400, 300, segments))
        assert np.all((result >= 0.0) & (result <= 1.0 + 1e-12))


def test_missing_segments() -> None:
    """The metric requires a segmentation."""
    gui_image = image_utils.to_png_image_base64(Image.new("RGB", (10, 10), "white"))
    with pytest.raises(ValueError):
        Metric.execute_metric(gui_image)


@pytest.mark.parametrize("fixture", sorted((DATA_DIR / "segments").glob("*.json")) or [None])
def test_segmentation_fixture(fixture) -> None:
    """Segmentation fixtures (if present) yield 14 values in [0, 1]."""
    if fixture is None:
        pytest.skip("no segmentation fixture in tests/data/segments")
    gui_segments = json.loads(fixture.read_text(encoding="utf-8"))
    height, width = gui_segments["img_shape"][:2]
    gui_image = image_utils.to_png_image_base64(Image.new("RGB", (width, height), "white"))
    result = Metric.execute_metric(gui_image, gui_segments=gui_segments)
    assert len(result) == 14
    if result[0] is not None:
        assert all(0.0 <= r <= 1.0 + 1e-12 for r in result)
