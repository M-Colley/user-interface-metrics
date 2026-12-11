"""
Flight deck alerting colors: 14 CFR 25.1322 and FAA Advisory Circular 25-11B.

The rules need CSS selectors of the warning, caution, and advisory alert
indications, because a screenshot does not show which elements are alerts.
"""

from pydantic import Field

from uim.standards.checks import ColorParams, alert_color_check, run_colors
from uim.standards.document import Document
from uim.standards.model import Citation, Rule, Selector, Viewing, Violation

DOMAIN = "aviation"
CFR = "cfr-14-25-1322"
AC = "faa-ac-25-11b"
ALERT_COLORS = {"red", "amber", "yellow"}


class AlertParams(ColorParams):
    warning: Selector = Field(None, description="CSS selector of warning alert indications.")
    caution: Selector = Field(None, description="CSS selector of caution alert indications.")
    advisory: Selector = Field(None, description="CSS selector of advisory alert indications.")


def _reserved(doc: Document, params: AlertParams, viewing: Viewing) -> tuple[list[Violation], int]:
    doc.require_section()
    alerts = [doc.within(s) for s in (params.warning, params.caution, params.advisory) if s]
    runs = [
        r
        for r in doc.scoped(doc.runs, params)
        if not any(0 <= r.element < len(f) and f[r.element] for f in alerts)
    ]
    found = []
    for run in runs:
        names = run_colors(run, params) & ALERT_COLORS
        if names:
            found.append(
                doc.violation(run, f"{', '.join(sorted(names))} outside flightcrew alerts")
            )
    return found, len(runs)


RULES = (
    Rule(
        id="aviation.alert_colors",
        domain=DOMAIN,
        title="Alert colors: red for warnings, amber or yellow for cautions",
        method="Classifies the hue of the text and background colors of the text inside the "
        "configured alert selectors. Warnings need red, cautions amber or yellow, and advisories "
        "must not use red or green.",
        citations=(
            Citation(
                CFR,
                "25.1322(e)(1)",
                "(i) Red for warning alert indications. (ii) Amber or yellow for caution alert indications. (iii) Any color except red or green for advisory alert indications.",
                "must",
            ),
            Citation(
                AC,
                "5.8, Table 5-1",
                "Warnings | Red; Cautions, non-normal sources | Yellow/Amber",
                "recommended",
            ),
        ),
        inputs=("dom_style", "dom_structure"),
        check=alert_color_check(
            required={"warning": {"red"}, "caution": {"amber", "yellow"}},
            forbidden={"advisory": {"red", "green"}},
        ),
        params=AlertParams,
        false_positives="Hue names come from fixed HSV ranges (parameter 'hues'). Only the text "
        "and background colors count, not borders or icons. Monochrome displays may use other "
        "visual coding (25.1322(e)(2)).",
    ),
    Rule(
        id="aviation.alert_color_reserved",
        domain=DOMAIN,
        title="Red, amber, and yellow limited to alerts",
        method="Reports text outside the configured alert selectors whose text or background "
        "color is red, amber, or yellow.",
        citations=(
            Citation(
                CFR,
                "25.1322(f)",
                "Use of the colors red, amber, and yellow on the flight deck for functions other than flightcrew alerting must be limited",
                "must",
            ),
            Citation(
                AC,
                "Table 5-2, note 1",
                "Use of the color yellow for functions other than flightcrew alerting should be limited",
                "should",
            ),
        ),
        inputs=("dom_style", "dom_structure"),
        check=_reserved,
        params=AlertParams,
        advisory=True,
        false_positives="The regulation limits these colors without prohibiting them, for example "
        "red flight envelope limits (AC 25-11B Table 5-1). Every use is reported for review.",
    ),
)
