"""
Human engineering of displays: MIL-STD-1472H (validated by Notice 1, 2026).
"""

import re

from pydantic import Field

from uim.standards.checks import SizeParams, character_height_check, text_check
from uim.standards.model import Citation, Rule, ScopedParams

DOMAIN = "military"
MIL = "mil-std-1472h"
# Two or more single letters that each end with a full stop: U.S.A., e.g., S.P.D.S.
DOTTED_ABBREVIATION = re.compile(r"(?<![\w.])(?:[A-Za-z]\.){2,}(?!\w)")


class MilitarySizeParams(SizeParams):
    min_arcmin: float = Field(
        10.0, gt=0, description="Minimum cap height in minutes of arc (shall: 10; should: 15)."
    )


class GroupingParams(ScopedParams):
    min_digits: int = Field(5, ge=2, description="Length of digit runs that need separators.")


RULES = (
    Rule(
        id="military.character_height",
        domain=DOMAIN,
        title="Character height of at least 10 minutes of arc",
        method="Converts the cap height of each text run to visual angle at the viewing distance "
        "and pixel density, and reports runs below min_arcmin.",
        citations=(
            Citation(
                MIL,
                "5.17.18.2",
                "shall subtend not less than 2.9 milliradians (10 minutes) of visual angle and should subtend not less than 4.5 milliradians (15 minutes)",
                "shall / should",
            ),
        ),
        inputs=("dom_text", "dom_geometry"),
        check=character_height_check,
        params=MilitarySizeParams,
        false_positives="The standard measures from the greatest anticipated viewing distance; "
        "set distance_mm to it. The cap height is measured from the font metrics of the "
        "computed font, or estimated as 0.7 of the font size if the measurement failed.",
    ),
    Rule(
        id="military.abbreviation_punctuation",
        domain=DOMAIN,
        title="No punctuation in abbreviations",
        method="Finds abbreviations written as single letters with full stops (U.S.A., e.g.).",
        citations=(
            Citation(MIL, "5.17.14.2.6", "No punctuation shall be used in abbreviations.", "shall"),
        ),
        inputs=("dom_text",),
        check=text_check(
            lambda p: DOTTED_ABBREVIATION, lambda m: f"abbreviation with full stops '{m.group(0)}'"
        ),
        params=ScopedParams,
        false_positives="Initials of names (J.R.R.). Abbreviations of longer words with one full "
        "stop (Fig., approx.) are not detected.",
    ),
    Rule(
        id="military.numeric_grouping",
        domain=DOMAIN,
        title="Separators in long numbers",
        method="Finds runs of min_digits or more digits without commas, spaces, or slashes.",
        citations=(
            Citation(
                MIL,
                "5.17.18.10.5",
                "long numeric fields shall be punctuated with commas, spaces, or slashes",
                "shall",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            lambda p: re.compile(rf"(?<![\w.,/:-])\d{{{p.min_digits},}}(?!\w)"),
            lambda m: f"{len(m.group(0))} digits without separators",
        ),
        params=GroupingParams,
        advisory=True,
        false_positives="The requirement applies to numbers without natural organization. Postal "
        "codes and other numbers with a fixed format are reported for review.",
    ),
)
