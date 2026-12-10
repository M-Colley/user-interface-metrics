"""
Metric:
    Use of color


Description:
    Checks whether color is the only visual means that distinguishes inline
    links from the surrounding text and the selected, current, or pressed
    state of controls from their peers (WCAG 2.2 Success Criterion 1.4.1,
    Use of Color, Level A).

    Links in text follow the logic of the axe-core 4.14.1 rule
    link-in-text-block. Like axe-core, the metric compares each link with its
    nearest block ancestor. A link passes if one of the following holds.
    - It has a visible top or bottom border, outline, background image, or
      box shadow, or it differs from the surrounding text in text
      decoration, first font family, font style, text transform, font
      weight, or font size. Text decorations of inline ancestors count as
      decorations of the link.
    - The contrast ratio between link color and text color is at least 3:1
      (technique G183).
    - The contrast ratio between link background and surrounding background
      is at least 3:1.
    - Link and surrounding text have identical foreground and background
      colors. The link is then indistinguishable for everyone, which is out
      of scope of failure F73.
    Contrast ratios are floored to two decimals as in axe-core. UIM also
    accepts box shadow and text transform as cues; axe-core 4.14.1 checks
    neither. A different text-decoration-style counts only if both the link
    and the surrounding text are decorated. Failure F73 also applies if a
    non-color cue appears only on hover or focus. The metric reads the
    resting style and does not evaluate hover or focus styles.

    States (current, selected, pressed, checked, or a class such as active)
    are compared with up to three peers of the same group, tag, and role
    without a state. A state is shown by color only against a peer if no
    non-color property differs (weight, style, case, decoration, background
    image, transform, size, icons, border presence or width, outline,
    shadow shape, or pseudo-element presence and geometry), no luminance cue
    of at least 3:1 exists (text color, background, or pseudo-element
    background), and at least one color property differs. A state fails if
    it is shown by color only against every peer. States without peers are
    not rated. The 3:1 luminance threshold for states is taken from F73 and
    has no direct counterpart in axe-core, which has no state rule.

    The check uses computed styles at rest. Colors inside images, gradients,
    and pseudo-elements other than ::before and ::after are not analyzed.


References:
    1.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C
        Recommendation, 5 October 2023. Success Criterion 1.4.1 Use of
        Color. https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html

    2.  W3C. G183: Using a contrast ratio of 3:1 with surrounding text and
        providing additional visual cues on focus for links or controls
        where color alone is used to identify them.
        https://www.w3.org/WAI/WCAG22/Techniques/general/G183

    3.  W3C. F73: Failure of Success Criterion 1.4.1 due to creating links
        that are not visually evident without color vision.
        https://www.w3.org/WAI/WCAG22/Techniques/failures/F73

    4.  Deque Systems. axe-core rule link-in-text-block, version 4.14.1.
        https://github.com/dequelabs/axe-core


Change log:
    v1.0 (2026-12-09)
      * Initial implementation (UIM)
"""

import math
import re
from typing import Any

import numpy as np
from PIL import ImageDraw

from uim.common import dom_utils, image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.common.wcag import contrast_ratio
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"

MIN_CONTRAST: float = 3.0
MAX_LISTED: int = 10

COLOR_FAIL = (214, 39, 40)
COLOR_PASS = (44, 160, 44)

LINK_STYLE_KEYS = (
    "decoration",
    "border_bottom",
    "border_top",
    "outline",
    "background_image",
    "font_family",
    "font_style",
    "text_transform",
    "box_shadow",
)
COLOR_FUNCTION = re.compile(r"rgba?\([^)]*\)|#[0-9a-fA-F]{3,8}\b")


def composite(color: list[float], background: list[float]) -> np.ndarray:
    """Alpha-composite an RGB or RGBA color over an RGB (or RGBA) background."""
    alpha = color[3] if len(color) > 3 else 1.0
    return alpha * np.array(color[:3], dtype=float) + (1 - alpha) * np.array(
        background[:3], dtype=float
    )


def axe_contrast(a: np.ndarray, b: np.ndarray) -> float:
    """WCAG contrast ratio floored to two decimals, as in axe-core."""
    return math.floor(float(contrast_ratio(a, b)) * 100 + 1e-9) / 100


def link_passes(link: dict[str, Any]) -> bool:
    """axe-core link-in-text-block (with box shadow accepted as a cue)."""
    if any(link.get(k) for k in LINK_STYLE_KEYS):
        return True
    if link.get("font_weight", 0) != 0 or link.get("font_size", 0) > 0:
        return True
    link_fg = composite(link["color"], link["background"])
    parent_fg = composite(link["parent_color"], link["parent_background"])
    fg = axe_contrast(link_fg, parent_fg)
    bg = axe_contrast(link["background"], link["parent_background"])
    return fg >= MIN_CONTRAST or bg >= MIN_CONTRAST or (fg == 1.0 and bg == 1.0)


def _border_differs(a: list | None, b: list | None) -> bool:
    for x, y in zip(a or [None] * 4, b or [None] * 4, strict=True):
        if (x is None) != (y is None):
            return True
        if x is not None and abs(x["width"] - y["width"]) >= 1:
            return True
    return False


def _shadow_shape(css: str | None) -> str:
    return " ".join(COLOR_FUNCTION.sub("", css or "none").split())


def _pseudo_differs(a: dict | None, b: dict | None) -> bool:
    if (a is None) != (b is None):
        return True
    if a is None:
        return False
    return (
        a.get("content") != b.get("content")
        or abs(a.get("width", 0) - b.get("width", 0)) >= 1
        or abs(a.get("height", 0) - b.get("height", 0)) >= 1
        or any(
            (x is None) != (y is None)
            for x, y in zip(
                a.get("border") or [None] * 4, b.get("border") or [None] * 4, strict=True
            )
        )
    )


def non_color_difference(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True if two element styles differ in a property other than color."""
    if abs(a["font_weight"] - b["font_weight"]) >= 100:
        return True
    if abs(a["font_size"] - b["font_size"]) >= 1:
        return True
    for key in ("font_style", "text_transform", "decoration", "background_image", "transform"):
        if a.get(key) != b.get(key):
            return True
    if a.get("icons") != b.get("icons"):
        return True
    if _border_differs(a.get("border"), b.get("border")):
        return True
    if (a.get("outline") is None) != (b.get("outline") is None):
        return True
    if _shadow_shape(a.get("box_shadow")) != _shadow_shape(b.get("box_shadow")):
        return True
    return any(_pseudo_differs(a.get(k), b.get(k)) for k in ("before", "after"))


def luminance_cue(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True if text color, background, or pseudo-element background differ by 3:1."""
    if (
        axe_contrast(composite(a["color"], a["background"]), composite(b["color"], b["background"]))
        >= MIN_CONTRAST
    ):
        return True
    if axe_contrast(a["background"], b["background"]) >= MIN_CONTRAST:
        return True
    for key in ("before", "after"):
        pa, pb = a.get(key), b.get(key)
        if pa is None or pa.get("background") is None:
            continue
        own = composite(pa["background"], a["background"])
        other = (
            composite(pb["background"], b["background"])
            if pb and pb.get("background")
            else b["background"]
        )
        if axe_contrast(own, other) >= MIN_CONTRAST:
            return True
    return False


def color_difference(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True if any color property differs."""
    if any(a.get(k) != b.get(k) for k in ("color", "background", "decoration_color")):
        return True
    if any(
        (x or {}).get("color") != (y or {}).get("color")
        for x, y in zip(a.get("border") or [None] * 4, b.get("border") or [None] * 4, strict=True)
    ):
        return True
    if (a.get("outline") or {}).get("color") != (b.get("outline") or {}).get("color"):
        return True
    if a.get("box_shadow") != b.get("box_shadow"):
        return True
    for key in ("before", "after"):
        pa, pb = a.get(key) or {}, b.get(key) or {}
        if pa.get("background") != pb.get("background") or pa.get("color") != pb.get("color"):
            return True
    return False


def color_only(state: dict[str, Any], peer: dict[str, Any]) -> bool:
    """True if the state differs from the peer only in color and without a luminance cue."""
    pairs = [(state["style"], peer["style"])]
    if state.get("item") and peer.get("item"):
        pairs.append((state["item"], peer["item"]))
    if any(non_color_difference(a, b) for a, b in pairs):
        return False
    if any(luminance_cue(a, b) for a, b in pairs):
        return False
    return any(color_difference(a, b) for a, b in pairs)


def state_fails(state: dict[str, Any]) -> bool | None:
    """True if color only against all peers; None without peers."""
    peers = state.get("peers") or []
    if not peers:
        return None
    return all(color_only(state, p) for p in peers)


def _listed(names: list[str]) -> str:
    return "; ".join(names[:MAX_LISTED]) + (
        f"; and {len(names) - MAX_LISTED} more" if len(names) > MAX_LISTED else ""
    )


class Metric(UIMMetricInterface):
    """
    Metric: Use of color.
    """

    @staticmethod
    def execute_metric(
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
        gui_dom: dict[str, Any] | None = None,
    ) -> list[int | float | str | None]:
        """
        Execute the metric.

        Args:
            gui_image: GUI image (PNG) encoded in Base64

        Kwargs:
            gui_dom: DOM snapshot from uim.capture (required)

        Returns:
            Results (list of measures)
            - Links in text (int)
            - Share of links distinguished by color only (float, [0, 1]; None without links)
            - State indicators (int)
            - Share of states shown by color only (float, [0, 1]; None without rated states)
            - Text of failing links and names of failing states (str)
            - Visualization: red fails, green passes (str)
        """
        dom = dom_utils.require_dom(gui_dom, "text_links", "states")
        targets = dom.get("targets", [])
        links = dom["text_links"]
        states = dom["states"]

        img = image_utils.rgb_image(gui_image)
        draw = ImageDraw.Draw(img)

        def mark(entry: dict[str, Any], failed: bool) -> None:
            if entry.get("in_viewport") and not entry.get("obscured"):
                x, y = entry["x"], entry["y"]
                draw.rectangle(
                    (x, y, x + entry["width"], y + entry["height"]),
                    outline=COLOR_FAIL if failed else COLOR_PASS,
                    width=2,
                )

        failing_links = []
        for link in links:
            failed = not link_passes(link)
            mark(link, failed)
            if failed:
                failing_links.append(link.get("text", "").strip() or "(no text)")

        failing_states, rated, failed_count = [], 0, 0
        for state in states:
            target = targets[state["target"]] if 0 <= state["target"] < len(targets) else {}
            failed = state_fails(state)
            if failed is None:
                continue
            rated += 1
            if target:
                mark(target, failed)
            if failed:
                failed_count += 1
                failing_states.append(target.get("name") or target.get("label") or "(no name)")

        details = (
            f"Links: {_listed(failing_links) or 'none'}. "
            f"States: {_listed(failing_states) or 'none'}."
        )
        return [
            len(links),
            len(failing_links) / len(links) if links else None,
            len(states),
            failed_count / rated if rated else None,
            details,
            image_utils.to_png_image_base64(img),
        ]
