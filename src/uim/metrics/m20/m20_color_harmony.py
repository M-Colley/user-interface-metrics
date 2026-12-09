#!/usr/bin/env python

"""
Metric:
    Color harmony


Description:
    The closest harmonic color scheme and distance to it.


Source:
    The utils module contains some code that is imported and adopted from
    https://github.com/tartarskunk/ColorHarmonization.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Cohen-Or, D., Sorkine, O., Gal, R., Leyvand, T., and Xu, Y.Q. (2006).
        Color Harmonization. ACM Transactions on Graphics, 25(3), 624-630.
        doi: https://doi.org/10.1145/1141911.1141933


Implementation notes:
    * Hue and saturation come from OpenCV's 8-bit HSV conversion, so hues
      have a resolution of 2 degrees.
    * The harmony score F follows [1]: the sum over pixels of the arc
      distance (radians) between the pixel hue and the closest border of
      the closest template sector (0 inside a sector), weighted by the
      pixel saturation in [0, 1]. F is not normalised by the number of
      pixels, so values depend on the image size; desktop (1280 x 800) and
      mobile (390 x 844) values are not comparable.
    * Template orientations are searched on a 1-degree grid (alpha = 0 to
      359); [1] optimises alpha continuously. The best template is the
      global minimum over all templates and orientations.
    * Scores can tie exactly, for example when two uncovered hues of equal
      weight lie on both sides of a template (an image with 33 % red,
      33 % green, and 34 % blue gives 73 tied pairs of template and
      orientation). Ties are broken deterministically: the first template
      in the order i, V, L, mirror_L, I, T, Y, X and then the smallest
      alpha whose score is within a relative 1e-12 of the minimum. v1.0
      broke ties by floating-point rounding of its per-pixel sums.
    * Templates i, V, L, I, T, Y, and X follow [1, Fig. 2]; "mirror_L" (L
      reflected) is an addition from the source implementation. The gray
      template N of [1] is not used.
    * The harmonized image shifts only hues outside the template, using the
      Gaussian shift of [1, Eq. 3]; hues inside a sector stay unchanged,
      and the graph-cut step of [1] for spatial coherence is not
      implemented.


Change log:
    v2.0 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Harmony scores of all 8 x 360 template orientations are computed
        from a saturation-weighted histogram of the 180 hue codes instead
        of 2880 passes over all pixels. With the faster plots below, a
        1280 x 800 image takes about 1.4 s instead of 316 s. Distances
        agree with v1.0 within floating-point rounding (maximum relative
        difference 9e-16 on the test images).
      * Exact ties between templates and orientations are broken
        deterministically (see the implementation notes). On the test
        images, this changes the chosen orientation, and therefore the
        harmonized image and the plots, only for
        red_33_green_33_blue_34.png (73 tied pairs) and rgbspan.png (6
        tied pairs); the distance is the same.
      * The hue histogram plots use the object-oriented Matplotlib API and
        no GUI backend; pixels differ from v1.0 by at most 1 intensity
        level.
      * Removed the unused superpixel option, which needed the OpenCV
        contrib module (cv2.ximgproc).

    v1.0 (2022-06-29)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from typing import Any

import cv2
import numpy as np
from PIL import Image

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface
from uim.metrics.m20.utils import (
    HarmonicScheme,
    HueSector,
    count_hue_histogram,
    get_img_from_fig,
    harmony_scores,
    hue_weights,
    plot_histogram,
)

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.0"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


def _first_min_index(scores: np.ndarray, rtol: float = 1e-12) -> int:
    """
    Flat index of the first score within a relative tolerance of the minimum.

    Harmony scores are non-negative. Scores that are equal in exact
    arithmetic can differ in the last bits depending on the summation order
    of the platform's BLAS; the tolerance makes the choice deterministic.

    Args:
        scores: Harmony scores (non-negative)
        rtol: Relative tolerance

    Returns:
        Flat index into scores
    """
    flat: np.ndarray = np.ravel(scores)
    return int(np.flatnonzero(flat <= flat.min() * (1.0 + rtol))[0])


class Metric(UIMMetricInterface):
    """
    Metric: Color harmony.
    """

    # Private constants
    # Harmonic templates on the hue wheel based on [1] (Fig. 2).
    # List of sectors (center, width) in fractions of 360 degrees.
    _HUE_TEMPLATES: dict[str, list[tuple[float, float]]] = {
        "i": [(0.00, 0.05)],
        "V": [(0.00, 0.26)],
        "L": [(0.00, 0.05), (0.25, 0.22)],
        "mirror_L": [(0.00, 0.05), (-0.25, 0.22)],
        "I": [(0.00, 0.05), (0.50, 0.05)],
        "T": [(0.25, 0.50)],
        "Y": [(0.00, 0.26), (0.50, 0.05)],
        "X": [(0.00, 0.26), (0.50, 0.26)],
    }
    _N_ALPHAS: int = 360  # template orientations, 1 degree apart

    # Private methods
    @classmethod
    def _get_sectors(cls, template_type: str, alpha: float | int) -> list[HueSector]:
        """
        Get the hue sectors of a template at an orientation.

        Args:
            template_type: Template type (options: 'i', 'V', 'L', 'mirror_L',
                           'I', 'T', 'Y', and 'X')
            alpha: Orientation of the template (degrees)

        Returns:
            A list of HueSectors for the template
        """
        return [
            HueSector(center * 360 + float(alpha), width * 360)
            for center, width in cls._HUE_TEMPLATES[template_type]
        ]

    @classmethod
    def _get_schemes(cls, X: np.ndarray) -> tuple[str, dict[str, dict[str, Any]]]:
        """
        Compute the best orientation of every template and the best template.

        Args:
            X: OpenCV HSV image (np.ndarray)

        Returns:
            - Best-fitting harmonic template (str)
            - Per template: best orientation "alpha", harmony score "distance",
              and "harmonic_scheme" (dict)
        """
        weights: np.ndarray = hue_weights(X)
        F_matrix: np.ndarray = np.stack(
            [
                harmony_scores(weights, sectors, cls._N_ALPHAS)
                for sectors in cls._HUE_TEMPLATES.values()
            ]
        )

        # Best template: global minimum over templates and orientations
        best_m_idx, _ = np.unravel_index(_first_min_index(F_matrix), F_matrix.shape)
        template_types: list[str] = list(cls._HUE_TEMPLATES)
        best_m: str = template_types[int(best_m_idx)]

        # Best orientation for each template
        harmonic_schemes: dict[str, dict[str, Any]] = {}
        for m_idx, scheme_m in enumerate(template_types):
            scheme_alpha: int = _first_min_index(F_matrix[m_idx])
            harmonic_schemes[scheme_m] = {
                "alpha": scheme_alpha,
                "distance": float(F_matrix[m_idx, scheme_alpha]),
                "harmonic_scheme": HarmonicScheme(cls._get_sectors(scheme_m, scheme_alpha)),
            }

        return best_m, harmonic_schemes

    # Public methods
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
            - Distance to the closest harmonic template (float, [0, +inf))
            - Harmonized image (str, image (PNG) encoded in Base64)
            - Source and target hues (str, image (PNG) encoded in Base64)
        """
        img_rgb_arr: np.ndarray = image_utils.rgb_array(gui_image)
        img_hsv_arr: np.ndarray = cv2.cvtColor(img_rgb_arr, cv2.COLOR_RGB2HSV)

        # Best harmonic scheme and its distance
        best_m, all_harmonic_schemes = cls._get_schemes(img_hsv_arr)
        best_harmonic_scheme: HarmonicScheme = all_harmonic_schemes[best_m]["harmonic_scheme"]
        best_distance: float = float(all_harmonic_schemes[best_m]["distance"])

        # Harmonized image
        shifted_img_hsv_arr: np.ndarray = best_harmonic_scheme.hue_shifted(img_hsv_arr)
        shifted_img_rgb_arr: np.ndarray = cv2.cvtColor(shifted_img_hsv_arr, cv2.COLOR_HSV2RGB)
        shifted_b64: str = image_utils.to_png_image_base64(Image.fromarray(shifted_img_rgb_arr))

        # Hue plots before (source) and after (target) the shift, side by side
        fig_source = plot_histogram(
            count_hue_histogram(img_hsv_arr), best_harmonic_scheme, "Source Hue"
        )
        fig_target = plot_histogram(
            count_hue_histogram(shifted_img_hsv_arr), best_harmonic_scheme, "Target Hue"
        )
        hues_arr: np.ndarray = np.concatenate(
            (get_img_from_fig(fig_source), get_img_from_fig(fig_target)), axis=1
        )
        hues_b64: str = image_utils.to_png_image_base64(Image.fromarray(hues_arr))

        return [
            best_distance,
            shifted_b64,
            hues_b64,
        ]
