"""
Metric:
    Text contrast


Description:
    Contrast ratio between the visible text in the first viewport and its
    background, following the WCAG 2.2 definition of contrast ratio and
    relative luminance.

    The text color comes from the computed style of each text node. The
    background is the most frequent color of the rendered screenshot inside
    the bounding box of the text, so overlays, positioned backgrounds, and
    flat background images are handled. If no color covers at least half of
    the box (text on photographs or gradients), the background is
    undetermined and the text is excluded from the shares; their share is
    reported separately.

    Text is large if it is at least 24 CSS px, or at least 18.67 CSS px and
    bold (font weight 700 or more).
    - Success Criterion 1.4.3 Contrast (Minimum), Level AA: 4.5:1, or 3:1 for
      large text.
    - Success Criterion 1.4.6 Contrast (Enhanced), Level AAA: 7:1, or 4.5:1
      for large text.
    Exemptions for incidental text (inactive controls, decoration) and logos
    cannot be detected automatically and are not applied. Text opacity set on
    ancestors is not taken into account.


References:
    1.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C
        Recommendation, 5 October 2023. https://www.w3.org/TR/WCAG22/

    2.  Legge, G. E., Rubin, G. S., and Luebker, A. (1987). Psychophysics of
        Reading. V. The Role of Contrast in Normal Vision. Vision Research,
        27(7), 1165-1177. doi: https://doi.org/10.1016/0042-6989(87)90028-9

    3.  Hall, R. H. and Hanna, P. (2004). The Impact of Web Page
        Text-Background Colour Combinations on Readability, Retention,
        Aesthetics and Behavioural Intention. Behaviour & Information
        Technology, 23(3), 183-195.
        doi: https://doi.org/10.1080/01449290410001669932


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

LARGE_PX: float = 24.0  # 18 pt
LARGE_BOLD_PX: float = 18.66  # 14 pt
MIN_BACKGROUND_SHARE: float = 0.5

COLOR_FAIL_AA = (214, 39, 40)
COLOR_FAIL_AAA = (255, 127, 14)
COLOR_PASS = (44, 160, 44)
COLOR_UNDETERMINED = (127, 127, 127)


def relative_luminance(rgb: np.ndarray) -> np.ndarray:
    """WCAG 2.2 relative luminance of sRGB colors with channels in [0, 255]."""
    c = np.asarray(rgb, dtype=float) / 255.0
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return linear @ np.array([0.2126, 0.7152, 0.0722])


def contrast_ratio(rgb1: np.ndarray, rgb2: np.ndarray) -> np.ndarray:
    """WCAG 2.2 contrast ratio, in [1, 21]."""
    l1, l2 = relative_luminance(rgb1), relative_luminance(rgb2)
    return (np.maximum(l1, l2) + 0.05) / (np.minimum(l1, l2) + 0.05)


def dominant_color(pixels: np.ndarray) -> tuple[np.ndarray, float]:
    """Most frequent color of an (h, w, 3) array and the share of pixels it covers."""
    flat = pixels.reshape(-1, 3).astype(np.int32)
    packed = (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]
    values, counts = np.unique(packed, return_counts=True)
    top = int(np.argmax(counts))
    v = int(values[top])
    return np.array([v >> 16, (v >> 8) & 255, v & 255], dtype=float), counts[top] / packed.size


def is_large(text: dict[str, Any]) -> bool:
    size = text["font_size"]
    return size >= LARGE_PX or (size >= LARGE_BOLD_PX and text.get("font_weight", 400) >= 700)


class Metric(UIMMetricInterface):
    """
    Metric: Text contrast.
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
            gui_image: GUI image (PNG) encoded in Base64; must be the
                screenshot captured with the DOM snapshot (1 px = 1 CSS px)

        Kwargs:
            gui_dom: DOM snapshot from uim.capture (required)

        Returns:
            Results (list of measures)
            - Share of characters failing WCAG 2.2 SC 1.4.3 (AA) (float, [0, 1]; None without text)
            - Share of characters failing WCAG 2.2 SC 1.4.6 (AAA) (float, [0, 1]; None without text)
            - Median contrast ratio, weighted by characters (float, [1, 21]; None without text)
            - Share of characters with undetermined background (float, [0, 1]; None without text)
            - Visualization: red fails AA, orange fails AAA, green passes, grey undetermined (str)
        """
        dom = dom_utils.require_dom(gui_dom)
        pixels = image_utils.rgb_array(gui_image)
        height, width = pixels.shape[:2]
        img = image_utils.rgb_image(gui_image)
        draw = ImageDraw.Draw(img)

        chars, ratios, large, undetermined = [], [], [], 0.0
        for text in dom_utils.in_viewport(dom.get("texts", [])):
            color = text.get("color")
            if color is None or color[3] == 0:
                continue  # transparent text is not visible
            x0, y0 = max(0, int(np.floor(text["x"]))), max(0, int(np.floor(text["y"])))
            x1 = min(width, int(np.ceil(text["x"] + text["width"])))
            y1 = min(height, int(np.ceil(text["y"] + text["height"])))
            if x1 - x0 < 2 or y1 - y0 < 2:
                continue  # visually hidden text (for example screen-reader-only labels)
            background, share = dominant_color(pixels[y0:y1, x0:x1])
            box = (x0, y0, x1 - 1, y1 - 1)
            if share < MIN_BACKGROUND_SHARE:
                undetermined += text["chars"]
                draw.rectangle(box, outline=COLOR_UNDETERMINED, width=1)
                continue
            alpha = color[3]
            foreground = alpha * np.array(color[:3], dtype=float) + (1 - alpha) * background
            ratio = float(contrast_ratio(foreground, background))
            chars.append(text["chars"])
            ratios.append(ratio)
            large.append(is_large(text))
            aa, aaa = (3.0, 4.5) if large[-1] else (4.5, 7.0)
            outline = (
                COLOR_PASS if ratio >= aaa else COLOR_FAIL_AAA if ratio >= aa else COLOR_FAIL_AA
            )
            draw.rectangle(box, outline=outline, width=1)

        visualization = image_utils.to_png_image_base64(img)
        total = sum(chars) + undetermined
        if total == 0:
            return [None, None, None, None, visualization]
        undetermined_share = undetermined / total
        if not chars:
            return [None, None, None, undetermined_share, visualization]
        w = np.array(chars, dtype=float)
        r = np.array(ratios)
        big = np.array(large)
        fails_aa = r < np.where(big, 3.0, 4.5)
        fails_aaa = r < np.where(big, 4.5, 7.0)
        return [
            float(w[fails_aa].sum() / w.sum()),
            float(w[fails_aaa].sum() / w.sum()),
            dom_utils.weighted_median(r, w),
            float(undetermined_share),
            visualization,
        ]
