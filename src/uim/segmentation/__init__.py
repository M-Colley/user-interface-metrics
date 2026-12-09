"""
UI element detection.

Wraps the UIED pipeline (Xie et al., 2020) in :mod:`uim.segmentation.model`.
Text lines come from RapidOCR (PP-OCR models on ONNX Runtime); importing this
package does not load the OCR models.
"""

from typing import Any

from uim.common.constants import GUIType


def segment(gui_image: str, gui_type: GUIType | int | str = GUIType.DESKTOP) -> dict[str, Any]:
    """
    Detect text and non-text UI elements in a GUI image.

    The first call in a process loads the OCR models (a few seconds); later
    calls reuse them.

    Args:
        gui_image: GUI image (PNG) encoded in Base64
        gui_type: GUI type, which selects the detection parameters (the mobile
            parameters detect smaller elements and use a smaller paragraph gap)

    Returns:
        A dictionary with three keys::

            {
                "segments": [
                    {
                        "id": int,
                        "class": str,
                        "subclass": None,
                        "height": int,
                        "width": int,
                        "position": {
                            "column_min": int,
                            "row_min": int,
                            "column_max": int,
                            "row_max": int,
                        },
                        "text_content": str,  # only if class == "Text"
                        "children": [int],  # only if the element contains others
                        "parent": int,  # only if another element contains it
                    },
                    ...
                ],
                "img_shape": (height, width, 3),
                "img_b64": str,
            }

        ``segments`` lists the detected elements. Non-text elements come
        first, text elements after them. ``id`` is the index of the element
        in ``segments``. ``class`` is ``"Text"`` for text, ``"Block"`` for a
        rectangular frame that encloses other elements, and ``"Component"``
        for any other non-text element. ``subclass`` is always ``None``.
        ``position`` holds pixel coordinates in the input image with the
        origin at the top left; ``width == column_max - column_min`` and
        ``height == row_max - row_min``. ``text_content`` is the recognized
        text; text lines merged into a paragraph are joined with ``"\\n"``.
        ``children`` lists the ids of all elements inside the element
        (including nested ones) and ``parent`` is the highest id among the
        elements that contain it; containment allows a tolerance of 2 pixels.
        ``img_shape`` is the shape of the input image after conversion to RGB
        (a tuple; JSON turns it into a list). ``img_b64`` is a PNG image
        encoded in Base64 that shows the input image with text boxes in red
        and non-text boxes in green.
    """
    try:
        from uim.segmentation.model import Segmentation
    except ImportError as err:
        from uim.registry import missing_dependency

        raise missing_dependency(err, "Segmentation") from err
    return Segmentation.execute(gui_image, gui_type=int(GUIType.parse(gui_type)))
