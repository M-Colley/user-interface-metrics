#!/usr/bin/env python

"""
Color harmony utility functions.

Some code is imported and adapted from
https://github.com/tartarskunk/ColorHarmonization.

Hues are in degrees. OpenCV stores the hue of 8-bit HSV images as H / 2, so
the hue resolution is 2 degrees and hue codes are 0 to 179.

Modified for UIM by Mark Colley, 2026: the harmony scores of all template
orientations are computed from a saturation-weighted hue histogram instead
of per-pixel arrays, hue shifts are computed once per hue code, circular
distances wrap correctly for angles outside [0, 360), and plots use the
object-oriented Matplotlib API (no pyplot state or GUI backend, Matplotlib
loaded lazily) with one patch collection per bar series.
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from io import BytesIO
from typing import TYPE_CHECKING, cast

import cv2
import numpy as np

if TYPE_CHECKING:
    import matplotlib.axes
    import matplotlib.figure

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.0"

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

N_HUE_CODES: int = 180  # OpenCV 8-bit hue codes, 2 degrees each
HUE_DEGREES: np.ndarray = np.arange(N_HUE_CODES, dtype=np.int32) * 2


# ----------------------------------------------------------------------------
# Color harmony utility functions
# ----------------------------------------------------------------------------


def deg_distance(deg_arr: np.ndarray, deg_float: float | np.ndarray) -> np.ndarray:
    """
    Compute the arc distance on the hue circle between angles (degrees).

    Args:
        deg_arr: Array of angles in degrees
        deg_float: Angle(s) in degrees, broadcastable against deg_arr

    Returns:
        Distances in degrees, in [0, 180]
    """
    d1: np.ndarray = np.mod(np.abs(deg_arr - deg_float), 360)
    return np.minimum(d1, 360 - d1)


def normalized_gaussian(X: np.ndarray, mu: int | float, S: np.ndarray) -> np.ndarray:
    """
    Compute an unnormalized Gaussian with peak 1 (angles in degrees).

    Args:
        X: Array of inputs (degrees)
        mu: Mean (degrees)
        S: Standard deviation (degrees)

    Returns:
        exp(-(X - mu)^2 / (2 S^2)), computed in radians
    """
    X = np.asarray(X).astype(np.float64)
    S = np.asarray(S).astype(np.float64)
    D: np.ndarray = np.deg2rad(X - mu)
    S = np.deg2rad(S)
    D2: np.ndarray = np.multiply(D, D)
    S2: np.ndarray = np.multiply(S, S)
    return np.exp(-D2 / (2 * S2))


class HueSector:
    """A sector of the hue wheel (center and width in degrees)."""

    def __init__(self, center: int | float, width: int | float):
        self.center: int | float = center
        self.width: int | float = width
        self.border: list[float | int] = [
            (self.center - self.width / 2),
            (self.center + self.width / 2),
        ]

    def is_in_sector(self, H: np.ndarray) -> np.ndarray:
        """True where the hue lies strictly inside the sector."""
        return deg_distance(H, self.center) < self.width / 2

    def distance_to_border(self, H: np.ndarray) -> np.ndarray:
        """Distance to the closer sector border."""
        return np.minimum(deg_distance(H, self.border[0]), deg_distance(H, self.border[1]))

    def closest_border(self, H: np.ndarray) -> np.ndarray:
        """-1 where the lower border is closer (or equally close), +1 otherwise."""
        H_1: np.ndarray = deg_distance(H, self.border[0])
        H_2: np.ndarray = deg_distance(H, self.border[1])
        return 2 * (np.argmin((H_1, H_2), axis=0) - 0.5)

    def distance_to_center(self, H: np.ndarray) -> np.ndarray:
        """Distance to the sector center."""
        return deg_distance(H, self.center)


class HarmonicScheme:
    """A harmonic template at one orientation (a list of hue sectors)."""

    def __init__(self, sectors: list[HueSector]):
        self.sectors: list[HueSector] = sectors

    def hue_distance(self, H: np.ndarray) -> np.ndarray:
        """Distance to the closest sector border; 0 inside a sector."""
        H_dis: list[np.ndarray] = []
        for sector in self.sectors:
            distance: np.ndarray = sector.distance_to_border(H)
            distance[sector.is_in_sector(H)] = 0
            H_dis.append(distance)
        return np.asarray(H_dis).min(axis=0)

    def harmony_score(self, X: np.ndarray) -> float:
        """
        Harmony score F of Cohen-Or et al. (2006) for an OpenCV HSV image.

        F is the sum over pixels of the arc distance (radians) from the pixel
        hue to the closest sector border, weighted by saturation.
        """
        return float(np.dot(np.deg2rad(self.hue_distance(HUE_DEGREES)), hue_weights(X)))

    def hue_shift_table(self) -> np.ndarray:
        """
        Shifted hue code for each OpenCV hue code (0-179).

        Hues outside the template move towards the center of the closest
        sector, as in Cohen-Or et al. (2006, Eq. 3), and land inside the
        sector; hues inside a sector stay unchanged.
        """
        H: np.ndarray = HUE_DEGREES
        H_d2b: np.ndarray = np.asarray([sector.distance_to_border(H) for sector in self.sectors])
        H_cls: np.ndarray = np.argmin(H_d2b, axis=0)

        H_ctr: np.ndarray = np.zeros(H.shape)
        H_wid: np.ndarray = np.zeros(H.shape)
        H_d2c: np.ndarray = np.zeros(H.shape)
        H_dir: np.ndarray = np.zeros(H.shape)
        for i, sector in enumerate(self.sectors):
            mask: np.ndarray = H_cls == i
            H_ctr[mask] = sector.center
            H_wid[mask] = sector.width
            H_dir += sector.closest_border(H) * mask
            H_d2c += sector.distance_to_center(H) * mask

        H_sgm: np.ndarray = H_wid / 2
        H_gau: np.ndarray = normalized_gaussian(H_d2c, 0, H_sgm)
        H_shf: np.ndarray = np.multiply(H_dir, np.multiply(H_sgm, 1 - H_gau))
        H_new: np.ndarray = (H_ctr + H_shf).astype(np.int32)

        for sector in self.sectors:
            np.copyto(H_new, H, where=sector.is_in_sector(H))

        return (np.remainder(H_new, 360) / 2).astype(np.uint8)

    def hue_shifted(self, X: np.ndarray) -> np.ndarray:
        """Return a copy of an OpenCV HSV image with hues shifted into the template."""
        Y: np.ndarray = X.copy()
        Y[:, :, 0] = self.hue_shift_table()[X[:, :, 0]]
        return Y


def hue_weights(X: np.ndarray) -> np.ndarray:
    """
    Saturation-weighted histogram of the OpenCV hue codes of an HSV image.

    Saturation is scaled to [0, 1] in float32 (AIM v2.0 convention) and
    summed in float64 per hue code.

    Returns:
        Array of shape (180,)
    """
    S: np.ndarray = X[:, :, 1].astype(np.float32) / 255.0
    return np.bincount(X[:, :, 0].ravel(), weights=S.ravel(), minlength=N_HUE_CODES)


def harmony_scores(
    hue_weights_arr: np.ndarray, sectors: list[tuple[float, float]], n_alphas: int = 360
) -> np.ndarray:
    """
    Harmony scores of one template for all integer orientations.

    Args:
        hue_weights_arr: Saturation-weighted hue histogram, shape (180,)
        sectors: Template sectors as (center, width) in fractions of 360 degrees
        n_alphas: Number of orientations (alpha = 0, 1, ..., n_alphas - 1 degrees)

    Returns:
        Harmony scores F, shape (n_alphas,)
    """
    alphas: np.ndarray = np.arange(n_alphas, dtype=np.float64)[:, None]
    H: np.ndarray = HUE_DEGREES[None, :]
    distance: np.ndarray = np.full((n_alphas, N_HUE_CODES), np.inf)
    for center_fraction, width_fraction in sectors:
        center: np.ndarray = center_fraction * 360 + alphas
        width: float = width_fraction * 360
        sector_distance: np.ndarray = np.minimum(
            deg_distance(H, center - width / 2), deg_distance(H, center + width / 2)
        )
        sector_distance[deg_distance(H, center) < width / 2] = 0
        distance = np.minimum(distance, sector_distance)
    return np.deg2rad(distance) @ hue_weights_arr


def count_hue_histogram(X: np.ndarray) -> np.ndarray:
    """Saturation-weighted hue histogram with one bin per degree (shape (360,))."""
    H: np.ndarray = X[:, :, 0].astype(np.int32) * 2
    S: np.ndarray = X[:, :, 1].astype(np.float64) / 255.0
    return np.bincount(H.ravel(), weights=S.ravel(), minlength=360)


def _polar_bars(
    ax: "matplotlib.axes.Axes",
    theta: np.ndarray,
    heights: np.ndarray,
    width: float,
    bottom: float,
    colors: np.ndarray,
    alpha: float,
) -> None:
    """
    Add bars to a polar axes as one patch collection.

    The bars are the rectangles that Axes.bar creates (centered on theta,
    100 interpolation steps per edge in polar coordinates), but one
    collection is much faster to build and draw than one patch per bar.
    """
    from matplotlib.collections import PatchCollection
    from matplotlib.patches import Rectangle

    rectangles = []
    for t, h in zip(theta, heights, strict=True):
        rectangle = Rectangle((t - width / 2, bottom), width, h)
        # Private Path attribute without a type stub; it sets the curve resolution
        rectangle.get_path()._interpolation_steps = 100  # ty: ignore[missing-attribute]
        rectangles.append(rectangle)
    ax.add_collection(
        PatchCollection(
            rectangles, facecolors=colors, edgecolors="none", linewidths=0, alpha=alpha
        ),
        autolim=False,
    )


def plot_histogram(
    hue_histo: np.ndarray, harmonic_scheme: HarmonicScheme, caption: str
) -> "matplotlib.figure.Figure":
    """Polar plot of a hue histogram with the sectors of a harmonic scheme."""
    from matplotlib.figure import Figure

    N: int = 360

    # Compute pie slices
    theta: np.ndarray = np.linspace(0.0, 2 * np.pi, N, endpoint=False)
    width: float = float(np.pi / 180)

    # Bar colors: fully saturated hues (OpenCV hue code = degree / 2)
    hue_hsv: np.ndarray = np.zeros((1, N, 3), dtype=np.uint8)
    hue_hsv[0, :, 0] = np.arange(N) // 2
    hue_hsv[0, :, 1:] = 255
    hue_rgb: np.ndarray = cv2.cvtColor(hue_hsv, cv2.COLOR_HSV2RGB)[0] / 255.0
    hue_colors: np.ndarray = np.column_stack([hue_rgb, np.ones(N)])
    shadow_colors: np.ndarray = np.tile([0.0, 0.0, 0.0, 1.0], (N, 1))

    # Normalize hue histogram
    hue_histo = hue_histo.astype(float)
    hue_histo_max: float = float(np.max(hue_histo))
    if hue_histo_max != 0.0:
        hue_histo /= hue_histo_max

    # Shadow over the sectors of the harmonic scheme
    shadow_histo: np.ndarray = np.zeros(N)
    for sector in harmonic_scheme.sectors:
        end: int = int((sector.center + sector.width / 2) % 360)
        start: int = int((sector.center - sector.width / 2) % 360)
        if start < end:
            shadow_histo[start:end] = 1.0
        else:
            shadow_histo[start:360] = 1.0
            shadow_histo[0:end] = 1.0

    # Plot, 640 x 800 pixels at 100 dpi
    fig = Figure(figsize=(6.4, 8))
    ax = fig.add_subplot(111, projection="polar")
    # Hue histogram
    _polar_bars(ax, theta, hue_histo, width, 0.0, hue_colors, 1.0)
    # Guide line
    _polar_bars(ax, theta, np.full(N, 0.05), width, 1.0, hue_colors, 1.0)
    # Shadow over the template sectors
    _polar_bars(ax, theta, shadow_histo, width, 0.0, shadow_colors, 0.1)
    # Radial limit that autoscaling gives for bars reaching 1.05 (5 % margin)
    ax.set_ylim(0.0, 1.05 * 1.05)
    ax.set_title(caption, pad=15)

    return fig


def get_img_from_fig(fig: "matplotlib.figure.Figure", dpi: int = 100) -> np.ndarray:
    """
    Render a Matplotlib figure to an RGB array.

    Args:
        fig: Input Matplotlib figure
        dpi: Dots per inch

    Returns:
        RGB image, shape (height, width, 3), uint8
    """
    buf: BytesIO = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi)
    img_buff: np.ndarray = np.frombuffer(buf.getvalue(), dtype=np.uint8)
    buf.close()
    img_arr_bgr = cast(np.ndarray, cv2.imdecode(img_buff, cv2.IMREAD_COLOR))
    return cv2.cvtColor(img_arr_bgr, cv2.COLOR_BGR2RGB)
