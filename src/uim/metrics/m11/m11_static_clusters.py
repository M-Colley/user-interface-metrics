#!/usr/bin/env python

"""
Metric:
    Static clusters


Description:
    The number of static 32-sized color clusters; only clusters with more
    than five values are counted.

    In previous papers [2, 3], Miniukovich et al. use color reduction; only
    RGB values covering more than five pixels (for desktop) or two pixels
    (for mobile) are counted). However, in their most recent work [1], color
    reduction is not used; instead, clusters with more than five values are
    counted. As [1] is their most recent work, this code follows its
    approach.

    Category: Visual complexity > Information amount > Color variability >
    Dominant colors. For details, see CV4 [1], A1 [2], and C6 [3].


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


Implementation notes:
    Each RGB channel is divided into 32 bins of 8 values, which gives
    32 x 32 x 32 = 32768 cells. A cell counts as a cluster if it contains
    more than five pixels. [1, 2, 3] describe "32 x 32 x 32" color cubes
    without stating whether 32 is the number of bins or the bin width; AIM
    v2.0 uses 32 bins per channel and this implementation keeps it.


Change log:
    v2.1 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Bins pixels with NumPy instead of a loop over the color histogram
        (same results; about 0.40 s -> 0.05 s per 1280 x 800 image). Corrected a comment that described the bin width as
        32 values; the code uses 32 bins of width 8.

    v2.0 (2022-05-16)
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

__author__ = "Amir Hossein Kargaran, Markku Laine, Thomas Langerak, Yuxi Zhu, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Static clusters.
    """

    # Private constants
    _CUBE_SIZE: int = 32  # number of bins per RGB channel (bin width 256 / 32 = 8 values)
    _CLUSTER_REDUCTION_THRESHOLD: int = 5  # only cells containing more than 5 pixels are counted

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
            - Number of static color clusters (int, [0, 32^3])
        """
        img_rgb: np.ndarray = image_utils.rgb_array(gui_image)

        # Bin index per channel: floor(value * 32 / 256), i.e., value // 8
        bins: np.ndarray = (img_rgb.reshape(-1, 3).astype(np.int32) * cls._CUBE_SIZE) // 256
        cells: np.ndarray = (bins[:, 0] * cls._CUBE_SIZE + bins[:, 1]) * cls._CUBE_SIZE + bins[:, 2]
        cell_counts: np.ndarray = np.bincount(cells, minlength=cls._CUBE_SIZE**3)

        # The amount of cells that have more than cls._CLUSTER_REDUCTION_THRESHOLD pixels
        n_clusters: int = int(np.count_nonzero(cell_counts > cls._CLUSTER_REDUCTION_THRESHOLD))

        return [
            n_clusters,
        ]
