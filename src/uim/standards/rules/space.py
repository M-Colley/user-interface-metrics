"""
Crew displays: NASA-STD-3001 Volume 2, Revision F (2026), Appendix F Display Standard.
"""

import re

from pydantic import Field

from uim.standards.checks import (
    CaseParams,
    ColorParams,
    SizeParams,
    alert_color_check,
    character_height_check,
    contrast,
    mixed_case_check,
    text_check,
)
from uim.standards.document import Document
from uim.standards.model import Citation, Rule, ScopedParams, Selector, Viewing, Violation

DOMAIN = "space"
NASA = "nasa-std-3001-vol2"


class SpaceSizeParams(SizeParams):
    min_arcmin: float = Field(
        15.0,
        gt=0,
        description="Minimum cap height in minutes of arc (0.25 deg; 0.4 deg = 24 "
        "arcmin is preferred).",
    )


class AlertParams(ColorParams):
    emergency: Selector = Field(None, description="CSS selector of emergency alerts.")
    warning: Selector = Field(None, description="CSS selector of warning alerts.")
    caution: Selector = Field(None, description="CSS selector of caution alerts.")
    advisory: Selector = Field(None, description="CSS selector of advisory alerts.")


class ContrastParams(ScopedParams):
    min_ratio: float = Field(6.0, ge=1, le=21, description="Minimum contrast ratio (10 preferred).")


def _contrast(
    doc: Document, params: ContrastParams, viewing: Viewing
) -> tuple[list[Violation], int]:
    doc.require_section()
    runs = [r for r in doc.scoped(doc.runs, params) if not r.background_image and r.color]
    found = []
    for run in runs:
        ratio = contrast(run)
        if ratio is not None and ratio < params.min_ratio:
            found.append(
                doc.violation(run, f"contrast {ratio:.2f}:1, minimum {params.min_ratio:g}:1")
            )
    return found, len(runs)


RULES = (
    Rule(
        id="space.character_height",
        domain=DOMAIN,
        title="Character height of at least 0.25 degrees",
        method="Converts the cap height of each text run to visual angle at the viewing distance "
        "and pixel density, and reports runs below min_arcmin.",
        citations=(
            Citation(
                NASA,
                "Appendix F.5.1 g",
                "Character height must be a minimum of 0.25 deg, with 0.4 deg or greater is preferred.",
                "must",
            ),
        ),
        inputs=("dom_text", "dom_geometry"),
        check=character_height_check,
        params=SpaceSizeParams,
    ),
    Rule(
        id="space.contrast",
        domain=DOMAIN,
        title="Contrast of at least 6:1 between characters and background",
        method="Computes the WCAG 2.2 contrast ratio of the text color and the background color "
        "of each text run.",
        citations=(
            Citation(
                NASA,
                "Appendix F.5.10 f",
                "Contrast between characters and background must be 6:1 or greater (10:1 preferred).",
                "must",
            ),
        ),
        inputs=("dom_style",),
        check=_contrast,
        params=ContrastParams,
        false_positives="Text over background images is not checked. The standard cites an online "
        "contrast analyzer (webaim.org), which uses the WCAG formula.",
    ),
    Rule(
        id="space.mixed_case",
        domain=DOMAIN,
        title="Mixed case for text that is not an acronym",
        method="Reports text runs of at least min_words words that are displayed in uppercase only.",
        citations=(
            Citation(
                NASA,
                "Appendix F.5.1 h",
                "Non-acronym text must be mixed case (e.g., uppercase and lowercase letters).",
                "must",
            ),
        ),
        inputs=("dom_text", "dom_style"),
        check=mixed_case_check,
        params=CaseParams,
        false_positives="Runs that consist of min_words or more acronyms.",
    ),
    Rule(
        id="space.leading_zero",
        domain=DOMAIN,
        title="Leading zero for numbers below 1",
        method="Finds numbers that start with a decimal point (.25).",
        citations=(
            Citation(
                NASA,
                "Appendix F.5.6 f",
                "Numbers that have absolute values less than 1 must be displayed with a leading zero",
                "must",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            lambda p: re.compile(r"(?<![\w.,])\.\d+(?!\d)"),
            lambda m: f"no leading zero in '{m.group(0)}'",
        ),
        params=ScopedParams,
    ),
    Rule(
        id="space.alert_colors",
        domain=DOMAIN,
        title="Alert colors: red for emergencies and warnings, yellow for cautions, blue for advisories",
        method="Classifies the hue of the text and background colors of the text inside the "
        "configured alert selectors and compares it with the color of the alert class.",
        citations=(
            Citation(
                NASA,
                "Appendix F.6.4 a",
                "Emergency (E) and Warning (W) alerts must be associated with red symbology/text.",
                "must",
            ),
            Citation(
                NASA,
                "Appendix F.6.4 b",
                "Caution (C) alerts must be associated with yellow symbology/text.",
                "must",
            ),
            Citation(
                NASA,
                "Appendix F.6.4 c",
                "Advisory (A) alerts must be associated with blue symbology/text.",
                "must",
            ),
        ),
        inputs=("dom_style", "dom_structure"),
        check=alert_color_check(
            required={
                "emergency": {"red"},
                "warning": {"red"},
                "caution": {"yellow"},
                "advisory": {"blue"},
            },
            forbidden={},
        ),
        params=AlertParams,
        false_positives="Hue names come from fixed HSV ranges (parameter 'hues'). Amber and orange "
        "fail the yellow requirement. Only the text and background colors count, not symbols "
        "drawn as images.",
    ),
)
