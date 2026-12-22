"""
Tests for the filters and the histogram of the visual clutter metrics (m7 and m8).
"""

import numpy as np
import pytest
from scipy import signal

from uim.common.image_visual_clutter_utils import RRoverlapconv, conv2, entropy

SIZES = [(1, 5), (5, 1), (1, 57), (13, 13), (4, 6), (1, 2), (1, 1)]


@pytest.fixture
def image() -> np.ndarray:
    return np.random.default_rng(0).normal(size=(30, 70))


@pytest.mark.parametrize("size", SIZES)
def test_conv2_returns_the_central_part_as_matlab(image: np.ndarray, size: tuple[int, int]) -> None:
    kernel = np.random.default_rng(1).normal(size=size)
    full = signal.convolve2d(image, kernel)
    top, left = size[0] // 2, size[1] // 2
    expected = full[top : top + image.shape[0], left : left + image.shape[1]]
    np.testing.assert_allclose(conv2(image, kernel, "same"), expected, rtol=0, atol=1e-12)
    np.testing.assert_allclose(conv2(image, kernel), full)


@pytest.mark.parametrize("size", SIZES)
def test_overlap_convolution_rescales_the_kernel_at_the_border(
    image: np.ndarray, size: tuple[int, int]
) -> None:
    kernel = np.random.default_rng(2).uniform(0.1, 1.0, size=size)
    weights = conv2(np.ones_like(image), kernel, "same")
    expected = kernel.sum() * conv2(image, kernel, "same") / weights
    np.testing.assert_allclose(RRoverlapconv(kernel, image), expected, rtol=1e-12)
    np.testing.assert_allclose(RRoverlapconv(kernel, np.full((9, 80), 3.0)), 3.0 * kernel.sum())


def test_entropy_counts_the_last_edge_as_its_own_bin() -> None:
    # Three bins of width 1 from 0 to 3, and a fourth bin for the two samples at the last edge
    x = np.array([0.0, 0.5, 1.0, 2.0, 2.5, 2.9, 3.0, 3.0])
    p = np.array([2, 1, 3, 2]) / 8
    assert entropy(x, nbins=4) == pytest.approx(-np.sum(p * np.log(p)))
    assert entropy(np.zeros(100)) == 0.0
    assert entropy(x, nbins=1) == 0


def test_entropy_equals_the_count_per_sample() -> None:
    x = np.random.default_rng(3).normal(size=5000).round(2)
    edges = np.histogram(x, bins=int(np.ceil(np.sqrt(x.size))) - 1)[1]
    counts = np.zeros(edges.size)
    for i in np.digitize(x, edges):
        counts[i - 1] += 1
    p = counts[counts > 0] / x.size
    assert entropy(x) == -np.sum(p * np.log(p))
