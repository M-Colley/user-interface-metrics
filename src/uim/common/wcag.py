"""
WCAG 2.2 color computations shared by the contrast metrics.

Relative luminance and contrast ratio follow the WCAG 2.2 definitions
(https://www.w3.org/TR/WCAG22/#dfn-relative-luminance), with the sRGB
linearization threshold of 0.04045.
"""

import numpy as np


def relative_luminance(rgb: np.ndarray) -> np.ndarray:
    """WCAG 2.2 relative luminance of sRGB colors with channels in [0, 255]."""
    c = np.asarray(rgb, dtype=float) / 255.0
    linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return linear @ np.array([0.2126, 0.7152, 0.0722])


def contrast_ratio(rgb1: np.ndarray, rgb2: np.ndarray) -> np.ndarray:
    """WCAG 2.2 contrast ratio, in [1, 21]."""
    l1, l2 = relative_luminance(rgb1), relative_luminance(rgb2)
    return (np.maximum(l1, l2) + 0.05) / (np.minimum(l1, l2) + 0.05)


def dominant_color(pixels: np.ndarray) -> tuple[np.ndarray, float]:
    """Most frequent color of an (h, w, 3) array and the share of pixels it covers."""
    flat = pixels.reshape(-1, 3).astype(np.int32)
    packed = (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]
    values, counts = np.unique(packed, return_counts=True)
    top = int(np.argmax(counts))
    v = int(values[top])
    return np.array([v >> 16, (v >> 8) & 255, v & 255], dtype=float), counts[top] / packed.size
