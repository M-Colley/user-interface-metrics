"""
Hue harmonization after Cohen-Or et al. (2006).

Pure NumPy/OpenCV functions for the harmony function F (Eq. 1), its
minimization over templates and orientations (Eq. 2), and the hue shift
(Eq. 3). Hue angles are in degrees on a circle of 360 degrees. Hue codes are
the 8-bit OpenCV hue values 0..179, where code k is the hue 2k degrees.

The templates are the hue templates of Matsuda (1995) with the sector widths
of the appendix of Cohen-Or et al. (2006). The graph-cut step of the paper is
not implemented.
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Third-party modules
import cv2
import numpy as np

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

N_HUES: int = 180
N_ALPHAS: int = 360

# Sector: (center offset in degrees, width in degrees)
Sector = tuple[float, float]

# The order is the tie-breaking order of the template selection.
TEMPLATES: dict[str, tuple[Sector, ...]] = {
    "i": ((0.0, 18.0),),
    "V": ((0.0, 93.6),),
    "L": ((0.0, 18.0), (90.0, 79.2)),
    "mirror_L": ((0.0, 18.0), (-90.0, 79.2)),
    "I": ((0.0, 18.0), (180.0, 18.0)),
    "T": ((90.0, 180.0),),
    "Y": ((0.0, 93.6), (180.0, 18.0)),
    "X": ((0.0, 93.6), (180.0, 93.6)),
}

# Relative tolerance of the tie-breaking in the template selection
TIE_TOLERANCE: float = 1e-12

# Plot geometry (pixels per panel: 640 x 800)
PLOT_PANEL_FIGSIZE: tuple[float, float] = (6.4, 8.0)
PLOT_DPI: int = 100


# ----------------------------------------------------------------------------
# Functions
# ----------------------------------------------------------------------------


def arc_distance(x: np.ndarray | float, y: np.ndarray | float) -> np.ndarray | float:
    """
    Distance of two hues on the hue circle.

    Args:
        x: Hue(s) in degrees
        y: Hue(s) in degrees

    Returns:
        Arc length in degrees, in [0, 180]
    """
    r = np.abs(np.asarray(x, dtype=np.float64) - np.asarray(y, dtype=np.float64)) % 360.0
    out = np.minimum(r, 360.0 - r)
    return float(out) if out.ndim == 0 else out


def template_distance(
    hues: np.ndarray | float, sectors: tuple[Sector, ...], alpha: np.ndarray | float
) -> np.ndarray | float:
    """
    Distance of hues to the template with the given sectors rotated by alpha.

    The distance is 0 inside a sector and on its border. Outside, it is the
    arc length to the closest sector border.

    Args:
        hues: Hue(s) in degrees
        sectors: Template sectors (center offset, width), in degrees
        alpha: Template rotation in degrees

    Returns:
        Distance(s) in degrees
    """
    out = np.minimum.reduce(
        [np.maximum(0.0, arc_distance(hues, alpha + c) - w / 2.0) for c, w in sectors]
    )
    return float(out) if np.ndim(out) == 0 else out


def hue_histogram(hsv: np.ndarray) -> np.ndarray:
    """
    Saturation-weighted hue histogram.

    Args:
        hsv: OpenCV 8-bit HSV image (H x W x 3)

    Returns:
        Weight s_k per hue code, shape (180,), float64
    """
    weights = hsv[..., 1].astype(np.float32) / 255.0
    return np.bincount(hsv[..., 0].ravel(), weights=weights.ravel(), minlength=N_HUES)[:N_HUES]


def distance_matrix(sectors: tuple[Sector, ...]) -> np.ndarray:
    """
    Distance D of every hue code to a template at every integer orientation.

    Args:
        sectors: Template sectors (center offset, width), in degrees

    Returns:
        Distances in degrees, shape (360, 180) (orientation, hue code)
    """
    hues = 2.0 * np.arange(N_HUES)[None, :]
    alphas = np.arange(N_ALPHAS, dtype=np.float64)[:, None]
    return np.asarray(template_distance(hues, sectors, alphas))


def harmony_matrix(s: np.ndarray) -> np.ndarray:
    """
    Harmony function F (Eq. 1) for all templates and integer orientations.

    Args:
        s: Saturation-weighted hue histogram, shape (180,)

    Returns:
        F with shape (8, 360) (template order of ``TEMPLATES``, orientation)
    """
    return np.stack([distance_matrix(sec) @ s for sec in TEMPLATES.values()]) * (np.pi / 180.0)


def select_template(f: np.ndarray) -> tuple[str, int, float]:
    """
    Select the template and orientation with minimal F (Eq. 2).

    Ties go to the first pair in row-major order (template order, then
    orientation ascending).

    Args:
        f: F matrix, shape (8, 360)

    Returns:
        Template name, orientation alpha in degrees, and F of the pair
    """
    f_min = float(f.min())
    idx = int(np.flatnonzero((f <= f_min * (1.0 + TIE_TOLERANCE)).ravel())[0])
    m, alpha = divmod(idx, f.shape[1])
    return list(TEMPLATES)[m], alpha, float(f[m, alpha])


def hue_shift_table(sectors: tuple[Sector, ...], alpha: float) -> np.ndarray:
    """
    Lookup table of the hue shift (Eq. 3) for all hue codes.

    Hue codes inside or on the border of a sector stay unchanged. Other hue
    codes move toward the associated (closest) sector with a Gaussian falloff
    of sigma = w / 2, and are rounded to the nearest hue code.

    Args:
        sectors: Template sectors (center offset, width), in degrees
        alpha: Template rotation in degrees

    Returns:
        New hue code per hue code, shape (180,), uint8
    """
    hues = 2.0 * np.arange(N_HUES)
    centers = np.array([alpha + c for c, _ in sectors], dtype=np.float64)
    widths = np.array([w for _, w in sectors], dtype=np.float64)
    dist = np.maximum(0.0, arc_distance(hues[:, None], centers[None, :]) - widths / 2.0)
    j = np.argmin(dist, axis=1)  # first sector on ties
    c, half = centers[j], widths[j] / 2.0
    d = ((hues - c + 180.0) % 360.0) - 180.0
    shifted = c + np.where(d < 0, -1.0, 1.0) * half * (1.0 - np.exp(-(d**2) / (2.0 * half**2)))
    codes = np.rint(shifted / 2.0).astype(np.int64) % N_HUES
    return np.where(dist.min(axis=1) == 0.0, np.arange(N_HUES), codes).astype(np.uint8)


def harmonize(rgb: np.ndarray) -> tuple[float, np.ndarray, np.ndarray, np.ndarray, str, int]:
    """
    Harmonize an RGB image to the closest hue template.

    Args:
        rgb: RGB image, uint8, H x W x 3

    Returns:
        Distance F, harmonized RGB image, source histogram s_k, target
        histogram s_k, template name, orientation alpha in degrees
    """
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    s_source = hue_histogram(hsv)
    name, alpha, distance = select_template(harmony_matrix(s_source))
    table = hue_shift_table(TEMPLATES[name], alpha)
    hsv_new = hsv.copy()
    hsv_new[..., 0] = table[hsv[..., 0].astype(np.intp)]
    s_target = hue_histogram(hsv_new)
    # Only pixels with a shifted hue are converted back from HSV. The 8-bit
    # HSV round trip changes most colors by up to 6 levels per channel.
    shifted = (hsv_new[..., 0] != hsv[..., 0])[..., None]
    harmonized = np.where(shifted, cv2.cvtColor(hsv_new, cv2.COLOR_HSV2RGB), rgb)
    return (
        distance,
        harmonized,
        s_source,
        s_target,
        name,
        alpha,
    )


def hue_plot(
    s_source: np.ndarray, s_target: np.ndarray, sectors: tuple[Sector, ...], alpha: float
) -> np.ndarray:
    """
    Plot source and target hue histograms with the selected template.

    Args:
        s_source: Hue histogram of the input, shape (180,)
        s_target: Hue histogram of the harmonized image, shape (180,)
        sectors: Template sectors (center offset, width), in degrees
        alpha: Template rotation in degrees

    Returns:
        RGB image, uint8, 800 x 1280 x 3
    """
    # Matplotlib is imported lazily: it is only needed for this plot
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    codes = np.arange(N_HUES)
    theta = np.deg2rad(2.0 * codes)
    bar_width = np.deg2rad(2.0)
    hsv_full = np.stack([codes, np.full(N_HUES, 255), np.full(N_HUES, 255)], axis=-1).astype(
        np.uint8
    )[None]
    colors = cv2.cvtColor(hsv_full, cv2.COLOR_HSV2RGB)[0] / 255.0

    panels = []
    for title, s in (("Source hues", s_source), ("Target hues", s_target)):
        peak = float(s.max())
        heights = s / peak if peak > 0 else np.zeros_like(s)
        fig = Figure(figsize=PLOT_PANEL_FIGSIZE, dpi=PLOT_DPI)
        canvas = FigureCanvasAgg(fig)
        ax = fig.add_subplot(projection="polar")
        ax.bar(theta, heights, width=bar_width, color=colors, align="center")
        ax.bar(theta, 0.05, width=bar_width, bottom=1.0, color=colors, align="center")
        ax.bar(
            np.deg2rad([alpha + c for c, _ in sectors]),
            1.05,
            width=np.deg2rad([w for _, w in sectors]),
            color="black",
            alpha=0.1,
            align="center",
        )
        ax.set_ylim(0.0, 1.1)
        ax.set_yticklabels([])
        ax.set_title(title)
        canvas.draw()
        panels.append(np.asarray(canvas.buffer_rgba())[..., :3].copy())
    return np.hstack(panels)
