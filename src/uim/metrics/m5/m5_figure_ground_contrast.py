#!/usr/bin/env python

"""
Metric:
    Figure-ground contrast


Description:
    The difference in color or luminance between two adjacent areas.

    Category: Visual complexity > Information discriminability.
    For details, see 'Figure-ground contrast' [1, 2, 3].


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

    4.  Reber, R., Wurtz, P., and Zimmermann, T.D. (2004). Exploring "Fringe"
        Consciousness: The Subjective Experience of Perceptual Fluency and
        its Objective Bases. Consciousness and Cognition, 13(1), 47-60.
        doi: https://doi.org/10.1016/S1053-8100(03)00049-7

    5.  Hall, R.H. and Hanna, P. (2004). The Impact of Web Page
        Text-Background Colour Combinations on Readability, Retention,
        Aesthetics and Behavioural Intention. Behaviour & Information
        Technology, 23(3), 183-195.
        doi: https://doi.org/10.1080/01449290410001669932

    6.  Reber, R., Winkielman, P., and Schwarz, N. (1998). Effects of
        Perceptual Fluency on Affective Judgments. Psychological Science,
        9(1), 45-48. doi: https://doi.org/10.1111/1467-9280.00008


Implementation notes:
    The edge maps use the OpenCV Canny operationalisation of m4 (Gaussian
    blur with sigma = 2, 3 x 3 Sobel, L1 gradient norm, thresholds scaled by
    255). [2, 3] specify MATLAB thresholds, which apply to the gradient
    magnitude normalised by its maximum; values are therefore not directly
    comparable with [2, 3].

    UIM uses OpenCV Canny with fixed thresholds on the raw Sobel magnitude,
    sigma = 2, and the L1 gradient norm. The MATLAB Canny of the papers
    uses thresholds relative to the image maximum, sigma = sqrt(2), and the
    L2 norm.

    Weights: UIM uses the weights of [3] (AVI '14), 1 - (l - 1)/6 for the
    seven threshold levels l. [1] (CHI '15) prints other weights (1, 0.8,
    0.6, 0.4, 0.2, 0).

    Direction: edge pixels found only at the lowest threshold level receive
    the highest weight. High values mean that weak edges dominate, which is
    low figure-ground contrast. [3] and [2] report positive correlations of
    this value with aesthetics ratings, hence the judgments in the metadata.


Change log:
    v2.1 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Bug fix: images whose edge count does not change between the lowest
        and the highest threshold (for example uniform images) returned NaN
        under NumPy 2, because np.count_nonzero returns a NumPy integer and
        the division by zero no longer raised ZeroDivisionError. They return
        0.0 again, as in v2.0 under NumPy 1.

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

__author__ = "Markku Laine, Thomas Langerak, Yuxi Zhu, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Figure-ground contrast.
    """

    # Private constants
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
            - Figure-ground contrast (float, [0, 1])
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

        # Generate levels (with a step of 1) and luminance levels; from 0.1
        # to 0.7 for desktop GUIs and from 0.05 to 0.65 for mobile GUIs with
        # a step of 0.1
        levels: list[int] = list(range(1, 8, 1))
        luminance_levels: list[float] = (
            [round(0.1 * (level - 0.5), 2) for level in levels]
            if gui_type == GUI_TYPE_MOBILE
            else [round(0.1 * level, 1) for level in levels]
        )

        # Canny edge detection parameters
        high_thresholds: list[float] = [
            round(
                cls._CANNY_EDGE_DETECTION_PYTHON_MAX_THRESHOLD * luminance_level,
                2,
            )
            for luminance_level in luminance_levels
        ]
        low_thresholds: list[float] = [
            round(0.4 * high_threshold, 2) for high_threshold in high_thresholds
        ]  # 40% of high thresholds
        # Note 1: According to [2, 3], high thresholds varied from 0.1 to 0.7
        # and from 0.05 to 0.65 (MATLAB) with a step of 0.1 for desktop GUIs
        # and mobile GUIs, respectively. However, MATLAB's edge() function
        # (https://www.mathworks.com/help/images/ref/edge.html) with the
        # 'Canny' method expects thresholds to be in the range of [0, 1],
        # whereas OpenCV's Canny() function
        # (https://docs.opencv.org/4.4.0/dd/d1a/group__imgproc__feature.html#ga04723e007ed888ddf11d9ba04e2232de)
        # does not specify the scale. According to the following link
        # (https://www.pyimagesearch.com/2015/04/06/zero-parameter-automatic-canny-edge-detection-with-python-and-opencv/),
        # OpenCV's Canny() function expects thresholds to be in the range of
        # [0, 255], though.

        # Count edge pixels per level
        edge_pixels_per_level: list[int] = [
            int(
                np.count_nonzero(
                    cv2.Canny(image=img_blurred_nparray, threshold1=low, threshold2=high)
                )
            )
            for low, high in zip(low_thresholds, high_thresholds, strict=True)
        ]

        # Compute the sum of weighted difference in pixels between each
        # successive level
        sum_of_weighted_differences: float = 0.0
        for index in range(len(edge_pixels_per_level) - 1):
            level: int = levels[index]
            # The difference in pixels between each successive level
            difference: int = edge_pixels_per_level[index] - edge_pixels_per_level[index + 1]
            weight: float = 1 - ((level - 1) / (len(edge_pixels_per_level) - 1))
            # The weighted difference in pixels between each successive level
            weighted_difference: float = difference * weight
            sum_of_weighted_differences += weighted_difference

        # Compute figure-ground contrast
        # (normalized sum of weighted differences)
        denominator: int = edge_pixels_per_level[0] - edge_pixels_per_level[-1]
        figure_ground_contrast: float = (
            sum_of_weighted_differences / denominator if denominator != 0 else 0.0
        )
        # Note 1: According to the equation in [3], the denominator is
        # supposed to be E1 - E6, but the text description says 0.1 - 0.7
        # (i.e., E1 - E7). The latter should be correct.

        return [
            figure_ground_contrast,
        ]
