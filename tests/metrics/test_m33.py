"""
Tests for the text size metric (m33).
"""

import pytest

from tests.metrics.dom_fixtures import blank_image, item
from uim.metrics.m33.m33_text_size import Metric

TEXTS = [
    item(0, 0, 100, 20, chars=100, font_size=16),
    item(0, 30, 100, 20, chars=50, font_size=11),
    item(0, 60, 100, 20, chars=50, font_size=20),
    item(0, 900, 100, 20, in_viewport=False, chars=1000, font_size=10),
]


def test_results():
    median, below_12, below_16, chars = Metric.execute_metric(
        blank_image(), gui_dom={"texts": TEXTS}
    )
    assert median == pytest.approx(16.0)
    assert below_12 == pytest.approx(0.25)
    assert below_16 == pytest.approx(0.25)
    assert chars == 200


def test_no_text():
    assert Metric.execute_metric(blank_image(), gui_dom={"texts": []}) == [None, None, None, 0]
