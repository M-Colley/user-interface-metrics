"""
Metric:
    Alignment


Description:
    Alignment and layout complexity of the layout boxes (text blocks, media,
    controls, and containers) in the first viewport.

    Layout complexity follows Bonsiepe (1968), as computed by Comber and
    Maltby (1997): C = -N * sum(p_i * log2 p_i), with N the number of
    objects and p_i the share of objects in class i. Classes are the unique
    values, rounded to CSS pixels, of the left position, top position, width,
    and height. C grows with N. UIM sums C over the four properties and
    divides by N to compare pages. Comber and Maltby (1997) found no
    monotonic relation between complexity and the rankings of 30 users, so
    the value is descriptive. Tullis (1983) describes layout complexity as
    one of four characteristics of alphanumeric displays.

    The number of distinct left edges corresponds to the gridedness of
    SHERLOCK, which counts stacks of identical coordinates (Mahajan and
    Shneiderman, 1997). The authors report that they found no satisfactory
    misalignment metric.

    A near miss is a pair of boxes whose left, right, top, or bottom edges
    differ by more than 1 and at most 3 CSS pixels. Offsets of 1 px or less
    can come from fractional layout and are ignored. A pair that is aligned
    within 0.5 px on the start, center, or end line of an axis is aligned on
    that axis; centered icons next to text are an example. Left and right
    edges are compared for boxes with a vertical gap of at most 200 px, top
    and bottom edges for boxes with a horizontal gap of at most 200 px.
    Edges outside the viewport or on its border are skipped, and so are
    pairs in which one box contains the other. Media boxes that abut another
    media box of the same size (map tiles, image mosaics) are excluded from
    all results. The near-miss rule is a heuristic without validation.
    Intended offsets of 2 or 3 px, for example from borders, are reported
    as well.


References:
    1.  Bonsiepe, G. (1968). A Method of Quantifying Order in Typographic
        Design. Journal of Typographic Research, 2(3), 203-220.
        https://journals.uc.edu/index.php/vl/article/view/5026

    2.  Tullis, T. S. (1983). The Formatting of Alphanumeric Displays: A
        Review and Analysis. Human Factors, 25(6), 657-682.
        doi: https://doi.org/10.1177/001872088302500604

    3.  Comber, T., and Maltby, J. R. (1997). Layout Complexity: Does It
        Measure Usability? In Human-Computer Interaction INTERACT '97,
        pp. 623-626. Springer.
        doi: https://doi.org/10.1007/978-0-387-35175-9_109

    4.  Mahajan, R., and Shneiderman, B. (1997). Visual and Textual
        Consistency Checking Tools for Graphical User Interfaces. IEEE
        Transactions on Software Engineering, 23(11), 722-735.
        doi: https://doi.org/10.1109/32.637386


Change log:
    v1.0 (2026-12-09)
      * Initial implementation (UIM)
"""

from collections import Counter
from collections.abc import Sequence
from typing import Any

import numpy as np
from PIL import ImageDraw

from uim.common import dom_utils, image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"

COLOR_NEAR_MISS = (214, 39, 40)
COLOR_OTHER = (200, 200, 200)
ALIGN_TOLERANCE_PX: float = 0.5
CONTAINMENT_SLACK = 1.0


def bonsiepe_complexity(values: Sequence[float]) -> float:
    """
    Layout complexity C = -N * sum(p_i * log2 p_i) of Bonsiepe (1968).

    Classes are the unique values rounded to integers. Returns 0 for fewer
    than 2 values.
    """
    n = len(values)
    if n < 2:
        return 0.0
    counts = np.array(list(Counter(int(round(v)) for v in values).values()), dtype=float)
    p = counts / n
    return float(-n * np.sum(p * np.log2(p)))


def tiles(boxes: list[dict[str, Any]], tolerance: float = ALIGN_TOLERANCE_PX) -> set[int]:
    """
    Indices of media boxes that abut another media box of the same size.

    Map tiles and image mosaics form one continuous picture. Their edges are
    not layout edges.
    """
    media = [i for i, b in enumerate(boxes) if b.get("kind") == "media"]
    found: set[int] = set()
    for k, i in enumerate(media):
        a = boxes[i]
        for j in media[k + 1 :]:
            b = boxes[j]
            if (
                abs(a["width"] - b["width"]) > tolerance
                or abs(a["height"] - b["height"]) > tolerance
            ):
                continue
            row = (
                abs(a["y"] - b["y"]) <= tolerance
                and min(abs(a["x"] + a["width"] - b["x"]), abs(b["x"] + b["width"] - a["x"]))
                <= tolerance
            )
            column = (
                abs(a["x"] - b["x"]) <= tolerance
                and min(abs(a["y"] + a["height"] - b["y"]), abs(b["y"] + b["height"] - a["y"]))
                <= tolerance
            )
            if row or column:
                found |= {i, j}
    return found


def near_misses(
    boxes: list[dict[str, Any]],
    low: float = 1.0,
    high: float = 3.0,
    reach: float = 200.0,
    viewport: tuple[float, float] | None = None,
    tolerance: float = ALIGN_TOLERANCE_PX,
) -> list[tuple[int, int, str, float]]:
    """
    Pairs of boxes with nearly aligned edges.

    Returns tuples (i, j, edge, offset) with i < j and at most one tuple per
    pair and axis. ``edge`` is "left" or "right" (horizontal axis) or "top"
    or "bottom" (vertical axis). ``offset`` is the signed edge position of
    box j minus box i, with low < |offset| <= high in CSS px. Pairs aligned
    within ``tolerance`` on one of the three lines of an axis (start,
    center, end) are aligned on that axis and skipped. Horizontal edges count
    only for boxes whose vertical gap is at most ``reach``, vertical edges
    only for boxes whose horizontal gap is at most ``reach``. Edges outside
    the viewport or on its border are not visible layout edges and are
    skipped. Pairs in which one box contains the other (1 px slack) are
    skipped. Box coordinates are divided by the ``page_scale`` of the box
    (default 1).
    """
    n = len(boxes)
    if n < 2:
        return []
    scale = np.array([float(b.get("page_scale") or 1.0) for b in boxes])
    b = dom_utils.boxes(boxes) / scale[:, None]
    x0, y0, x1, y1 = b.T
    width, height = viewport if viewport else (np.inf, np.inf)
    axes = (
        (("left", x0, width), ("right", x1, width)),
        (("top", y0, height), ("bottom", y1, height)),
    )
    lines = ((x0, (x0 + x1) / 2, x1), (y0, (y0 + y1) / 2, y1))
    visible = [
        [(pos > tolerance) & (pos < limit - tolerance) for _, pos, limit in edges] for edges in axes
    ]
    s = CONTAINMENT_SLACK
    result: list[tuple[int, int, str, float]] = []
    for i in range(n - 1):
        j = np.arange(i + 1, n)
        i_in_j = (
            (x0[i] >= x0[j] - s)
            & (y0[i] >= y0[j] - s)
            & (x1[i] <= x1[j] + s)
            & (y1[i] <= y1[j] + s)
        )
        j_in_i = (
            (x0[j] >= x0[i] - s)
            & (y0[j] >= y0[i] - s)
            & (x1[j] <= x1[i] + s)
            & (y1[j] <= y1[i] + s)
        )
        ok = ~(i_in_j | j_in_i)
        v_gap = np.maximum(0, np.maximum(y0[i], y0[j]) - np.minimum(y1[i], y1[j]))
        h_gap = np.maximum(0, np.maximum(x0[i], x0[j]) - np.minimum(x1[i], x1[j]))
        for axis, gap in ((0, v_gap), (1, h_gap)):
            aligned = np.zeros(len(j), dtype=bool)
            for line in lines[axis]:
                aligned |= np.abs(line[j] - line[i]) <= tolerance
            free = ok & ~aligned & (gap <= reach)
            reported = np.zeros(len(j), dtype=bool)
            for e, (edge, pos, _) in enumerate(axes[axis]):
                off = pos[j] - pos[i]
                hit = (
                    free
                    & ~reported
                    & visible[axis][e][i]
                    & visible[axis][e][j]
                    & (np.abs(off) > low)
                    & (np.abs(off) <= high)
                )
                reported |= hit
                for k in np.flatnonzero(hit):
                    result.append((i, int(j[k]), edge, float(off[k])))
    return result


class Metric(UIMMetricInterface):
    """
    Metric: Alignment.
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
            - Number of layout boxes in the viewport (int, [0, +inf))
            - Layout complexity per box in CSS px classes (float; None without boxes)
            - Distinct left edges (int, [0, +inf))
            - Share of boxes in a near-miss pair (float, [0, 1]; None without boxes)
            - Near misses (str)
            - Visualization: red boxes in near-miss pairs, gray others (str)
        """
        dom = dom_utils.require_dom(gui_dom, "boxes")
        scale = float(dom.get("page_scale") or 1.0)
        boxes = [b for b in dom["boxes"] if b.get("in_viewport")]
        scaled = [
            {**b, **{k: b[k] / scale for k in ("x", "y", "width", "height")}, "page_scale": 1.0}
            for b in boxes
        ]
        drop = tiles(scaled)
        boxes = [b for i, b in enumerate(boxes) if i not in drop]
        scaled = [b for i, b in enumerate(scaled) if i not in drop]
        n = len(boxes)
        vp = dom.get("viewport") or {}
        viewport = (float(vp["width"]), float(vp["height"])) if vp.get("width") else None
        pairs = near_misses(scaled, viewport=viewport)

        img = image_utils.rgb_image(gui_image)
        draw = ImageDraw.Draw(img)
        flagged = {i for p in pairs for i in p[:2]}
        for i, b in enumerate(boxes):
            if i not in flagged:
                x0, y0 = b["x"], b["y"]
                draw.rectangle((x0, y0, x0 + b["width"], y0 + b["height"]), outline=COLOR_OTHER)
        for i in sorted(flagged):
            b = boxes[i]
            x0, y0 = b["x"], b["y"]
            x1, y1 = x0 + b["width"], y0 + b["height"]
            draw.rectangle(
                (x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)), outline=COLOR_NEAR_MISS, width=2
            )
        for i, j, edge, _ in pairs:
            for b in (boxes[i], boxes[j]):
                x0, y0 = b["x"], b["y"]
                x1, y1 = x0 + b["width"], y0 + b["height"]
                if edge == "left":
                    draw.line((x0, y0, x0, y1), fill=COLOR_NEAR_MISS, width=1)
                elif edge == "right":
                    draw.line((x1, y0, x1, y1), fill=COLOR_NEAR_MISS, width=1)
                elif edge == "top":
                    draw.line((x0, y0, x1, y0), fill=COLOR_NEAR_MISS, width=1)
                else:
                    draw.line((x0, y1, x1, y1), fill=COLOR_NEAR_MISS, width=1)

        details = []
        for i, j, edge, off in pairs:
            a, c = scaled[i], scaled[j]
            details.append(
                f"{edge} edge: {a.get('tag', 'box')} at ({a['x']:.0f}, {a['y']:.0f}) "
                f"vs {c.get('tag', 'box')} at ({c['x']:.0f}, {c['y']:.0f}), {abs(off):.1f} px"
            )
        text = dom_utils.join_details(details)

        if n == 0:
            return [0, None, 0, None, "", image_utils.to_png_image_base64(img)]
        props = [[b[k] for b in scaled] for k in ("x", "y", "width", "height")]
        complexity = sum(bonsiepe_complexity(p) for p in props) / n
        return [
            n,
            float(complexity),
            len({int(round(v)) for v in props[0]}),
            len(flagged) / n,
            text,
            image_utils.to_png_image_base64(img),
        ]
