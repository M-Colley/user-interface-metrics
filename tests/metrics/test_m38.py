"""
Tests for the use of color metric (m38).
"""

import pytest

from tests.metrics.dom_fixtures import blank_image, item
from uim.metrics.m38.m38_use_of_color import Metric, link_passes

BLUE = [0, 0, 238, 1]
BLACK = [0, 0, 0, 1]
WHITE = [255, 255, 255]


def link(**extra):
    base = {
        "color": BLUE,
        "parent_color": [60, 60, 60, 1],
        "background": WHITE,
        "parent_background": WHITE,
        "decoration": False,
        "border_bottom": False,
        "box_shadow": False,
        "background_image": False,
        "font_weight": 0,
        "font_style": False,
        "font_family": False,
        "font_size": 0,
        "text_transform": False,
        "outline": False,
        "text": "more",
    }
    base.update(extra)
    return item(10, 10, 40, 16, **base)


def style(**extra):
    base = {
        "color": BLACK,
        "background": WHITE,
        "own_background": [0, 0, 0, 0],
        "border": [None] * 4,
        "outline": None,
        "decoration": "none",
        "decoration_color": BLACK,
        "font_weight": 400,
        "font_style": "normal",
        "font_size": 14,
        "text_transform": "none",
        "box_shadow": "none",
        "background_image": False,
        "opacity": 1,
        "transform": "none",
        "before": None,
        "after": None,
        "icons": 0,
    }
    base.update(extra)
    return base


def state(own, peer, **extra):
    return {
        "target": 0,
        "state": "current",
        "style": own,
        "item": None,
        "peers": [{"target": 1, "style": peer, "item": None}],
        **extra,
    }


TARGETS = [
    item(10, 100, 80, 20, name="Home", label=""),
    item(100, 100, 80, 20, name="About", label=""),
]


def run(links=(), states=()):
    return Metric.execute_metric(
        blank_image(),
        gui_dom={"targets": TARGETS, "text_links": list(links), "states": list(states)},
    )


def test_link_rules():
    assert not link_passes(link())  # 2.3 ratio? blue vs dark gray is low, no style
    assert link_passes(link(decoration=True))
    assert link_passes(link(font_weight=300))
    assert link_passes(link(box_shadow=True))
    assert link_passes(link(parent_color=[255, 255, 255, 1]))  # 3:1 or more
    assert link_passes(link(background=[0, 0, 0], parent_background=WHITE))
    assert link_passes(link(color=[60, 60, 60, 1]))  # identical, out of scope


def test_link_contrast_floor():
    # 2.96 fails the 3:1 threshold; 4.54 passes.
    gray = [118, 118, 118, 1]  # 4.54 vs white
    assert link_passes(link(color=gray, parent_color=[255, 255, 255, 1]))
    assert not link_passes(link(color=[150, 150, 150, 1], parent_color=[255, 255, 255, 1]))


def test_state_rules():
    base = style()
    red = style(color=[100, 0, 0, 1])
    results = run(states=[state(red, base)])
    assert results[3] == 1.0  # color only, below 3:1 luminance
    bold = style(color=[100, 0, 0, 1], font_weight=700)
    assert run(states=[state(bold, base)])[3] == 0.0
    underline = style(decoration="underline")
    assert run(states=[state(underline, base)])[3] == 0.0
    dark_bg = style(background=[0, 0, 0], color=WHITE + [1])
    assert run(states=[state(dark_bg, base)])[3] == 0.0  # luminance cue
    border = style(border=[None, None, {"width": 2, "style": "solid", "color": BLACK}, None])
    assert run(states=[state(border, base)])[3] == 0.0
    shadow = style(box_shadow="rgb(0, 0, 0) 0px 2px 4px")
    shadow2 = style(box_shadow="rgb(9, 9, 9) 0px 2px 4px")
    assert run(states=[state(shadow, shadow2)])[3] == 1.0  # shadow color differs only
    pseudo = style(after={"content": '""', "width": 60, "height": 2, "background": BLACK})
    assert run(states=[state(pseudo, base)])[3] == 0.0


def test_state_fails_only_against_all_peers():
    base = style()
    red = style(color=[100, 0, 0, 1])
    bold = style(font_weight=700)
    s = state(red, base)
    s["peers"].append({"target": 1, "style": bold, "item": None})
    assert run(states=[s])[3] == 0.0


def test_state_without_peers_not_rated():
    s = state(style(), style())
    s["peers"] = []
    results = run(states=[s])
    assert results[2] == 1
    assert results[3] is None


def test_empty():
    assert run() == [0, None, 0, None, "Links: none. States: none.", run()[5]]


def test_execute_metric():
    links = [link(), link(decoration=True, text="docs")]
    s = state(style(color=[100, 0, 0, 1]), style())
    results = run(links, [s])
    assert results[:4] == [2, 0.5, 1, 1.0]
    assert results[4] == "Links: more. States: Home."
    assert isinstance(results[5], str)


def test_requires_dom_collections():
    with pytest.raises(ValueError):
        Metric.execute_metric(blank_image(), gui_dom={"targets": []})
