#!/usr/bin/env python

"""
Metric:
    AIM legacy segmentation


Description:
    A GUI element detection tool based on computer vision.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Oulasvirta, A., De Pascale, S., Koch, J., Langerak, T.,
        Jokinen, J.P.P., Todi, K., Laine, M., Kristhombuge, M., Zhu, Y.,
        Miniukovich, A., Palmas, G., and Weinkauf, T. (2018). Aalto Interface
        Metrics (AIM): A Service and Codebase for Computational GUI
        Evaluation. In Proceedings of the 31st Annual ACM Symposium on User
        Interface Software and Technology (UIST'18 Adjunct), pp. 16-19. ACM.
        doi: https://doi.org/10.1145/3266037.3266087


Implementation notes:
    Elements are the bounding boxes of the external contours of the Otsu
    threshold image, joined by a horizontal blur (13 px) and drawn in red if
    they are wider than 15 px and taller than 10 px. The optional overlap
    merging of edge contours (_BOUNDING_BOX) is disabled, as in AIM 2.


Change log:
    v2.1 (2026-12-09), modified for UIM by Mark Colley, 2026
      * The edge contours (median, gradient, Sobel, and Canny filters) are
        only computed when _BOUNDING_BOX is enabled; with the default
        settings they did not affect the output (same image, about 8x
        faster)
      * remove_overlaps returns an empty set for fewer than one box (AIM 2
        returned 0)
      * Removed the OpenCV debug window

    v2.0 (2022-08-05)
      * Revised implementation

    v1.0.1 (2018-10-18)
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
from uim.metrics.m24 import utils

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Khushhall Chandra Mahajan, Janin Koch, Samuli De Pascale, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: AIM legacy segmentation.
    """

    # Private constants
    _H_BLUR: int = 13  # 11 # Horizontal Blurring filter
    _V_BLUR: int = 9  # 13 # Vertical Blurring filter
    _H_THRESHOLD_MIN_SIZE: int = 10  # Minimum acceptable height of element
    _W_THRESHOLD_MIN_SIZE: int = 15  # Minimum acceptable width of element
    _DETAILED: bool = True
    _BOUNDING_BOX: bool = False  # Bounding Box

    # Private methods
    @staticmethod
    def edge_contours(img_bgr: np.ndarray, img_grey: np.ndarray) -> tuple:
        """
        External contours of the edge maps (per-channel gradients, denoised
        gradient, Sobel, and Canny), used by the optional overlap merging.

        Args:
            img_bgr: Image in OpenCV (BGR) format
            img_grey: Grey-scale image

        Returns:
            Contours of all edge maps
        """
        # Imported here: scikit-image is only needed for this optional step
        from skimage import img_as_ubyte
        from skimage.feature import canny
        from skimage.filters import rank
        from skimage.morphology import disk

        denoised = rank.median(img_grey, disk(5))
        edge_maps = [
            rank.gradient(img_bgr[:, :, 0], disk(1)),
            rank.gradient(img_bgr[:, :, 1], disk(1)),
            rank.gradient(img_bgr[:, :, 2], disk(1)),
            rank.gradient(denoised, disk(1)),
            # Upstream casts the absolute Sobel response to uint8 (wraps above 255)
            np.uint8(np.absolute(cv2.Sobel(img_grey, cv2.CV_64F, 1, 0, ksize=5))),
            img_as_ubyte(canny(img_grey, mode="constant")),
        ]
        contours: tuple = ()
        for edge_map in edge_maps:
            contours += tuple(
                cv2.findContours(edge_map, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
            )
        return contours

    @classmethod
    def segment(cls, img_bgr: np.ndarray):
        BW = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

        _, thresh = cv2.threshold(BW, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        contours_thresh, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

        temp = np.zeros_like(BW)
        if cls._BOUNDING_BOX:
            bbox = utils.remove_overlaps(cls.edge_contours(img_bgr, BW))
            for bb in bbox:
                temp = cv2.rectangle(temp, (bb.x1, bb.y1), (bb.x2, bb.y2), (255, 255, 255), 1)

        for c in contours_thresh:
            x, y, w, h = cv2.boundingRect(c)
            temp = cv2.rectangle(temp, (x, y), (x + w, y + h), (255, 255, 255), 1)

        # Horizontal Blurring filter
        size: int = cls._H_BLUR
        kmb: np.ndarray = np.zeros((size, size))
        kmb[int(size / 2), :] = np.ones(size)
        kmb = kmb / size

        # Apply horizontal blurring here
        temp = cv2.filter2D(temp, -1, kmb)
        contours_all_h, _ = cv2.findContours(temp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

        # Vertical Blurring filter
        size = cls._V_BLUR
        kmb = np.zeros((size, size))
        kmb[:, int(size / 2)] = np.ones(size)
        kmb = kmb / size

        # Apply vertical blurring here
        temp = cv2.filter2D(temp, -1, kmb)
        contours_all_v, _ = cv2.findContours(temp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

        return contours_all_v, contours_all_h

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
            - AIM legacy segmented image (str, image (PNG) encoded in Base64)
        """
        # Decode the image; RGB conversion drops alpha without compositing, as in AIM
        img_rgb: Image.Image = image_utils.rgb_image(gui_image)
        img_bgr_nparray = cv2.cvtColor(np.asarray(img_rgb), cv2.COLOR_RGB2BGR)
        img_out_bgr_nparray = np.copy(img_bgr_nparray)

        contours_all_v, contours_all_h = cls.segment(img_bgr_nparray)

        thickness = 1
        if cls._DETAILED:
            contours_all = contours_all_h
        else:
            contours_all = contours_all_v
            thickness = 2

        for c in contours_all:
            x, y, w, h = cv2.boundingRect(c)

            if w <= cls._W_THRESHOLD_MIN_SIZE:
                continue
            if h <= cls._H_THRESHOLD_MIN_SIZE:
                continue

            cv2.rectangle(
                img_out_bgr_nparray,
                (x, y),
                (x + w, y + h),
                (0, 0, 255),
                thickness,
            )

        # Convert output segmented image to PNG encoded in Base64
        img_out_rgb_nparray: np.ndarray = cv2.cvtColor(img_out_bgr_nparray, cv2.COLOR_BGR2RGB)
        img_b64: str = image_utils.to_png_image_base64(Image.fromarray(img_out_rgb_nparray))

        return [
            img_b64,
        ]
