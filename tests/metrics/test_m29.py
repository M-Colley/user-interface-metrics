#!/usr/bin/env python

"""
Tests for the 'Fractal dimension' metric (m29).
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import math

# Third-party modules
import numpy as np
import pytest
from PIL import Image

from tests.common.utils import load_input

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_MOBILE
from uim.metrics.m29.m29_fractal_dimension import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def slope(counts: list[int]) -> float:
    """Least-squares slope of log2 N against log2(1 / s) for s = 2^1, 2^2, ..."""
    exponents = np.arange(1, len(counts) + 1)
    return float(np.polyfit(-exponents, np.log2(counts), 1)[0])


# ----------------------------------------------------------------------------
# Tests: box counting on binary masks with known dimension
# ----------------------------------------------------------------------------


def test_filled_square() -> None:
    """A filled 256 x 256 square: N(s) = (256 / s)^2 -> D = 2."""
    mask = np.zeros((512, 512), dtype=bool)
    mask[:256, :256] = True
    assert Metric.box_counts(mask, 7).tolist() == [(256 // 2**j) ** 2 for j in range(1, 8)]
    assert Metric.box_counting_dimension(mask, 7) == pytest.approx(2.0)


def test_straight_line() -> None:
    """A horizontal line of 512 px: N(s) = 512 / s -> D = 1."""
    mask = np.zeros((512, 512), dtype=bool)
    mask[100, :] = True
    assert Metric.box_counting_dimension(mask, 7) == pytest.approx(1.0)


def test_sierpinski_gasket() -> None:
    """Pascal's triangle mod 2 on 2^9 px: N(2^j) = 3^(9 - j) -> D = log2(3)."""
    i, j = np.mgrid[0:512, 0:512]
    mask = (i & j) == 0
    assert Metric.box_counts(mask, 7).tolist() == [3 ** (9 - e) for e in range(1, 8)]
    assert Metric.box_counting_dimension(mask, 7) == pytest.approx(math.log2(3))


def test_single_point() -> None:
    """A single pixel occupies one box at every scale -> D = 0."""
    mask = np.zeros((512, 512), dtype=bool)
    mask[5, 7] = True
    assert Metric.box_counting_dimension(mask, 7) == pytest.approx(0.0)


def test_undefined_cases() -> None:
    """Empty masks and fewer than two scales have no dimension."""
    assert Metric.box_counting_dimension(np.zeros((512, 512), dtype=bool), 7) is None
    assert Metric.box_counting_dimension(np.ones((8, 8), dtype=bool), 1) is None


@pytest.mark.parametrize(
    ["shape", "expected"], [((800, 1280), 7), ((844, 390), 6), ((15, 15), 1), ((3, 3), 0)]
)
def test_max_exponent(shape: tuple[int, int], expected: int) -> None:
    """At least four boxes cover the shorter side at the largest scale."""
    assert Metric.max_exponent(*shape) == expected


# ----------------------------------------------------------------------------
# Tests: metric on images
# ----------------------------------------------------------------------------


@pytest.mark.parametrize("input_value", ["white.png", "black.png", "blue.png", "transparent.png"])
def test_no_contours(input_value: str) -> None:
    """Images without contours have no dimension."""
    assert Metric.execute_metric(load_input(input_value)) == [None]


@pytest.mark.parametrize(
    "input_value",
    [
        "white_50_black_50.png",  # one vertical edge of 800 px
        "black_50_transparent_50.png",  # transparent -> white: same edge
        "4_high-contrast_shades_of_gray.png",  # three edges in different boxes: N(s) x 3
    ],
)
def test_vertical_edges(input_value: str) -> None:
    """Vertical edges of 800 px occupy ceil(800 / s) boxes per edge at s = 2, ..., 128."""
    expected = slope([math.ceil(800 / 2**j) for j in range(1, 8)])
    assert expected == pytest.approx(0.978441, abs=1e-6)
    assert Metric.execute_metric(load_input(input_value)) == pytest.approx([expected])


def test_vertical_edge_mobile() -> None:
    """The mobile Canny thresholds detect the same edge."""
    result = Metric.execute_metric(load_input("white_50_black_50.png"), gui_type=GUI_TYPE_MOBILE)
    assert result == pytest.approx([slope([math.ceil(800 / 2**j) for j in range(1, 8)])])


def test_noise_is_between_line_and_plane() -> None:
    """Blurred random blobs produce a contour network with 1 < D < 2."""
    rng = np.random.default_rng(3)
    img = rng.integers(0, 256, size=(100, 160), dtype=np.uint8)
    img = np.asarray(Image.fromarray(img).resize((640, 400), Image.Resampling.NEAREST))
    result = Metric.execute_metric(image_utils.to_png_image_base64(Image.fromarray(img)))
    assert 1.0 < result[0] < 2.0


def test_regression_aalto() -> None:
    """Value for a real screenshot."""
    assert Metric.execute_metric(load_input("aalto.fi_website.png")) == pytest.approx(
        [1.372956], abs=1e-6
    )
