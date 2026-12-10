"""
Tests for the text contrast metric (m36).
"""

import pytest

from tests.metrics.dom_fixtures import blank_image, contrast_image, item
from uim.metrics.m36.m36_text_contrast import Metric, contrast_ratio, relative_luminance

TEXTS = [
    item(10, 10, 200, 20, chars=50, font_size=16, color=[0, 0, 0, 1]),  # 21:1
    item(10, 40, 200, 20, chars=30, font_size=16, color=[170, 170, 170, 1]),  # 2.3:1, fails AA
    item(10, 70, 200, 20, chars=20, font_size=16, color=[0, 0, 0, 1]),  # noise: undetermined
    item(10, 100, 200, 20, chars=10, font_size=30, color=[118, 118, 118, 1]),  # large, 4.54:1
    item(10, 900, 200, 20, in_viewport=False, chars=500, font_size=16, color=[200, 200, 200, 1]),
    item(10, 130, 200, 20, chars=500, font_size=16, color=[0, 0, 0, 0]),  # transparent
    item(10, 160, 1, 1, chars=500, font_size=16, color=[255, 255, 255, 1]),  # screen-reader only
]


def test_wcag_formulas():
    assert relative_luminance([255, 255, 255]) == pytest.approx(1.0)
    assert contrast_ratio([0, 0, 0], [255, 255, 255]) == pytest.approx(21.0)
    assert contrast_ratio([118, 118, 118], [255, 255, 255]) == pytest.approx(4.54, abs=0.01)
    assert contrast_ratio([10, 20, 30], [10, 20, 30]) == pytest.approx(1.0)


def test_results():
    fail_aa, fail_aaa, median, undetermined, image = Metric.execute_metric(
        contrast_image(), gui_dom={"texts": TEXTS}
    )
    assert fail_aa == pytest.approx(30 / 90)
    assert fail_aaa == pytest.approx(30 / 90)
    assert median == pytest.approx(21.0)
    assert undetermined == pytest.approx(20 / 110)
    assert isinstance(image, str)


def test_semi_transparent_text_is_composited():
    texts = [item(10, 10, 200, 20, chars=10, font_size=16, color=[0, 0, 0, 0.5])]
    median = Metric.execute_metric(blank_image(), gui_dom={"texts": texts})[2]
    assert median == pytest.approx(float(contrast_ratio([127.5] * 3, [255] * 3)))


def test_no_text():
    assert Metric.execute_metric(blank_image(), gui_dom={"texts": []})[:4] == [None] * 4
