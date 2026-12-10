#!/usr/bin/env python

"""
Metric:
    Fractal dimension


Description:
    Box-counting dimension of the contour map. Contours are detected with
    the Canny edge detector using the settings of the contour density metric
    (m4). For box sizes s = 2^1, ..., 2^k px, N(s) is the number of boxes of a
    grid aligned with the top-left corner that contain at least one contour
    pixel; boxes at the right and bottom border may be partial. The
    dimension D is the least-squares slope of log N(s) against log(1 / s).
    k is the largest integer with 2^k <= min(height, width) / 4, so that at
    least four boxes cover the shorter image side at the largest scale
    (k = 7 for 1280 x 800 px, k = 6 for 390 x 844 px).

    D is 0 for isolated points, 1 for straight lines, and approaches 2 for
    contours that fill the image. Spehar et al. [2] report the highest
    aesthetic preference for fractal patterns with D between 1.3 and 1.5.
    Images without contours return None.

    Category: Visual complexity > Information amount.
    For details, see [1] and [2].


References:
    1.  Mandelbrot, B. B. (1982). The Fractal Geometry of Nature. W. H.
        Freeman, San Francisco. ISBN 0-7167-1186-9.

    2.  Spehar, B., Clifford, C. W. G., Newell, B. R., and Taylor, R. P.
        (2003). Universal aesthetic of fractals. Computers & Graphics, 27(5),
        813-820. doi: https://doi.org/10.1016/S0097-8493(03)00154-7

    3.  Canny, J. (1986). A Computational Approach to Edge Detection. IEEE
        Transactions on Pattern Analysis and Machine Intelligence, PAMI-8(6),
        679-698. doi: https://doi.org/10.1109/TPAMI.1986.4767851


License:
    MIT.


Change log:
    v1.0 (2026-12-09)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import cv2
import numpy as np
from skimage.measure import block_reduce

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Fractal dimension.
    """

    # Canny settings of the contour density metric (m4)
    _CANNY_THRESHOLDS_DESKTOP: tuple[float, float] = (
        round(255 * 0.11, 2),
        round(255 * 0.27, 2),
    )
    _CANNY_THRESHOLDS_MOBILE: tuple[float, float] = (50.0, 50.0)
    _GAUSSIAN_SIGMA: float = 2.0

    # The largest box covers at most 1/_MIN_BOXES_PER_SIDE of the shorter side
    _MIN_BOXES_PER_SIDE: int = 4

    @classmethod
    def contour_map(cls, img_gray: np.ndarray, gui_type: int = GUI_TYPE_DESKTOP) -> np.ndarray:
        """Boolean Canny contour map with the settings of m4."""
        low, high = (
            cls._CANNY_THRESHOLDS_MOBILE
            if gui_type == GUI_TYPE_MOBILE
            else cls._CANNY_THRESHOLDS_DESKTOP
        )
        blurred = cv2.GaussianBlur(
            img_gray, ksize=(0, 0), sigmaX=cls._GAUSSIAN_SIGMA, sigmaY=cls._GAUSSIAN_SIGMA
        )
        return cv2.Canny(blurred, threshold1=low, threshold2=high) > 0

    @classmethod
    def max_exponent(cls, height: int, width: int) -> int:
        """Largest k with 2^k <= min(height, width) / _MIN_BOXES_PER_SIDE."""
        shorter = min(height, width) // cls._MIN_BOXES_PER_SIDE
        return int(shorter).bit_length() - 1 if shorter > 0 else 0

    @staticmethod
    def box_counts(mask: np.ndarray, max_exponent: int) -> np.ndarray:
        """
        Number of occupied boxes for box sizes 2^1, ..., 2^max_exponent.

        Each scale halves the previous one with a 2 x 2 maximum (zero padding
        at the right and bottom border), so a box of size 2^j is occupied if
        any pixel inside it is set.
        """
        counts = np.empty(max_exponent, dtype=np.int64)
        level = mask.astype(np.uint8)
        for j in range(max_exponent):
            level = block_reduce(level, block_size=(2, 2), func=np.max, cval=0)
            counts[j] = np.count_nonzero(level)
        return counts

    @classmethod
    def box_counting_dimension(cls, mask: np.ndarray, max_exponent: int) -> float | None:
        """
        Least-squares slope of log N(s) against log(1 / s) for s = 2^1, ..., 2^max_exponent.

        Returns:
            Dimension, or None for an empty mask or fewer than two scales
        """
        if max_exponent < 2 or not mask.any():
            return None
        counts = cls.box_counts(mask, max_exponent)
        exponents = np.arange(1, max_exponent + 1, dtype=float)
        slope = np.polyfit(-exponents, np.log2(counts), deg=1)[0]
        return float(slope)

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
            - Fractal dimension of the contour map (float, [0, 2]; None without contours)
        """
        img = image_utils.rgb_image(gui_image)
        contours = cls.contour_map(np.asarray(img.convert("L")), gui_type)
        k = cls.max_exponent(*contours.shape)
        return [cls.box_counting_dimension(contours, k)]
