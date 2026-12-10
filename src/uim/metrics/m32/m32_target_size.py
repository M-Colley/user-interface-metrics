"""
Metric:
    Target size


Description:
    Size of the interactive targets (links, buttons, form controls, and
    elements with interactive ARIA roles) in the first viewport, measured in
    CSS pixels from the rendered document.

    Results follow WCAG 2.2:
    - Success Criterion 2.5.8 Target Size (Minimum), Level AA: a target
      passes if it is at least 24 x 24 CSS pixels, or if a circle with a
      diameter of 24 CSS pixels centered on its bounding box intersects
      neither another target nor the circle of another undersized target
      (spacing exception). Inline targets in sentences or paragraphs are
      exempt. The equivalent-control, user-agent, and essential exceptions
      cannot be detected automatically and are not applied. A small target
      nested in a larger target (for example a link in a clickable card)
      intersects it and fails. Targets covered by another element (a modal
      or banner) at their center are excluded.
    - Success Criterion 2.5.5 Target Size (Enhanced), Level AAA: at least
      44 x 44 CSS pixels (exceptions not applied).

    Smaller targets take longer to acquire and cause more errors (Fitts,
    1954; Parhi et al., 2006).


References:
    1.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C
        Recommendation, 5 October 2023. https://www.w3.org/TR/WCAG22/

    2.  Parhi, P., Karlson, A. K., and Bederson, B. B. (2006). Target Size
        Study for One-Handed Thumb Use on Small Touchscreen Devices. In
        Proceedings of MobileHCI '06, pp. 203-210. ACM.
        doi: https://doi.org/10.1145/1152215.1152260

    3.  Fitts, P. M. (1954). The Information Capacity of the Human Motor
        System in Controlling the Amplitude of Movement. Journal of
        Experimental Psychology, 47(6), 381-391.
        doi: https://doi.org/10.1037/h0055392


Change log:
    v1.0 (2026-12-09)
      * Initial implementation (UIM)
"""

from typing import Any

import numpy as np
from PIL import ImageDraw

from uim.common import dom_utils, image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"

MINIMUM: float = 24.0  # WCAG 2.2 SC 2.5.8 (AA)
ENHANCED: float = 44.0  # WCAG 2.2 SC 2.5.5 (AAA)

COLOR_FAIL = (214, 39, 40)
COLOR_BELOW_ENHANCED = (255, 127, 14)
COLOR_PASS = (44, 160, 44)


def minimum_target_failures(targets: list[dict[str, Any]]) -> np.ndarray:
    """
    Boolean mask of targets that fail WCAG 2.2 SC 2.5.8 (size and spacing).

    Inline targets never fail. The spacing check uses all targets in the
    list, including those outside the viewport.
    """
    b = dom_utils.boxes(targets)
    n = len(targets)
    if n == 0:
        return np.zeros(0, dtype=bool)
    w, h = b[:, 2] - b[:, 0], b[:, 3] - b[:, 1]
    inline = np.array([bool(t.get("inline")) for t in targets])
    undersized = ((w < MINIMUM) | (h < MINIMUM)) & ~inline
    centers = np.column_stack(((b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2))
    radius = MINIMUM / 2
    fails = np.zeros(n, dtype=bool)
    for i in np.flatnonzero(undersized):
        cx, cy = centers[i]
        # Distance from the circle center to every other target box
        dx = np.maximum(np.maximum(b[:, 0] - cx, 0), cx - b[:, 2])
        dy = np.maximum(np.maximum(b[:, 1] - cy, 0), cy - b[:, 3])
        hits_box = np.hypot(dx, dy) < radius
        # Circles of two undersized targets intersect if their centers are closer than 24 px
        hits_circle = undersized & (np.hypot(*(centers - centers[i]).T) < 2 * radius)
        hits_box[i] = hits_circle[i] = False
        fails[i] = bool(hits_box.any() or hits_circle.any())
    return fails


class Metric(UIMMetricInterface):
    """
    Metric: Target size.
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
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            gui_segments: GUI segments (unused)
            gui_url: GUI URL (unused)
            gui_dom: DOM snapshot from uim.capture (required)

        Returns:
            Results (list of measures)
            - Number of interactive targets in the viewport (int, [0, +inf))
            - Share of targets failing WCAG 2.2 SC 2.5.8 (float, [0, 1]; None without targets)
            - Share of targets smaller than 44 x 44 CSS px (float, [0, 1]; None without targets)
            - Median of the smaller target side in CSS px (float; None without targets)
            - Visualization: red fails SC 2.5.8, orange below 44 px, green 44 px or larger (str)
        """
        dom = dom_utils.require_dom(gui_dom)
        targets = [t for t in dom.get("targets", []) if not t.get("obscured")]
        fails_all = minimum_target_failures(targets)
        visible = np.array([bool(t.get("in_viewport")) for t in targets], dtype=bool)
        b = dom_utils.boxes(targets)
        short_side = np.minimum(b[:, 2] - b[:, 0], b[:, 3] - b[:, 1])

        img = image_utils.rgb_image(gui_image)
        draw = ImageDraw.Draw(img)
        for i in np.flatnonzero(visible):
            if fails_all[i]:
                color = COLOR_FAIL
            elif short_side[i] < ENHANCED:
                color = COLOR_BELOW_ENHANCED
            else:
                color = COLOR_PASS
            x0, y0, x1, y1 = b[i]
            draw.rectangle((x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)), outline=color, width=2)

        n = int(visible.sum())
        if n == 0:
            return [0, None, None, None, image_utils.to_png_image_base64(img)]
        sizes = short_side[visible]
        return [
            n,
            float(fails_all[visible].mean()),
            float((sizes < ENHANCED).mean()),
            float(np.median(sizes)),
            image_utils.to_png_image_base64(img),
        ]
