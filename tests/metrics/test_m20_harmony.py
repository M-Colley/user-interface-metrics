#!/usr/bin/env python

"""
Unit tests for the hue harmonization functions of the 'Color harmony' metric
(m20).
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Third-party modules
import cv2
import numpy as np
import pytest

# First-party modules
from uim.metrics.m20 import harmony

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-11"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


def test_arc_distance_wraps() -> None:
    """Test that the arc distance wraps around 360 degrees."""
    assert harmony.arc_distance(350, 10) == 20
    assert harmony.arc_distance(10, 350) == 20
    assert harmony.arc_distance(0, 180) == 180
    assert harmony.arc_distance(90, 90) == 0


def test_template_distance_inside_border_outside() -> None:
    """Test D: 0 inside and on the border, linear growth outside."""
    sectors = harmony.TEMPLATES["i"]  # width 18, border at +-9 degrees
    assert harmony.template_distance(0.0, sectors, 0.0) == 0.0
    assert harmony.template_distance(5.0, sectors, 0.0) == 0.0
    assert harmony.template_distance(9.0, sectors, 0.0) == 0.0
    assert harmony.template_distance(19.0, sectors, 0.0) == pytest.approx(10.0)
    assert harmony.template_distance(29.0, sectors, 0.0) == pytest.approx(20.0)
    # Wrap-around: hue 355 is 5 degrees from 0, inside
    assert harmony.template_distance(355.0, sectors, 0.0) == 0.0
    # Rotation by alpha
    assert harmony.template_distance(100.0, sectors, 90.0) == 1.0


def test_harmony_matrix_shape() -> None:
    """Test the shape of the F matrix."""
    s = np.ones(harmony.N_HUES)
    assert harmony.harmony_matrix(s).shape == (8, 360)


def test_harmony_hand_computed() -> None:
    """Test F for a hand-built histogram."""
    s = np.zeros(harmony.N_HUES)
    s[0] = 1.0  # hue 0 degrees, weight 1
    s[90] = 2.0  # hue 180 degrees, weight 2
    f = harmony.harmony_matrix(s)
    # Template i, alpha 90: both hues are 90 degrees from the center, border
    # at 9 degrees, so D = 81 degrees for each: F = 3 * 81 degrees in radians
    assert f[0, 90] == pytest.approx(3 * 81 * np.pi / 180)
    # Template I, alpha 0 contains both hues
    assert f[4, 0] == 0.0


def test_select_template_first_tie() -> None:
    """Test that the selection picks the first tied pair."""
    s = np.zeros(harmony.N_HUES)
    s[0] = 1.0
    s[90] = 1.0  # hue 180 degrees
    f_i = harmony.harmony_matrix(s)[:1]
    # Under template i, every alpha in 9..171 gives F = 162 degrees (rad)
    assert f_i[0, 90] == pytest.approx(f_i[0, 9])
    assert f_i[0, 90] == pytest.approx(162 * np.pi / 180)
    name, alpha, distance = harmony.select_template(f_i)
    assert (name, alpha) == ("i", 9)
    assert distance == f_i[0, 9]
    # Over all templates, I fits both hues exactly
    name, alpha, distance = harmony.select_template(harmony.harmony_matrix(s))
    assert (name, alpha, distance) == ("I", 0, 0.0)


def test_single_hue_image_unchanged() -> None:
    """Test that a single-hue image has distance 0 and stays unchanged."""
    # Both colors have hue code 0. The 8-bit HSV round trip of OpenCV changes
    # them by one level, so the test also covers that unshifted pixels keep
    # their RGB values.
    rgb = np.zeros((20, 30, 3), dtype=np.uint8)
    rgb[...] = (201, 31, 30)
    rgb[:5] = (90, 20, 19)
    distance, harmonized, *_ = harmony.harmonize(rgb)
    assert distance == 0.0
    assert np.array_equal(harmonized, rgb)


def test_hue_shift_within_template() -> None:
    """Test that shifted hues are within 2 degrees of the template."""
    for name, sectors in harmony.TEMPLATES.items():
        for alpha in (0, 37, 211):
            table = harmony.hue_shift_table(sectors, alpha)
            codes = np.arange(harmony.N_HUES)
            before = harmony.template_distance(2.0 * codes, sectors, alpha)
            after = harmony.template_distance(2.0 * table.astype(float), sectors, alpha)
            assert np.all(after <= 2.0), name
            inside = before == 0.0
            assert np.array_equal(table[inside], codes[inside]), name


def test_harmonize_image_hues_within_template() -> None:
    """Test the full pipeline on an image with all hues."""
    hsv = np.zeros((4, harmony.N_HUES, 3), dtype=np.uint8)
    hsv[..., 0] = np.arange(harmony.N_HUES)
    hsv[..., 1] = 200
    hsv[..., 2] = 220
    rgb = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    _, harmonized, _, _, name, alpha = harmony.harmonize(rgb)
    new_hue = cv2.cvtColor(harmonized, cv2.COLOR_RGB2HSV)[..., 0].astype(float)
    # Allow a small margin for the HSV round trip of the 8-bit image
    d = harmony.template_distance(2.0 * new_hue, harmony.TEMPLATES[name], alpha)
    assert np.all(d <= 6.0)


def test_hue_plot_size() -> None:
    """Test the plot size, also for an all-zero histogram."""
    s = np.zeros(harmony.N_HUES)
    plot = harmony.hue_plot(s, s, harmony.TEMPLATES["V"], 10)
    assert plot.shape == (800, 1280, 3)
    assert plot.dtype == np.uint8
