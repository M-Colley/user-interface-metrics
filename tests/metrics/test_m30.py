"""
Tests for the MD-EAM metric (m30).
"""

import numpy as np
import pytest

from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR, IDIFF_TOLERANCE
from tests.common.utils import load_expected_result
from uim.common import image_utils
from uim.metrics.m30.m30_mdeam import Metric, letterbox, overlay_image


def test_geometry_wide():
    box = letterbox(1280, 800)
    assert not box.tall
    assert (box.placed_columns, box.placed_rows) == (320, 200)
    assert (box.top, box.left) == (20, 0)
    assert (box.output_rows, box.output_columns) == (960, 1280)
    assert box.crop_start == 80


def test_geometry_tall():
    box = letterbox(390, 844)
    assert box.tall
    assert (box.placed_columns, box.placed_rows) == (110, 240)
    assert (box.top, box.left) == (0, 105)
    assert (box.output_rows, box.output_columns) == (844, 1125)
    assert box.crop_start == 367


def test_geometry_four_to_three():
    box = letterbox(640, 480)
    assert not box.tall
    assert (box.placed_columns, box.placed_rows) == (320, 240)
    assert (box.top, box.left) == (0, 0)
    assert (box.output_rows, box.output_columns) == (480, 640)
    assert box.crop_start == 0


def test_geometry_extreme():
    box = letterbox(1, 400)
    assert box.tall
    assert box.placed_columns == 1
    assert box.left == 159
    assert letterbox(400, 1).placed_rows == 1


def test_overlay_of_constant_map_is_screenshot():
    screenshot = np.full((4, 6, 3), 200, dtype=np.uint8)
    overlay = overlay_image(np.ones((4, 6), dtype=np.float32), screenshot)
    assert np.array_equal(np.asarray(overlay), screenshot)


@pytest.mark.slow
@pytest.mark.parametrize("name", ["aalto.fi_website.png", "myhelsinki.fi_website.png"])
def test_results(name):
    pytest.importorskip("torch")
    pytest.importorskip("pyfive")
    results = Metric.execute_metric(image_utils.read_image(DATA_TESTS_INPUT_VALUES_DIR / name))
    assert len(results) == 6
    for i, result in enumerate(results):
        expected = load_expected_result(f"m30_{i}_{name}")
        assert image_utils.idiff(result, expected) <= IDIFF_TOLERANCE
