#!/usr/bin/env python

"""
Tests for the 'Mirror symmetry (contour pixel)' metric (m26).
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import numpy as np
import pytest
from PIL import Image
from scipy.spatial import cKDTree

from tests.common.utils import load_input

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_MOBILE
from uim.metrics.m26.m26_mirror_symmetry_contour_pixel import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__version__ = "2.0"


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def encode(img: np.ndarray) -> str:
    """Encode an RGB array as a Base64 PNG."""
    return image_utils.to_png_image_base64(Image.fromarray(img))


def white(height: int = 300, width: int = 400) -> np.ndarray:
    return np.full((height, width, 3), 255, dtype=np.uint8)


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "input_value",
    ["white.png", "black.png", "blue.png", "transparent.png", "white_50_transparent_50.png"],
)
def test_no_contours(input_value: str) -> None:
    """Images without contours have undefined symmetry."""
    assert Metric.execute_metric(load_input(input_value)) == [None, None, None]


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        # One vertical edge at the center: key pixels lie on one column, the
        # pixels within 4 px of them form a 9 px wide band -> chance = 9 / 1280
        ("white_50_black_50.png", [1280 / 9, 1.0, 1.0]),
        ("black_50_transparent_50.png", [1280 / 9, 1.0, 1.0]),  # transparent -> white
        # Three vertical edges at 320, 640, and 960 px -> chance = 27 / 1280
        ("4_high-contrast_shades_of_gray.png", [1280 / 27, 1.0, 1.0]),
    ],
)
def test_symmetric_edges(input_value: str, expected_results: list[Any]) -> None:
    """Vertical edges placed symmetrically about the center."""
    assert Metric.execute_metric(load_input(input_value)) == pytest.approx(expected_results)


def test_symmetric_edges_mobile() -> None:
    """The mobile Canny thresholds detect the same edge."""
    result = Metric.execute_metric(load_input("white_50_black_50.png"), gui_type=GUI_TYPE_MOBILE)
    assert result == pytest.approx([1280 / 9, 1.0, 1.0])


def test_asymmetric_square() -> None:
    """A square far from both axes has no mirrored counterpart."""
    img = white()
    img[20:60, 20:60] = 0
    assert Metric.execute_metric(encode(img)) == [0.0, 0.0, 0.0]


def test_left_right_symmetric_pair() -> None:
    """Two squares mirrored across the vertical axis, both in the top half."""
    img = white()
    img[30:70, 40:80] = 0
    img[30:70, 320:360] = 0  # columns 399 - x for x in 40..79
    normalized, left_right, top_bottom = Metric.execute_metric(encode(img))
    assert left_right == 1.0
    assert top_bottom == 0.0
    assert normalized > 1.0


def test_random_mirror_symmetric_image() -> None:
    """Any exactly left-right symmetric image is fully matched despite thinning and Canny ties."""
    rng = np.random.default_rng(1)
    img = white(240, 320)
    for _ in range(25):
        y, x = rng.integers(0, 220), rng.integers(0, 150)
        h, w = rng.integers(3, 30), rng.integers(3, 30)
        img[y : y + h, x : x + w] = rng.integers(0, 256, size=3)
    img[:, 160:] = img[:, :160][:, ::-1]
    assert Metric.execute_metric(encode(img))[1] == 1.0


def test_key_pixels_are_a_maximal_spaced_subset() -> None:
    """Key pixels are more than 3 px apart, and every contour pixel is within 3 px of one."""
    rng = np.random.default_rng(2)
    contours = rng.random((120, 160)) < 0.08
    keys = Metric.key_pixels(contours)
    assert not np.any(keys & ~contours)
    key_points = np.argwhere(keys)
    tree = cKDTree(key_points)
    assert not tree.query_pairs(r=3, p=np.inf)
    distance, _ = tree.query(np.argwhere(contours), p=np.inf)
    assert distance.max() <= 3


def test_regression_aalto() -> None:
    """Values for a real screenshot (pull request #75 reported 0.45583, see module docstring)."""
    result = Metric.execute_metric(load_input("aalto.fi_website.png"))
    assert result == pytest.approx([1.449120, 0.426465, 0.333732], abs=1e-6)
