"""
Constants shared by the UIM package, its metrics, and its tools.

Derived from the AIM constants module by Markku Laine (Aalto University).
"""

from enum import IntEnum

# ----------------------------------------------------------------------------
# GUI types
# ----------------------------------------------------------------------------


class GUIType(IntEnum):
    """GUI type passed to metrics. The integer values match AIM 2."""

    DESKTOP = 0
    MOBILE = 1

    @classmethod
    def parse(cls, value: "GUIType | int | str") -> "GUIType":
        """Parse a GUI type from an enum member, an integer, or a name such as ``"mobile"``."""
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            try:
                return cls[value.strip().upper()]
            except KeyError as err:
                raise ValueError(
                    f"Unknown GUI type {value!r}; expected 'desktop' or 'mobile'"
                ) from err
        return cls(int(value))


# Backward-compatible aliases used by the metric implementations
GUI_TYPE_DESKTOP: int = GUIType.DESKTOP.value
GUI_TYPE_MOBILE: int = GUIType.MOBILE.value

# ----------------------------------------------------------------------------
# Images
# ----------------------------------------------------------------------------

IMAGE_QUALITY_JPEG: int = 75
IMAGE_COMPRESS_LEVEL_PNG: int = 6
IMAGE_BACKGROUND_COLOR: tuple[int, int, int] = (255, 255, 255)

# Canonical evaluation viewport in CSS pixels at a device pixel ratio of 1.
# Desktop matches AIM 2 and the ALEXA_500 reference dataset. Mobile matches the
# logical viewport of current 6.1-inch phones (for example iPhone 12 to 16).
IMAGE_WIDTH_DESKTOP: int = 1280
IMAGE_HEIGHT_DESKTOP: int = 800
IMAGE_WIDTH_MOBILE: int = 390
IMAGE_HEIGHT_MOBILE: int = 844

VIEWPORTS: dict[GUIType, tuple[int, int]] = {
    GUIType.DESKTOP: (IMAGE_WIDTH_DESKTOP, IMAGE_HEIGHT_DESKTOP),
    GUIType.MOBILE: (IMAGE_WIDTH_MOBILE, IMAGE_HEIGHT_MOBILE),
}

# Upper bound for decoded input images (protects against decompression bombs)
MAX_INPUT_PIXELS: int = 40_000_000

# ----------------------------------------------------------------------------
# Batch evaluation
# ----------------------------------------------------------------------------

EVALUATOR_EXCLUDE_FILENAME: str = "exclude.txt"
