#!/usr/bin/env python

"""
Metric:
    Layout aesthetics (Ngo et al.)


Description:
    The fourteen layout measures of Ngo et al. [1, 2]: balance,
    equilibrium, symmetry, sequence, cohesion, unity, proportion, simplicity,
    density, regularity, economy, homogeneity, rhythm, and order and
    complexity. Every measure is in [0, 1]; 1 is the most aesthetic value
    according to [1, 2]. The formulas follow [1] (symmetry, sequence,
    cohesion, regularity, homogeneity, rhythm) and [2] (balance,
    equilibrium, unity, proportion, simplicity, density, economy) and are
    implemented in uim.metrics.m28.ngo_measures. The later journal paper by
    the same authors (Information Sciences 152, 2003) was not available for
    verification. Deviations: symmetry sums the arctangent of the ratio in
    Eq. 9 of [1]; equilibrium has no factor n (Eqs. 5-7 in [2]); objects
    crossing an axis are split for balance, symmetry, sequence, and rhythm.

    Screen objects are the bounding boxes of the top-level elements of the
    UI segmentation, that is, elements without a parent. Children are
    excluded because their area is already part of their parent block, so
    counting both would count the same pixels twice. Boxes are clipped to
    the frame (the screenshot); boxes without area are dropped.

    Objects that cross a central axis of the frame are split at the axis for
    the side- and quadrant-based measures (balance, symmetry, sequence,
    rhythm). Each part counts as an object of its side or quadrant with its
    own center, size, and area. Homogeneity assigns each whole object to the
    quadrant of its center (integer counts, floor(n/4) as on p. 421 of [1]).
    Equilibrium, cohesion, proportion, unity, simplicity, regularity, and
    economy use the unsplit objects. One object gives regularity 0.5
    (Eq. 24 of [1]).

    Occupied area (sum of object areas in unity and density) is the area of
    the union of the objects, which equals the sum for non-overlapping
    objects and keeps both measures in [0, 1].

    Alignment points are the column starting points (left edges) and row
    starting points (top edges) of the objects, so that each object adds at
    most one point per direction, as the ranges of simplicity and regularity
    in [1] require. Coordinates within 2 px of each other count as one point
    (single linkage), as in the grid quality metric (m21); the same tolerance
    applies to object sizes and to spacings between consecutive starting
    points. n_spacing is the number of distinct spacings of columns and rows
    combined.

    Order and complexity is the mean of the other 13 measures.

    Category: Aesthetics > Layout.
    For details, see [1] and [2].


References:
    1.  Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2000). A method for
        determining the properties of multi-screen interfaces. International
        Journal of Applied Mathematics and Computer Science, 10(2), 413-427.

    2.  Ngo, D. C. L. and Byrne, J. G. (2001). Another look at a model for
        evaluating interface aesthetics. International Journal of Applied
        Mathematics and Computer Science, 11(2), 515-535.

    3.  Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2003). Modelling
        interface aesthetics. Information Sciences, 152, 25-46.
        doi: https://doi.org/10.1016/S0020-0255(02)00404-8
        The standard reference for the 14 measures. It was not available for
        verification; the equations follow [1] and [2].


License:
    MIT.


Change log:
    v1.1 (2026-12-09)
      * Regularity of one object is 0.5 (Eq. 24 of [1]), was 1.
      * Homogeneity uses integer object counts per quadrant and floor(n/4),
        as on p. 421 of [1].
      * The equations follow the two AMCS papers; the Information Sciences
        paper (2003) remains the standard reference.

    v1.0 (2026-12-09)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import numpy as np

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface
from uim.metrics.m28 import ngo_measures as ngo

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Layout aesthetics (Ngo et al.).
    """

    # Coordinates, sizes, and spacings within this distance are equal (px)
    _TOLERANCE: float = 2.0

    _N_RESULTS: int = 14

    @staticmethod
    def top_level_boxes(segments: list[dict[str, Any]], width: int, height: int) -> np.ndarray:
        """
        Bounding boxes of the top-level elements, clipped to the frame.

        Args:
            segments: GUI elements of the segmentation
            width: Frame width (px)
            height: Frame height (px)

        Returns:
            Array of shape (n, 4) with columns x0, y0, x1, y1 (x1 and y1 exclusive)
        """
        boxes = np.array(
            [
                [
                    s["position"]["column_min"],
                    s["position"]["row_min"],
                    s["position"]["column_max"],
                    s["position"]["row_max"],
                ]
                for s in segments
                if s.get("parent") is None
            ],
            dtype=float,
        ).reshape(-1, 4)
        boxes = np.clip(boxes, 0, [width, height, width, height])
        keep = (boxes[:, 2] > boxes[:, 0]) & (boxes[:, 3] > boxes[:, 1])
        return boxes[keep]

    @staticmethod
    def union_area(boxes: np.ndarray, width: int, height: int) -> int:
        """Area of the union of boxes, rasterized on the pixel grid (2-D difference array)."""
        b = np.rint(boxes).astype(np.intp)
        diff = np.zeros((height + 1, width + 1), dtype=np.int32)
        np.add.at(diff, (b[:, 1], b[:, 0]), 1)
        np.add.at(diff, (b[:, 1], b[:, 2]), -1)
        np.add.at(diff, (b[:, 3], b[:, 0]), -1)
        np.add.at(diff, (b[:, 3], b[:, 2]), 1)
        coverage = diff.cumsum(axis=0).cumsum(axis=1)[:height, :width]
        return int(np.count_nonzero(coverage))

    @staticmethod
    def split_at_axes(boxes: np.ndarray, xc: float, yc: float) -> tuple[np.ndarray, np.ndarray]:
        """
        Split boxes at the central axes of the frame.

        Returns:
            Parts with columns x0, y0, x1, y1 and the index of the box of each part
        """
        n = boxes.shape[0]
        # Quadrant limits for UL, UR, LL, LR (x limits may exceed the frame; boxes are clipped)
        q_x0 = np.array([-np.inf, xc, -np.inf, xc])
        q_x1 = np.array([xc, np.inf, xc, np.inf])
        q_y0 = np.array([-np.inf, -np.inf, yc, yc])
        q_y1 = np.array([yc, yc, np.inf, np.inf])
        parts = np.stack(
            [
                np.maximum(boxes[:, [0]], q_x0),
                np.maximum(boxes[:, [1]], q_y0),
                np.minimum(boxes[:, [2]], q_x1),
                np.minimum(boxes[:, [3]], q_y1),
            ],
            axis=-1,
        ).reshape(-1, 4)
        owner = np.repeat(np.arange(n), 4)
        keep = (parts[:, 2] > parts[:, 0]) & (parts[:, 3] > parts[:, 1])
        return parts[keep], owner[keep]

    # Public methods
    @classmethod
    def execute_metric(
        cls,
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
    ) -> list[MetricValue]:
        """
        Execute the metric.

        Args:
            gui_image: GUI image (PNG) encoded in Base64

        Kwargs:
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            gui_segments: GUI segments (required)
            gui_url: GUI URL (not used)

        Returns:
            Results (list of measures, each float in [0, 1]; all None without objects)
            - Balance
            - Equilibrium
            - Symmetry
            - Sequence
            - Cohesion
            - Unity
            - Proportion
            - Simplicity
            - Density
            - Regularity
            - Economy
            - Homogeneity
            - Rhythm
            - Order and complexity
        """
        if gui_segments is None:
            raise ValueError("The value of 'gui_segments' cannot be 'None'.")
        if gui_segments.get("img_shape") is not None:
            height, width = (int(v) for v in gui_segments["img_shape"][:2])
        else:
            width, height = image_utils.image_size(gui_image)

        boxes = cls.top_level_boxes(gui_segments.get("segments", []), width, height)
        n = boxes.shape[0]
        if n == 0:
            return [None] * cls._N_RESULTS

        xc, yc = width / 2.0, height / 2.0
        frame_area = float(width * height)

        # Objects
        x0, y0, x1, y1 = boxes.T
        obj_w, obj_h = x1 - x0, y1 - y0
        obj_area = obj_w * obj_h
        obj_cx, obj_cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0

        # Layout (bounding box of all objects) and occupied area
        layout_w = x1.max() - x0.min()
        layout_h = y1.max() - y0.min()
        occupied = float(cls.union_area(boxes, width, height))

        # Parts of objects split at the central axes
        parts, _ = cls.split_at_axes(boxes, xc, yc)
        p_w, p_h = parts[:, 2] - parts[:, 0], parts[:, 3] - parts[:, 1]
        p_area = p_w * p_h
        p_cx, p_cy = (parts[:, 0] + parts[:, 2]) / 2.0, (parts[:, 1] + parts[:, 3]) / 2.0
        p_quadrant = ngo.quadrant_index(p_cx, p_cy, xc, yc)

        # Alignment points, spacings, and sizes
        n_vap, col_starts = ngo.count_groups(x0, cls._TOLERANCE)
        n_hap, row_starts = ngo.count_groups(y0, cls._TOLERANCE)
        spacings = np.concatenate([np.diff(col_starts), np.diff(row_starts)])
        n_spacing, _ = ngo.count_groups(spacings, cls._TOLERANCE)
        n_sizes = ngo.count_size_groups(obj_w, obj_h, cls._TOLERANCE)

        measures = [
            ngo.balance(p_cx, p_cy, p_area, xc, yc),
            ngo.equilibrium(obj_cx, obj_cy, obj_area, width, height),
            ngo.symmetry(p_cx, p_cy, p_w, p_h, xc, yc),
            ngo.sequence(p_area, p_quadrant),
            ngo.cohesion(obj_w, obj_h, layout_w, layout_h, width, height),
            ngo.unity(n, n_sizes, occupied, float(layout_w * layout_h), frame_area),
            ngo.proportion(obj_w, obj_h, layout_w, layout_h),
            ngo.simplicity(n_vap, n_hap, n),
            ngo.density(occupied, frame_area),
            ngo.regularity(n_vap, n_hap, n_spacing, n),
            ngo.economy(n_sizes),
            ngo.homogeneity(np.bincount(ngo.quadrant_index(obj_cx, obj_cy, xc, yc), minlength=4)),
            ngo.rhythm(p_cx, p_cy, p_area, xc, yc),
        ]
        measures.append(float(np.mean(measures)))
        return [float(m) for m in measures]
