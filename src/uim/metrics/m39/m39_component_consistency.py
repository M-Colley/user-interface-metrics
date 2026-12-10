"""
Metric:
    Component consistency


Description:
    Consistency of the size of buttons and form fields in the rendered
    document. The metric counts distinct button heights, distinct form field
    heights, distinct corner radii, and button labels that appear with
    different sizes. It also counts near-duplicate heights: adjacent height
    clusters less than 15 % apart.

    Heights within 1 CSS pixel form one cluster. Up to 3 distinct heights
    count as good, 4 as normal, and 5 or more as bad. Design systems
    differ: the Material Design 3 baseline has one button height (40 dp), and
    IBM Carbon defines six (24, 32, 40, 48, 64, and 80 px). The Apple Human
    Interface Guidelines recommend style to distinguish the preferred
    choice, because adjacent buttons of different sizes can look
    inconsistent. Grudin (1989) argues that consistency is an
    unreliable design guide, so a high count is a hint and no defect.

    The step between two adjacent clusters is the difference of their
    smallest heights relative to the lower one. The limit of 15 % for
    near-duplicates lies below the smallest step between adjacent button
    sizes in Bootstrap 5.3 (23 %: 31, 38, and 48 px) and IBM Carbon (20 %:
    40 and 48 px). The limits for distinct and near-duplicate heights are
    UIM conventions without empirical validation.

    Buttons with a height between 12 and 96 CSS pixels are used, including
    disabled buttons, icon-only buttons, and buttons outside the viewport.
    The check for labels follows the button concordance of SHERLOCK (Mahajan
    and Shneiderman, 1997), which lists every button with its size and flags
    variants. SHERLOCK applies no tolerance. UIM uses 1 px for the height and
    0.5 px for the font size.


References:
    1.  Mahajan, R., and Shneiderman, B. (1997). Visual and Textual
        Consistency Checking Tools for Graphical User Interfaces. IEEE
        Transactions on Software Engineering, 23(11), 722-735.
        doi: https://doi.org/10.1109/32.637386

    2.  Nielsen, J. (1994). Enhancing the Explanatory Power of Usability
        Heuristics. In Proceedings of CHI '94, pp. 152-158. ACM.
        doi: https://doi.org/10.1145/191666.191729

    3.  Grudin, J. (1989). The Case Against User Interface Consistency.
        Communications of the ACM, 32(10), 1164-1173.
        doi: https://doi.org/10.1145/67933.67934

    4.  IBM Carbon Design System. Button style.
        https://carbondesignsystem.com/components/button/style/

    5.  Apple. Human Interface Guidelines: Buttons.
        https://developer.apple.com/design/human-interface-guidelines/buttons

    6.  Bootstrap. Buttons (version 5.3).
        https://getbootstrap.com/docs/5.3/components/buttons/


Change log:
    v1.0 (2026-12-09)
      * Initial implementation (UIM)

    v1.1 (2026-12-10)
      * Near-duplicate heights (results 7 and 8)
      * Judgment bands for distinct heights: good up to 3, normal 4, bad from 5
      * Height summary with the step from the previous cluster
"""

import itertools
import math
from collections.abc import Sequence
from typing import Any

from PIL import ImageDraw

from uim.common import dom_utils, image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-10"
__version__ = "1.1"

GOOD_MAX_HEIGHTS: int = 3  # UIM convention
BAD_MIN_HEIGHTS: int = 5  # UIM convention
NEAR_DUPLICATE_PERCENT: float = 15.0  # UIM convention, below the Bootstrap 5.3 and Carbon steps
TOLERANCE_PX: float = 1.0
FONT_TOLERANCE_PX: float = 0.5
MIN_BUTTON_HEIGHT: float = 12.0
MAX_BUTTON_HEIGHT: float = 96.0

PALETTE = [
    (31, 119, 180),
    (255, 127, 14),
    (44, 160, 44),
    (214, 39, 40),
    (148, 103, 189),
    (140, 86, 75),
    (227, 119, 194),
    (23, 190, 207),
]


def cluster_values(values: Sequence[float], tolerance: float = TOLERANCE_PX) -> list[list[int]]:
    """
    Cluster values greedily.

    A cluster starts at the smallest unassigned value and takes every
    following value that is at most ``tolerance`` above that start. Returns
    index lists sorted by the start value of the cluster.
    """
    order = sorted(range(len(values)), key=lambda i: values[i])
    clusters: list[list[int]] = []
    start = None
    for i in order:
        if start is None or values[i] - start > tolerance:
            clusters.append([])
            start = values[i]
        clusters[-1].append(i)
    return clusters


def count_distinct(values: Sequence[float], tolerance: float = TOLERANCE_PX) -> int:
    """Number of clusters in ``values``."""
    return len(cluster_values(values, tolerance))


def height_judgment(count: int) -> str:
    """Judgment of a number of distinct heights: good, normal, or bad."""
    if count <= GOOD_MAX_HEIGHTS:
        return "good"
    return "bad" if count >= BAD_MIN_HEIGHTS else "normal"


def cluster_steps(
    values: Sequence[float], clusters: Sequence[Sequence[int]]
) -> list[tuple[float, float, float]]:
    """
    Steps between adjacent clusters as (lower start, upper start, step in %).

    The start of a cluster is its smallest value. The step is the difference
    of the two starts relative to the lower start. A lower start of 0 or less
    gives an infinite step.
    """
    starts = [min(values[i] for i in c) for c in clusters]
    return [
        (low, high, (high - low) / low * 100 if low > 0 else math.inf)
        for low, high in itertools.pairwise(starts)
    ]


def near_duplicates(values: Sequence[float], clusters: Sequence[Sequence[int]]) -> int:
    """Number of adjacent clusters less than NEAR_DUPLICATE_PERCENT apart."""
    return sum(step < NEAR_DUPLICATE_PERCENT for _, _, step in cluster_steps(values, clusters))


def distribution(values: Sequence[float], clusters: Sequence[Sequence[int]]) -> list[str]:
    """
    One entry per cluster: its start in whole px, its size, and the step from
    the previous cluster, for example "44 px: 2 (+10 %, near-duplicate)".
    Steps are rounded down, so every shown step below 15 % is a near-duplicate.
    """
    if not clusters:
        return []
    steps = [math.nan, *(step for _, _, step in cluster_steps(values, clusters))]
    entries = []
    for cluster, step in zip(clusters, steps, strict=True):
        entry = f"{_fmt(min(values[i] for i in cluster))} px: {len(cluster)}"
        if math.isfinite(step):
            note = ", near-duplicate" if step < NEAR_DUPLICATE_PERCENT else ""
            entry += f" (+{math.floor(step)} %{note})"
        entries.append(entry)
    return entries


def label_groups(buttons: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Buttons by case-folded, whitespace-collapsed label; buttons without a label are skipped."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for b in buttons:
        label = " ".join(str(b.get("text") or "").split()).casefold()
        if label:
            groups.setdefault(label, []).append(b)
    return groups


def size_text(buttons: list[dict[str, Any]]) -> str:
    """
    Distinct heights of ``buttons`` in whole CSS px, and their font sizes if
    these differ by more than FONT_TOLERANCE_PX, for example "21, 22 px;
    font 12, 14.1 px".
    """
    heights = sorted({round(float(b["css_height"])) for b in buttons})
    text = f"{', '.join(str(h) for h in heights)} px"
    fonts = [float(b["font_size"]) for b in buttons if b.get("font_size") is not None]
    if fonts and max(fonts) - min(fonts) > FONT_TOLERANCE_PX:
        text += f"; font {', '.join(f'{f:g}' for f in sorted({round(f, 1) for f in fonts}))} px"
    return text


def inconsistent_labels(
    buttons: list[dict[str, Any]], tolerance: float = TOLERANCE_PX
) -> dict[str, list[float]]:
    """
    Button labels that appear with different sizes.

    Labels are case-folded and whitespace-collapsed. A label is inconsistent
    if two or more buttons use it and their ``css_height`` spans more than
    ``tolerance`` or their ``font_size`` differs by more than 0.5 px. Maps
    the label to its sorted distinct heights.
    """
    result: dict[str, list[float]] = {}
    for label, group in label_groups(buttons).items():
        if len(group) < 2:
            continue
        heights = [float(b["css_height"]) for b in group]
        fonts = [float(b["font_size"]) for b in group if b.get("font_size") is not None]
        height_span = max(heights) - min(heights) > tolerance
        font_span = bool(fonts) and max(fonts) - min(fonts) > FONT_TOLERANCE_PX
        if height_span or font_span:
            result[label] = sorted(set(heights))
    return result


def _fmt(value: float) -> str:
    return f"{round(value):d}"


class Metric(UIMMetricInterface):
    """
    Metric: Component consistency.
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
            - Number of buttons (int, [0, +inf))
            - Distinct button heights (int; None without buttons)
            - Distinct form field heights (int; None without fields)
            - Labels with inconsistent button sizes (int, [0, +inf))
            - Distinct button corner radii (int; None without buttons)
            - Button heights and inconsistent labels (str)
            - Visualization: buttons in the viewport outlined per height cluster (str)
            - Near-duplicate button heights (int; None without buttons)
            - Near-duplicate form field heights (int; None without fields)
        """
        dom = dom_utils.require_dom(gui_dom, "buttons", "fields")
        buttons = [
            b
            for b in dom["buttons"]
            if MIN_BUTTON_HEIGHT <= float(b["css_height"]) <= MAX_BUTTON_HEIGHT
        ]
        fields = dom["fields"]
        heights = [float(b["css_height"]) for b in buttons]
        clusters = cluster_values(heights)
        inconsistent = inconsistent_labels(buttons)

        # Original spelling of the first button per label for display
        display: dict[str, str] = {}
        for b in buttons:
            text = " ".join(str(b.get("text") or "").split())
            display.setdefault(text.casefold(), text)

        parts = distribution(heights, clusters)
        if inconsistent:
            groups = label_groups(buttons)
            items = [f"{display[label]} ({size_text(groups[label])})" for label in inconsistent]
            parts += [f"Inconsistent: {items[0]}", *items[1:]]
        summary = dom_utils.join_details(parts)

        img = image_utils.rgb_image(gui_image)
        draw = ImageDraw.Draw(img)
        for k, cluster in enumerate(clusters):
            color = PALETTE[k % len(PALETTE)]
            label = f"{_fmt(min(heights[i] for i in cluster))} px"
            for i in cluster:
                b = buttons[i]
                if not b.get("in_viewport") or b.get("obscured"):
                    continue
                x0, y0 = b["x"], b["y"]
                x1, y1 = x0 + b["width"], y0 + b["height"]
                draw.rectangle((x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)), outline=color, width=2)
                draw.text((x0, max(0, y0 - 11)), label, fill=color)

        field_heights = [float(f["css_height"]) for f in fields]
        field_clusters = cluster_values(field_heights)
        return [
            len(buttons),
            len(clusters) if buttons else None,
            len(field_clusters) if fields else None,
            len(inconsistent),
            count_distinct([float(b.get("radius") or 0) for b in buttons]) if buttons else None,
            summary,
            image_utils.to_png_image_base64(img),
            near_duplicates(heights, clusters) if buttons else None,
            near_duplicates(field_heights, field_clusters) if fields else None,
        ]
