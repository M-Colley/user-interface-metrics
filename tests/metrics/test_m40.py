"""
Tests for the alignment metric (m40).
"""

import math

import pytest

from tests.metrics.dom_fixtures import blank_image, item
from uim.metrics.m40.m40_alignment import Metric, bonsiepe_complexity, near_misses, tiles


def test_bonsiepe_complexity():
    assert bonsiepe_complexity([5]) == 0
    assert bonsiepe_complexity([]) == 0
    assert bonsiepe_complexity([5, 5, 5]) == 0
    assert bonsiepe_complexity([1, 2]) == pytest.approx(2.0)
    assert bonsiepe_complexity([1, 2, 3, 4]) == pytest.approx(4 * math.log2(4))
    assert bonsiepe_complexity([1.2, 0.8, 5]) == pytest.approx(
        -3 * (2 / 3 * math.log2(2 / 3) + 1 / 3 * math.log2(1 / 3))
    )


def test_near_misses_edges():
    a = item(100, 10, 50, 50)
    assert near_misses([a, item(102, 100, 60, 50)]) == [(0, 1, "left", 2.0)]
    assert near_misses([a, item(100, 100, 50, 50)]) == []  # exact alignment
    assert near_misses([a, item(101, 100, 60, 50)]) == []  # 1 px or less: fractional layout
    assert near_misses([a, item(104, 100, 50, 50)]) == []  # above 3 px
    assert near_misses([a, item(80, 100, 72, 50)]) == [(0, 1, "right", 2.0)]
    assert near_misses([a, item(300, 13, 50, 20)]) == [(0, 1, "top", 3.0)]
    assert near_misses([a, item(300, 32, 50, 30)]) == [(0, 1, "bottom", 2.0)]


def test_near_misses_skip_other_alignment():
    a = item(100, 10, 50, 50)
    assert near_misses([a, item(300, 12, 50, 46)]) == []  # vertically centered
    assert near_misses([a, item(102, 100, 48, 50)]) == []  # right edges aligned
    # one tuple per pair and axis: left and right are both 2 px off
    assert near_misses([a, item(102, 100, 50, 50)]) == [(0, 1, "left", 2.0)]


def test_near_misses_viewport():
    a, b = item(1100, 100, 182, 50), item(1000, 200, 280, 50)  # right edges 1282 and 1280
    assert near_misses([a, b]) == [(0, 1, "right", -2.0)]
    assert near_misses([a, b], viewport=(1280, 800)) == []  # outside and on the border


def test_tiles():
    boxes = [
        item(0, 0, 256, 256, kind="media"),
        item(256, 0, 256, 256, kind="media"),
        item(0, 256, 256, 256, kind="media"),
        item(600, 0, 256, 256, kind="media"),  # same size, 88 px gap
        item(258, 300, 100, 20, kind="text"),
    ]
    assert tiles(boxes) == {0, 1, 2}


def test_near_misses_reach_and_containment():
    a = item(100, 0, 50, 50)
    assert near_misses([a, item(102, 300, 50, 50)]) == []  # vertical gap 250 px
    assert near_misses([a, item(400, 2, 50, 50)]) == []  # horizontal gap 250 px
    assert near_misses([item(0, 0, 500, 500), item(2, 2, 50, 50)]) == []  # nested


def test_near_misses_page_scale():
    a = item(100, 0, 50, 50, page_scale=2)
    b = item(104, 100, 60, 50, page_scale=2)  # 2 CSS px apart
    assert near_misses([a, b]) == [(0, 1, "left", 2.0)]


def test_results():
    boxes = [
        item(100, 0, 50, 50, tag="div"),
        item(102, 100, 60, 50, tag="p"),
        item(100, 200, 70, 50, tag="h1"),
        item(0, 900, 50, 50, in_viewport=False),
    ]
    n, complexity, left, share, text, image = Metric.execute_metric(
        blank_image(), gui_dom={"boxes": boxes}
    )
    assert n == 3
    # left (100, 102, 100) and a 2-class set: 3 * H(2/3, 1/3); top and width: 3 * log2 3;
    # height (50, 50, 50): 0
    h = -(2 / 3 * math.log2(2 / 3) + 1 / 3 * math.log2(1 / 3))
    assert complexity == pytest.approx((3 * h + 3 * math.log2(3) * 2) / 3)
    assert left == 2
    assert share == pytest.approx(1.0)  # boxes 0 and 1, 1 and 2 (left edges)
    assert text == (
        "left edge: div at (100, 0) vs p at (102, 100), 2.0 px; "
        "left edge: p at (102, 100) vs h1 at (100, 200), 2.0 px"
    )
    assert isinstance(image, str)


def test_no_boxes():
    assert Metric.execute_metric(blank_image(), gui_dom={"boxes": []})[:5] == [
        0,
        None,
        0,
        None,
        "",
    ]


def test_requires_dom():
    with pytest.raises(ValueError, match="DOM"):
        Metric.execute_metric(blank_image())
