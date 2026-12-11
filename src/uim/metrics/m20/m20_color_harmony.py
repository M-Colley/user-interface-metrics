#!/usr/bin/env python

"""
Metric:
    Color harmony


Description:
    Distance of the hues of a GUI to the closest harmonic hue template, and
    the GUI recolored to that template.

    Hues are taken from the 8-bit HSV representation of OpenCV (2 degree hue
    resolution). The saturation-weighted hue histogram of the image is
    compared with eight hue templates at 360 integer orientations. The
    distance is the harmony function F of [1] (Eq. 1): the sum over all
    pixels of the arc length (radians) from the pixel hue to the closest
    border of the template, weighted by the saturation in [0, 1]. The
    template and orientation with the lowest F are selected (Eq. 2). Hues
    outside the selected template are shifted toward it with a Gaussian
    falloff (Eq. 3). Gray and single-hue images have a distance of 0.

    Results:
    0. Distance F to the closest harmonic template (not normalized by the
       number of pixels).
    1. Harmonized image (PNG, Base64).
    2. Hue histograms of the input and the harmonized image with the selected
       template (PNG, Base64).

    Category: Color perception > Color harmony.
    For details, see [1] and [2].


Source:
    Written from the equations of Cohen-Or et al. (2006) [1] and the hue
    templates of Matsuda (1995) [2], with the sector widths of the appendix
    of [1] (18, 93.6, 79.2, and 180 degrees). The code contains no
    third-party code.


References:
    1.  Cohen-Or, D., Sorkine, O., Gal, R., Leyvand, T., and Xu, Y.Q. (2006).
        Color Harmonization. ACM Transactions on Graphics, 25(3), 624-630.
        doi: https://doi.org/10.1145/1141911.1141933

    2.  Matsuda, Y. (1995). Color design. Asakura Shoten (in Japanese).


Implementation notes:
    * The OpenCV 8-bit HSV representation limits the hue resolution to
      2 degrees.
    * F is not normalized. Its values depend on the image size, so desktop
      and mobile values are not comparable.
    * The orientation is searched on an integer grid of 1 degree. The paper
      minimizes the orientation with Brent's method.
    * Ties are broken by the first pair in the order of templates (i, V, L,
      mirror_L, I, T, Y, X), then by ascending orientation. A pair is tied
      if F is within a relative 1e-12 of the minimum.
    * Template L is also evaluated as its mirror image (mirror_L), which
      Section 3 of [1] names.
    * Eq. 3 uses sigma = w / 2, where w is the width of the closest sector
      (Section 4.1 of [1]). [1] maps all hues toward the sector center.
      This implementation shifts only the hues outside the template. Hues
      on a sector border count as inside and stay unchanged.
    * The gray template N of [1] is not used.
    * Shifted hues are rounded to the nearest hue code.
    * The graph-cut step of [1] (spatial coherence) is not implemented.


Change log:
    v3.0 (2026-12-11)
      * Reimplemented by Mark Colley from the equations of [1] without
        third-party code; MIT.
      * Same template and orientation as v2.0 for all 41 test images and
        all 427 ALEXA_500 screenshots. The distance F differs from v2.0 by
        at most a relative 1.1e-14.
      * Shifted hues are rounded to the nearest hue code (v2.0 truncated).
        This changes one hue code in a median of 2.0 percent of the
        pixels. Hues on a sector border stay unchanged (v2.0 shifted
        them). Plots redrawn.
      * Pixels with an unshifted hue keep their RGB values. v2.0 converted
        every pixel back from 8-bit HSV, which changes most colors by up
        to 6 levels per channel.

    v2.0 (2026-12-09)
      * Modified for UIM by Mark Colley: harmony scores from a
        saturation-weighted hue histogram, deterministic tie-breaking,
        faster plots.

    v1.0 (2022-06-29)
      * Initial implementation by Amir Hossein Kargaran and Markku Laine
        (AIM).
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
from PIL import Image

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface
from uim.metrics.m20 import harmony

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-11"
__version__ = "3.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Color harmony.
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
            gui_segments: GUI segments (not used)
            gui_url: GUI URL (not used)

        Returns:
            Results (list of measures)
            - Distance to the closest harmonic template (float, [0, +inf))
            - Harmonized image (PNG image encoded in Base64)
            - Source and target hues (PNG image encoded in Base64)
        """
        rgb = image_utils.rgb_array(gui_image)
        distance, harmonized, s_source, s_target, name, alpha = harmony.harmonize(rgb)
        plot = harmony.hue_plot(s_source, s_target, harmony.TEMPLATES[name], alpha)
        return [
            float(distance),
            image_utils.to_png_image_base64(Image.fromarray(harmonized)),
            image_utils.to_png_image_base64(Image.fromarray(plot)),
        ]
