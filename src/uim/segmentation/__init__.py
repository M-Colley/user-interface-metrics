"""
UI element detection.

Wraps the UIED pipeline (Xie et al., 2020) in :mod:`uim.segmentation.model`.
"""

from typing import Any

from uim.common.constants import GUIType


def segment(gui_image: str, gui_type: GUIType | int | str = GUIType.DESKTOP) -> dict[str, Any]:
    """
    Detect text and non-text UI elements in a GUI image.

    Args:
        gui_image: GUI image (PNG) encoded in Base64
        gui_type: GUI type, which selects the detection parameters

    Returns:
        Segments with element bounding boxes and a visualisation (``img_b64``)
    """
    try:
        from uim.segmentation.model import Segmentation
    except ImportError as err:
        from uim.registry import missing_dependency

        raise missing_dependency(err, "Segmentation") from err
    return Segmentation.execute(gui_image, gui_type=int(GUIType.parse(gui_type)))
