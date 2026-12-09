"""
Layout aesthetics measures of Ngo, Teo, and Byrne (2003).

Vectorized implementations of the fourteen measures of [1] for rectangular
screen objects. The functions take object centers, sizes, and weights as
NumPy arrays, so that the layout aesthetics metric (m28) and the quadtree
decomposition metric (m27) share one implementation. Coordinates are in
pixels with the origin at the top-left corner of the frame; y grows
downwards. Every measure is in [0, 1], where 1 is the most aesthetic value.

Quadrants are indexed 0 = upper left (UL), 1 = upper right (UR),
2 = lower left (LL), and 3 = lower right (LR). An object centered exactly on
a central axis belongs to the right or lower side.

Deviations from the equations printed in [1] (see notes/wp-c-new-metrics.md):

* Equilibrium omits the factor 1/n in the denominator of EM_x and EM_y
  (Eq. 5-6 of [1] as reproduced in aalto-ui/aim pull request #77). With it,
  |EM_x| <= 1/n, so the measure tends to 1 as the number of objects grows.
  [1] describes equilibrium as the offset of the center of mass from the
  frame center.
* The symmetry term Theta of [1] uses the ratio |y - yc| / |x - xc|, which is
  unbounded for objects centered on the vertical axis. UIM uses the angle
  arctan(|y - yc| / |x - xc|) in [0, pi/2].
* Normalized quadrant values (X', Y', H', B', Theta', R', A') are the values
  divided by their maximum over the four quadrants; [1] does not specify the
  normalization.
* Homogeneity evaluates (n/4)! with the gamma function and accepts
  fractional object counts per quadrant.
* Sequence breaks ties between quadrant weights in reading order.

References:
    1.  Ngo, D. C. L., Teo, L. S., and Byrne, J. G. (2003). Modelling
        interface aesthetics. Information Sciences, 152, 25-46.
        doi: https://doi.org/10.1016/S0020-0255(02)00404-8

    2.  Zen, M. and Vanderdonckt, J. (2014). Towards an evaluation of
        graphical user interfaces aesthetics based on metrics. In 2014 IEEE
        Eighth International Conference on Research Challenges in Information
        Science (RCIS), pp. 1-12. IEEE.
        doi: https://doi.org/10.1109/RCIS.2014.6861050

Author: Mark Colley. License: MIT.
"""

import itertools

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.special import gammaln

# Reading-order weights q_j of the sequence measure for UL, UR, LL, LR
READING_ORDER_WEIGHTS: np.ndarray = np.array([4.0, 3.0, 2.0, 1.0])

# Proportional shapes of [1]: square, 1:sqrt(2), golden rectangle, 1:sqrt(3), double square
PROPORTION_RATIOS: np.ndarray = np.array(
    [1.0, 1.0 / np.sqrt(2.0), 2.0 / (1.0 + np.sqrt(5.0)), 1.0 / np.sqrt(3.0), 0.5]
)

_PAIRS_VERTICAL_AXIS = ((0, 1), (2, 3))  # UL-UR, LL-LR
_PAIRS_HORIZONTAL_AXIS = ((0, 2), (1, 3))  # UL-LL, UR-LR
_PAIRS_RADIAL = ((0, 3), (1, 2))  # UL-LR, UR-LL
_PAIRS_ALL = tuple(itertools.combinations(range(4), 2))


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def quadrant_index(cx: np.ndarray, cy: np.ndarray, xc: float, yc: float) -> np.ndarray:
    """Quadrant of each object center (0 = UL, 1 = UR, 2 = LL, 3 = LR)."""
    return (np.asarray(cx) >= xc).astype(np.intp) + 2 * (np.asarray(cy) >= yc).astype(np.intp)


def quadrant_sums(values: np.ndarray, quadrant: np.ndarray) -> np.ndarray:
    """Sum of ``values`` per quadrant (array of length 4)."""
    return np.bincount(quadrant, weights=np.asarray(values, dtype=float), minlength=4)


def _normalize_rows(stats: np.ndarray) -> np.ndarray:
    """Divide each row by its maximum (rows with maximum 0 stay 0)."""
    peak = stats.max(axis=1, keepdims=True)
    return np.divide(stats, peak, out=np.zeros_like(stats), where=peak > 0)


def _mean_pair_difference(stats: np.ndarray, pairs: tuple[tuple[int, int], ...]) -> float:
    """Mean absolute difference between quadrant columns over the given pairs and all rows."""
    a, b = np.array(pairs).T
    return float(np.abs(stats[:, a] - stats[:, b]).mean())


def _signed_imbalance(a: float, b: float) -> float:
    """(a - b) / max(|a|, |b|), defined as 0 when both are 0."""
    peak = max(abs(a), abs(b))
    return 0.0 if peak == 0 else (a - b) / peak


def count_groups(values: np.ndarray, tolerance: float) -> tuple[int, np.ndarray]:
    """
    Group 1-D values that are within ``tolerance`` of a neighbor (single linkage).

    Returns:
        Number of groups and the smallest value of each group (ascending)
    """
    v = np.sort(np.asarray(values, dtype=float).ravel())
    if v.size == 0:
        return 0, v
    starts = np.r_[True, np.diff(v) > tolerance]
    return int(starts.sum()), v[starts]


def count_size_groups(widths: np.ndarray, heights: np.ndarray, tolerance: float) -> int:
    """Number of distinct object sizes; sizes within ``tolerance`` in both dimensions are equal."""
    w = np.asarray(widths, dtype=float)
    h = np.asarray(heights, dtype=float)
    if w.size == 0:
        return 0
    adjacency = (np.abs(w[:, None] - w[None, :]) <= tolerance) & (
        np.abs(h[:, None] - h[None, :]) <= tolerance
    )
    n_groups, _ = connected_components(csr_matrix(adjacency), directed=False)
    return int(n_groups)


def _closeness_to_ratios(ratio: np.ndarray) -> np.ndarray:
    """1 - min_j |p_j - r| / 0.5 for aspect ratios r in (0, 1]."""
    r = np.asarray(ratio, dtype=float)[..., None]
    return 1.0 - np.abs(PROPORTION_RATIOS - r).min(axis=-1) / 0.5


def _min_max_ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """min(a, b) / max(a, b) element-wise."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    return np.minimum(a, b) / np.maximum(a, b)


# ----------------------------------------------------------------------------
# Measures
# ----------------------------------------------------------------------------


def balance(cx: np.ndarray, cy: np.ndarray, weight: np.ndarray, xc: float, yc: float) -> float:
    """
    Balance BM = 1 - (|BM_vertical| + |BM_horizontal|) / 2.

    BM_vertical = (w_L - w_R) / max(|w_L|, |w_R|) and
    BM_horizontal = (w_T - w_B) / max(|w_T|, |w_B|), where w_j is the sum of
    weight times distance to the central axis over the objects on side j.
    [1] uses the object area as weight.
    """
    weight = np.asarray(weight, dtype=float)
    dx = np.asarray(cx, dtype=float) - xc
    dy = np.asarray(cy, dtype=float) - yc
    w_left = float(np.sum(weight * -dx, where=dx < 0))
    w_right = float(np.sum(weight * dx, where=dx > 0))
    w_top = float(np.sum(weight * -dy, where=dy < 0))
    w_bottom = float(np.sum(weight * dy, where=dy > 0))
    bm_vertical = _signed_imbalance(w_left, w_right)
    bm_horizontal = _signed_imbalance(w_top, w_bottom)
    return 1.0 - (abs(bm_vertical) + abs(bm_horizontal)) / 2.0


def equilibrium(
    cx: np.ndarray,
    cy: np.ndarray,
    weight: np.ndarray,
    frame_width: float,
    frame_height: float,
) -> float:
    """
    Equilibrium EM = 1 - (|EM_x| + |EM_y|) / 2.

    EM_x = 2 sum_i w_i (x_i - x_c) / (b_frame sum_i w_i), likewise EM_y with
    h_frame: the offset of the weighted center of mass from the frame center,
    relative to half the frame size. [1] uses the object area as weight and
    prints an additional factor n in the denominator (omitted here).
    """
    weight = np.asarray(weight, dtype=float)
    total = weight.sum()
    if total <= 0:
        return 1.0
    em_x = 2.0 * np.sum(weight * (np.asarray(cx) - frame_width / 2.0)) / (frame_width * total)
    em_y = 2.0 * np.sum(weight * (np.asarray(cy) - frame_height / 2.0)) / (frame_height * total)
    return float(1.0 - (abs(em_x) + abs(em_y)) / 2.0)


def symmetry(
    cx: np.ndarray,
    cy: np.ndarray,
    width: np.ndarray,
    height: np.ndarray,
    xc: float,
    yc: float,
) -> float:
    """
    Symmetry SYM = 1 - (|SYM_vertical| + |SYM_horizontal| + |SYM_radial|) / 3.

    Per quadrant j: X_j = sum |x_i - x_c|, Y_j = sum |y_i - y_c|,
    H_j = sum h_i, B_j = sum b_i, Theta_j = sum arctan(|y_i - y_c| / |x_i - x_c|),
    R_j = sum sqrt((x_i - x_c)^2 + (y_i - y_c)^2). After normalization, each
    component is the mean absolute difference of the six variables between
    UL-UR and LL-LR (vertical axis), UL-LL and UR-LR (horizontal axis), and
    UL-LR and UR-LL (radial).
    """
    cx = np.asarray(cx, dtype=float)
    cy = np.asarray(cy, dtype=float)
    q = quadrant_index(cx, cy, xc, yc)
    dx = np.abs(cx - xc)
    dy = np.abs(cy - yc)
    variables = (dx, dy, height, width, np.arctan2(dy, dx), np.hypot(dx, dy))
    stats = _normalize_rows(np.stack([quadrant_sums(v, q) for v in variables]))
    sym_vertical = _mean_pair_difference(stats, _PAIRS_VERTICAL_AXIS)
    sym_horizontal = _mean_pair_difference(stats, _PAIRS_HORIZONTAL_AXIS)
    sym_radial = _mean_pair_difference(stats, _PAIRS_RADIAL)
    return 1.0 - (sym_vertical + sym_horizontal + sym_radial) / 3.0


def sequence(area: np.ndarray, quadrant: np.ndarray) -> float:
    """
    Sequence SQM = 1 - sum_j |q_j - v_j| / 8.

    q = (4, 3, 2, 1) for UL, UR, LL, LR (reading order); v_j is the rank
    (4 = largest) of w_j = q_j * sum of the object areas in quadrant j. Ties
    are broken in reading order.
    """
    w = READING_ORDER_WEIGHTS * quadrant_sums(area, quadrant)
    order = np.lexsort((-READING_ORDER_WEIGHTS, -w))  # w descending, then q descending
    rank = np.empty(4)
    rank[order] = [4.0, 3.0, 2.0, 1.0]
    return float(1.0 - np.abs(READING_ORDER_WEIGHTS - rank).sum() / 8.0)


def cohesion(
    width: np.ndarray,
    height: np.ndarray,
    layout_width: float,
    layout_height: float,
    frame_width: float,
    frame_height: float,
) -> float:
    """
    Cohesion CM = (|CM_fl| + |CM_lo|) / 2.

    CM_fl compares the aspect ratio (height / width) of the layout with the
    frame and CM_lo averages the comparison of each object with the layout,
    where each comparison c is mapped to c if c <= 1 and 1 / c otherwise.
    """
    layout_ratio = layout_height / layout_width
    c_fl = layout_ratio / (frame_height / frame_width)
    cm_fl = min(c_fl, 1.0 / c_fl)
    c_i = (np.asarray(height, dtype=float) / np.asarray(width, dtype=float)) / layout_ratio
    cm_lo = float(np.minimum(c_i, 1.0 / c_i).mean())
    return (cm_fl + cm_lo) / 2.0


def unity(
    n_objects: int, n_sizes: int, occupied_area: float, layout_area: float, frame_area: float
) -> float:
    """
    Unity UM = (|UM_form| + |UM_space|) / 2.

    UM_form = 1 - (n_size - 1) / n and
    UM_space = 1 - (a_layout - sum a_i) / (a_frame - sum a_i), where
    ``occupied_area`` replaces sum a_i (see the m28 module). UM_space is 1
    when the objects cover the frame.
    """
    um_form = 1.0 - (n_sizes - 1) / n_objects
    free_area = frame_area - occupied_area
    um_space = 1.0 if free_area <= 0 else 1.0 - (layout_area - occupied_area) / free_area
    return (um_form + um_space) / 2.0


def proportion(
    width: np.ndarray, height: np.ndarray, layout_width: float, layout_height: float
) -> float:
    """
    Proportion PM = (|PM_object| + |PM_layout|) / 2.

    With r = min(h, b) / max(h, b), each object and the layout score
    1 - min_j |p_j - r| / 0.5 against the ratios p = (1, 1/sqrt(2),
    1/golden ratio, 1/sqrt(3), 1/2). PM_object is the mean over objects.
    """
    pm_object = float(_closeness_to_ratios(_min_max_ratio(height, width)).mean())
    pm_layout = float(_closeness_to_ratios(_min_max_ratio(layout_height, layout_width)))
    return (pm_object + pm_layout) / 2.0


def simplicity(n_vertical_alignment: int, n_horizontal_alignment: int, n_objects: int) -> float:
    """Simplicity SMM = 3 / (n_vap + n_hap + n)."""
    return 3.0 / (n_vertical_alignment + n_horizontal_alignment + n_objects)


def density(occupied_area: float, frame_area: float) -> float:
    """Density DM = 1 - 2 |0.5 - sum a_i / a_frame| (``occupied_area`` replaces sum a_i)."""
    return 1.0 - 2.0 * abs(0.5 - occupied_area / frame_area)


def regularity(
    n_vertical_alignment: int, n_horizontal_alignment: int, n_spacings: int, n_objects: int
) -> float:
    """
    Regularity RM = (|RM_alignment| + |RM_spacing|) / 2.

    For n > 1, RM_alignment = 1 - (n_vap + n_hap) / (2 n) and
    RM_spacing = 1 - (n_spacing - 1) / (2 (n - 1)); both are 1 for n = 1.
    n_spacing - 1 is bounded below by 0 so that RM_spacing <= 1.
    """
    if n_objects <= 1:
        return 1.0
    rm_alignment = 1.0 - (n_vertical_alignment + n_horizontal_alignment) / (2.0 * n_objects)
    rm_spacing = 1.0 - max(n_spacings - 1, 0) / (2.0 * (n_objects - 1))
    return (abs(rm_alignment) + abs(rm_spacing)) / 2.0


def economy(n_sizes: int) -> float:
    """Economy ECM = 1 / n_size."""
    return 1.0 / n_sizes


def homogeneity(counts: np.ndarray) -> float:
    """
    Homogeneity HM = W / W_max.

    W = n! / (n_UL! n_UR! n_LL! n_LR!) and W_max = n! / ((n/4)!)^4, so
    HM = ((n/4)!)^4 / prod_j n_j!. Factorials are evaluated with the gamma
    function, which admits fractional counts.
    """
    counts = np.asarray(counts, dtype=float)
    n = counts.sum()
    return float(np.exp(4.0 * gammaln(n / 4.0 + 1.0) - gammaln(counts + 1.0).sum()))


def rhythm(cx: np.ndarray, cy: np.ndarray, area: np.ndarray, xc: float, yc: float) -> float:
    """
    Rhythm RHM = 1 - (|RHM_x| + |RHM_y| + |RHM_area|) / 3.

    Per quadrant j: X_j = sum |x_i - x_c|, Y_j = sum |y_i - y_c|, and
    A_j = sum a_i. After normalization, each component is the mean absolute
    difference over all six pairs of quadrants.
    """
    cx = np.asarray(cx, dtype=float)
    cy = np.asarray(cy, dtype=float)
    q = quadrant_index(cx, cy, xc, yc)
    variables = (np.abs(cx - xc), np.abs(cy - yc), area)
    stats = _normalize_rows(np.stack([quadrant_sums(v, q) for v in variables]))
    return 1.0 - _mean_pair_difference(stats, _PAIRS_ALL)
