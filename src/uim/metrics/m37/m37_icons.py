"""
Metric:
    Icons


Description:
    Accessibility and visual properties of the icons in the first viewport
    and of the icon-only controls on the page, computed from the DOM
    snapshot and the screenshot.

    Results:
    - Icon-only controls need an accessible name (WCAG 2.2 SC 1.1.1 and
      4.1.2). The name is approximated from the DOM (text content, aria
      attributes, title, alt text). Icon-only controls also benefit from a
      tooltip or a visible label (Wiedenbeck, 1999; Kendrick, 2019).
      Tooltips are detected from attributes and classes, and by hovering
      over up to 10 controls per page during capture. Controls that were not
      hovered and show no static tooltip are undetermined and excluded.
      Icon links with the same destination as a text link within 48 CSS px
      (for example a logo next to its name) have a visible label and are
      excluded from the tooltip share. Technique H2 of WCAG 2.2 recommends
      combining such adjacent links.
    - Informative icons need a contrast ratio of at least 3:1 against the
      adjacent color (WCAG 2.2 SC 1.4.11). The icon of an icon-only control
      is informative, also if it is hidden from assistive technology,
      because it is the only visual identification of the control. Other
      icons are informative if they are outside controls and not marked
      decorative. The metric uses the DOM paint
      colors when available. For images, masks, backgrounds, and icon fonts,
      it estimates the contrast from the screenshot: the background is the
      dominant color of a 2 px ring around the icon box, and the contrast is
      the 99th percentile of the per-pixel contrast ratios in the box. This
      percentile measures the ink of thin glyphs, which can cover less than
      10 % of a padded box (for example a close button of 30 px with a cross
      of 2 px strokes). Like the maximum over the DOM paints, it rates an
      icon of several colors by its strongest color. The estimate is
      undetermined for icons outside the viewport.
    - Perimetric complexity is the perimeter squared divided by the ink
      area of the icon (Pelli et al., 2006). Watson (2012) divides
      this value by 4 pi, which keeps the rank order. Ink coverage per pixel
      is the RGB distance from the background around the box, scaled by the
      99th percentile distance. The area is the sum of coverage and the
      perimeter the length of the 50 % coverage contours, including inner
      contours. Pixel counts underestimate the perimeter of thin strokes in
      small icons (Watson, 2012); the sub-pixel contours gave values within
      10 % of 4 pi for a disk and of 16 for a square rendered at 16 px.
    - Edge density is the share of pixels marked by the Canny detector
      (sigma 1) on the grayscale crop. Forsythe et al. (2003) found that
      edge information correlated with rated icon complexity (rs = .64).
      No threshold from the literature exists for either complexity
      measure. Byrne (1993) found that simple icons supported search better
      than complex icons. That study classified complexity in categories.
    - Inconsistent glyph names count icons (glyph keys) used with several
      names and names used with several icons on the page. Consistent
      identification of components with the same function is required
      across pages by WCAG 2.2 SC 3.2.4. The metric checks one page only.

    Concreteness, meaningfulness, familiarity, and semantic distance
    (McDougall et al., 1999) need human ratings and are not computed.
    McDougall et al. (2000) found that concreteness mainly affects the first
    use of an icon, while complexity effects persist.

    Limitations: The metric cannot judge whether a name describes the
    function. Icon detection covers inline SVGs, images, icon fonts, and CSS
    icons of 6 to 64 CSS px. Tooltips that need keyboard focus are not
    probed.


References:
    1.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C
        Recommendation, 5 October 2023. https://www.w3.org/TR/WCAG22/

    2.  McDougall, S. J. P., Curry, M. B., and de Bruijn, O. (1999).
        Measuring symbol and icon characteristics: Norms for concreteness,
        complexity, meaningfulness, familiarity, and semantic distance for
        239 symbols. Behavior Research Methods, Instruments, & Computers,
        31(3), 487-519.
        doi: https://doi.org/10.3758/BF03200730

    3.  McDougall, S. J. P., de Bruijn, O., and Curry, M. B. (2000).
        Exploring the effects of icon characteristics on user performance:
        The role of icon concreteness, complexity, and distinctiveness.
        Journal of Experimental Psychology: Applied, 6(4), 291-306.
        doi: https://doi.org/10.1037/1076-898X.6.4.291

    4.  Forsythe, A., Sheehy, N., and Sawey, M. (2003). Measuring icon
        complexity: An automated analysis. Behavior Research Methods,
        Instruments, & Computers, 35(2), 334-342.
        doi: https://doi.org/10.3758/BF03202562

    5.  Pelli, D. G., Burns, C. W., Farell, B., and Moore-Page, D. C.
        (2006). Feature detection and letter identification. Vision
        Research, 46(28), 4646-4674.
        doi: https://doi.org/10.1016/j.visres.2006.04.023

    6.  Watson, A. B. (2012). Perimetric complexity of binary digital
        images. The Mathematica Journal, 14.
        doi: https://doi.org/10.3888/tmj.14-5

    6.  Wiedenbeck, S. (1999). The use of icons and labels in an end user
        application program: An empirical study of learning and retention.
        Behaviour & Information Technology, 18(2), 68-82.
        doi: https://doi.org/10.1080/014492999119129

    7.  Kendrick, A. (2019, updated 2024). Tooltip Guidelines. Nielsen
        Norman Group. https://www.nngroup.com/articles/tooltip-guidelines/

    8.  Byrne, M. D. (1993). Using icons to find documents: Simplicity is
        critical. In Proceedings of INTERCHI '93, pp. 446-453. ACM.
        doi: https://doi.org/10.1145/169059.169369


Change log:
    v1.1 (2026-12-09)
      * Screenshot contrast uses the 99th percentile of the pixel contrast
        (was the 90th), so thin glyphs in padded boxes are measured.

    v1.0 (2026-12-09)
      * Initial implementation (UIM)
"""

import re
from collections import defaultdict
from typing import Any

import numpy as np
from PIL import ImageDraw
from skimage.color import rgb2gray
from skimage.feature import canny
from skimage.measure import find_contours

from uim.common import dom_utils, image_utils, wcag
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.1"

MIN_CONTRAST: float = 3.0  # WCAG 2.2 SC 1.4.11
INK_CONTRAST: float = 1.5
INK_PERCENTILE: float = 99  # pixel percentile that stands for the ink of an icon
MIN_CROP_PX: int = 8
CROP_MARGIN_PX: int = 2  # ring outside the icon box for the background estimate
MIN_INK_PIXELS: int = 4
MAX_NAMES: int = 20
LABEL_REACH_PX: float = 48.0  # CSS px between an icon link and a text link to the same URL

COLOR_NO_NAME = (214, 39, 40)
COLOR_NO_TOOLTIP = (255, 127, 14)
COLOR_LOW_CONTRAST = (148, 103, 189)
COLOR_PASS = (44, 160, 44)
COLOR_OTHER = (127, 127, 127)


def crop_icon(pixels: np.ndarray, icon: dict[str, Any], margin: int = 0) -> np.ndarray | None:
    """Screenshot crop of an icon box grown by ``margin`` px, clipped to the image; None if empty."""
    h, w = pixels.shape[:2]
    x0 = max(int(np.floor(icon["x"])) - margin, 0)
    y0 = max(int(np.floor(icon["y"])) - margin, 0)
    x1 = min(int(np.ceil(icon["x"] + icon["width"])) + margin, w)
    y1 = min(int(np.ceil(icon["y"] + icon["height"])) + margin, h)
    if x1 <= x0 or y1 <= y0:
        return None
    return pixels[y0:y1, x0:x1]


def icon_crop(pixels: np.ndarray, icon: dict[str, Any]) -> tuple[np.ndarray, np.ndarray] | None:
    """
    Crop of the icon box and the background color around it.

    Icons often fill their box, so the background is the dominant color of
    the ring just outside the box (``CROP_MARGIN_PX``).
    """
    crop = crop_icon(pixels, icon)
    outer = crop_icon(pixels, icon, CROP_MARGIN_PX)
    if crop is None or outer is None:
        return None
    return crop, crop_background(outer, icon.get("background"))


def crop_background(crop: np.ndarray, fallback: Any = None) -> np.ndarray:
    """Dominant color of the 1 px border ring of a crop (fallback if the crop is too small)."""
    h, w = crop.shape[:2]
    if h < 3 or w < 3:
        if fallback is not None:
            return np.asarray(fallback[:3], dtype=float)
        return wcag.dominant_color(crop)[0]
    ring = np.concatenate([crop[0], crop[-1], crop[1:-1, 0], crop[1:-1, -1]])
    return wcag.dominant_color(ring.reshape(1, -1, 3))[0]


def paint_contrast(icon: dict[str, Any]) -> float | None:
    """Maximum contrast ratio of the DOM paints against the icon background."""
    bg = icon.get("background")
    paints = icon.get("paints") or []
    if bg is None or not paints:
        return None
    bg = np.asarray(bg[:3], dtype=float)
    ratios = []
    for p in paints:
        alpha = float(p[3]) if len(p) > 3 else 1.0
        composite = alpha * np.asarray(p[:3], dtype=float) + (1 - alpha) * bg
        ratios.append(float(wcag.contrast_ratio(composite, bg)))
    return max(ratios)


def icon_contrast(icon: dict[str, Any], pixels: np.ndarray) -> float | None:
    """Contrast ratio of an icon from its DOM paints or, if absent, from the screenshot."""
    ratio = paint_contrast(icon)
    if ratio is not None:
        return ratio
    if not icon.get("in_viewport") or icon.get("obscured"):
        return None
    cropped = icon_crop(pixels, icon)
    if cropped is None:
        return None
    crop, bg = cropped
    return float(np.percentile(wcag.contrast_ratio(crop, bg), INK_PERCENTILE))


def ink_coverage(crop: np.ndarray, background: np.ndarray) -> np.ndarray | None:
    """
    Ink coverage of each pixel in [0, 1]; None if the crop has no visible ink.

    Coverage is the RGB distance from the background divided by the 99th
    percentile distance in the crop. For a one-color icon this is the
    anti-aliasing coverage. Crops whose 99th percentile contrast ratio
    against the background is below 1.5 have no visible ink.
    """
    if np.percentile(wcag.contrast_ratio(crop, background), INK_PERCENTILE) < INK_CONTRAST:
        return None
    dist = np.linalg.norm(crop.astype(float) - np.asarray(background, dtype=float)[:3], axis=-1)
    return np.clip(dist / np.percentile(dist, INK_PERCENTILE), 0.0, 1.0)


def perimetric_complexity(crop: np.ndarray, background: np.ndarray | None = None) -> float | None:
    """
    Perimeter squared over ink area (Pelli et al., 2006); None without at least 4 px of ink.

    The area is the sum of ink coverage. The perimeter is the length of the
    50 % coverage contours (marching squares), inner contours included. The
    sub-pixel contours keep the estimate stable for icons of 16 px: a disk
    gives 4 pi and a square 16 within 10 %.
    """
    if background is None:
        background = crop_background(crop)
    coverage = ink_coverage(crop, background)
    if coverage is None:
        return None
    area = float(coverage.sum())
    if area < MIN_INK_PIXELS:
        return None
    contours = find_contours(np.pad(coverage, 1), 0.5)
    length = sum(float(np.hypot(*np.diff(c, axis=0).T).sum()) for c in contours)
    return length**2 / area


def edge_density(crop: np.ndarray) -> float:
    """Share of pixels marked by the Canny detector (sigma 1) on the grayscale crop."""
    return float(canny(rgb2gray(crop.astype(np.uint8)), sigma=1, mode="constant").mean())


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip().casefold()


def inconsistent_glyphs(controls: list[tuple[str, str]]) -> int:
    """Keys with two or more names plus names with two or more keys; input is (key, name) pairs."""
    names_by_key: dict[str, set[str]] = defaultdict(set)
    keys_by_name: dict[str, set[str]] = defaultdict(set)
    for key, name in controls:
        names_by_key[key].add(name)
        keys_by_name[name].add(key)
    return sum(len(v) > 1 for v in names_by_key.values()) + sum(
        len(v) > 1 for v in keys_by_name.values()
    )


def box_gap(a: dict[str, Any], b: dict[str, Any]) -> float:
    """Largest axis gap between two boxes in their pixel units; 0 if they touch or overlap."""
    dx = max(b["x"] - (a["x"] + a["width"]), a["x"] - (b["x"] + b["width"]), 0.0)
    dy = max(b["y"] - (a["y"] + a["height"]), a["y"] - (b["y"] + b["height"]), 0.0)
    return max(dx, dy)


def labeled_by_text_link(targets: list[dict[str, Any]], i: int, reach: float) -> bool:
    """True if a target with visible text links to the same URL within ``reach`` pixels."""
    href = targets[i].get("href")
    if not href:
        return False
    return any(
        j != i
        and t.get("href") == href
        and str(t.get("text") or "").strip()
        and box_gap(targets[i], t) <= reach
        for j, t in enumerate(targets)
    )


def share(flags: list[bool]) -> float | None:
    return float(np.mean(flags)) if flags else None


class Metric(UIMMetricInterface):
    """
    Metric: Icons.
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
            - Icons that are not obscured (int, [0, +inf))
            - Icon-only controls that are not obscured (int, [0, +inf))
            - Share of icon-only controls without accessible name (float, [0, 1]; None without controls)
            - Share of determined icon-only controls without tooltip (float, [0, 1]; None if none is determined)
            - Share of informative icons below 3:1 contrast (float, [0, 1]; None if none is determined)
            - Median perimetric complexity (float; None without suitable icons)
            - Median edge density (float, [0, 1]; None without suitable icons)
            - Glyphs with inconsistent names (int, [0, +inf))
            - Names of controls without tooltip (str)
            - Visualization: red no name, orange no tooltip, purple below 3:1, green passes, gray other (str)
        """
        dom = dom_utils.require_dom(gui_dom, "icons", "targets")
        icons = dom["icons"]
        targets = dom["targets"]
        pixels = image_utils.rgb_array(gui_image)

        controls = [
            i for i, t in enumerate(targets) if t.get("icon_only") and not t.get("obscured")
        ]
        visible_icons = [i for i, ic in enumerate(icons) if not ic.get("obscured")]

        no_name = {i for i in controls if not str(targets[i].get("name") or "").strip()}
        reach = LABEL_REACH_PX * float(dom.get("page_scale") or 1.0)
        determined = [
            i
            for i in controls
            if (targets[i].get("tooltip") is not None or targets[i].get("tooltip_probed"))
            and not labeled_by_text_link(targets, i, reach)
        ]
        no_tooltip = [i for i in determined if targets[i].get("tooltip") is None]

        # Icon of an icon-only control: the first icon inside the target
        control_icon = {
            targets[i].get("icon"): i for i in controls if targets[i].get("icon") is not None
        }

        def informative(k: int) -> bool:
            if k in control_icon:  # the only visual identification of the control
                return True
            return not icons[k].get("decorative") and icons[k].get("target") is None

        contrast: dict[int, float] = {}
        low_contrast: set[int] = set()
        for k in visible_icons:
            ratio = icon_contrast(icons[k], pixels)
            if ratio is None:
                continue
            contrast[k] = ratio
            if informative(k) and ratio < MIN_CONTRAST:
                low_contrast.add(k)
        informative_determined = [k for k in contrast if informative(k)]

        complexities, densities = [], []
        for k in visible_icons:
            ic = icons[k]
            if not ic.get("in_viewport"):
                continue
            cropped = icon_crop(pixels, ic)
            if cropped is None or min(cropped[0].shape[:2]) < MIN_CROP_PX:
                continue
            crop, bg = cropped
            densities.append(edge_density(crop))
            pc = perimetric_complexity(crop, bg)
            if pc is not None:
                complexities.append(pc)

        pairs = []
        for i in controls:
            k, name = targets[i].get("icon"), normalize_name(str(targets[i].get("name") or ""))
            key = icons[k].get("key") if k is not None else None
            if name and key:
                pairs.append((key, name))

        listed = [str(targets[i].get("name") or "").strip() or "(no name)" for i in no_tooltip]
        names = "; ".join(listed[:MAX_NAMES])
        if len(listed) > MAX_NAMES:
            names += f" and {len(listed) - MAX_NAMES} more"

        img = image_utils.rgb_image(gui_image)
        draw = ImageDraw.Draw(img)
        for k in visible_icons:
            ic = icons[k]
            if not ic.get("in_viewport"):
                continue
            i = control_icon.get(k)
            if i is not None and i in no_name:
                color = COLOR_NO_NAME
            elif i is not None and i in no_tooltip:
                color = COLOR_NO_TOOLTIP
            elif k in low_contrast:
                color = COLOR_LOW_CONTRAST
            elif i is not None:
                color = COLOR_PASS
            else:
                color = COLOR_OTHER
            x0, y0 = ic["x"], ic["y"]
            x1, y1 = x0 + ic["width"], y0 + ic["height"]
            draw.rectangle((x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)), outline=color, width=2)

        return [
            len(visible_icons),
            len(controls),
            share([i in no_name for i in controls]),
            share([i in no_tooltip for i in determined]),
            share([k in low_contrast for k in informative_determined]),
            float(np.median(complexities)) if complexities else None,
            float(np.median(densities)) if densities else None,
            inconsistent_glyphs(pairs),
            names,
            image_utils.to_png_image_base64(img),
        ]
