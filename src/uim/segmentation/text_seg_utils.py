#!/usr/bin/env python

"""
Text segmentation utility functions of the UIED pipeline.

Based on Xie et al.'s Python implementation available at
https://github.com/MulongXie/UIED (Apache-2.0, see LICENSE).

Modified for UIM by Mark Colley, 2026: text lines come from RapidOCR
(``text_cvt_ocr_format_rapidocr``) instead of PaddleOCR, and the unused
debug drawing functions were removed.
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Third-party modules
import numpy as np

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.0"


# ----------------------------------------------------------------------------
# Text segmentation utility functions
# ----------------------------------------------------------------------------


class Text:
    def __init__(self, id, content, location):
        self.id = id
        self.content = content
        self.location = location

        self.width = self.location["right"] - self.location["left"]
        self.height = self.location["bottom"] - self.location["top"]
        self.area = self.width * self.height


def text2json(texts, img_shape):
    output = {"img_shape": img_shape, "texts": []}
    for text in texts:
        c = {"id": text.id, "content": text.content}
        loc = text.location
        c["column_min"], c["row_min"], c["column_max"], c["row_max"] = (
            loc["left"],
            loc["top"],
            loc["right"],
            loc["bottom"],
        )
        c["width"] = text.width
        c["height"] = text.height
        output["texts"].append(c)
    return output


def text_cvt_ocr_format_rapidocr(boxes, contents):
    """
    Convert RapidOCR text lines to Text objects.

    Args:
        boxes: Text line quadrilaterals (n, 4, 2) as (x, y) points, or None
        contents: Recognized text of each line, or None

    Returns:
        Texts with the axis-aligned bounding box of each quadrilateral
        (coordinates truncated to integers, as for PaddleOCR upstream)
    """
    texts = []
    if boxes is None or contents is None:
        return texts
    for i, (points, content) in enumerate(zip(boxes, contents, strict=True)):
        points = np.asarray(points)
        location = {
            "left": int(points[:, 0].min()),
            "top": int(points[:, 1].min()),
            "right": int(points[:, 0].max()),
            "bottom": int(points[:, 1].max()),
        }
        texts.append(Text(i, content, location))
    return texts
