"""
Tests for the icons metric (m37).
"""

import numpy as np
import pytest
from PIL import Image, ImageDraw

from tests.metrics.dom_fixtures import blank_image, item
from uim.common import image_utils
from uim.metrics.m37.m37_icons import (
    Metric,
    edge_density,
    icon_contrast,
    inconsistent_glyphs,
    paint_contrast,
    perimetric_complexity,
)


def icon_image() -> str:
    """
    White page with icons of 16 px at x=20 (black square), x=100 (light gray square), x=200
    (black bar), and a gray cross of 2 px strokes in a box of 30 px at x=300.
    """
    img = Image.new("RGB", (1280, 800), "white")
    draw = ImageDraw.Draw(img)
    draw.rectangle((24, 24, 31, 31), fill=(0, 0, 0))
    draw.rectangle((104, 24, 111, 31), fill=(225, 225, 225))
    draw.rectangle((203, 24, 212, 27), fill=(0, 0, 0))
    draw.line((308, 28, 321, 41), fill=(136, 136, 136), width=2)
    draw.line((308, 41, 321, 28), fill=(136, 136, 136), width=2)
    return image_utils.to_png_image_base64(img)


def icon(x, y, size=16, **extra):
    base = {"kind": "img", "key": None, "paints": [], "background": [255, 255, 255]}
    base |= {"decorative": False, "name": "", "target": None, "obscured": False}
    return item(x, y, size, size, **(base | extra))


def target(name="", tooltip=None, probed=False, icon_idx=0, **extra):
    base = {"icon_only": True, "icon": icon_idx, "name": name, "tooltip": tooltip}
    base |= {"tooltip_probed": probed, "obscured": False}
    return item(0, 0, 40, 40, **(base | extra))


def test_paint_contrast_composites_alpha():
    black = {"paints": [[0, 0, 0, 1]], "background": [255, 255, 255]}
    assert paint_contrast(black) == pytest.approx(21.0)
    half = {"paints": [[0, 0, 0, 0.5]], "background": [255, 255, 255]}
    assert 3.0 < paint_contrast(half) < 5.0
    assert paint_contrast({"paints": [], "background": [255, 255, 255]}) is None


def test_screenshot_contrast():
    pixels = image_utils.rgb_array(icon_image())
    assert icon_contrast(icon(20, 20), pixels) == pytest.approx(21.0)
    assert icon_contrast(icon(100, 20), pixels) < 1.5
    # The cross covers about 6 % of its box; its strokes have 3.54:1
    assert icon_contrast(icon(300, 20, size=30), pixels) == pytest.approx(3.54, abs=0.01)
    assert icon_contrast(icon(20, 20, in_viewport=False), pixels) is None


def test_complexity_measures():
    pixels = image_utils.rgb_array(icon_image())
    square = pixels[20:36, 20:36]
    assert perimetric_complexity(square) > 5
    assert perimetric_complexity(np.full((10, 10, 3), 255, dtype=np.uint8)) is None
    assert edge_density(square) > 0
    assert edge_density(np.full((10, 10, 3), 255, dtype=np.uint8)) == 0


def test_inconsistent_glyphs():
    assert inconsistent_glyphs([("a", "search"), ("a", "find"), ("b", "close")]) == 1
    assert inconsistent_glyphs([("a", "search"), ("b", "search")]) == 1
    assert inconsistent_glyphs([("a", "search"), ("a", "search"), ("b", "close")]) == 0


def test_results():
    icons = [
        icon(20, 20, target=0),  # no name, high contrast
        icon(100, 20, target=1, key="k1"),  # named, no tooltip, low contrast
        icon(200, 20, target=2, key="k2", paints=[[0, 0, 0, 1]]),  # tooltip, passes
        icon(300, 20, target=3, decorative=True, paints=[[250, 250, 250, 1]]),  # decorative
        icon(400, 20, paints=[[200, 200, 200, 1]]),  # free icon below 3:1
        icon(500, 20, target=0, obscured=True),  # obscured: ignored
    ]
    targets = [
        target("", probed=True, icon_idx=0),
        target("Search", probed=True, icon_idx=1),
        target("Close", tooltip="title", icon_idx=2),
        item(0, 0, 40, 40, icon_only=False, icon=3, name="Menu", obscured=False),
        target("Other", icon_idx=None),  # unprobed, no static tooltip: undetermined
    ]
    (n_icons, n_controls, no_name, no_tip, low, pc, ed, glyphs, listed, image) = (
        Metric.execute_metric(icon_image(), gui_dom={"icons": icons, "targets": targets})
    )
    assert n_icons == 5
    assert n_controls == 4
    assert no_name == pytest.approx(1 / 4)
    assert no_tip == pytest.approx(2 / 3)  # unnamed and Search; Close has a tooltip
    # informative with contrast: icon 0 (21), icon 1 (< 3), icon 2 (21), icon 4 (< 3)
    assert low == pytest.approx(2 / 4)
    assert pc is not None and ed is not None
    assert glyphs == 0
    assert listed == "(no name); Search"
    assert isinstance(image, str)


def test_inconsistent_names_in_results():
    icons = [icon(20, 20, target=0, key="k"), icon(100, 20, target=1, key="k")]
    targets = [target("Search", icon_idx=0), target("Find", icon_idx=1)]
    result = Metric.execute_metric(icon_image(), gui_dom={"icons": icons, "targets": targets})
    assert result[7] == 1


def test_no_icons():
    result = Metric.execute_metric(blank_image(), gui_dom={"icons": [], "targets": []})
    assert result[:9] == [0, 0, None, None, None, None, None, 0, ""]


def test_names_are_capped():
    n = 25
    icons = [icon(10 + 20 * i, 20, target=i) for i in range(n)]
    targets = [target(f"c{i}", probed=True, icon_idx=i) for i in range(n)]
    result = Metric.execute_metric(blank_image(), gui_dom={"icons": icons, "targets": targets})
    assert result[8].endswith("and 5 more")


def test_requires_dom():
    with pytest.raises(ValueError, match="DOM"):
        Metric.execute_metric(blank_image())
    with pytest.raises(ValueError, match="icons"):
        Metric.execute_metric(blank_image(), gui_dom={"targets": []})
