#!/usr/bin/env python

"""
Metric:
    LAB average and standard deviation


Description:
    LAB color space average and standard deviation.

    In the reference, there is no specific type of luminance recommended,
    so the type is determined based on the legacy implementation.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in
        Natural Images. In Human Vision and Electronic Imaging VIII, 5007,
        87-95. SPIE. doi: https://doi.org/10.1117/12.477378


Implementation notes:
    scikit-image converts the 8-bit sRGB values to floats in [0, 1],
    removes the sRGB gamma, and converts to CIE L*a*b* (D65, 2-degree
    observer), so L* is in [0, 100] and a*, b* are not offset. OpenCV's
    8-bit conversion (cv2.COLOR_RGB2Lab) would instead scale L* to
    [0, 255] and add 128 to a* and b*; it is not used here. Pure white
    gives a* = -0.0025 and b* = 0.0047 instead of 0 because the sRGB
    matrix and the D65 white point of scikit-image are rounded
    independently.


Change log:
    v2.1 (2026-12-09)
      * Uses the shared decoded image; no change in results.

    v2.0 (2022-05-25)
      * Revised implementation

    v1.0 (2017-05-29)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from typing import Any

import numpy as np
from skimage import color

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Thomas Langerak, Yuxi Zhu"
__date__ = "2022-05-25"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: LAB average and standard deviation.
    """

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
            - L average (float, [0, 100])
            - L standard deviation (float, [0, +inf))
            - A average (float, [-128, +128])
            - A standard deviation (float, [0, +inf))
            - B average (float, [-128, +128))
            - B standard deviation (float, [0, +inf))
        """
        img_rgb_nparray: np.ndarray = image_utils.rgb_array(gui_image)

        # Convert to the CIE Lab color space. The color.rgb2lab function gets
        # optional parameters for type of luminance. In the reference, there
        # is no specific type of luminance recommended, so the type is
        # determined based on the legacy implementation. Name of the
        # illuminant types are: {"A", "B", "C", "D50", "D55", "D65", "D75",
        # "E"}. The default value is: "D65" (CIE standard illuminant).
        # The observer parameter is the aperture angle of the observer.
        # The observer types are: {"2", "10", "R"}, The default value is "2".
        # Reference: https://en.wikipedia.org/wiki/Standard_illuminant
        lab: np.ndarray = color.rgb2lab(img_rgb_nparray, illuminant="D65", observer="2")

        # Get LAB
        L: np.ndarray = lab[:, :, 0]
        A: np.ndarray = lab[:, :, 1]
        B: np.ndarray = lab[:, :, 2]

        # Compute average and standard deviation for each value separately
        return [
            float(np.mean(L)),
            float(np.std(L)),
            float(np.mean(A)),
            float(np.std(A)),
            float(np.mean(B)),
            float(np.std(B)),
        ]
