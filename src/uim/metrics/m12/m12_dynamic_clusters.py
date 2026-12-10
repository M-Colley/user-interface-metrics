#!/usr/bin/env python

"""
Metric:
    Dynamic clusters


Description:
    The number of dynamic color clusters after color reduction; only RGB
    values covering more than five pixels are counted. If a difference
    between two colors in a color cube is less than or equal to three, two
    colors are united in the same cluster, which continues recursively for
    all colors.

    Category: Visual complexity > Information amount > Color variability >
    Dominant colors. For details, see CV5 [1], A2 [2], and C7 [3].


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Miniukovich, A. and De Angeli, A. (2015). Computation of Interface
        Aesthetics. In Proceedings of the 33rd Annual ACM Conference on Human
        Factors in Computing Systems (CHI '15), pp. 1163-1172. ACM.
        doi: https://doi.org/10.1145/2702123.2702575

    2.  Miniukovich, A. and De Angeli, A. (2014). Visual Impressions of Mobile
        App Interfaces. In Proceedings of the 8th Nordic Conference on
        Human-Computer Interaction (NordiCHI '14), pp. 31-40. ACM.
        doi: https://doi.org/10.1145/2639189.2641219

    3.  Miniukovich, A. and De Angeli, A. (2014). Quantification of Interface
        Visual Complexity. In Proceedings of the 2014 International Working
        Conference on Advanced Visual Interfaces (AVI '14), pp. 153-160. ACM.
        doi: https://doi.org/10.1145/2598153.2598173


Implementation notes:
    The papers [1, 2, 3] do not define the clustering algorithm beyond the
    description above. This implementation keeps the AIM v2.0 algorithm, a
    sequential leader clustering: colors with more than five pixels are
    processed in descending order of (pixel count, B, G, R); a color joins
    the first existing cluster whose center lies within a Euclidean RGB
    distance of three, and the cluster center moves to the pixel-weighted
    mean of the cluster (truncated to integers); otherwise the color starts
    a new cluster. Only clusters with more than five colors are counted.
    The result depends on the processing order and differs from a
    transitive (single-linkage) reading of "continues recursively".

    UIM thus uses sequential leader clustering with the Euclidean distance.
    The papers unite colors recursively with a per-channel criterion ([3]:
    difference in all color components less than three; [1, 2]: less than
    or equal to three).


Change log:
    v3.0 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Bug fix: v2.0 seeded the first cluster with the least frequent
        color and then processed that color a second time, so one color
        was counted twice. Every color is now processed once.
      * Bug fix: images without any color covering more than five pixels
        raised IndexError; they now have zero clusters.
      * Color histogram with NumPy and cluster search over a bucket index
        of cluster centers; clusters are identical to the v2.0 algorithm
        (about 41 s -> 0.14 s per 1280 x 800 image).

    v2.0 (2022-06-09)
      * Revised implementation

    v1.0 (2017-05-29)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from typing import Any

import numpy as np

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Thomas Langerak, Yuxi Zhu, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "3.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


def color_histogram(img_rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Distinct colors of an RGB image and their pixel counts.

    Args:
        img_rgb: RGB image data, shape (height, width, 3), uint8

    Returns:
        Colors (int64, shape (n, 3), sorted by packed RGB value) and pixel
        counts (int64, shape (n,))
    """
    flat: np.ndarray = img_rgb.reshape(-1, 3).astype(np.int64)
    codes: np.ndarray = (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]
    unique_codes, counts = np.unique(codes, return_counts=True)
    colors: np.ndarray = np.stack(
        [unique_codes >> 16, (unique_codes >> 8) & 0xFF, unique_codes & 0xFF], axis=1
    )
    return colors, counts.astype(np.int64)


def leader_clustering(
    colors: np.ndarray, counts: np.ndarray, max_distance: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Sequential leader clustering of colors in the given order.

    A color joins the first (oldest) cluster whose integer center lies
    within ``max_distance`` (Euclidean, RGB). The center then moves to the
    pixel-weighted mean of center and color, truncated to integers.
    Otherwise the color starts a new cluster.

    Cluster centers are indexed in buckets of 8 x 8 x 8 RGB values, so each
    color is compared only with the centers in the (at most 8) buckets
    that intersect the cube of half-width ``max_distance`` around it.

    Args:
        colors: Colors in processing order, shape (n, 3), integer
        counts: Pixel counts of the colors, shape (n,), integer
        max_distance: Maximum Euclidean distance between color and center

    Returns:
        Cluster centers (shape (k, 3)), pixel counts (shape (k,)), and
        numbers of colors (shape (k,)), in order of creation
    """
    shift: int = 3  # bucket edge 2**3 = 8 > 2 * max_distance for max_distance = 3
    max_distance_squared: int = max_distance * max_distance
    buckets: dict[tuple[int, int, int], set[int]] = {}
    center_r: list[int] = []
    center_g: list[int] = []
    center_b: list[int] = []
    pixels: list[int] = []
    members: list[int] = []

    for (r, g, b), count in zip(colors.tolist(), counts.tolist(), strict=True):
        # First cluster (smallest index) within max_distance
        best: int = -1
        for kr in range((r - max_distance) >> shift, ((r + max_distance) >> shift) + 1):
            for kg in range((g - max_distance) >> shift, ((g + max_distance) >> shift) + 1):
                for kb in range((b - max_distance) >> shift, ((b + max_distance) >> shift) + 1):
                    for j in buckets.get((kr, kg, kb), ()):
                        if best < 0 or j < best:
                            dr, dg, db = center_r[j] - r, center_g[j] - g, center_b[j] - b
                            if dr * dr + dg * dg + db * db <= max_distance_squared:
                                best = j

        if best < 0:
            # New cluster
            buckets.setdefault((r >> shift, g >> shift, b >> shift), set()).add(len(pixels))
            center_r.append(r)
            center_g.append(g)
            center_b.append(b)
            pixels.append(count)
            members.append(1)
            continue

        # Join cluster `best` and move its center to the weighted mean
        old_r, old_g, old_b, old_count = (
            center_r[best],
            center_g[best],
            center_b[best],
            pixels[best],
        )
        new_count: int = old_count + count
        new_r: int = (r * count + old_r * old_count) // new_count
        new_g: int = (g * count + old_g * old_count) // new_count
        new_b: int = (b * count + old_b * old_count) // new_count
        old_key = (old_r >> shift, old_g >> shift, old_b >> shift)
        new_key = (new_r >> shift, new_g >> shift, new_b >> shift)
        if old_key != new_key:
            buckets[old_key].discard(best)
            buckets.setdefault(new_key, set()).add(best)
        center_r[best], center_g[best], center_b[best] = new_r, new_g, new_b
        pixels[best] = new_count
        members[best] += 1

    centers: np.ndarray = np.array([center_r, center_g, center_b], dtype=np.int64).T
    return centers, np.array(pixels, dtype=np.int64), np.array(members, dtype=np.int64)


class Metric(UIMMetricInterface):
    """
    Metric: Dynamic clusters.
    """

    # Private constants
    # Color points with enough presence: [1, 2] use one threshold for both
    # GUI types. [2] (p. 37) keeps the five-pixel cut-off for mobile and
    # argues against a lower one, because trails of rare colors between
    # real clusters would merge the clusters.
    _COLOR_REDUCTION_THRESHOLD_DESKTOP: int = 5
    _COLOR_REDUCTION_THRESHOLD_MOBILE: int = 5
    _CLUSTER_REDUCTION_THRESHOLD: int = 5  # only clusters containing more than 5 colors are counted
    _DISTANCE_THRESHOLD: int = (
        3  # colors within a Euclidean RGB distance <= 3 of a cluster center join it
    )

    # Public methods
    @classmethod
    def get_dynamic_clusters(
        cls,
        img_rgb: np.ndarray,
        gui_type: int = GUI_TYPE_DESKTOP,
    ) -> list[list[int]]:
        """
        Get dynamic clusters of the input image.

        Args:
            img_rgb: RGB image data, shape (height, width, 3), uint8

        Kwargs:
            gui_type: GUI type, desktop = 0 (default), mobile = 1

        Returns:
            Retained clusters as [R, G, B, pixel count, number of colors]
        """
        color_reduction_threshold: int = (
            cls._COLOR_REDUCTION_THRESHOLD_MOBILE
            if gui_type == GUI_TYPE_MOBILE
            else cls._COLOR_REDUCTION_THRESHOLD_DESKTOP
        )

        # Only colors with enough presence
        colors, counts = color_histogram(img_rgb)
        keep: np.ndarray = counts > color_reduction_threshold
        colors, counts = colors[keep], counts[keep]

        # Process colors in descending order of (count, B, G, R). The order
        # changes the result; the papers do not specify it.
        order: np.ndarray = np.lexsort((colors[:, 0], colors[:, 1], colors[:, 2], counts))[::-1]
        centers, pixels, members = leader_clustering(
            colors[order], counts[order], cls._DISTANCE_THRESHOLD
        )

        # Only keep clusters with more than cls._CLUSTER_REDUCTION_THRESHOLD colors
        retained: np.ndarray = members > cls._CLUSTER_REDUCTION_THRESHOLD
        return [
            [int(r), int(g), int(b), int(p), int(m)]
            for (r, g, b), p, m in zip(
                centers[retained], pixels[retained], members[retained], strict=True
            )
        ]

    @classmethod
    def execute_metric(
        cls,
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
    ) -> list[MetricValue]:
        """
        Execute the metric.

        Args:
            gui_image: GUI image (PNG) encoded in Base64

        Kwargs:
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            gui_segments: GUI segments (defaults to None)
            gui_url: GUI URL (defaults to None)

        Returns:
            Results (list of measures)
            - Number of dynamic color clusters (int, [0, +inf))
        """
        img_rgb: np.ndarray = image_utils.rgb_array(gui_image)
        center_of_clusters: list[list[int]] = cls.get_dynamic_clusters(img_rgb, gui_type)

        return [
            len(center_of_clusters),
        ]
