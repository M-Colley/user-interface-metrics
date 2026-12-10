#!/usr/bin/env python

"""
Metric:
    Quadtree decomposition


Description:
    Quadtree decomposition (QTD) of the screenshot into blocks of homogeneous
    color [2, 3], and the balance, symmetry, and equilibrium of the leaf
    blocks according to Ngo et al. [1]. The number of leaves indicates visual
    complexity [2, 3].

    Decomposition: a block is split into four quadrants if it is at depth 0
    or 1, or if its color statistic C is below 55, provided that both halves
    of the block are larger than 8 px. With hue (30 bins over [0, 360)) and
    saturation (32 bins over [0, 100]) histograms of the block in HSV space,
    relative frequencies q, and bin widths d,
    C = |sum_i (100 q_i / d_h + e) ln(100 q_i / d_h + e)
         + sum_k (100 q_k / d_s + e) ln(100 q_k / d_s + e)| / 2, e = 1e-12.
    C is 64.3 for a single color and decreases as the color entropy
    increases, so blocks with mixed colors are split. Achromatic structure
    (for example black text on white) has hue 0 and saturation 0 and does
    not cause splits.

    Measures: each leaf is an object with weight 1 at its center. Balance,
    symmetry, and equilibrium follow Ngo et al. [1] as implemented in
    uim.metrics.m28.ngo_measures. Area weights cannot be used: the leaves
    tile the image, so the area-weighted distance sums of the left and right
    halves (and of the top and bottom halves) equal the integrals over the
    halves and the area-weighted center of mass is the image center. Balance
    and equilibrium would then equal 1 for every image. With unit weights,
    regions with many small leaves (detailed content) weigh more than large
    homogeneous regions.

    Visualizations: leaf borders (red, 1 px) of the color quadtree and of a
    second decomposition that splits a block in two along its longer side
    while the standard deviation of its gray levels is at least 20 and its
    longer side is at least 25 px. No measure uses the second decomposition.

    Category: Visual complexity > Information organization > Layout.
    For details, see [1], [2], and [3].


Changes with respect to aalto-ui/aim pull request #77:
    * Balance used x-distances for the top/bottom weights and y-distances
      for the left/right weights, assigned leaves by their top-left corner,
      and weighted by area (which yields 1 for every image once the other
      errors are corrected; see above).
    * Symmetry truncated the normalized quadrant values to integers (0 or 1)
      and the tangent term to an integer; the tangent is replaced by the
      angle arctan(|dy| / |dx|).
    * Equilibrium summed absolute distances, used the x-distances for EM_y,
      and divided by the number of leaves, which kept it above 0.99 for most
      pages.
    * The intensity-entropy split criterion (value > 70) could not be met:
      the statistic is at most 20 ln 20 = 59.9. It is removed, which does
      not change the decomposition.
    * Leaf sizes were recorded as half of the parent size (rounded down), so
      leaves of odd-sized blocks did not tile the image. Leaves now have the
      exact sizes of the image slices.
    * Leaves were stored in class attributes and accumulated across calls.
    * Visualizations were matplotlib figures with margins. UIM draws the leaf
      borders with OpenCV on the screenshot at its original size.
    * The pull request needed 2.4-11.3 s per AIM test screenshot. UIM
      computes hue and saturation once per image and the gray-level
      statistics with integral images (0.3-1.1 s on the same machine).


References:
    1.  Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2003). Modelling
        interface aesthetics. Information Sciences, 152, 25-46.
        doi: https://doi.org/10.1016/S0020-0255(02)00404-8

    2.  Zheng, X. S., Chakraborty, I., Lin, J. J.-W., and Rauschenberger, R.
        (2009). Correlating Low-Level Image Statistics with Users' Rapid
        Aesthetic and Affective Judgments of Web Pages. In Proceedings of the
        SIGCHI Conference on Human Factors in Computing Systems (CHI '09),
        pp. 1-10. ACM. doi: https://doi.org/10.1145/1518701.1518703

    3.  Reinecke, K., Yeh, T., Miratrix, L., Mardiko, R., Zhao, Y., Liu, J.,
        and Gajos, K. Z. (2013). Predicting Users' First Impressions of
        Website Aesthetics With a Quantification of Perceived Visual
        Complexity and Colorfulness. In Proceedings of the SIGCHI Conference
        on Human Factors in Computing Systems (CHI '13), pp. 2049-2058. ACM.
        doi: https://doi.org/10.1145/2470654.2481281


License:
    MIT. Ported from aalto-ui/aim pull request #77 (MIT License).


Change log:
    v3.0 (2026-12-09)
      * Ported to UIM; corrected balance, symmetry, and equilibrium;
        vectorized statistics; stateless

    v2.0 (2023-01-02)
      * Revised implementation (aalto-ui/aim pull request #77)

    v1.0.1 (2017-05-29)
      * Initial implementation (AIM 1)
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import cv2
import numpy as np
from PIL import Image
from skimage import color

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface
from uim.metrics.m28 import ngo_measures as ngo

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = (
    "Amir Hossein Kargaran, Nafiseh Nikeghbal, Markku Laine, Thomas Langerak; "
    "ported to UIM by Mark Colley"
)
__date__ = "2026-12-09"
__version__ = "3.0"

Leaf = tuple[int, int, int, int]  # x, y, width, height


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Quadtree decomposition.
    """

    # Color quadtree (values of the pull request)
    _COLOR_THRESHOLD: float = 55.0
    _HUE_BINS: int = 30  # over [0, 360)
    _SATURATION_BINS: int = 32  # over [0, 100]
    _MIN_DEPTH: int = 2  # depths 0 and 1 are always split
    _MIN_HALF_SIZE: int = 8  # both halves must be larger than this (px)
    _EPSILON: float = 1e-12

    # Gray-level decomposition (visualization only)
    _GRAY_MIN_STD: float = 20.0
    _GRAY_MIN_BLOCK_SIZE: int = 25

    _LEAF_COLOR: tuple[int, int, int] = (255, 0, 0)

    @staticmethod
    def _bin_indices(values: np.ndarray, n_bins: int, upper: float) -> np.ndarray:
        """Histogram bin of each value as in numpy.histogram on [0, upper] (last bin closed)."""
        edges = np.linspace(0.0, upper, n_bins + 1)
        idx = np.searchsorted(edges, values, side="right") - 1
        return np.minimum(idx, n_bins - 1).astype(np.intp)

    @classmethod
    def _scaled_neg_entropy(cls, bins: np.ndarray, n_bins: int, bin_width: float) -> float:
        """sum_i (100 q_i / d + e) ln(100 q_i / d + e) for the bin indices of a block."""
        counts = np.bincount(bins.ravel(), minlength=n_bins)
        p = 100.0 * counts / (counts.sum() * bin_width) + cls._EPSILON
        return float(np.sum(p * np.log(p)))

    @classmethod
    def color_statistic(cls, hue_bins: np.ndarray, saturation_bins: np.ndarray) -> float:
        """Color statistic C of a block (high for homogeneous color)."""
        c_hue = cls._scaled_neg_entropy(hue_bins, cls._HUE_BINS, 360.0 / cls._HUE_BINS)
        c_sat = cls._scaled_neg_entropy(
            saturation_bins, cls._SATURATION_BINS, 100.0 / cls._SATURATION_BINS
        )
        return abs(c_hue + c_sat) / 2.0

    @classmethod
    def color_quadtree(cls, img_rgb: np.ndarray) -> list[Leaf]:
        """
        Color-entropy quadtree decomposition.

        Args:
            img_rgb: RGB image (uint8)

        Returns:
            Leaves (x, y, width, height)
        """
        hsv = color.rgb2hsv(img_rgb / 255.0)
        hue_bins = cls._bin_indices(hsv[:, :, 0] * 360.0, cls._HUE_BINS, 360.0)
        saturation_bins = cls._bin_indices(hsv[:, :, 1] * 100.0, cls._SATURATION_BINS, 100.0)

        height, width = hue_bins.shape
        leaves: list[Leaf] = []
        stack: list[tuple[int, int, int, int, int]] = [(0, 0, width, height, 0)]
        while stack:
            x, y, w, h, depth = stack.pop()
            hw, hh = w // 2, h // 2
            split = (
                hw > cls._MIN_HALF_SIZE
                and hh > cls._MIN_HALF_SIZE
                and (
                    depth < cls._MIN_DEPTH
                    or cls.color_statistic(
                        hue_bins[y : y + h, x : x + w], saturation_bins[y : y + h, x : x + w]
                    )
                    < cls._COLOR_THRESHOLD
                )
            )
            if split:
                stack.extend(
                    [
                        (x + hw, y + hh, w - hw, h - hh, depth + 1),
                        (x + hw, y, w - hw, hh, depth + 1),
                        (x, y + hh, hw, h - hh, depth + 1),
                        (x, y, hw, hh, depth + 1),
                    ]
                )
            else:
                leaves.append((x, y, w, h))
        return leaves

    @classmethod
    def gray_decomposition(cls, img_rgb: np.ndarray) -> list[Leaf]:
        """
        Binary decomposition by gray-level standard deviation (visualization only).

        A block is split in two along its longer side (width if equal) while
        its population standard deviation is at least 20 and its longer side
        is at least 25 px.

        Args:
            img_rgb: RGB image (uint8)

        Returns:
            Leaves (x, y, width, height)
        """
        gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
        s1, s2 = cv2.integral2(gray, sdepth=cv2.CV_64F, sqdepth=cv2.CV_64F)

        def std(x: int, y: int, w: int, h: int) -> float:
            n = w * h
            total = s1[y + h, x + w] - s1[y, x + w] - s1[y + h, x] + s1[y, x]
            total_sq = s2[y + h, x + w] - s2[y, x + w] - s2[y + h, x] + s2[y, x]
            return float(np.sqrt(max(total_sq / n - (total / n) ** 2, 0.0)))

        height, width = gray.shape
        leaves: list[Leaf] = []
        stack: list[Leaf] = [(0, 0, width, height)]
        while stack:
            x, y, w, h = stack.pop()
            if max(w, h) >= cls._GRAY_MIN_BLOCK_SIZE and std(x, y, w, h) >= cls._GRAY_MIN_STD:
                if w >= h:
                    hw = w // 2
                    stack.extend([(x + hw, y, w - hw, h), (x, y, hw, h)])
                else:
                    hh = h // 2
                    stack.extend([(x, y + hh, w, h - hh), (x, y, w, hh)])
            else:
                leaves.append((x, y, w, h))
        return leaves

    @classmethod
    def draw_leaves(cls, img_rgb: np.ndarray, leaves: list[Leaf]) -> str:
        """Draw the 1-px border of each leaf on a copy of the image (PNG, Base64)."""
        canvas = np.ascontiguousarray(img_rgb.copy())
        for x, y, w, h in leaves:
            cv2.rectangle(canvas, (x, y), (x + w - 1, y + h - 1), cls._LEAF_COLOR, thickness=1)
        return image_utils.to_png_image_base64(Image.fromarray(canvas))

    @staticmethod
    def layout_measures(leaves: list[Leaf], width: int, height: int) -> tuple[float, float, float]:
        """Balance, symmetry, and equilibrium of the leaves (unit weights)."""
        x, y, w, h = np.asarray(leaves, dtype=float).T
        cx, cy = x + w / 2.0, y + h / 2.0
        ones = np.ones_like(cx)
        xc, yc = width / 2.0, height / 2.0
        return (
            ngo.balance(cx, cy, ones, xc, yc),
            ngo.symmetry(cx, cy, w, h, xc, yc),
            ngo.equilibrium(cx, cy, ones, width, height),
        )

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
            gui_segments: GUI segments (not used)
            gui_url: GUI URL (not used)

        Returns:
            Results (list of measures)
            - Balance (float, [0, 1])
            - Symmetry (float, [0, 1])
            - Equilibrium (float, [0, 1])
            - Number of leaves (int, [1, +inf))
            - Quadtree leaves, color entropy (str, image (PNG) encoded in Base64)
            - Decomposition leaves, gray-level standard deviation (str, image (PNG) encoded in Base64)
        """
        img_rgb = np.asarray(image_utils.rgb_image(gui_image))
        height, width = img_rgb.shape[:2]

        color_leaves = cls.color_quadtree(img_rgb)
        balance, symmetry, equilibrium = cls.layout_measures(color_leaves, width, height)

        return [
            balance,
            symmetry,
            equilibrium,
            len(color_leaves),
            cls.draw_leaves(img_rgb, color_leaves),
            cls.draw_leaves(img_rgb, cls.gray_decomposition(img_rgb)),
        ]
