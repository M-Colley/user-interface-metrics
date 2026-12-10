#!/usr/bin/env python

"""
Metric:
    Distinct RGB values per dynamic cluster


Description:
    The ratio of distinct RGB values to the number of dynamic clusters.

    Category: Visual complexity > Information amount > Color variability >
    Color range. For details, see CV3 [1] and A8 [2].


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


Change log:
    v3.1 (2026-12-09)
      * None for GUIs without a dynamic cluster (was 0.0); the ratio is
        undefined.

    v3.0 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Uses the corrected and vectorised dynamic clusters of m12 v3.0 (each
        color is counted once; about 40 s -> 0.14 s per 1280 x 800 image).

    v2.0 (2022-06-09)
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
from uim.metrics.m12.m12_dynamic_clusters import Metric as m12

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Thomas Langerak, Yuxi Zhu, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "3.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Distinct RGB values per dynamic cluster.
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
            - Ratio of distinct RGB values to the number of dynamic clusters
              (float, [0, +inf)); None if there is no dynamic cluster, because
              the ratio is then undefined
        """
        img_rgb: np.ndarray = image_utils.rgb_array(gui_image)
        center_of_clusters: list[list[int]] = m12.get_dynamic_clusters(img_rgb, gui_type)

        # Number of dynamic clusters and of the distinct RGB values in them
        count_dynamic_cluster: int = len(center_of_clusters)
        num_distinct_rgb: int = sum(cluster[4] for cluster in center_of_clusters)

        # Ratio of distinct RGB values to the number of dynamic clusters
        ratio_unq_colors_dynamic_cluster: float | None = (
            num_distinct_rgb / count_dynamic_cluster if count_dynamic_cluster > 0 else None
        )

        return [
            ratio_unq_colors_dynamic_cluster,
        ]
