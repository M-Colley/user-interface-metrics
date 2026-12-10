#!/usr/bin/env python

"""
Metric:
    Color preference


Description:
    This is the mean of a simple mapping of pixel colors to the mean color
    preference ratings experimentally obtained by Palmer and Schloss.

    Details: Under their hypothesis that people's color preferences reflect
    their dispositions towards objects of those colors, participants rated
    their preference for 32 chromatic colors. The scores are these mean
    preference ratings (Fig. 1C of [1]), min-max scaled to [0, 1]. The
    WAVE values of [1] (Fig. 1D) correlate with them at r = .89.
    Sociocultural factors likely influence these preferences, so the values
    may not reflect the impressions of all website visitors. Examples of
    cross-cultural differences in color preference:
    https://palmerlab.berkeley.edu/color1.html


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Palmer, S.E. and Schloss, K.B., (2010). An Ecological Valence Theory
        of Human Color Preference. Proceedings of the National Academy of
        Sciences, 107(19), pp.8877-8882.
        doi: https://doi.org/10.1073/pnas.0906172107


Implementation notes:
    Every pixel is mapped to the nearest of the 32 chromatic colors of [1]
    by Euclidean distance in sRGB (0-255); ties go to the first color in
    the table. [1] covers only these chromatic colors, so achromatic
    pixels are mapped to chromatic colors as well: white maps
    to Light Green (score 0.461), black to Dark Red (0.848), and mid gray
    (128, 128, 128) to Muted Purple (0.745). These assignments have no
    empirical basis. For typical GUIs, which consist mostly of white, gray,
    and black pixels, they dominate the mean. The scores are the mean
    preference ratings of [1, Fig. 1C], min-max scaled so that the lowest
    value (Dark Yellow) is 0 and the highest (Saturated Blue) is 1.

    The RGB values of the table have no documented source. Compared with
    the Berkeley Color Project colorimetry (CIELAB values of the BCP-37
    set, github.com/SchlossVRL/coloremoblues), the median CIE76 Delta E is
    13.6 (maximum 26.4 for Saturated Purple).


Change log:
    v2.2 (2026-12-09)
      * Documentation only: the scores are the mean preference ratings of
        Fig. 1C; the metric is renamed to Color preference. Results are
        unchanged.

    v2.1 (2026-12-09)
      * Modified for UIM by Mark Colley, 2026.
      * Maps each distinct color once and weights the scores by pixel
        counts. v2.0 computed 32 distances per pixel in a 786 MB array.
        The nearest colors are identical; the mean agrees with v2.0
        within floating-point rounding (about 2.6 s -> 0.19 s per
        1280 x 800 image).

    v2.0 (2022-05-11)
      * Revised implementation

    v1.0 (2018-11-23)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

from typing import Any

import numpy as np

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import MetricValue, UIMMetricInterface

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Yustynn Panicker, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.2"


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: Average color preference score.
    """

    # Private constants

    # Scores are min-max scaled mean preference ratings from Fig. 1C in [1]. There are a total of 37 colors:
    # For the 32 chromatic colors, the first letter is the
    # saturation/lightness level (S[aturated], L[ight], M[uted], or D[ark])
    # and the 2nd letter is the hue (R[ed], O[range], Y[ellow],
    # [c]H[artreuse], G[reen], C[yan], B[lue], and P[urple])
    # 5 achromatic colors, BK = Black, A1 = dark gray, A2 = medium gray,
    # A3 = light gray, and WH = white are excluded from the table.
    # Related source: https://github.com/SchlossVRL/coloremoblues
    # Related source 2: https://github.com/SchlossVRL/ColorConceptAssociations

    _WAVE_COLORS: dict[tuple[int, int, int], dict[str, str | float]] = {
        (235, 45, 92): {
            "Level": "Saturated",
            "Hue": "Red",
            "Abbreviation": "SR",
            "Score": 0.5488069414316703,
        },
        (242, 149, 185): {
            "Level": "Light",
            "Hue": "Red",
            "Abbreviation": "LR",
            "Score": 0.4577006507592191,
        },
        (204, 119, 141): {
            "Level": "Muted",
            "Hue": "Red",
            "Abbreviation": "MR",
            "Score": 0.4859002169197397,
        },
        (162, 32, 66): {
            "Level": "Dark",
            "Hue": "Red",
            "Abbreviation": "DR",
            "Score": 0.8481561822125814,
        },
        (243, 145, 51): {
            "Level": "Saturated",
            "Hue": "Orange",
            "Abbreviation": "SO",
            "Score": 0.7114967462039046,
        },
        (251, 200, 166): {
            "Level": "Light",
            "Hue": "Orange",
            "Abbreviation": "LO",
            "Score": 0.3741865509761389,
        },
        (208, 154, 119): {
            "Level": "Muted",
            "Hue": "Orange",
            "Abbreviation": "MO",
            "Score": 0.39154013015184386,
        },
        (159, 90, 48): {
            "Level": "Dark",
            "Hue": "Orange",
            "Abbreviation": "DO",
            "Score": 0.18329718004338397,
        },
        (253, 228, 51): {
            "Level": "Saturated",
            "Hue": "Yellow",
            "Abbreviation": "SY",
            "Score": 0.7201735357917572,
        },
        (252, 232, 158): {
            "Level": "Light",
            "Hue": "Yellow",
            "Abbreviation": "LY",
            "Score": 0.5140997830802604,
        },
        (218, 198, 118): {
            "Level": "Muted",
            "Hue": "Yellow",
            "Abbreviation": "MY",
            "Score": 0.49132321041214755,
        },
        (162, 149, 59): {
            "Level": "Dark",
            "Hue": "Yellow",
            "Abbreviation": "DY",
            "Score": 0.0,
        },
        (179, 208, 68): {
            "Level": "Saturated",
            "Hue": "cHartreuse",
            "Abbreviation": "SH",
            "Score": 0.4652928416485901,
        },
        (224, 231, 153): {
            "Level": "Light",
            "Hue": "cHartreuse",
            "Abbreviation": "LH",
            "Score": 0.2928416485900217,
        },
        (177, 200, 101): {
            "Level": "Muted",
            "Hue": "cHartreuse",
            "Abbreviation": "MH",
            "Score": 0.33731019522776573,
        },
        (126, 152, 68): {
            "Level": "Dark",
            "Hue": "cHartreuse",
            "Abbreviation": "DH",
            "Score": 0.3579175704989154,
        },
        (101, 190, 131): {
            "Level": "Saturated",
            "Hue": "Green",
            "Abbreviation": "SG",
            "Score": 0.648590021691974,
        },
        (193, 224, 196): {
            "Level": "Light",
            "Hue": "Green",
            "Abbreviation": "LG",
            "Score": 0.46095444685466386,
        },
        (129, 199, 144): {
            "Level": "Muted",
            "Hue": "Green",
            "Abbreviation": "MG",
            "Score": 0.5726681127982647,
        },
        (37, 152, 114): {
            "Level": "Dark",
            "Hue": "Green",
            "Abbreviation": "DG",
            "Score": 0.7125813449023862,
        },
        (86, 197, 208): {
            "Level": "Saturated",
            "Hue": "Cyan",
            "Abbreviation": "SC",
            "Score": 0.8297180043383949,
        },
        (164, 219, 228): {
            "Level": "Light",
            "Hue": "Cyan",
            "Abbreviation": "LC",
            "Score": 0.7028199566160521,
        },
        (133, 204, 208): {
            "Level": "Muted",
            "Hue": "Cyan",
            "Abbreviation": "MC",
            "Score": 0.5932754880694144,
        },
        (24, 155, 154): {
            "Level": "Dark",
            "Hue": "Cyan",
            "Abbreviation": "DC",
            "Score": 0.6377440347071583,
        },
        (96, 163, 215): {
            "Level": "Saturated",
            "Hue": "Blue",
            "Abbreviation": "SB",
            "Score": 1.0,
        },
        (170, 194, 228): {
            "Level": "Light",
            "Hue": "Blue",
            "Abbreviation": "LB",
            "Score": 0.7537960954446855,
        },
        (124, 159, 201): {
            "Level": "Muted",
            "Hue": "Blue",
            "Abbreviation": "MB",
            "Score": 0.8318872017353579,
        },
        (59, 125, 181): {
            "Level": "Dark",
            "Hue": "Blue",
            "Abbreviation": "DB",
            "Score": 0.7396963123644252,
        },
        (156, 78, 155): {
            "Level": "Saturated",
            "Hue": "Purple",
            "Abbreviation": "SP",
            "Score": 0.6843817787418656,
        },
        (184, 158, 199): {
            "Level": "Light",
            "Hue": "Purple",
            "Abbreviation": "LP",
            "Score": 0.63882863340564,
        },
        (162, 115, 167): {
            "Level": "Muted",
            "Hue": "Purple",
            "Abbreviation": "MP",
            "Score": 0.7451193058568331,
        },
        (115, 56, 145): {
            "Level": "Dark",
            "Hue": "Purple",
            "Abbreviation": "DP",
            "Score": 0.8080260303687636,
        },
    }

    _MATCH_COLORS: np.ndarray = np.array(list(_WAVE_COLORS), dtype=np.int64)  # (32, 3)
    _SCORES: np.ndarray = np.array([color["Score"] for color in _WAVE_COLORS.values()])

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
        ).astype(np.int64)

        # Nearest WAVE color (squared Euclidean distance in RGB) per color;
        # strict comparison keeps the first color on ties, as argmin does
        best_distances: np.ndarray = np.full(len(colors), np.iinfo(np.int64).max)
        match_indices: np.ndarray = np.zeros(len(colors), dtype=np.intp)
        for index, match_color in enumerate(cls._MATCH_COLORS):
            squared_distances: np.ndarray = ((colors - match_color) ** 2).sum(axis=1)
            closer: np.ndarray = squared_distances < best_distances
            best_distances[closer] = squared_distances[closer]
            match_indices[closer] = index

        # Mean score over pixels
        wave_mean: float = float(np.dot(counts, cls._SCORES[match_indices]) / counts.sum())

        return [
            wave_mean,
        ]
