"""
Metric:
    Readability


Description:
    Readability of the prose on the page (paragraphs, list items, block
    quotes, definitions, and figure captions), estimated with the Flesch
    Reading Ease score and the Flesch-Kincaid grade level.

    Readability formulas estimate difficulty from word and sentence length
    only. They were validated on English prose and are computed only for
    pages declared as English (or without a language declaration) with at
    least 100 words of prose. Navigation labels and other interface text are
    excluded because the formulas are undefined for sentence fragments.

    WCAG 2.2 Success Criterion 3.1.5 Reading Level (AAA) asks for
    supplemental content when text requires reading ability above the lower
    secondary education level, which corresponds to a grade level of about 9.


References:
    1.  Flesch, R. (1948). A New Readability Yardstick. Journal of Applied
        Psychology, 32(3), 221-233. doi: https://doi.org/10.1037/h0057532

    2.  Kincaid, J. P., Fishburne, R. P., Rogers, R. L., and Chissom, B. S.
        (1975). Derivation of New Readability Formulas (Automated Readability
        Index, Fog Count and Flesch Reading Ease Formula) for Navy Enlisted
        Personnel. Research Branch Report 8-75. Naval Technical Training
        Command. doi: https://doi.org/10.21236/ADA006655

    3.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. W3C
        Recommendation, 5 October 2023. https://www.w3.org/TR/WCAG22/


Change log:
    v1.0 (2026-12-09)
      * Initial implementation (UIM), using textstat
"""

from typing import Any

from uim.common import dom_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.0"

MIN_WORDS: int = 100


class Metric(UIMMetricInterface):
    """
    Metric: Readability.
    """

    @staticmethod
    def execute_metric(
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
        gui_dom: dict[str, Any] | None = None,
    ) -> list[int | float | str | None]:
        """
        Execute the metric.

        Kwargs:
            gui_dom: DOM snapshot from uim.capture (required)

        Returns:
            Results (list of measures)
            - Flesch Reading Ease (float, (-inf, 121]; higher is easier; None if not computable)
            - Flesch-Kincaid grade level (float; None if not computable)
            - Number of prose words analyzed (int)
        """
        import textstat

        dom = dom_utils.require_dom(gui_dom)
        prose = " ".join(dom.get("prose", []))
        words = textstat.lexicon_count(prose) if prose else 0
        lang = (dom.get("lang") or "en").lower()
        if words < MIN_WORDS or not lang.startswith("en"):
            return [None, None, words]
        textstat.set_lang("en_US")
        return [
            float(textstat.flesch_reading_ease(prose)),
            float(textstat.flesch_kincaid_grade(prose)),
            words,
        ]
