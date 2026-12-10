"""
Tests for the component consistency metric (m39).
"""

import json
from pathlib import Path

import pytest

import uim.metrics.m39.m39_component_consistency as m39
from tests.metrics.dom_fixtures import blank_image, item
from uim.api import judge
from uim.metrics.m39.m39_component_consistency import (
    Metric,
    cluster_values,
    count_distinct,
    distribution,
    height_judgment,
    inconsistent_labels,
    near_duplicates,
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


def test_near_duplicates():
    heights = [32, 36, 40, 48]
    clusters = cluster_values(heights)
    assert near_duplicates(heights, clusters) == 2  # 32 and 36 px, 36 and 40 px
    assert distribution(heights, clusters) == [
        "32 px: 1",
        "36 px: 1 (+12 %, near-duplicate)",
        "40 px: 1 (+11 %, near-duplicate)",
        "48 px: 1 (+20 %)",
    ]
    assert near_duplicates([0.0, 30.0], cluster_values([0.0, 30.0])) == 0
    assert distribution([], []) == []


def test_height_bands_match_metadata():
    meta = json.loads(Path(m39.__file__).with_name("metadata.json").read_text(encoding="utf-8"))
    results = {r["id"]: r for r in meta["results"]}
    assert [height_judgment(n) for n in (1, 3, 4, 5, 6)] == ["good", "good", "normal", "bad", "bad"]
    for result_id in ("m39_1", "m39_2"):
        judged = [judge(results[result_id], n)[0] for n in range(8)]
        assert judged == [height_judgment(n) for n in range(8)]
    for result_id in ("m39_7", "m39_8"):
        assert [judge(results[result_id], n)[0] for n in (0, 1, 2)] == ["good", "bad", "bad"]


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
    n, heights, fields, labels, radii, text, image, near, near_fields = Metric.execute_metric(
        blank_image(), gui_dom={"buttons": BUTTONS, "fields": FIELDS}
    )
    assert n == 5
    assert heights == 3
    assert fields == 2
    assert labels == 1
    assert radii == 2
    assert text == (
        "32 px: 3; 40 px: 1 (+25 %); 48 px: 1 (+20 %); Inconsistent: Sign in (32, 40 px)"
    )
    assert isinstance(image, str)
    assert near == 0
    assert near_fields == 0


def test_no_items():
    result = Metric.execute_metric(blank_image(), gui_dom={"buttons": [], "fields": []})
    assert result[:6] == [0, None, None, 0, None, ""]
    assert result[7:] == [None, None]


def test_requires_dom():
    with pytest.raises(ValueError, match="DOM"):
        Metric.execute_metric(blank_image())
    with pytest.raises(ValueError, match="buttons"):
        Metric.execute_metric(blank_image(), gui_dom={"targets": []})
