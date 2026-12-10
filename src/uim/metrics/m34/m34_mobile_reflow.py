"""
Metric:
    Mobile viewport and reflow


Description:
    Checks of how a page adapts to a 390 CSS pixel wide mobile viewport,
    from the rendered document:

    - Viewport declaration: a <meta name="viewport"> element with
      width=device-width; without it, mobile browsers lay out the page for a
      desktop width (typically 980 px) and scale it down.
    - Horizontal overflow: document width beyond the layout viewport width. Content
      that requires horizontal scrolling at narrow widths fails WCAG 2.2
      Success Criterion 1.4.10 Reflow (AA, specified at 320 CSS px).
    - Zoom disabled: user-scalable=no or maximum-scale below 2 prevents
      enlarging text to 200%, which WCAG 2.2 Success Criterion 1.4.4 Resize
      Text (AA) requires (the same rule as axe-core's meta-viewport check).


References:
    1.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C
        Recommendation, 5 October 2023. https://www.w3.org/TR/WCAG22/

    2.  W3C (2023). Understanding Success Criterion 1.4.10: Reflow.
        https://www.w3.org/WAI/WCAG22/Understanding/reflow.html


Change log:
    v1.0 (2026-12-09)
      * Initial implementation (UIM), addresses upstream issue #11
"""

import re
from typing import Any

from uim.common import dom_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"


def parse_viewport(content: str | None) -> dict[str, str]:
    """Parse the content attribute of a viewport meta element into lower-case key/value pairs."""
    if not content:
        return {}
    pairs = {}
    for part in re.split(r"[,;]", content):
        key, _, value = part.partition("=")
        if key.strip():
            pairs[key.strip().lower()] = value.strip().lower()
    return pairs


def zoom_disabled(viewport: dict[str, str]) -> bool:
    """True if the viewport declaration prevents zooming to 200%."""
    if viewport.get("user-scalable") in ("no", "0"):
        return True
    try:
        return float(viewport.get("maximum-scale", "inf")) < 2.0
    except ValueError:
        return False


class Metric(UIMMetricInterface):
    """
    Metric: Mobile viewport and reflow.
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

        Kwargs:
            gui_dom: DOM snapshot from uim.capture (required)

        Returns:
            Results (list of measures)
            - Viewport declares width=device-width (int, 0 or 1)
            - Horizontal overflow in CSS px (int, [0, +inf))
            - Zoom disabled (int, 0 or 1)
        """
        dom = dom_utils.require_dom(gui_dom)
        viewport = parse_viewport(dom.get("viewport_meta"))
        width = viewport.get("width", "").replace(" ", "")
        overflow = max(0, int(round(dom["scroll_width"] - dom["client_width"])))
        return [
            int(width == "device-width"),
            overflow,
            int(zoom_disabled(viewport)),
        ]
