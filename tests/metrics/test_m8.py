#!/usr/bin/env python

"""
Tests for the 'Feature congestion' metric (m8).
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import pathlib
from typing import Any

# Third-party modules
import numpy as np
import pytest

from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR, IDIFF_TOLERANCE
from tests.common.utils import load_expected_result

# First-party modules
from uim.common import image_utils

# pyrtools is a required dependency without wheels for some platforms
pytest.importorskip("pyrtools")

from uim.metrics.m8.m8_feature_congestion import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine"
__date__ = "2021-12-11"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("aalto.fi_website.png", [3.826554]),  # AIM 2: 3.826612
        ("myhelsinki.fi_website.png", [4.667863]),  # AIM 2: 4.667929
        ("wikipedia.org_website.png", [6.741627]),  # AIM 2: 6.741694
        ("black.png", [1.248283]),
        ("white_50_transparent_50.png", [1.248283]),
        ("red.png", [1.248283]),
        ("green.png", [1.248283]),
        ("blue.png", [1.248283]),
        ("transparent.png", [1.248283]),
        ("white.png", [1.248283]),
        (
            "map.png",
            [
                3.282046,  # AIM 2: 3.282042
                load_expected_result("m8_1_map.png"),
            ],
        ),
    ],
)
def test_feature_congestion_desktop(input_value: str, expected_results: list[Any]) -> None:
    """
    Test feature congestion (desktop GUIs).

    Args:
        input_value: GUI image file name
        expected_results: Expected results (list of measures)
    """
    # Build GUI image file path
    gui_image_filepath: pathlib.Path = pathlib.Path(DATA_TESTS_INPUT_VALUES_DIR) / input_value

    # Read GUI image (PNG)
    gui_image_png_base64: str = image_utils.read_image(gui_image_filepath)

    # Execute metric
    result: list[int | float | str] | None = Metric.execute_metric(gui_image_png_base64)

    # Test result
    assert result is not None
    assert isinstance(result[0], float)
    assert result[0] == pytest.approx(expected_results[0], rel=1e-6, abs=1e-12)
    if len(expected_results) == 2:
        assert isinstance(result[1], str)
        assert image_utils.idiff(result[1], expected_results[1]) <= IDIFF_TOLERANCE


def test_collapse_takes_the_maximum_over_scales() -> None:
    """Test that finer levels keep their values where they are larger."""
    fine = np.zeros((9, 12))
    fine[0, 0] = 5.0
    # Upsampling doubles both axes with a kernel of sum 1, which divides the values by 4
    collapsed = Metric._collapse([fine, np.full((5, 6), 4.0)])
    assert collapsed.shape == fine.shape
    assert collapsed[0, 0] == 5.0
    np.testing.assert_allclose(collapsed[2:-2, 2:-2], 1.0)
    assert fine[4, 4] == 0.0  # the input is unchanged
