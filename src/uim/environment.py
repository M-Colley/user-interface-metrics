"""
Versions of Python and of the packages that can change metric values.

Reports include this information so that results can be reproduced and
differences between installations traced, for example OCR output that changes
with the rapidocr version.
"""

import functools
import importlib.metadata
import platform
import sys

# Packages whose versions can change metric values (image decoding and
# encoding, image processing, OCR, deep learning, browser capture, text
# statistics). Packages that are not installed are omitted.
PACKAGES: tuple[str, ...] = (
    "numpy",
    "scipy",
    "pillow",
    "opencv-python-headless",
    "opencv-python",
    "scikit-image",
    "pyrtools",
    "matplotlib",
    "rapidocr",
    "openvino",
    "torch",
    "pyfive",
    "playwright",
    "textstat",
)


@functools.cache
def environment() -> dict[str, object]:
    """Return the Python version, the platform, and the installed versions of `PACKAGES`."""
    packages: dict[str, str] = {}
    for name in PACKAGES:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(terse=True),
        "machine": platform.machine(),
        "packages": packages,
    }
