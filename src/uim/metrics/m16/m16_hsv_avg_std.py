#!/usr/bin/env python

"""
Metric:
    HSV average and standard deviation


Description:
    HSV color space average and standard deviation.

    The HSV (Hue, Saturation, Value) color space aligns more closely with the
    human visual system. These metrics report average and standard deviation
    for each channel in HSV. Empirical research has shown hue and saturation
    channels to correlated with aesthetic impression.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Hasler, D. and Suesstrunk, S.E. (2003). Measuring Colorfulness in
        Natural Images. In Human Vision and Electronic Imaging VIII, 5007,
        87-95. SPIE. doi: https://doi.org/10.1117/12.477378


Implementation notes:
    HSV values come from PIL's 8-bit conversion: hue, saturation, and value
    are integers 0-255, truncated (not rounded) from the exact values. Hue
    code h corresponds to h * 360 / 255 degrees. The hue average is the
    circular mean, atan2(mean(sin H), mean(cos H)), in [0, 360) degrees;
    it is None if the mean resultant vector is zero. Achromatic pixels
    (white, grays, black) have hue code 0 and are included, which pulls the
    hue average towards red (0 degrees) for GUIs with large achromatic
    areas.


Change log:
    v2.1 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Bug fix: hue codes were converted to degrees with a factor of
        359 / 255 instead of 360 / 255, so pure blue had a hue of 239.33
        instead of 240 degrees. All hue averages change by a factor of up
        to 360 / 359.
      * The circular mean uses a 256-entry sine and cosine table and
        numpy.arctan2 instead of element-wise Python calls
        (about 1.2 s -> 0.06 s per 1280 x 800 image).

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
    Metric: HSV average and standard deviation.
    """

    # Private constants
    _HUE_DEGREES_PER_CODE: float = 360.0 / 255.0  # PIL hue code -> degrees

    # Private methods
    @classmethod
    def _circular_mean_hue(cls, hue_codes: np.ndarray) -> float | None:
        """
        Circular mean of PIL hue codes, in degrees [0, 360).

        Args:
            hue_codes: PIL hue codes (uint8)

        Returns:
            Mean hue in degrees, or None if the mean resultant vector is zero
        """
        counts: np.ndarray = np.bincount(hue_codes.ravel(), minlength=256)
        angles: np.ndarray = np.deg2rad(np.arange(256) / 255.0 * 360.0)
        mean_sin: float = float(np.dot(counts, np.sin(angles)) / hue_codes.size)
        mean_cos: float = float(np.dot(counts, np.cos(angles)) / hue_codes.size)
        if mean_sin == 0.0 and mean_cos == 0.0:
            return None
        hue_avg: float = float(np.rad2deg(np.arctan2(mean_sin, mean_cos)))
        if hue_avg < 0.0:
            hue_avg += 360.0
        return 0.0 if hue_avg >= 360.0 else hue_avg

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
            - Hue average (float, [0, 360), circular mean in degrees)
            - Saturation average (float, [0, 1])
            - Saturation standard deviation (float, [0, +inf))
            - Value average (float, [0, 1])
            - Value standard deviation (float, [0, +inf))
        """
        # Convert image to HSV color space
        # Note that all three values (Hue, Satuation, and Value) are between
        # (0, 255): https://github.com/python-pillow/Pillow/issues/3650
        img_hsv: np.ndarray = np.asarray(
            Image.fromarray(image_utils.rgb_array(gui_image)).convert("HSV")
        )

        # Hue is an angle, so cannot simply add and average it
        # Based on: http://mkweb.bcgsc.ca/color-summarizer/?faq#averagehue
        hue_avg: float | None = cls._circular_mean_hue(img_hsv[:, :, 0])

        # Saturation and Value in [0, 1]
        img_saturation: np.ndarray = img_hsv[:, :, 1] / 255.0
        img_value: np.ndarray = img_hsv[:, :, 2] / 255.0

        return [
            hue_avg,
            float(np.mean(img_saturation)),
            float(np.std(img_saturation)),
            float(np.mean(img_value)),
            float(np.std(img_value)),
        ]
