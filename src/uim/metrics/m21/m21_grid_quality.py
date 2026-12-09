#!/usr/bin/env python

"""
Metric:
    Grid quality


Description:
    Grid quality indicates the internal alignment of the various components
    or identifiable regions of the GUI with respect to each other.

    The code considers each GUI element as a visual block. This metric is
    calculated in two ways, by considering all blocks or only parent blocks.
    Parent blocks are those whose area is on top of another block area
    (child).

    Category: Visual complexity > Information organization > Layout quality.
    For details, see 'Grid quality' [1].


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1. Miniukovich, A. and De Angeli, A. (2015). Computation of Interface
       Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human
       Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM.
       doi: https://doi.org/10.1145/2702123.2702575

    2. Balinsky, H. (2006). Evaluating Interface Aesthetics: Measure of
       Symmetry. In Digital Publishing (Proc. SPIE Vol. 6076, 607608). SPIE.
       doi: https://doi.org/10.1117/12.642120


Implementation notes:
    The visual blocks are the UIED segments (text and non-text elements,
    see uim.segmentation), so the block detection differs from the one
    used in [1]. The pixel tolerances below and the variants without child
    elements are choices of the AIM implementation. Two blocks have the
    same size if their widths and heights each differ by at most twice the
    tolerance (4 px); block sizes are grouped transitively (connected
    components of this relation).


Change log:
    v1.1 (2026-12-09), modified for UIM by Mark Colley, 2026
      * GUI coverage is 0 for a GUI without segments (raised
        UnboundLocalError before)
      * Same-size relation computed with NumPy instead of set intersections
        of all tolerated shapes (same result)

    v1.0 (2022-08-05)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import numpy as np
from pydantic import HttpUrl
from scipy.sparse.csgraph import connected_components

# First-party modules
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.interfaces import UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Grid quality.
    """

    # Private constants
    _G2_PIXEL_TOLERANCE_ROW: int = 2  # 0 or positive
    _G2_PIXEL_TOLERANCE_COLUMN: int = 2  # 0 or positive

    _G3_PIXEL_TOLERANCE_WIDTH: int = 2  # 0 or positive
    _G3_PIXEL_TOLERANCE_HEIGHT: int = 2  # 0 or positive

    _G4_PIXEL_TOLERANCE_WIDTH: int = 2  # 0 or positive
    _G4_PIXEL_TOLERANCE_HEIGHT: int = 2  # 0 or positive

    _G5_PIXEL_TOLERANCE_VERTICAL: int = 2  # 0 or positive

    @staticmethod
    def blocks_without_children(segments: list) -> list:
        """
        Filter the elements that are not contained in another element.

        Args:
            segments: List of GUI elements

        Returns:
            Elements without a 'parent' key
        """
        return [element for element in segments if "parent" not in element]

    @classmethod
    def g1_num_visual_blocks(cls, gui_type, segments: list) -> tuple[int, int]:
        """
        Count the number of visual GUI blocks. For details, see G1 [1].

        Args:
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            segments: List of GUI elements

        Returns:
            - Number of visual GUI blocks (int, [0, +inf))
            - Number of visual GUI blocks - without children (int, [0, +inf))
        """
        # Based on [1], this metric should not apply for mobile GUIs
        if gui_type == GUI_TYPE_MOBILE:
            raise ValueError("The value of 'gui_type' cannot be 1 (mobile).")

        num_blocks: int = len(segments)
        num_blocks_woch: int = len(cls.blocks_without_children(segments))

        return num_blocks, num_blocks_woch

    @staticmethod
    def count_points(points: list[int], tolerance: int) -> int:
        """
        Count the number of points with tolerance distance from each other.

        Args:
            points: List of alignment points
            tolerance: Tolerance distance

        Returns:
            - Number of points with tolerance
        """
        if len(points) == 0:
            return 0

        # Alignment points with at least tolerance + 1 distance are added
        points = sorted(points)
        points_tol: list[int] = [points[0]]
        for p in points:
            if p - points_tol[-1] > tolerance:
                points_tol.append(p)

        return len(points_tol)

    @classmethod
    def g2_num_alignment_points(cls, gui_type, segments: list) -> tuple[int, int]:
        """
        Count the number of alignment points of GUI blocks. Due to
        segmentation errors, this code considers only points with tolerance
        distances from each other. For details, see G2 [1].

        Args:
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            segments: List of GUI elements

        Returns:
            - Number of alignment points (int, [0, +inf))
            - Number of alignment points - without children (int, [0, +inf))
        """
        # Based on [1], this metric should not apply for mobile GUIs
        if gui_type == GUI_TYPE_MOBILE:
            raise ValueError("The value of 'gui_type' cannot be 1 (mobile).")

        def num_align_points(elements: list) -> int:
            columns: list[int] = []
            rows: list[int] = []
            for element in elements:
                position = element["position"]
                columns.extend((position["column_min"], position["column_max"]))
                rows.extend((position["row_min"], position["row_max"]))
            return cls.count_points(
                points=rows, tolerance=cls._G2_PIXEL_TOLERANCE_ROW
            ) + cls.count_points(points=columns, tolerance=cls._G2_PIXEL_TOLERANCE_COLUMN)

        return num_align_points(segments), num_align_points(cls.blocks_without_children(segments))

    @staticmethod
    def same_size_relation(
        blocks: list, pixel_tolerance_width: int, pixel_tolerance_height: int
    ) -> np.ndarray:
        """
        Compute which blocks have the same size (considering the tolerance).

        Each block stands for all shapes (width + dw, height + dh) with
        |dw| <= pixel_tolerance_width and |dh| <= pixel_tolerance_height. Two
        blocks have the same size if these shape sets intersect.

        Args:
            blocks: List of GUI elements
            pixel_tolerance_width: Width pixel tolerance threshold
            pixel_tolerance_height: Height pixel tolerance threshold

        Returns:
            - Same-size relation of the blocks (np.ndarray, bool, (n, n)),
              False on the diagonal
        """
        sizes = np.array(
            [(element["width"], element["height"]) for element in blocks], dtype=np.int64
        ).reshape(-1, 2)
        difference = np.abs(sizes[:, None, :] - sizes[None, :, :])
        relation = (difference[..., 0] <= 2 * pixel_tolerance_width) & (
            difference[..., 1] <= 2 * pixel_tolerance_height
        )
        np.fill_diagonal(relation, False)
        return relation

    @classmethod
    def g3_num_block_sizes(cls, segments: list) -> tuple[int, int]:
        """
        Count the number of block sizes, grid proportionality. This code also
        supports tolerance because of segmentation errors. For details,
        see G3 [1].

        Args:
            segments: List of GUI elements

        Returns:
            - Number of block sizes (int, [0, +inf))
            - Number of block sizes - without children (int, [0, +inf))
        """

        def num_block_sizes(blocks: list) -> int:
            if len(blocks) == 0:
                return 0
            relation = cls.same_size_relation(
                blocks,
                pixel_tolerance_width=cls._G3_PIXEL_TOLERANCE_WIDTH,
                pixel_tolerance_height=cls._G3_PIXEL_TOLERANCE_HEIGHT,
            )
            # Compute the number of different block sizes the GUI has
            return int(connected_components(relation)[0])

        return num_block_sizes(segments), num_block_sizes(cls.blocks_without_children(segments))

    @staticmethod
    def coverage_mask(blocks: list, relation: np.ndarray, height: int, width: int) -> float:
        """
        Compute the GUI coverage of same size elements.

        Args:
            blocks: List of GUI elements
            relation: Same-size relation of the blocks
            height: Height of input GUI
            width: Width of input GUI

        Returns:
            - Proportion of the GUI covered by blocks that have at least one
              block of the same size (float, [0, 1])
        """
        covered = np.zeros((height, width), dtype=bool)
        for block, has_same_size in zip(blocks, relation.any(axis=1), strict=True):
            if has_same_size:
                position = block["position"]
                covered[
                    max(0, position["row_min"]) : max(0, position["row_max"]),
                    max(0, position["column_min"]) : max(0, position["column_max"]),
                ] = True

        return float(np.mean(covered))

    @classmethod
    def g4_gui_coverage(cls, segments: list, height, width) -> tuple[float, float]:
        """
        The proportion of GUI covered by same-size blocks (the cell coverage
        computation from [2]). This code computes the percentage coverage of
        GUI blocks with same size. In other words, it does not consider blocks
        with just one size appearance. For details, see G4 [1].

        Args:
            segments: List of GUI elements
            height: Height of input GUI
            width: Width of input GUI

        Returns:
            - GUI coverage (float, [0, 1])
            - GUI coverage - without children (float, [0, 1])
        """

        def gui_coverage(blocks: list) -> float:
            if len(blocks) == 0:
                return 0.0
            relation = cls.same_size_relation(
                blocks,
                pixel_tolerance_width=cls._G4_PIXEL_TOLERANCE_WIDTH,
                pixel_tolerance_height=cls._G4_PIXEL_TOLERANCE_HEIGHT,
            )
            return cls.coverage_mask(blocks, relation, height, width)

        return gui_coverage(segments), gui_coverage(cls.blocks_without_children(segments))

    @classmethod
    def g5_num_vertical_block_sizes(cls, segments: list) -> tuple[int, int]:
        """
        The number of vertical block sizes, i.e., vertical grid
        proportionality. This code computes the number of different heights
        for blocks in the GUI. For details, see G5 [1].

        Args:
            segments: List of GUI elements

        Returns:
            - Number of vertical block sizes (int, [0, +inf))
            - Number of vertical block sizes - without children (int, [0, +inf))
        """

        def num_vertical_sizes(blocks: list) -> int:
            return cls.count_points(
                [element["height"] for element in blocks],
                tolerance=cls._G5_PIXEL_TOLERANCE_VERTICAL,
            )

        return num_vertical_sizes(segments), num_vertical_sizes(
            cls.blocks_without_children(segments)
        )

    # Public methods
    @classmethod
    def execute_metric(
        cls,
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: HttpUrl | None = None,
    ) -> list[int | float | str] | None:
        """
        Execute the metric.

        Args:
            gui_image: GUI image (PNG) encoded in Base64

        Kwargs:
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            gui_segments: GUI segments (defaults to None)
            gui_url: GUI URL (defaults to None)

        Returns:
            Results (list of measures)
            - Number of visual GUI blocks (int, [0, +inf))
            - Number of visual GUI blocks - without children (int, [0, +inf))
            - Number of alignment points (int, [0, +inf))
            - Number of alignment points - without children (int, [0, +inf))
            - Number of block sizes (int, [0, +inf))
            - Number of block sizes - without children (int, [0, +inf))
            - GUI coverage (float, [0, 1])
            - GUI coverage - without children (float, [0, 1])
            - Number of vertical block sizes (int, [0, +inf))
            - Number of vertical block sizes - without children (int, [0, +inf))
        """
        # Get all elements
        if gui_segments is not None:
            segments: list = gui_segments["segments"]
            height, width = gui_segments["img_shape"][:2]
        else:
            raise ValueError("The value of 'gui_segments' cannot be 'None'.")

        # Based on [1], G1 and G2 metrics should not apply for mobile GUIs.
        # Compute (non-mobile) grid quality metrics
        g1: tuple[int, int] = cls.g1_num_visual_blocks(gui_type, segments)
        g2: tuple[int, int] = cls.g2_num_alignment_points(gui_type, segments)

        # Compute the rest of grid quality metrics
        g3: tuple[int, int] = cls.g3_num_block_sizes(segments)
        g4: tuple[float, float] = cls.g4_gui_coverage(segments, height, width)
        g5: tuple[int, int] = cls.g5_num_vertical_block_sizes(segments)

        return [
            g1[0],
            g1[1],
            g2[0],
            g2[1],
            g3[0],
            g3[1],
            g4[0],
            g4[1],
            g5[0],
            g5[1],
        ]
