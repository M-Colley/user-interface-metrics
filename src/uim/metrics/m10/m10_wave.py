#!/usr/bin/env python

"""
Metric:
    Color preference


Description:
    The pixel-weighted mean of the color preference ratings that Palmer and
    Schloss [1] measured for the 32 chromatic colors of the Berkeley Color
    Project (BCP). Every pixel is mapped to the closest BCP color in CIELAB.
    The scores are the mean ratings of the 48 participants of [1] (Fig. 1C),
    min-max scaled to [0, 1]: dark yellow is 0 and saturated blue is 1.
    Sociocultural factors likely influence these preferences, so the values
    may not reflect the impressions of all website visitors.


Data:
    * CIE 1931 xyY of the 32 colors: Table S1 of the supporting information
      of [1], transcribed into palmer_schloss_2010.csv.
    * Mean preference ratings (scale -100 to +100): Fig. 1C of [1],
      digitized from the raster image of the published figure with
      scripts/digitize_m10_ratings.py. The script calibrates the y axis
      from its ticks (1.907 pixels per rating unit) and locates each marker
      from its color or from the series lines that connect the markers.
      The column "digitization" of the CSV names the method per color.
      The digitized ratings deviate from the WAVE table of AIM 2 by a
      median of 0.11 and a maximum of 0.99 rating units (median 0.0012,
      maximum 0.011 on the scaled scores).
    * Fig. 1C draws muted blue with the triangle glyph of the light colors.
      Its marker color and its series line identify it as muted blue. Light
      blue is hidden behind dark blue and is located from the light series
      line.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Palmer, S.E. and Schloss, K.B., (2010). An Ecological Valence Theory
        of Human Color Preference. Proceedings of the National Academy of
        Sciences, 107(19), pp.8877-8882.
        doi: https://doi.org/10.1073/pnas.0906172107

    2.  ASTM D1535. Standard Practice for Specifying Color by the Munsell
        System. ASTM International.


Implementation notes:
    * Pixels are converted from sRGB to CIELAB with the D65 white of sRGB.
      The BCP colors are converted to CIELAB with the white of the BCP
      display: the chromaticity of the neutral gray background of [1]
      (x = 0.312, y = 0.318) and the luminance 119.0 cd/m2. The Munsell
      values of Table S1 imply this luminance: for the colors with integer
      Munsell values, Y divided by the luminance factor of [2] gives 118.9
      to 119.0 cd/m2. Fig. 1B of [1] uses the gray background (19.26 cd/m2)
      as the white, so its a* and b* are 1.835 times larger.
    * Every pixel is mapped to the closest BCP color by Euclidean distance in
      CIELAB (Delta E 1976); ties go to the first color in the table.
    * [1] rated only chromatic colors. Achromatic pixels are mapped to
      chromatic colors without empirical basis: white maps to light cyan
      (score 0.705, Delta E 32.5), black to dark blue (0.741, Delta E 43.5),
      and mid gray (128, 128, 128) to muted blue (0.828, Delta E 22.8).
      For typical GUIs, which consist mostly of white, gray, and black
      pixels, these assignments dominate the mean.
    * Table S1 gives dark yellow the Munsell value 5, but its luminance
      (18.43 cd/m2) is that of the colors with value 4.5. The metric uses
      the CIE values.


Change log:
    v3.0 (2026-12-11)
      * Rebuilt by Mark Colley from [1] without third-party data: CIE xyY
        from Table S1, mean ratings digitized from Fig. 1C. The RGB values
        of the AIM 2 table had no documented source and deviated from the
        BCP colorimetry by a median Delta E 1976 of 13.6.
      * Pixels map to the nearest color by Delta E 1976 in CIELAB (v2.2:
        Euclidean distance in sRGB).
      * White maps to Light Cyan (0.705; v2.2: Light Green, 0.461). On the
        427 ALEXA_500 screenshots, the values correlate with v2.2 at
        Spearman rho = 0.23.

    v2.2 (2026-12-09)
      * Documentation only: the scores are the mean preference ratings of
        Fig. 1C; the metric is renamed to Color preference. Results are
        unchanged.

    v2.1 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Maps each distinct color once and weights the scores by pixel
        counts.

    v2.0 (2022-05-11)
      * Revised implementation

    v1.0 (2018-11-23)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

import csv
from pathlib import Path
from typing import Any

import numpy as np
from skimage import color as skcolor

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Yustynn Panicker, Mark Colley"
__date__ = "2026-12-11"
__email__ = "markku.laine@aalto.fi"
__version__ = "3.0"


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------

TABLE_FILE: Path = Path(__file__).with_name("palmer_schloss_2010.csv")

# White of the BCP display: chromaticity of the gray background of [1] and
# the luminance (cd/m2) that the Munsell values of Table S1 imply
WHITE_XYY: tuple[float, float, float] = (0.312, 0.318, 119.0)


def xyy_to_xyz(xyy: np.ndarray) -> np.ndarray:
    """Convert CIE xyY (..., 3) to CIE XYZ (..., 3)."""
    x, y, big_y = np.moveaxis(np.asarray(xyy, dtype=np.float64), -1, 0)
    return np.stack([x * big_y / y, big_y, (1.0 - x - y) * big_y / y], axis=-1)


def load_table() -> tuple[list[str], np.ndarray, np.ndarray]:
    """
    Load the BCP colors of [1].

    Returns:
        - Color codes, for example "SB" for saturated blue
        - CIELAB coordinates relative to the BCP white, shape (32, 3)
        - Mean preference ratings of Fig. 1C (-100 to +100), shape (32,)
    """
    with TABLE_FILE.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    xyy = np.array([[float(r["x"]), float(r["y"]), float(r["Y_cd_m2"])] for r in rows])
    xyz = xyy_to_xyz(xyy) / xyy_to_xyz(np.array(WHITE_XYY))
    lab = skcolor.xyz2lab(xyz, illuminant="E")
    ratings = np.array([float(r["preference"]) for r in rows])
    return [r["code"] for r in rows], lab, ratings


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Color preference.
    """

    # Private constants
    _CODES, _LAB, _RATINGS = load_table()
    _SCORES: np.ndarray = (_RATINGS - _RATINGS.min()) / (_RATINGS.max() - _RATINGS.min())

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
            - Average color preference score across pixels (float, [0, 1])
        """
        img_rgb: np.ndarray = image_utils.rgb_array(gui_image)

        # Distinct colors and their pixel counts
        flat: np.ndarray = img_rgb.reshape(-1, 3).astype(np.uint32)
        codes: np.ndarray = (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]
        unique_codes, counts = np.unique(codes, return_counts=True)
        colors: np.ndarray = np.stack(
            [unique_codes >> 16, (unique_codes >> 8) & 0xFF, unique_codes & 0xFF], axis=1
        )
        lab: np.ndarray = skcolor.rgb2lab(colors.astype(np.float64) / 255.0)

        # Closest BCP color (squared Delta E 1976) per distinct color; strict
        # comparison keeps the first color on ties, as argmin does
        best: np.ndarray = np.full(len(colors), np.inf)
        match: np.ndarray = np.zeros(len(colors), dtype=np.intp)
        for index, reference in enumerate(cls._LAB):
            distance: np.ndarray = ((lab - reference) ** 2).sum(axis=1)
            closer: np.ndarray = distance < best
            best[closer] = distance[closer]
            match[closer] = index

        # Mean score over pixels
        mean_score: float = float(np.dot(counts, cls._SCORES[match]) / counts.sum())

        return [
            mean_score,
        ]
