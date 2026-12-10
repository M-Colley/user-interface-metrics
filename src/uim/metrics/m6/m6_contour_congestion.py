#!/usr/bin/env python

"""
Metric:
    Contour congestion


Description:
    The mental effort needed to differentiate spatially proximal lines.

    Category: Visual complexity > Information discriminability.
    For details, see 'Contour congestion' [1, 2, 3].


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Miniukovich, A. and De Angeli, A. (2015). Computation of Interface
        Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human
        Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM.
        doi: https://doi.org/10.1145/2702123.2702575

    2.  Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile
        App Interfaces. In Proceedings of the 8th Nordic Conference on
        Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM.
        doi: https://doi.org/10.1145/2639189.2641219

    3.  Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface
        Visual Complexity. In Proceedings of the 2014 International Working
        Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM.
        doi: https://doi.org/10.1145/2598153.2598173

    4.  van den Berg, R., Cornelissen, F.W., and Roerdink, J.B.T.M. (2009).
        A Crowding Model of Visual Clutter. Journal of Vision, 9(4):24, 1-11.
        doi: https://doi.org/10.1167/9.4.24

    5.  Levi, D.M. (2008). Crowding—An Essential Bottleneck for Object
        Recognition: A Mini-Review. Vision Research, 48(5), 635-654.
        doi: https://doi.org/10.1016/j.visres.2007.12.009

    6.  Wong, N., Carpendale, S., and Greenberg, S. (2003). EdgeLens: An
        Interactive Method for Managing Edge Congestion in Graphs. In
        Proceedings of IEEE Symposium on Information Visualization
        (INFOVIS '03), pp. 51-58. IEEE.
        doi: https://doi.org/10.1109/INFVIS.2003.1249008


Change log:
    v3.0 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Vectorised contour detection and the congestion test with NumPy.
        Results are identical to v2.0 on all test images (about 7.7 s ->
        0.07 s per 1280 x 800 image).
      * Returns 0.0 for images without contour pixels (v2.0 returned NaN
        under NumPy 2).

    v2.0 (2021-02-11)
      * Revised implementation

    v1.0 (2017-05-29)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from typing import Any

import numpy as np

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Markku Laine, Thomas Langerak, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "3.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Contour congestion.

    A pixel is a contour pixel if its east or south neighbour differs by more
    than ``_RGB_DIFFERENCE_THRESHOLD`` in at least one RGB channel. This is
    the closed form of the AIM v2.0 scan, which visited pixels column by
    column and tested all four neighbours against the contour map built so
    far: a north or west neighbour that differs by more than the threshold
    is always a contour pixel already, so only the east and south tests can
    succeed.

    A contour pixel is congested if every principal compass direction
    (north, east, south, west) contains another contour pixel within
    ``_CONGESTION_CLOSE_PROXIMITY_THRESHOLD`` pixels. Directions that leave
    the image within that distance count as congested (assumption: the
    screen bezel consists of contour pixels).
    """

    # Private constants
    _RGB_DIFFERENCE_THRESHOLD: int = 50
    _CONGESTION_CLOSE_PROXIMITY_THRESHOLD: int = 20

    # Private methods
    @classmethod
    def _detect_contours(cls, img_rgb_nparray: np.ndarray) -> np.ndarray:
        """
        Detect contour pixels in RGB image data.

        Args:
            img_rgb_nparray: RGB image data, shape (height, width, 3), uint8

        Returns:
            Boolean contour map, shape (height, width)
        """
        img: np.ndarray = img_rgb_nparray.astype(np.int16)
        threshold: int = cls._RGB_DIFFERENCE_THRESHOLD
        contours: np.ndarray = np.zeros(img.shape[:2], dtype=bool)
        # Pixel (y, x) versus its east neighbour (y, x + 1)
        contours[:, :-1] |= (np.abs(img[:, 1:] - img[:, :-1]) > threshold).any(axis=2)
        # Pixel (y, x) versus its south neighbour (y + 1, x)
        contours[:-1, :] |= (np.abs(img[1:, :] - img[:-1, :]) > threshold).any(axis=2)
        return contours

    @classmethod
    def _detect_congested_contours(cls, contours: np.ndarray) -> np.ndarray:
        """
        Detect congested contour pixels.

        Args:
            contours: Boolean contour map, shape (height, width)

        Returns:
            Boolean map of congested contour pixels, shape (height, width)
        """
        height, width = contours.shape
        d: int = cls._CONGESTION_CLOSE_PROXIMITY_THRESHOLD
        c: np.ndarray = contours.astype(np.int32)

        # Exclusive prefix sums: count of contour pixels in rows [a, b) of a
        # column is cs_v[b] - cs_v[a]; analogous for columns in a row.
        cs_v: np.ndarray = np.zeros((height + 1, width), dtype=np.int32)
        np.cumsum(c, axis=0, out=cs_v[1:])
        cs_h: np.ndarray = np.zeros((height, width + 1), dtype=np.int32)
        np.cumsum(c, axis=1, out=cs_h[:, 1:])

        # Directions that leave the image within distance d stay True
        north = np.ones_like(contours)
        south = np.ones_like(contours)
        west = np.ones_like(contours)
        east = np.ones_like(contours)
        if height > d:
            # North: rows [y - d, y) for y >= d
            north[d:] = (cs_v[d:height] - cs_v[: height - d]) > 0
            # South: rows [y + 1, y + 1 + d) for y + 1 + d <= height
            south[: height - d] = (cs_v[d + 1 :] - cs_v[1 : height - d + 1]) > 0
        if width > d:
            # West: columns [x - d, x) for x >= d
            west[:, d:] = (cs_h[:, d:width] - cs_h[:, : width - d]) > 0
            # East: columns [x + 1, x + 1 + d) for x + 1 + d <= width
            east[:, : width - d] = (cs_h[:, d + 1 :] - cs_h[:, 1 : width - d + 1]) > 0

        return contours & north & south & west & east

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
            gui_segments: GUI segments (defaults to None)
            gui_url: GUI URL (defaults to None)

        Returns:
            Results (list of measures)
            - Contour congestion (float, [0, 1])
        """
        img_rgb_nparray: np.ndarray = image_utils.rgb_array(gui_image)

        contours: np.ndarray = cls._detect_contours(img_rgb_nparray)
        congested: np.ndarray = cls._detect_congested_contours(contours)

        n_contour_pixels: int = int(np.count_nonzero(contours))
        n_congested_contour_pixels: int = int(np.count_nonzero(congested))
        contour_congestion: float = (
            n_congested_contour_pixels / n_contour_pixels if n_contour_pixels > 0 else 0.0
        )

        return [
            contour_congestion,
        ]
