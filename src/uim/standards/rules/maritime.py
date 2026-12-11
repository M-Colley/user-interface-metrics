"""
Shipborne navigational displays: IMO Resolution MSC.191(79), as amended by MSC.466(101).

IMO allows non-commercial reuse of its documents only. UIM quotes short excerpts
and states the requirements in its own words.
"""

from pydantic import Field

from uim.standards.checks import ColorParams, alert_color_check, luminance, text_rgb
from uim.standards.document import Document
from uim.standards.model import (
    Citation,
    NotApplicable,
    Rule,
    ScopedParams,
    Selector,
    Viewing,
    Violation,
)

DOMAIN = "maritime"
IMO = "imo-msc-191-79"


class NightParams(ScopedParams):
    night: bool = Field(
        False,
        description="Set to true for captures of the night color scheme; the rule does not "
        "apply to day captures.",
    )


class AlarmParams(ColorParams):
    alarm: Selector = Field(None, description="CSS selector of alarm indications.")
    warning: Selector = Field(None, description="CSS selector of warning indications.")


def _italic(doc: Document, params: ScopedParams, viewing: Viewing) -> tuple[list[Violation], int]:
    doc.require_section()
    runs = doc.scoped(doc.runs, params)
    found = [
        doc.violation(r, f"{r.font_style} text")
        for r in runs
        if r.font_style.startswith(("italic", "oblique"))
    ]
    return found, len(runs)


def _night(doc: Document, params: NightParams, viewing: Viewing) -> tuple[list[Violation], int]:
    if not params.night:
        raise NotApplicable("set the parameter 'night' to true for captures of the night colors")
    doc.require_section()
    runs = [r for r in doc.scoped(doc.runs, params) if not r.background_image and r.color]
    found = []
    for run in runs:
        fg = text_rgb(run)
        if fg is not None and luminance(fg) < luminance(run.background):
            found.append(doc.violation(run, "dark text on a lighter background"))
    return found, len(runs)


RULES = (
    Rule(
        id="maritime.italic",
        domain=DOMAIN,
        title="No italic text",
        method="Reports text runs with the computed font style italic or oblique.",
        citations=(
            Citation(
                IMO,
                "5.2.2",
                "presented using a clearly legible non-italic, sans-serif font",
                "should",
            ),
        ),
        inputs=("dom_style",),
        check=_italic,
        params=ScopedParams,
        false_positives="The sans-serif part of 5.2.2 is not checked, because the computed style "
        "does not name the font that was used.",
    ),
    Rule(
        id="maritime.alert_colors",
        domain=DOMAIN,
        title="Red for alarms and yellow for warnings",
        method="Classifies the hue of the text and background colors of the text inside the "
        "configured selectors. Alarms need red and warnings yellow.",
        citations=(
            Citation(
                IMO,
                "5.5.2",
                "the colour red should be used for coding of alarm related information",
                "should",
            ),
            Citation(
                IMO,
                "5.7.1",
                "Important Indications (Warnings) (e.g. low integrity) | Yellow",
                "should",
            ),
        ),
        inputs=("dom_style", "dom_structure"),
        check=alert_color_check(required={"alarm": {"red"}, "warning": {"yellow"}}, forbidden={}),
        params=AlarmParams,
        false_positives="Hue names come from fixed HSV ranges (parameter 'hues'). Orange counts "
        "as amber and fails the yellow requirement. Only the text and background colors count, "
        "not borders or icons.",
    ),
    Rule(
        id="maritime.night_polarity",
        domain=DOMAIN,
        title="Light text on a dark background at night",
        method="Reports text whose relative luminance is lower than that of its background. "
        "Runs only if the parameter 'night' is true, for captures of the night color scheme.",
        citations=(
            Citation(
                IMO,
                "5.3.2",
                "showing light foreground information on a dark non-reflecting background at night",
                "should",
            ),
        ),
        inputs=("dom_style",),
        check=_night,
        params=NightParams,
        false_positives="Text over background images is not checked.",
    ),
)
