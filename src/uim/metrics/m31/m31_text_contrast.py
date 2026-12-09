#!/usr/bin/env python

"""
Metric:
    Text contrast (WCAG 2.2)


Description:
    Contrast ratio between text and background for every text element of the
    UI segmentation, estimated from the pixels of the screenshot, and the
    share of text elements below the thresholds of WCAG 2.2 Success
    Criterion 1.4.3 Contrast (Minimum), level AA [1]: 4.5:1 for normal text
    and 3:1 for large text.

    Per text element (class "Text"; boxes clipped to the image, boxes with a
    side below 3 px are skipped):
    1. Relative luminance Y of each pixel as defined in WCAG 2.2:
       c = value / 255, c_lin = c / 12.92 if c <= 0.04045 else
       ((c + 0.055) / 1.055)^2.4, Y = 0.2126 R_lin + 0.7152 G_lin + 0.0722 B_lin.
    2. Otsu's threshold [2] splits the box into two classes on CIE lightness
       L* = 116 Y^(1/3) - 16 (Y > 216/24389), else 24389/27 Y, a monotone
       transform of Y that places anti-aliased edge pixels more evenly
       between text and background.
    3. The background is the class that covers the majority of the 1-px box
       border (ties: the larger class); the text is the other class.
    4. Background luminance = median of the background class. Text
       luminance = 10 % quantile of the text class on the side away from the
       background (the darkest 10 % for dark text, the lightest 10 % for
       light text). The median of the text class is biased towards the
       background by anti-aliased pixels: on rendered 10-20 px text the
       median underestimated the ratio by 4-13 % (median of log errors), the
       10 % quantile by 0-4 % (see notes/wp-c-new-metrics.md).
    5. Contrast ratio (L1 + 0.05) / (L2 + 0.05), L1 the lighter luminance. A
       box without two classes (uniform pixels) has ratio 1.

    Limitations: the ratios are estimates from rendered pixels. Anti-aliasing,
    subpixel rendering, gradients, background images, text shadows, and
    images of text affect the estimate. Text size and weight are unknown, so
    the large-text exception (3:1) cannot be applied per element; both shares
    are reported instead. Exempt text (logotypes, incidental text) is not
    detected. Elements are only as accurate as the segmentation.

    Category: Accessibility > Perceivable > Distinguishable.


References:
    1.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C
        Recommendation, 5 October 2023. https://www.w3.org/TR/WCAG22/

    2.  Otsu, N. (1979). A Threshold Selection Method from Gray-Level
        Histograms. IEEE Transactions on Systems, Man, and Cybernetics, 9(1),
        62-66. doi: https://doi.org/10.1109/TSMC.1979.4310076


License:
    MIT.


Change log:
    v1.0 (2026-12-09)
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
from skimage.filters import threshold_otsu

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Text contrast (WCAG 2.2).
    """

    # WCAG 2.2 SC 1.4.3 (AA) thresholds
    AA_NORMAL_TEXT: float = 4.5
    AA_LARGE_TEXT: float = 3.0

    # Relative luminance (WCAG 2.2, sRGB)
    _LINEAR_THRESHOLD: float = 0.04045
    _LUMINANCE_WEIGHTS: np.ndarray = np.array([0.2126, 0.7152, 0.0722])

    _TEXT_CLASS: str = "text"
    _MIN_SIDE: int = 3  # px
    _TEXT_QUANTILE: float = 0.1

    # Visualization (RGB)
    _COLOR_PASS: tuple[int, int, int] = (0, 170, 0)  # >= 4.5:1
    _COLOR_LARGE_ONLY: tuple[int, int, int] = (255, 140, 0)  # [3, 4.5)
    _COLOR_FAIL: tuple[int, int, int] = (220, 0, 0)  # < 3:1
    _LINE_WIDTH: int = 2

    @classmethod
    def relative_luminance(cls, rgb: np.ndarray) -> np.ndarray:
        """Relative luminance (WCAG 2.2) of sRGB uint8 values; the last axis holds R, G, B."""
        c = np.arange(256) / 255.0
        lut = np.where(c <= cls._LINEAR_THRESHOLD, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return lut[np.asarray(rgb, dtype=np.uint8)] @ cls._LUMINANCE_WEIGHTS

    @staticmethod
    def contrast_ratio(luminance_a: float, luminance_b: float) -> float:
        """WCAG contrast ratio (L1 + 0.05) / (L2 + 0.05), L1 the lighter luminance."""
        lighter, darker = max(luminance_a, luminance_b), min(luminance_a, luminance_b)
        return (lighter + 0.05) / (darker + 0.05)

    @staticmethod
    def cie_lightness(luminance: np.ndarray) -> np.ndarray:
        """CIE 1976 lightness L* of relative luminance Y (white point Y = 1)."""
        y = np.asarray(luminance, dtype=float)
        return np.where(y > 216 / 24389, 116.0 * np.cbrt(y) - 16.0, 24389 / 27 * y)

    @classmethod
    def element_contrast(cls, luminance: np.ndarray) -> float:
        """
        Estimate the text contrast ratio of one text box.

        Args:
            luminance: Relative luminance of the pixels of the box (2-D)

        Returns:
            Contrast ratio in [1, 21]
        """
        lightness = cls.cie_lightness(luminance)
        if lightness.max() == lightness.min():
            return 1.0
        upper = lightness > threshold_otsu(lightness)

        border = np.zeros(luminance.shape, dtype=bool)
        border[[0, -1], :] = True
        border[:, [0, -1]] = True
        upper_on_border = 2 * np.count_nonzero(upper & border) - np.count_nonzero(border)
        if upper_on_border == 0:  # tie: the larger class is the background
            upper_on_border = 2 * np.count_nonzero(upper) - upper.size
        background = upper if upper_on_border > 0 else ~upper

        text_values = luminance[~background]
        if text_values.size == 0:
            return 1.0
        background_luminance = float(np.median(luminance[background]))
        dark_text = background_luminance > float(np.median(text_values))
        q = cls._TEXT_QUANTILE if dark_text else 1.0 - cls._TEXT_QUANTILE
        text_luminance = float(np.quantile(text_values, q))
        return cls.contrast_ratio(background_luminance, text_luminance)

    @classmethod
    def text_boxes(cls, gui_segments: dict[str, Any], width: int, height: int) -> np.ndarray:
        """
        Boxes of the text elements in image coordinates.

        Boxes are scaled if the segmentation refers to a different image size,
        clipped to the image, and dropped if a side is below 3 px.

        Returns:
            Integer array of shape (n, 4) with columns x0, y0, x1, y1 (x1 and y1 exclusive)
        """
        boxes = np.array(
            [
                [
                    s["position"]["column_min"],
                    s["position"]["row_min"],
                    s["position"]["column_max"],
                    s["position"]["row_max"],
                ]
                for s in gui_segments.get("segments", [])
                if str(s.get("class", "")).lower() == cls._TEXT_CLASS
            ],
            dtype=float,
        ).reshape(-1, 4)
        shape = gui_segments.get("img_shape")
        if shape is not None and (int(shape[0]), int(shape[1])) != (height, width):
            boxes *= [width / shape[1], height / shape[0], width / shape[1], height / shape[0]]
        boxes = np.clip(np.rint(boxes), 0, [width, height, width, height]).astype(np.intp)
        keep = (boxes[:, 2] - boxes[:, 0] >= cls._MIN_SIDE) & (
            boxes[:, 3] - boxes[:, 1] >= cls._MIN_SIDE
        )
        return boxes[keep]

    @classmethod
    def _box_color(cls, ratio: float) -> tuple[int, int, int]:
        if ratio >= cls.AA_NORMAL_TEXT:
            return cls._COLOR_PASS
        if ratio >= cls.AA_LARGE_TEXT:
            return cls._COLOR_LARGE_ONLY
        return cls._COLOR_FAIL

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
            gui_segments: GUI segments (required)
            gui_url: GUI URL (not used)

        Returns:
            Results (list of measures)
            - Number of text elements analyzed (int, [0, +inf))
            - Share of text elements below 4.5:1 (float, [0, 1]; None without text elements)
            - Share of text elements below 3:1 (float, [0, 1]; None without text elements)
            - Median contrast ratio (float, [1, 21]; None without text elements)
            - Text elements colored by contrast (str, image (PNG) encoded in Base64)
        """
        if gui_segments is None:
            raise ValueError("The value of 'gui_segments' cannot be 'None'.")

        img_rgb = np.asarray(image_utils.rgb_image(gui_image))
        height, width = img_rgb.shape[:2]
        luminance = cls.relative_luminance(img_rgb)

        boxes = cls.text_boxes(gui_segments, width, height)
        ratios = np.array(
            [cls.element_contrast(luminance[y0:y1, x0:x1]) for x0, y0, x1, y1 in boxes]
        )

        canvas = img_rgb.copy()
        for (x0, y0, x1, y1), ratio in zip(boxes, ratios, strict=True):
            cv2.rectangle(
                canvas,
                (int(x0), int(y0)),
                (int(x1) - 1, int(y1) - 1),
                cls._box_color(ratio),
                thickness=cls._LINE_WIDTH,
            )
        visualization = image_utils.to_png_image_base64(Image.fromarray(canvas))

        n_elements = int(ratios.size)
        if n_elements == 0:
            return [0, None, None, None, visualization]
        return [
            n_elements,
            float(np.mean(ratios < cls.AA_NORMAL_TEXT)),
            float(np.mean(ratios < cls.AA_LARGE_TEXT)),
            float(np.median(ratios)),
            visualization,
        ]
