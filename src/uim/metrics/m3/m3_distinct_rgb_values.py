#!/usr/bin/env python

"""
Metric:
    Distinct RGB values


Description:
    The number of distinct values in the RGB color space after color
    reduction; only values covering more than five pixels (for desktop)
    or two pixels (for mobile) are counted.

    Category: Visual complexity > Information amount > Color variability >
    Color range. For details, see CV2 [1], A3 [2], and C4 [3].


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


Change log:
    v2.1 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Counts colors with NumPy on the shared decoded image instead of
        PIL's color histogram (same results, about 2 times faster).
      * Transparency: the alpha channel is dropped without compositing, as
        in v2.0. A transparent pixel counts with its stored RGB value.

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
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Markku Laine, Kseniia Palin, Thomas Langerak, Yuxi Zhu, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Distinct RGB values.
    """

    # Private constants
    _COLOR_REDUCTION_THRESHOLD_DESKTOP: int = 5
    _COLOR_REDUCTION_THRESHOLD_MOBILE: int = 2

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
            - Number of distinct RGB values (int, [0, +inf))
        """
        img_rgb: np.ndarray = image_utils.rgb_array(gui_image)

        # Pixel count of every distinct RGB value
        flat: np.ndarray = img_rgb.reshape(-1, 3).astype(np.uint32)
        codes: np.ndarray = (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]
        _, counts = np.unique(codes, return_counts=True)

        # Set color reduction threshold; five (pixels) for desktop GUIs and
        # two (pixels) for mobile GUIs
        color_reduction_threshold: int = (
            cls._COLOR_REDUCTION_THRESHOLD_MOBILE
            if gui_type == GUI_TYPE_MOBILE
            else cls._COLOR_REDUCTION_THRESHOLD_DESKTOP
        )

        # Calculate number of distinct RGB values after color reduction
        n_distinct_rgb_values: int = int(np.count_nonzero(counts > color_reduction_threshold))

        return [
            n_distinct_rgb_values,
        ]
