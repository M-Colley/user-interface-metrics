"""
Helpers for metrics that analyze a DOM snapshot (see :mod:`uim.capture`).
"""

from collections.abc import Sequence
from typing import Any

import numpy as np


def require_dom(gui_dom: dict[str, Any] | None, *fields: str) -> dict[str, Any]:
    """
    Return the DOM snapshot or raise a ValueError if the input has none.

    ``fields`` names collections that the metric needs. Snapshots of older UIM
    versions lack the collections added in snapshot version 2 (icons, buttons,
    and others); the error then asks for a new capture.
    """
    if not gui_dom:
        raise ValueError("This metric needs a DOM snapshot; evaluate a URL instead of an image")
    missing = [f for f in fields if f not in gui_dom]
    if missing:
        raise ValueError(
            f"The DOM snapshot lacks {', '.join(missing)}; capture the page again with UIM 3.0"
        )
    return gui_dom


def boxes(items: list[dict[str, Any]]) -> np.ndarray:
    """Bounding boxes as an (n, 4) float array of x0, y0, x1, y1 in CSS pixels."""
    if not items:
        return np.zeros((0, 4))
    arr = np.array([[i["x"], i["y"], i["width"], i["height"]] for i in items], dtype=float)
    arr[:, 2] += arr[:, 0]
    arr[:, 3] += arr[:, 1]
    return arr


def in_viewport(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Items whose bounding box intersects the initial viewport and that are not obscured."""
    return [i for i in items if i.get("in_viewport") and not i.get("obscured")]


def weighted_median(values: np.ndarray, weights: np.ndarray) -> float | None:
    """Median of ``values`` weighted by ``weights`` (for example font size per character)."""
    if values.size == 0 or weights.sum() <= 0:
        return None
    order = np.argsort(values)
    cumulative = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(cumulative, 0.5 * cumulative[-1])])


# Length of the detail strings of DOM metrics (str results)
MAX_DETAIL_CHARS: int = 480


def join_details(entries: Sequence[str], max_chars: int = MAX_DETAIL_CHARS) -> str:
    """
    Join detail entries with "; " up to about ``max_chars`` characters.

    Cuts between entries, never inside one, and appends "and N more" for the
    entries left out. The first entry is always shown.
    """
    shown: list[str] = []
    length = 0
    for entry in entries:
        if shown and length + len(entry) > max_chars:
            break
        shown.append(entry)
        length += len(entry) + 2
    rest = len(entries) - len(shown)
    return "; ".join(shown) + (f"; and {rest} more" if rest else "")
