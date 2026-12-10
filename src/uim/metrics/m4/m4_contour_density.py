#!/usr/bin/env python

"""
Metric:
    Contour density


Description:
    The ratio of contour pixels to all pixels.

    Category: Visual complexity > Information amount > Visual clutter.
    For details, see CL1 [1], A9 [2], and CL1 [3].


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

    4.  Rosenholtz, R., Li, Y., and Nakano, L. (2007). Measuring Visual
        Clutter. Journal of Vision, 7(2), 1-22.
        doi: https://doi.org/10.1167/7.2.17


Implementation notes:
    [3] reports MATLAB edge(I, 'canny') thresholds of 0.11 and 0.27. MATLAB
    filters with derivatives of a Gaussian (sigma = sqrt(2)) and applies
    the thresholds to the gradient magnitude divided by its maximum in the
    image. This implementation, kept from AIM v2.0, blurs with a Gaussian
    (sigma = 2), runs OpenCV's Canny (3 x 3 Sobel, L1 gradient norm), and
    uses fixed thresholds of 255 x 0.11 = 28.05 and 255 x 0.27 = 68.85 on
    the raw gradient magnitude. The two operationalisations are not
    equivalent; values are not directly comparable with [3].

    UIM uses OpenCV Canny with fixed thresholds on the raw Sobel magnitude,
    sigma = 2, and the L1 gradient norm. The MATLAB Canny of the papers
    uses thresholds relative to the image maximum, sigma = sqrt(2), and the
    L2 norm. For mobile GUIs, the thresholds 50 and 50 are unpublished:
    [2] states settings identical to [3] (0.11 and 0.27).


Change log:
    v2.1 (2026-12-09)
      * Uses the shared decoded image; no change in results.

    v2.0 (2021-02-11)
      * Revised implementation

    v1.0 (2017-05-29)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from typing import Any

import cv2
import numpy as np
from PIL import Image

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Markku Laine, Thomas Langerak, Yuxi Zhu"
__date__ = "2021-04-07"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Contour density.
    """

    # Private constants
    _CANNY_EDGE_DETECTION_MATLAB_LOW_THRESHOLD_DESKTOP: float = 0.11
    _CANNY_EDGE_DETECTION_MATLAB_HIGH_THRESHOLD_DESKTOP: float = 0.27
    _CANNY_EDGE_DETECTION_PYTHON_LOW_THRESHOLD_MOBILE: int = 50
    _CANNY_EDGE_DETECTION_PYTHON_HIGH_THRESHOLD_MOBILE: int = 50
    _CANNY_EDGE_DETECTION_PYTHON_MIN_THRESHOLD: int = 0
    _CANNY_EDGE_DETECTION_PYTHON_MAX_THRESHOLD: int = 255
    _GAUSSIAN_KERNEL_SIZE: tuple[int, int] = (0, 0)
    _GAUSSIAN_KERNEL_STANDARD_DEVIATION: int = 2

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
            - Contour density (float, [0, 1])
        """
        # Grayscale image (PIL "L": ITU-R 601-2 luma) of the RGB image
        img_l_nparray: np.ndarray = np.asarray(
            Image.fromarray(image_utils.rgb_array(gui_image)).convert("L")
        )

        # Gaussian filter parameters
        ksize: tuple[int, int] = cls._GAUSSIAN_KERNEL_SIZE
        sigma: int = cls._GAUSSIAN_KERNEL_STANDARD_DEVIATION
        # Note 1: ksize.width and ksize.height can differ but they both must
        # be positive and odd. Or, they can be zero's and then they are
        # computed from sigma. For details, see
        # https://docs.opencv.org/4.4.0/d4/d86/group__imgproc__filter.html#gaabe8c836e97159a9193fb0b11ac52cf1
        # Note 2: According to the following link
        # (https://dsp.stackexchange.com/questions/4716/differences-between-opencv-canny-and-matlab-canny),
        # OpenCV's GaussianBlur() function
        # (https://docs.opencv.org/4.4.0/d4/d86/group__imgproc__filter.html#gaabe8c836e97159a9193fb0b11ac52cf1)
        # with sigma=2 mimics the default sigma (sqrt(2)) in MATLAB Canny.

        # Smooth image
        img_blurred_nparray: np.ndarray = cv2.GaussianBlur(
            src=img_l_nparray, ksize=ksize, sigmaX=sigma, sigmaY=sigma
        )

        # Canny edge detection parameters
        low_threshold: float = (
            cls._CANNY_EDGE_DETECTION_PYTHON_LOW_THRESHOLD_MOBILE
            if gui_type == GUI_TYPE_MOBILE
            else round(
                cls._CANNY_EDGE_DETECTION_PYTHON_MAX_THRESHOLD
                * cls._CANNY_EDGE_DETECTION_MATLAB_LOW_THRESHOLD_DESKTOP,
                2,
            )
        )  # 50 or 28.05 [0, 255] for mobile and desktop GUIs, respectively
        high_threshold: float = (
            cls._CANNY_EDGE_DETECTION_PYTHON_HIGH_THRESHOLD_MOBILE
            if gui_type == GUI_TYPE_MOBILE
            else round(
                cls._CANNY_EDGE_DETECTION_PYTHON_MAX_THRESHOLD
                * cls._CANNY_EDGE_DETECTION_MATLAB_HIGH_THRESHOLD_DESKTOP,
                2,
            )
        )  # 50 or 68.85 [0, 255] for mobile and desktop GUIs, respectively
        # Note 1: According to [3], low and high thresholds for desktop GUIs
        # were set to 0.11 and 0.27 (MATLAB), respectively. However, MATLAB's
        # edge() function (https://www.mathworks.com/help/images/ref/edge.html)
        # with the 'Canny' method expects thresholds to be in the range of
        # [0, 1], whereas OpenCV's Canny() function
        # (https://docs.opencv.org/4.4.0/dd/d1a/group__imgproc__feature.html#ga04723e007ed888ddf11d9ba04e2232de)
        # does not specify the scale. According to the following link
        # (https://www.pyimagesearch.com/2015/04/06/zero-parameter-automatic-canny-edge-detection-with-python-and-opencv/),
        # OpenCV's Canny() function expects thresholds to be in the range of
        # [0, 255], though.
        # Note 2: According to a personal discussion with Miniukovich, both
        # low and high thresholds for mobile GUIs were set to 50 on the 0-255
        # scale. This information is not present in [2].
        # Note 3 (UIM): OpenCV applies the thresholds to the raw Sobel
        # gradient magnitude, which can exceed 255; MATLAB applies them to the
        # gradient magnitude normalised by its maximum. See the module notes.

        # Detect edges
        img_contours_nparray: np.ndarray = cv2.Canny(
            image=img_blurred_nparray,
            threshold1=low_threshold,
            threshold2=high_threshold,
        )

        # Calculate contour density
        n_all_pixels: int = img_contours_nparray.size  # height * width
        n_contour_pixels: int = int(np.count_nonzero(img_contours_nparray))
        contour_density: float = n_contour_pixels / n_all_pixels

        return [
            contour_density,
        ]
