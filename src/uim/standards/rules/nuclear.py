"""
Control room human-system interfaces: NUREG-0700 Revision 4 (2026).
"""

from pydantic import Field

from uim.standards.checks import (
    CaseParams,
    ColorParams,
    SizeParams,
    character_height_check,
    color_name,
    luminance,
    mixed_case_check,
    text_check,
    text_rgb,
)
from uim.standards.document import Document
from uim.standards.model import Citation, Rule, ScopedParams, Viewing, Violation
from uim.standards.rules.military import DOTTED_ABBREVIATION

DOMAIN = "nuclear"
NRC = "nureg-0700"


class NuclearSizeParams(SizeParams):
    min_arcmin: float = Field(16.0, gt=0, description="Minimum cap height in minutes of arc.")


class NuclearCaseParams(CaseParams):
    min_words: int = Field(
        5, ge=1, description="Minimum number of words for text to count as text to be read."
    )


class BlueParams(ScopedParams):
    max_red_green: float = Field(64, ge=0, le=255, description="Maximum red and green channel.")
    min_blue: float = Field(160, ge=0, le=255, description="Minimum blue channel.")
    max_background_luminance: float = Field(
        0.1, ge=0, le=1, description="WCAG relative luminance up to which a background is dark."
    )


class LineParams(ScopedParams):
    min_chars: float = Field(50, gt=0, description="Minimum characters per line.")
    min_lines: int = Field(3, ge=2, description="Blocks with fewer lines are not checked.")


def _plain_runs(doc: Document, params: ScopedParams) -> list:
    doc.require_section()
    return [r for r in doc.scoped(doc.runs, params) if not r.background_image and r.color]


def _pure_blue(doc: Document, params: BlueParams, viewing: Viewing) -> tuple[list[Violation], int]:
    runs = _plain_runs(doc, params)
    found = []
    for run in runs:
        rgb = text_rgb(run)
        if rgb is None:
            continue
        r, g, b = (float(c) for c in rgb)
        dark = luminance(run.background) <= params.max_background_luminance
        if dark and max(r, g) <= params.max_red_green and b >= params.min_blue:
            found.append(
                doc.violation(run, f"blue text rgb({r:.0f}, {g:.0f}, {b:.0f}) on a dark background")
            )
    return found, len(runs)


def _red_green(doc: Document, params: ColorParams, viewing: Viewing) -> tuple[list[Violation], int]:
    runs = _plain_runs(doc, params)
    found = []
    for run in runs:
        fg, bg = color_name(text_rgb(run), params), color_name(run.background, params)
        if {fg, bg} == {"red", "green"}:
            found.append(doc.violation(run, f"{fg} text on a {bg} background"))
    return found, len(runs)


def _line_length(
    doc: Document, params: LineParams, viewing: Viewing
) -> tuple[list[Violation], int]:
    doc.require_section()
    blocks = [
        b
        for b in doc.scoped(doc.blocks, params)
        if b.lines >= params.min_lines and b.char_width > 0 and b.width > 0
    ]
    found = []
    for b in blocks:
        per_line = b.width / b.char_width
        if per_line < params.min_chars:
            found.append(doc.violation(b, f"about {per_line:.0f} characters per line"))
    return found, len(blocks)


RULES = (
    Rule(
        id="nuclear.character_height",
        domain=DOMAIN,
        title="Character height of at least 16 minutes of arc",
        method="Converts the cap height of each text run to visual angle at the viewing distance "
        "and pixel density, and reports runs below min_arcmin.",
        citations=(
            Citation(
                NRC,
                "1.3.1-4",
                "The height of characters in displayed text or labels should be at least 16 minutes of arc",
                "should",
            ),
        ),
        inputs=("dom_text", "dom_geometry"),
        check=character_height_check,
        params=NuclearSizeParams,
        false_positives="Revision 4 also gives a maximum of 22 to 30 minutes of arc, which UIM "
        "does not check because the range is ambiguous.",
    ),
    Rule(
        id="nuclear.mixed_case",
        domain=DOMAIN,
        title="Mixed case for text to be read",
        method="Reports text runs of at least min_words words that are displayed in uppercase only.",
        citations=(
            Citation(
                NRC,
                "1.3.1-1",
                "Text to be read (except labels) should be presented using uppercase and lowercase characters.",
                "should",
            ),
        ),
        inputs=("dom_text", "dom_style"),
        check=mixed_case_check,
        params=NuclearCaseParams,
        advisory=True,
        false_positives="Labels and titles may be uppercase. UIM cannot tell labels from text "
        "to be read and uses the number of words instead.",
    ),
    Rule(
        id="nuclear.abbreviation_punctuation",
        domain=DOMAIN,
        title="No punctuation in abbreviations and acronyms",
        method="Finds abbreviations written as single letters with full stops (S.P.D.S.).",
        citations=(
            Citation(
                NRC,
                "1.3.2-4",
                "Abbreviations and acronyms should not include punctuation.",
                "should",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            lambda p: DOTTED_ABBREVIATION, lambda m: f"abbreviation with full stops '{m.group(0)}'"
        ),
        params=ScopedParams,
        false_positives="The guideline keeps punctuation where it is needed for clarity.",
    ),
    Rule(
        id="nuclear.pure_blue",
        domain=DOMAIN,
        title="No pure blue text on a dark background",
        method="Reports text whose red and green channels are at most max_red_green and whose "
        "blue channel is at least min_blue, on a background with a relative luminance of at "
        "most max_background_luminance.",
        citations=(
            Citation(
                NRC,
                "1.3.8-6",
                "Pure blue on a dark background should be avoided for text, thin lines, and high-resolution information.",
                "should",
            ),
        ),
        inputs=("dom_style",),
        check=_pure_blue,
        params=BlueParams,
        false_positives="The guideline does not define pure blue or dark; the thresholds are "
        "parameters. Text over background images is not checked.",
    ),
    Rule(
        id="nuclear.red_green",
        domain=DOMAIN,
        title="No red text on green and no green text on red",
        method="Classifies the hues of text and background and reports red on green and green "
        "on red.",
        citations=(
            Citation(
                NRC,
                "1.3.8-12",
                "Whenever possible, red and green colors should not be used in combination.",
                "should",
            ),
        ),
        inputs=("dom_style",),
        check=_red_green,
        params=ColorParams,
        false_positives="Only text against its own background is checked, not red and green "
        "elements side by side.",
    ),
    Rule(
        id="nuclear.line_length",
        domain=DOMAIN,
        title="At least 50 characters per line of continuous text",
        method="Divides the content width of each prose block of at least min_lines lines by "
        "the average character width of its font.",
        citations=(
            Citation(
                NRC,
                "1.2.1-12",
                "Continuous text should be displayed in wide columns, containing at least 50 characters per line.",
                "should",
            ),
        ),
        inputs=("dom_text", "dom_geometry"),
        check=_line_length,
        params=LineParams,
        false_positives="Prose blocks are p, li, blockquote, dd, and figcaption elements. Lists "
        "and captions of three or more lines are checked as continuous text.",
    ),
)
