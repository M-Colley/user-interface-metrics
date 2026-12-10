"""
Tests for the target size metric (m32).
"""

import pytest

from tests.metrics.dom_fixtures import blank_image, item
from uim.metrics.m32.m32_target_size import Metric, minimum_target_failures

TARGETS = [
    item(0, 0, 100, 50),  # large button
    item(500, 500, 10, 10),  # small but isolated: spacing exception
    item(700, 100, 10, 10),  # two small targets 12 px apart: both fail
    item(712, 100, 10, 10),
    item(300, 300, 40, 8, inline=True),  # inline link: exempt
    item(0, 900, 10, 10, in_viewport=False),  # below the fold
]


def test_spacing_exception():
    fails = minimum_target_failures(TARGETS).tolist()
    assert fails == [False, False, True, True, False, False]


def test_small_target_inside_larger_target_fails():
    fails = minimum_target_failures([item(0, 0, 200, 200), item(50, 50, 10, 10)])
    assert fails.tolist() == [False, True]


def test_results():
    n, fail_share, below_44, median, image = Metric.execute_metric(
        blank_image(), gui_dom={"targets": TARGETS}
    )
    assert n == 5
    assert fail_share == pytest.approx(2 / 5)
    assert below_44 == pytest.approx(4 / 5)
    assert median == pytest.approx(10.0)
    assert isinstance(image, str)


def test_no_targets():
    assert Metric.execute_metric(blank_image(), gui_dom={"targets": []})[:4] == [
        0,
        None,
        None,
        None,
    ]


def test_requires_dom():
    with pytest.raises(ValueError, match="DOM"):
        Metric.execute_metric(blank_image())


def test_obscured_targets_are_ignored():
    covered = [dict(t, obscured=True) for t in TARGETS]
    assert Metric.execute_metric(blank_image(), gui_dom={"targets": covered})[0] == 0
