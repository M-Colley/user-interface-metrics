#!/usr/bin/env python

"""
Metric:
    Distinct values of Hue, Saturation, and Value


Description:
    The number of distinct values of Hue, Saturation, and Value in the HSV
    color space after color reduction; only values covering more than 0.1%
    of image are counted.

    Category: Visual complexity > Information amount > Color variability >
    Color range. For details, see A5-A7 [1] and C1-C3 [2].


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile
        App Interfaces. In Proceedings of the 8th Nordic Conference on
        Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM.
        doi: https://doi.org/10.1145/2639189.2641219

    2.  Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface
        Visual Complexity. In Proceedings of the 2014 International Working
        Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM.
        doi: https://doi.org/10.1145/2598153.2598173

    3.  Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in
        Natural Images. In Human Vision and Electronic Imaging VIII, 5007,
        87-95. SPIE. doi: https://doi.org/10.1117/12.477378


Implementation notes:
    HSV values come from PIL's 8-bit conversion (codes 0-255). Achromatic
    pixels have hue code 0 and count towards that hue value.


Change log:
    v2.1 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Histograms with numpy.bincount on the shared decoded image (same
        results).

    v2.0 (2022-05-26)
      * Revised implementation

    v1.0 (2017-05-29)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from typing import Any

import numpy as np
from PIL import Image

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Thomas Langerak, Yuxi Zhu, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Distinct values of Hue, Saturation, and Value.
    """

    # Private constants
    _COLOR_REDUCTION_THRESHOLD_RATIO: float = 0.001  # minimum share of pixels: 0.1 %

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
            - Number of distinct Hue values (int, [1, 255])
            - Number of distinct Saturation values (int, [1, 256])
            - Number of distinct Value values (int, [1, 256])
        """
        # Convert image to HSV color space
        # Note that all three values (Hue, Satuation, and Value) are between
        # (0, 255): https://github.com/python-pillow/Pillow/issues/3650
        img_hsv: np.ndarray = np.asarray(
            Image.fromarray(image_utils.rgb_array(gui_image)).convert("HSV")
        )

        # Set color reduction threshold (pixel count)
        total_pixels: int = img_hsv.shape[0] * img_hsv.shape[1]
        color_reduction_threshold: int = int(total_pixels * cls._COLOR_REDUCTION_THRESHOLD_RATIO)

        # Number of distinct values per channel after color reduction
        return [
            int(
                np.count_nonzero(
                    np.bincount(img_hsv[:, :, channel].ravel(), minlength=256)
                    > color_reduction_threshold
                )
            )
            for channel in range(3)
        ]
