#!/usr/bin/env python

"""
Tests for the 'Quadtree decomposition' metric (m27).
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import base64
from io import BytesIO

# Third-party modules
import numpy as np
import pytest
from PIL import Image

from tests.common.utils import load_input

# First-party modules
from uim.common import image_utils
from uim.metrics.m27.m27_quadtree_decomposition import Metric
from uim.metrics.m28 import ngo_measures as ngo

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__version__ = "2.0"

RED = (255, 0, 0)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def decode(image_base64: str) -> np.ndarray:
    """Decode a Base64 PNG into an RGB array."""
    return np.asarray(Image.open(BytesIO(base64.b64decode(image_base64))).convert("RGB"))


def checker_in_upper_left() -> np.ndarray:
    """1280 x 800 white image with a 1-px red/white checkerboard in [0, 320) x [0, 200)."""
    img = np.full((800, 1280, 3), 255, dtype=np.uint8)
    yy, xx = np.mgrid[0:200, 0:320]
    img[:200, :320][(yy + xx) % 2 == 0] = RED
    return img


def expected_checker_leaves() -> list[tuple[int, int, int, int]]:
    """
    Leaves of checker_in_upper_left().

    Depths 0 and 1 are always split (16 blocks of 320 x 200). Red and white
    in equal shares give C = (17.67 + 88.72) / 2 = 53.2 < 55 in every
    sub-block of the checkerboard, which is split down to 20 x 12 and
    20 x 13 px (half height 6 <= 8). White blocks give C = 64.3 and stay.
    """
    leaves = [(x, y, 320, 200) for x in range(0, 1280, 320) for y in range(0, 800, 200)]
    leaves.remove((0, 0, 320, 200))
    for x in range(0, 320, 20):
        for y in range(0, 200, 25):
            leaves += [(x, y, 20, 12), (x, y + 12, 20, 13)]
    return leaves


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize("input_value", ["blue.png", "white.png", "transparent.png"])
def test_uniform_image(input_value: str) -> None:
    """A uniform image yields the forced 4 x 4 grid, which is perfectly balanced and symmetric."""
    result = Metric.execute_metric(load_input(input_value))
    assert result[:4] == pytest.approx([1.0, 1.0, 1.0, 16])
    assert isinstance(result[3], int)


def test_visualization_of_uniform_image() -> None:
    """Leaf borders are red 1-px lines on the 4 x 4 grid of 320 x 200 px; the rest is unchanged."""
    result = Metric.execute_metric(load_input("blue.png"))
    yy, xx = np.mgrid[0:800, 0:1280]
    border = np.isin(xx % 320, [0, 319]) | np.isin(yy % 200, [0, 199])
    expected = np.where(border[..., None], np.array(RED, np.uint8), np.array([0, 0, 255], np.uint8))
    np.testing.assert_array_equal(decode(result[4]), expected)
    # The gray decomposition does not split a uniform image: one leaf, the image border
    frame = (xx == 0) | (xx == 1279) | (yy == 0) | (yy == 799)
    expected = np.where(frame[..., None], np.array(RED, np.uint8), np.array([0, 0, 255], np.uint8))
    np.testing.assert_array_equal(decode(result[5]), expected)


def test_checkerboard_in_upper_left_quadrant() -> None:
    """Detail in the upper-left block attracts leaves; balance and equilibrium follow analytically."""
    img = checker_in_upper_left()
    leaves = expected_checker_leaves()
    assert sorted(Metric.color_quadtree(img)) == sorted(leaves)

    result = Metric.execute_metric(image_utils.to_png_image_base64(Image.fromarray(img)))
    assert result[3] == len(leaves) == 271

    x, y, w, h = np.array(leaves, dtype=float).T
    cx, cy = x + w / 2, y + h / 2
    # Balance with unit weights: w_L = sum(640 - cx) over left leaves, etc.
    w_left, w_right = np.sum(640 - cx[cx < 640]), np.sum(cx[cx > 640] - 640)
    w_top, w_bottom = np.sum(400 - cy[cy < 400]), np.sum(cy[cy > 400] - 400)
    bm = 1 - ((w_left - w_right) / w_left + (w_top - w_bottom) / w_top) / 2
    # Equilibrium with unit weights: offset of the mean leaf center
    em = 1 - (abs(2 * (cx.mean() - 640) / 1280) + abs(2 * (cy.mean() - 400) / 800)) / 2
    assert result[0] == pytest.approx(bm)
    assert result[0] == pytest.approx(0.020478, abs=1e-6)
    assert result[2] == pytest.approx(em)
    assert result[2] == pytest.approx(0.293985, abs=1e-6)
    assert result[1] == pytest.approx(ngo.symmetry(cx, cy, w, h, 640, 400))
    assert result[1] < 1.0


def test_stateless() -> None:
    """Leaves do not accumulate across calls."""
    gui_image = load_input("blue.png")
    first = Metric.execute_metric(gui_image)
    Metric.execute_metric(image_utils.to_png_image_base64(Image.fromarray(checker_in_upper_left())))
    assert Metric.execute_metric(gui_image)[:4] == first[:4]


@pytest.mark.parametrize(
    ["input_value", "n_leaves"],
    [
        # Leaf counts of the original implementation (aalto-ui/aim pull request #77)
        ("aalto.fi_website.png", 2497),
        ("wikipedia.org_website.png", 607),
    ],
)
def test_leaf_count_matches_pull_request(input_value: str, n_leaves: int) -> None:
    """The decomposition reproduces the pull request; the measures are in [0, 1]."""
    result = Metric.execute_metric(load_input(input_value))
    assert result[3] == n_leaves
    assert all(0.0 <= r <= 1.0 for r in result[:3])
