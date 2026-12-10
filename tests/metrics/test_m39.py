"""
Tests for the component consistency metric (m39).
"""

import pytest

from tests.metrics.dom_fixtures import blank_image, item
from uim.metrics.m39.m39_component_consistency import (
    Metric,
    cluster_values,
    count_distinct,
    inconsistent_labels,
    size_text,
)


def button(text, height, y=10, radius=4, font_size=14, **extra):
    return item(
        10,
        y,
        100,
        height,
        text=text,
        css_height=height,
        font_size=font_size,
        radius=radius,
        **extra,
    )


BUTTONS = [
    button("Sign in", 32, y=10),
    button("Sign in", 40, y=60),
    button("Save", 32, y=120, radius=0),
    button("Cancel", 32.5, y=170),
    button("Huge", 120, y=220),  # above 96 px: ignored
    button("Tiny", 8, y=300),  # below 12 px: ignored
    button("Below", 48, y=900, in_viewport=False),
]
FIELDS = [{"css_height": 30}, {"css_height": 30.5}, {"css_height": 44}]


def test_cluster_values():
    assert cluster_values([10, 1, 1.5, 2.5, 2.0]) == [[1, 2, 4], [3], [0]]
    assert cluster_values([]) == []
    assert count_distinct([32, 32.9, 33.1, 40]) == 3


def test_size_text_shows_differing_fonts():
    hide = [button("hide", 22, font_size=12), button("hide", 21.12, font_size=14.08)]
    assert size_text(hide) == "21, 22 px; font 12, 14.1 px"
    assert size_text([button("Sign in", 32), button("Sign in", 40)]) == "32, 40 px"


def test_inconsistent_labels():
    result = inconsistent_labels(BUTTONS[:4])
    assert result == {"sign in": [32, 40]}
    same_height_other_font = [button("Ok", 32), button("OK ", 32, font_size=16)]
    assert inconsistent_labels(same_height_other_font) == {"ok": [32]}
    assert inconsistent_labels([button("", 32), button("", 40)]) == {}


def test_results():
    n, heights, fields, labels, radii, text, image = Metric.execute_metric(
        blank_image(), gui_dom={"buttons": BUTTONS, "fields": FIELDS}
    )
    assert n == 5
    assert heights == 3
    assert fields == 2
    assert labels == 1
    assert radii == 2
    assert text == "32 px: 3; 40 px: 1; 48 px: 1; Inconsistent: Sign in (32, 40 px)"
    assert isinstance(image, str)


def test_no_items():
    result = Metric.execute_metric(blank_image(), gui_dom={"buttons": [], "fields": []})
    assert result[:6] == [0, None, None, 0, None, ""]


def test_requires_dom():
    with pytest.raises(ValueError, match="DOM"):
        Metric.execute_metric(blank_image())
    with pytest.raises(ValueError, match="buttons"):
        Metric.execute_metric(blank_image(), gui_dom={"targets": []})
