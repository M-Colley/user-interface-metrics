"""
Tests for the mobile viewport and reflow metric (m34).
"""

import pytest

from tests.metrics.dom_fixtures import blank_image
from uim.metrics.m34.m34_mobile_reflow import Metric, parse_viewport, zoom_disabled


def dom(meta, scroll_width):
    return {"viewport_meta": meta, "scroll_width": scroll_width, "client_width": 390}


@pytest.mark.parametrize(
    ("meta", "scroll_width", "expected"),
    [
        ("width=device-width, initial-scale=1", 390, [1, 0, 0]),
        ("width=device-width, initial-scale=1, maximum-scale=1", 420, [1, 30, 1]),
        ("width = device-width; user-scalable=no", 390, [1, 0, 1]),
        (None, 980, [0, 590, 0]),
        ("width=1024", 1024, [0, 634, 0]),
    ],
)
def test_results(meta, scroll_width, expected):
    image = blank_image(390, 844)
    assert Metric.execute_metric(image, gui_type=1, gui_dom=dom(meta, scroll_width)) == expected


def test_parse_viewport():
    assert parse_viewport("Width=Device-Width, Maximum-Scale=2.0") == {
        "width": "device-width",
        "maximum-scale": "2.0",
    }
    assert not zoom_disabled({"maximum-scale": "2.0"})
    assert zoom_disabled({"maximum-scale": "1.5"})
    assert not zoom_disabled({"maximum-scale": "abc"})
