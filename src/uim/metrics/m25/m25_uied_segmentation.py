#!/usr/bin/env python

"""
Metric:
    UIED segmentation


Description:
    A GUI element detection toolkit that leverages old-fashioned computer
    vision algorithms for non-text region extraction, and deep learning
    models to perform text detection and recognition. The result shows the
    detected elements on the GUI image: text in red, other elements in
    green.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Xie, M., Feng, S., Xing, Z., Chen, J., and Chen, C. (2020). UIED: A
        Hybrid Tool for GUI Element Detection. In Proceedings of the 28th ACM
        Joint Meeting on European Software Engineering Conference and
        Symposium on the Foundations of Software Engineering (ESEC/FSE '20),
        pp. 1655-1659. ACM. doi: https://doi.org/10.1145/3368089.3417940

    2.  Chen, J., Xie, M., Xing, Z., Chen, C., Xu, X., Zhu, L., and Li, G.
        (2020). Object Detection for Graphical User Interface: Old Fashioned
        or Deep Learning or a Combination? In Proceedings of the 28th ACM
        Joint Meeting on European Software Engineering Conference and
        Symposium on the Foundations of Software Engineering (ESEC/FSE '20),
        pp. 1202-1214. ACM. doi: https://doi.org/10.1145/3368089.3409691


Implementation notes:
    UIM detects text with RapidOCR (PP-OCR models on ONNX Runtime) instead
    of the OCR used in [1]; see uim.segmentation for details. The image
    classification step of [1] (CNN element classes) is not used.


Change log:
    v1.1 (2026-12-09), modified for UIM by Mark Colley, 2026
      * Segments without a visualization (for example precomputed segments
        loaded from JSON) are drawn on the GUI image
      * Applies to desktop and mobile GUIs (UIED has parameters for both)

    v1.0 (2022-08-05)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
from typing import Any

# Third-party modules
import cv2
import numpy as np
from PIL import Image
from pydantic import HttpUrl

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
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
    Metric: UIED segmentation.

    Reference:
        Based on Xie et al.'s Python implementation available at https://github.com/MulongXie/UIED.
    """

    # Private constants
    _COLOR_TEXT_RGB: tuple[int, int, int] = (255, 0, 0)
    _COLOR_NON_TEXT_RGB: tuple[int, int, int] = (0, 255, 0)

    # Private methods
    @classmethod
    def draw_segments(cls, gui_image: str, segments: list) -> str:
        """
        Draw the segment boxes on the GUI image (as uim.segmentation does).

        Args:
            gui_image: GUI image (PNG) encoded in Base64
            segments: List of GUI elements

        Returns:
            Image (PNG) encoded in Base64
        """
        img: np.ndarray = np.array(image_utils.rgb_image(gui_image))
        for element in segments:
            position = element["position"]
            cv2.rectangle(
                img,
                (position["column_min"], position["row_min"]),
                (position["column_max"], position["row_max"]),
                cls._COLOR_TEXT_RGB if element["class"] == "Text" else cls._COLOR_NON_TEXT_RGB,
                1,
            )
        return image_utils.to_png_image_base64(Image.fromarray(img))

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
            - UIED segmented image (str, image (PNG) encoded in Base64)
        """
        if gui_segments is None:
            raise ValueError("The value of 'gui_segments' cannot be 'None'.")

        # Use the visualization of the segmentation step if available
        segmented_im_b64: str | None = gui_segments.get("img_b64")
        if segmented_im_b64 is None:
            segmented_im_b64 = cls.draw_segments(gui_image, gui_segments["segments"])

        return [
            segmented_im_b64,
        ]
