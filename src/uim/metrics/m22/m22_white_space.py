#!/usr/bin/env python

"""
Metric:
    White space


Description:
    The proportion of white space: the share of GUI pixels that no detected
    element (UIED segment) covers.

    Category: Visual complexity > Layout quality.
    For details, see 'White space' [1].


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Miniukovich, A. and De Angeli, A. (2015). Computation of Interface
        Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human
        Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM.
        doi: https://doi.org/10.1145/2702123.2702575


Implementation notes:
    The elements come from the UIED segmentation (see uim.segmentation),
    which differs from the block detection used in [1]. Element boxes cover
    the pixels [row_min, row_max) x [column_min, column_max).


Change log:
    v1.1 (2026-12-09), modified for UIM by Mark Colley, 2026
      * Boxes are clipped to the image, so negative coordinates no longer
        wrap around to the opposite border

    v1.0 (2022-08-05)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import numpy as np
from pydantic import HttpUrl

# First-party modules
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.interfaces import UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "1.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: White space.
    """

    # Public methods
    @classmethod
    def execute_metric(
        cls,
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: HttpUrl | None = None,
    ) -> list[int | float | str] | None:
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
            - White space (float, [0, 1])
        """
        # Based on [1] this metric should not apply for mobile GUIs.
        if gui_type == GUI_TYPE_MOBILE:
            raise ValueError("The value of 'gui_type' cannot be 1 (mobile).")

        if gui_segments is None:
            raise ValueError("The value of 'gui_segments' cannot be 'None'.")

        # Mark the pixels covered by at least one element
        height, width = gui_segments["img_shape"][:2]
        covered = np.zeros((height, width), dtype=bool)
        for element in gui_segments["segments"]:
            position = element["position"]
            covered[
                max(0, position["row_min"]) : max(0, position["row_max"]),
                max(0, position["column_min"]) : max(0, position["column_max"]),
            ] = True

        # Compute white space (proportion of uncovered pixels)
        white_space: float = float(np.mean(~covered))

        return [
            white_space,
        ]
