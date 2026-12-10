#!/usr/bin/env python

"""
Tests for the 'Text contrast (WCAG 2.2)' metric (m31).

Expected contrast ratios follow from the WCAG 2.2 definitions of relative
luminance and contrast ratio for the colors drawn into synthetic images.
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import base64
import json
from io import BytesIO
from typing import Any

# Third-party modules
import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

from tests.common.constants import DATA_DIR

# First-party modules
from uim.common import image_utils
from uim.metrics.m31.m31_text_contrast import Metric

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def wcag_luminance(value: int) -> float:
    """Relative luminance of a gray sRGB value (WCAG 2.2)."""
    c = value / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def ratio_on_white(value: int) -> float:
    """Contrast ratio of a gray value against white."""
    return 1.05 / (wcag_luminance(value) + 0.05)


def segment(
    element_id: int, x0: int, y0: int, x1: int, y1: int, cls: str = "Text"
) -> dict[str, Any]:
    return {
        "id": element_id,
        "class": cls,
        "subclass": None,
        "height": y1 - y0,
        "width": x1 - x0,
        "position": {"column_min": x0, "row_min": y0, "column_max": x1, "row_max": y1},
    }


def run(img: np.ndarray, segments: list[dict[str, Any]], img_shape=None) -> list[Any]:
    gui_image = image_utils.to_png_image_base64(Image.fromarray(img))
    shape = img_shape if img_shape is not None else [*img.shape[:2], 3]
    return Metric.execute_metric(
        gui_image, gui_segments={"segments": segments, "img_shape": shape, "img_b64": gui_image}
    )


def decode(image_base64: str) -> np.ndarray:
    return np.asarray(Image.open(BytesIO(base64.b64decode(image_base64))).convert("RGB"))


def page_with_bars() -> tuple[np.ndarray, list[dict[str, Any]]]:
    """White page with three text boxes containing solid bars of gray 0, 118, and 160."""
    img = np.full((120, 300, 3), 255, dtype=np.uint8)
    img[20:30, 20:100] = 0  # box A: 21:1
    img[60:70, 20:100] = 118  # box B: 4.54:1
    img[20:30, 160:240] = 160  # box C: 2.61:1
    segments = [
        segment(0, 10, 10, 110, 40),
        segment(1, 10, 50, 110, 80),
        segment(2, 150, 10, 250, 40),
        segment(3, 0, 0, 300, 120, cls="Block"),  # not text
        segment(4, 150, 60, 250, 62),  # 2 px high: skipped
    ]
    return img, segments


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


def test_relative_luminance() -> None:
    """sRGB linearization with the WCAG 2.2 threshold 0.04045."""
    y = Metric.relative_luminance(
        np.array([[0, 0, 0], [255, 255, 255], [10, 10, 10], [11, 11, 11], [255, 0, 0]])
    )
    expected = [0.0, 1.0, 10 / 255 / 12.92, ((11 / 255 + 0.055) / 1.055) ** 2.4, 0.2126]
    assert y == pytest.approx(expected)


def test_known_contrast_ratios() -> None:
    """#767676 on white is the darkest gray that passes 4.5:1; #777777 fails."""
    white = 1.0
    assert Metric.contrast_ratio(white, wcag_luminance(0x76)) == pytest.approx(4.54, abs=0.005)
    assert Metric.contrast_ratio(wcag_luminance(0x77), white) == pytest.approx(4.48, abs=0.005)
    assert Metric.contrast_ratio(0.0, 1.0) == pytest.approx(21.0)


def test_page_with_three_text_elements() -> None:
    """Exact ratios for solid bars; non-text and too small elements are ignored."""
    img, segments = page_with_bars()
    n, below_45, below_3, median, visualization = run(img, segments)
    assert n == 3
    assert below_45 == pytest.approx(1 / 3)  # only box C
    assert below_3 == pytest.approx(1 / 3)
    assert median == pytest.approx(ratio_on_white(118))
    assert ratio_on_white(118) == pytest.approx(4.5423, abs=1e-4)
    vis = decode(visualization)
    assert tuple(vis[10, 10]) == Metric._COLOR_PASS
    assert tuple(vis[50, 10]) == Metric._COLOR_PASS
    assert tuple(vis[10, 150]) == Metric._COLOR_FAIL


def test_element_contrast_values() -> None:
    """Per-element estimates equal the drawn colors."""
    img, _ = page_with_bars()
    luminance = Metric.relative_luminance(img)
    assert Metric.element_contrast(luminance[10:40, 10:110]) == pytest.approx(21.0)
    assert Metric.element_contrast(luminance[10:40, 150:250]) == pytest.approx(ratio_on_white(160))


def test_light_text_on_dark_background() -> None:
    """White text on a dark background; the box border identifies the background."""
    img = np.zeros((40, 100, 3), dtype=np.uint8)
    img[:] = (0, 51, 102)
    img[15:25, 10:90] = 255
    navy = Metric.relative_luminance(np.array([0, 51, 102]))
    result = run(img, [segment(0, 0, 0, 100, 40)])
    assert result[3] == pytest.approx(1.05 / (navy + 0.05))


def test_background_from_border_when_text_dominates() -> None:
    """Text that covers most of the box: the border class is still the background."""
    img = np.full((20, 40, 3), 255, dtype=np.uint8)
    img[1:19, 1:39] = 0  # 684 text pixels, 116 background pixels
    assert run(img, [segment(0, 0, 0, 40, 20)])[3] == pytest.approx(21.0)


def test_uniform_box_has_ratio_one() -> None:
    """Text that cannot be distinguished from its background has ratio 1."""
    img = np.full((40, 100, 3), 200, dtype=np.uint8)
    assert run(img, [segment(0, 10, 10, 90, 30)])[:4] == [1, 1.0, 1.0, 1.0]


def test_antialiased_text() -> None:
    """Rendered anti-aliased gray text: the estimate is within 3 % of the true 4.54:1."""
    img = Image.new("RGB", (420, 60), "white")
    draw = ImageDraw.Draw(img)
    text = "Hamburgefonstiv 0123 quick"
    font = ImageFont.load_default(size=16)
    draw.text((10, 10), text, fill=(118, 118, 118), font=font)
    x0, y0, x1, y1 = draw.textbbox((10, 10), text, font=font)
    result = run(np.asarray(img), [segment(0, x0 - 2, y0 - 2, x1 + 2, y1 + 2)])
    assert result[3] == pytest.approx(ratio_on_white(118), rel=0.03)


def test_segments_of_a_larger_image_are_scaled() -> None:
    """Boxes are scaled when the segmentation refers to a different image size."""
    img, segments = page_with_bars()
    doubled = [
        {**s, "position": {k: 2 * v for k, v in s["position"].items()}} for s in segments[:3]
    ]
    assert run(img, doubled, img_shape=[240, 600, 3])[:4] == pytest.approx(run(img, segments)[:4])


def test_no_text_elements() -> None:
    """Without text elements the shares are undefined and the image is unchanged."""
    img, segments = page_with_bars()
    result = run(img, [s for s in segments if s["class"] != "Text"])
    assert result[:4] == [0, None, None, None]
    np.testing.assert_array_equal(decode(result[4]), img)


def test_missing_segments() -> None:
    """The metric requires a segmentation."""
    gui_image = image_utils.to_png_image_base64(Image.new("RGB", (10, 10), "white"))
    with pytest.raises(ValueError):
        Metric.execute_metric(gui_image)


@pytest.mark.parametrize("fixture", sorted((DATA_DIR / "segments").glob("*.json")) or [None])
def test_segmentation_fixture(fixture) -> None:
    """Segmentation fixtures (if present) yield ratios in [1, 21]."""
    if fixture is None:
        pytest.skip("no segmentation fixture in tests/data/segments")
    gui_segments = json.loads(fixture.read_text(encoding="utf-8"))
    if not gui_segments.get("img_b64"):
        pytest.skip("fixture without image")
    result = Metric.execute_metric(gui_segments["img_b64"], gui_segments=gui_segments)
    assert isinstance(result[0], int)
    if result[0] > 0:
        assert 0.0 <= result[1] <= 1.0 and 0.0 <= result[2] <= result[1]
        assert 1.0 <= result[3] <= 21.0
