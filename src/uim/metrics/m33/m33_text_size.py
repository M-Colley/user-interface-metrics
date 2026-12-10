"""
Metric:
    Text size


Description:
    Computed font size of the visible text in the first viewport, weighted by
    the number of characters, from the rendered document.

    Small text is read more slowly and less accurately. Rello et al. (2016)
    found that larger font sizes increased readability and comprehension of
    web text, with 18 points or more performing best; Bernard et al. (2001)
    reported the same direction for older adults. Lighthouse flags text
    below 12 CSS pixels as illegible on mobile devices and fails a page when
    more than 40% of its text is smaller.


References:
    1.  Rello, L., Pielot, M., and Marcos, M.-C. (2016). Make It Big! The
        Effect of Font Size and Line Spacing on Online Readability. In
        Proceedings of CHI '16, pp. 3637-3648. ACM.
        doi: https://doi.org/10.1145/2858036.2858204

    2.  Bernard, M., Liao, C. H., and Mills, M. (2001). The Effects of Font
        Type and Size on the Legibility and Reading Time of Online Text by
        Older Adults. In CHI '01 Extended Abstracts, pp. 175-176. ACM.
        doi: https://doi.org/10.1145/634067.634173

    3.  Google (2024). Lighthouse: Document doesn't use legible font sizes.
        https://developer.chrome.com/docs/lighthouse/seo/font-size


Change log:
    v1.0 (2026-12-09)
      * Initial implementation (UIM)
"""

from typing import Any

import numpy as np

from uim.common import dom_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"

ILLEGIBLE_PX: float = 12.0
DEFAULT_PX: float = 16.0  # browser default font size


class Metric(UIMMetricInterface):
    """
    Metric: Text size.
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
            - Median font size in CSS px, weighted by characters (float; None without text)
            - Share of characters smaller than 12 CSS px (float, [0, 1]; None without text)
            - Share of characters smaller than 16 CSS px (float, [0, 1]; None without text)
            - Number of visible characters in the viewport (int)
        """
        dom = dom_utils.require_dom(gui_dom)
        texts = dom_utils.in_viewport(dom.get("texts", []))
        sizes = np.array([t["font_size"] for t in texts], dtype=float)
        chars = np.array([t["chars"] for t in texts], dtype=float)
        total = chars.sum()
        if total == 0:
            return [None, None, None, 0]
        return [
            dom_utils.weighted_median(sizes, chars),
            float(chars[sizes < ILLEGIBLE_PX].sum() / total),
            float(chars[sizes < DEFAULT_PX].sum() / total),
            int(total),
        ]
