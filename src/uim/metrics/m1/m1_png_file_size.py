#!/usr/bin/env python

"""
Metric:
    PNG file size


Description:
    The file size (in bytes) of an image, saved in the PNG format
    (24-bit per pixel).

    Category: Visual complexity > Information amount > Color variability >
    Color range. For details, see CV1 [1], A4 [2], and C5 [3].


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
    The metric encodes every GUI image the same way before measuring it: RGB
    (transparency composited on white), Pillow PNG encoder, zlib compression
    level 6. AIM 2 measured the file as uploaded, so its values also depended
    on the encoder, the color type (RGB or RGBA), and the compression level of
    the screenshot tool. The compressed size still varies with the zlib build
    and the processor. On the three test screenshots, Pillow 13.0 (zlib-ng)
    gives sizes on a Linux CI runner that differ from those on a Windows PC by
    up to 1.7 %.

Change log:
    v3.0 (2026-12-09)
      * Measure a canonical PNG encoding of the pixels (v2.1 measured the
        uploaded file).

    v2.1 (2026-12-09)
      * UIM type hints; no change in behaviour.

    v2.0 (2021-02-11)
      * Revised implementation

    v1.0 (2017-05-29)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

import base64
from typing import Any

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, IMAGE_COMPRESS_LEVEL_PNG
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Markku Laine, Thomas Langerak, Yuxi Zhu"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "3.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: PNG file size.

    The size of a canonical PNG encoding of the pixels (RGB, Pillow, zlib
    compression level IMAGE_COMPRESS_LEVEL_PNG). The value varies by up to
    1.7 % between zlib builds and processors.
    """

    # Public methods
    @staticmethod
    def execute_metric(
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
            - PNG file size in bytes (int, [0, +inf))
        """
        # Calculate PNG file size in bytes according to:
        # https://blog.aaronlenoir.com/2017/11/10/get-original-length-from-base-64-string/
        png_image_base64: str = image_utils.to_png_image_base64(
            image_utils.rgb_image(gui_image), png_image_compress_level=IMAGE_COMPRESS_LEVEL_PNG
        )
        png_file_size_in_bytes: int = len(base64.b64decode(png_image_base64))

        return [
            png_file_size_in_bytes,
        ]
