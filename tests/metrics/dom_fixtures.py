"""
Synthetic DOM snapshots and screenshots for the DOM-based metrics.
"""

import random

from PIL import Image, ImageDraw

from uim.common import image_utils


def item(x, y, width, height, in_viewport=True, **extra):
    return {"x": x, "y": y, "width": width, "height": height, "in_viewport": in_viewport, **extra}


def blank_image(width=1280, height=800) -> str:
    return image_utils.to_png_image_base64(Image.new("RGB", (width, height), "white"))


def contrast_image() -> str:
    """White page with glyph-like strokes in four text boxes and one noise box."""
    img = Image.new("RGB", (1280, 800), "white")
    draw = ImageDraw.Draw(img)
    for y, color in ((10, (0, 0, 0)), (40, (170, 170, 170)), (100, (118, 118, 118))):
        for x in range(12, 208, 8):
            draw.rectangle(
                (x, y + 4, x + 1, y + 15), fill=color
            )  # 2 px wide strokes, ~20% coverage
    rng = random.Random(0)
    for py in range(70, 90):
        for px in range(10, 210):
            img.putpixel((px, py), (rng.randrange(256), rng.randrange(256), rng.randrange(256)))
    return image_utils.to_png_image_base64(img)
