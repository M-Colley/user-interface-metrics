#!/usr/bin/env python

"""
Metric:
    Mirror symmetry (contour pixel)


Description:
    Symmetry of the contour map across the central vertical axis
    (left-right mirror) and the central horizontal axis (top-bottom mirror).

    Contours are detected with the Canny edge detector using the settings of
    the contour density metric (m4). Contour pixels are thinned to key pixels:
    a raster scan keeps a contour pixel if no previously kept key pixel lies
    within a Chebyshev distance of 3 px. A key pixel is symmetric across an
    axis if another key pixel lies within a Chebyshev distance of 4 px of its
    mirrored position. Because every contour pixel lies within 3 px of a key
    pixel, an exactly mirror-symmetric contour map yields a share of 1.

    Results:
    0. Normalized contour symmetry: the mean of the two shares divided by the
       share expected for a key pixel at a uniformly random position, which
       equals the fraction of the image within 4 px of a key pixel. A value
       of 1 corresponds to chance level.
    1. Left-right symmetry: share of key pixels with a counterpart across the
       central vertical axis.
    2. Top-bottom symmetry: share of key pixels with a counterpart across the
       central horizontal axis.

    Images without contour pixels return None for all results.

    Category: Visual complexity > Information organization > Symmetry.
    For details, see [1] and [2].


Changes with respect to aalto-ui/aim pull request #75:
    * The key-pixel suppression used the asymmetric window [-3, 2].
      Later key pixels therefore deleted earlier key pixels from the map
      (75-82 % of the counted key pixels on the AIM test screenshots), so most
      key pixels could not be matched. UIM uses the window [-3, 3].
    * The mirrored column was width - x (likewise for rows), and the search
      window excluded the mirrored pixel itself. UIM uses width - 1 - x and
      includes the mirrored pixel.
    * The top-bottom check covered only key pixels of the left half. UIM
      evaluates both axes for all key pixels and reports them separately.
    * The normalization by (n_keys - 1) * 4 / n_pixels mixed a length with an
      area. UIM divides by the empirical chance level (see result 0).
    * Images without contours returned 0.0; UIM returns None.
    * Vectorized with scikit-image and OpenCV (pull request: pure Python loops).


References:
    1.  Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface
        Visual Complexity. In Proceedings of the 2014 International Working
        Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM.
        doi: https://doi.org/10.1145/2598153.2598173

    2.  Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile
        App Interfaces. In Proceedings of the 8th Nordic Conference on
        Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM.
        doi: https://doi.org/10.1145/2639189.2641219

    3.  Canny, J. (1986). A Computational Approach to Edge Detection. IEEE
        Transactions on Pattern Analysis and Machine Intelligence, PAMI-8(6),
        679-698. doi: https://doi.org/10.1109/TPAMI.1986.4767851


License:
    MIT. Ported from aalto-ui/aim pull request #75 (MIT License).


Change log:
    v3.0 (2026-12-09)
      * Ported to UIM; corrected key-pixel thinning, mirroring, and
        normalization; separate results per axis; vectorized

    v2.0 (2022-12-24)
      * Revised implementation (aalto-ui/aim pull request #75)

    v1.0 (2017-05-29)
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
from skimage.morphology import remove_objects_by_distance

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Thomas Langerak; ported to UIM by Mark Colley"
__date__ = "2026-12-09"
__version__ = "3.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Mirror symmetry (contour pixel).
    """

    # Canny settings of the contour density metric (m4). Desktop thresholds
    # are the MATLAB values 0.11 and 0.27 of [1] scaled to [0, 255]; mobile
    # thresholds (50, 50) follow a personal communication with Miniukovich.
    _CANNY_THRESHOLDS_DESKTOP: tuple[float, float] = (
        round(255 * 0.11, 2),
        round(255 * 0.27, 2),
    )
    _CANNY_THRESHOLDS_MOBILE: tuple[float, float] = (50.0, 50.0)
    _GAUSSIAN_SIGMA: float = 2.0

    # Key pixels are more than _KEY_RADIUS px apart (Chebyshev distance).
    # A mirrored match may be up to _SYMMETRY_RADIUS px away. The search
    # radius must exceed the key radius so that an exactly symmetric contour
    # map is matched completely.
    _KEY_RADIUS: int = 3
    _SYMMETRY_RADIUS: int = 4

    @classmethod
    def contour_map(cls, img_gray: np.ndarray, gui_type: int = GUI_TYPE_DESKTOP) -> np.ndarray:
        """
        Detect contours as in the contour density metric (m4).

        Args:
            img_gray: Grayscale image (uint8)
            gui_type: GUI type, desktop = 0 (default), mobile = 1

        Returns:
            Boolean contour map
        """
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
    def key_pixels(cls, contours: np.ndarray) -> np.ndarray:
        """
        Thin a contour map to key pixels.

        A raster scan keeps a contour pixel if no previously kept pixel lies
        within a Chebyshev distance of ``_KEY_RADIUS``. Implemented with
        scikit-image: every contour pixel is an object, and earlier pixels in
        raster order have a higher priority.

        Args:
            contours: Boolean contour map

        Returns:
            Boolean key-pixel map
        """
        flat_indices = np.flatnonzero(contours)
        if flat_indices.size == 0:
            return np.zeros(contours.shape, dtype=bool)
        labels = np.zeros(contours.shape, dtype=np.int32)
        labels.flat[flat_indices] = np.arange(1, flat_indices.size + 1, dtype=np.int32)
        priority = -np.arange(flat_indices.size + 1, dtype=np.float64)
        kept = remove_objects_by_distance(
            labels, min_distance=cls._KEY_RADIUS, priority=priority, p_norm=np.inf
        )
        return kept > 0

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
            - Normalized contour symmetry (float, [0, +inf), 1 = chance level; None without contours)
            - Left-right contour symmetry (float, [0, 1]; None without contours)
            - Top-bottom contour symmetry (float, [0, 1]; None without contours)
        """
        img = image_utils.rgb_image(gui_image)
        img_gray = np.asarray(img.convert("L"))

        keys = cls.key_pixels(cls.contour_map(img_gray, gui_type))
        n_keys = int(np.count_nonzero(keys))
        if n_keys == 0:
            return [None, None, None]

        # Pixels within the symmetry radius of a key pixel
        size = 2 * cls._SYMMETRY_RADIUS + 1
        near_key = cv2.dilate(keys.view(np.uint8), np.ones((size, size), np.uint8)) > 0

        # A key pixel at (y, x) is symmetric if its mirrored position
        # (y, w - 1 - x) or (h - 1 - y, x) is near a key pixel
        share_left_right = np.count_nonzero(keys & near_key[:, ::-1]) / n_keys
        share_top_bottom = np.count_nonzero(keys & near_key[::-1, :]) / n_keys

        # Share expected for a key pixel at a uniformly random position
        chance = float(near_key.mean())
        normalized = (share_left_right + share_top_bottom) / 2 / chance

        return [float(normalized), float(share_left_right), float(share_top_bottom)]
