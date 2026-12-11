"""
Medication display: NHS CUI Medication Line, ISMP, The Joint Commission, and FDA tall man lettering.

The rules check medication text as rendered. Set ``scope`` to the elements that
show medication information (for example ``.medication-line``) to avoid
matches in unrelated text.
"""

import functools
import json
import re
from collections.abc import Callable
from importlib import resources

from pydantic import Field

from uim.standards.checks import alternation, text_check
from uim.standards.document import Document
from uim.standards.model import Citation, License, Rule, ScopedParams, Viewing, Violation

DOMAIN = "medical"
CUI = "nhs-cui-medication-line"
ISMP_LIST = "ismp-error-prone-list"
ISMP_GUIDE = "ismp-electronic-guidelines"
JC = "jc-prohibited-abbreviations"

UNITS = [
    "mg",
    "mcg",
    "microgram",
    "micrograms",
    "nanogram",
    "nanograms",
    "g",
    "kg",
    "mL",
    "ml",
    "L",
    "unit",
    "units",
    "Units",
    "mmol",
    "mEq",
]
# Abbreviations, symbols, and dose designations that NPG.14.01.01 EP 4 prohibits
JC_TOKENS = ["U", "u", "IU", "Q.D.", "QD", "q.d.", "qd", "Q.O.D.", "QOD", "q.o.d", "qod", "MS"]
JC_TOKENS += ["MSO4", "MgSO4"]
NO_ISMP_TEXT = License(note="Implements the check; bundles no text or rows of the ISMP list.")


class UnitParams(ScopedParams):
    units: list[str] = Field(
        default_factory=lambda: list(UNITS), description="Units of measure (case-sensitive)."
    )


class NumberParams(ScopedParams):
    units: list[str] = Field(
        default_factory=lambda: [*UNITS, "%"], description="Units of measure (case-sensitive)."
    )
    require_unit: bool = Field(True, description="Check only numbers that a unit follows.")


class AbbreviationParams(ScopedParams):
    tokens: list[str] = Field(
        default_factory=lambda: list(JC_TOKENS),
        description="Prohibited tokens (case-sensitive). 'U' and 'u' match only after a number, "
        "'MS' only before a number.",
    )


def _unit_after(params: NumberParams | UnitParams) -> str:
    return rf"(?=\s*(?:{alternation(params.units)})(?![A-Za-z]))"


def _number_pattern(core: str) -> Callable[[NumberParams], re.Pattern[str]]:
    def build(params: NumberParams) -> re.Pattern[str]:
        return re.compile(core + (_unit_after(params) if params.require_unit else ""))

    return build


def _abbreviations(params: AbbreviationParams) -> re.Pattern[str]:
    special = {"U", "u", "MS"}
    plain = [t for t in params.tokens if t not in special]
    parts = []
    if plain:
        parts.append(rf"(?<![\w.])(?P<plain>{alternation(plain)})(?![\w])")
    units = [t for t in params.tokens if t in ("U", "u")]
    if units:
        parts.append(rf"(?<![\w.])\d+(?:[.,]\d+)*\s?(?P<unit>{alternation(units)})(?![\w])")
    if "MS" in params.tokens:
        parts.append(r"(?<![\w.])(?P<ms>MS)(?=\s*\d)")
    return re.compile("|".join(parts) or r"(?!)")


def _token(m: re.Match[str]) -> str:
    return next(v for v in m.groupdict().values() if v)


@functools.cache
def tall_man_forms() -> dict[str, str]:
    """Lowercase established name -> tall man form recommended by the FDA."""
    path = resources.files("uim.standards").joinpath("data/fda_tall_man.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    forms: dict[str, str] = {}
    for row in data["rows"]:
        for name, form in zip(row["established"], row["recommended"], strict=True):
            forms[name.lower()] = form
    return forms


def _tall_man(doc: Document, params: ScopedParams, viewing: Viewing) -> tuple[list[Violation], int]:
    doc.require_section()
    forms = tall_man_forms()
    rx = re.compile(rf"\b(?:{alternation(list(forms))})\b", re.IGNORECASE)
    runs = doc.scoped(doc.runs, params)
    found = []
    for run in runs:
        for m in rx.finditer(run.rendered):
            form = forms[m.group(0).lower()]
            if m.group(0) != form:
                found.append(doc.violation(run, f"FDA tall man form is '{form}'", m.span()))
    return found, len(runs)


RULES = (
    Rule(
        id="medical.trailing_zero",
        domain=DOMAIN,
        title="No trailing zero after a decimal point",
        method="Finds decimal numbers that end in zero (5.0, 0.50) and that a unit follows.",
        citations=(
            Citation(JC, "NPG.14.01.01 EP 4", "Trailing zero (X.0 mg)", "prohibited"),
            Citation(
                CUI, "MEDi-015", "Do not put a trailing zero after a sub-decimal value", "Mandatory"
            ),
            Citation(ISMP_GUIDE, "13a", "Do not use trailing zeros at the end of a dose", "Do not"),
            Citation(
                ISMP_LIST,
                "p. 6",
                "Do not use trailing zeros for doses expressed in whole numbers",
                "Do not",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            _number_pattern(r"(?<![\w.,])\d[\d,]*\.\d*0(?!\d|\.\d)"),
            lambda m: f"trailing zero in '{m.group(0)}'",
        ),
        params=NumberParams,
        false_positives="Laboratory values, lesion sizes, and tube sizes may keep a trailing "
        "zero to show precision (The Joint Commission, Note 1). Set scope to medication text.",
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.leading_zero",
        domain=DOMAIN,
        title="Leading zero before a decimal point",
        method="Finds numbers that start with a decimal point (.5) and that a unit follows.",
        citations=(
            Citation(JC, "NPG.14.01.01 EP 4", "Lack of leading zero (.X mg)", "prohibited"),
            Citation(
                CUI,
                "MEDi-016",
                "Put a leading zero before a decimal point for values of less than one",
                "Mandatory",
            ),
            Citation(
                ISMP_GUIDE,
                "13b",
                "Use leading zeros for doses less than one measurement unit",
                "Use",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            _number_pattern(r"(?<![\w.,])\.\d+(?!\d)"),
            lambda m: f"no leading zero in '{m.group(0)}'",
        ),
        params=NumberParams,
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.error_prone_abbreviation",
        domain=DOMAIN,
        title="No prohibited abbreviations (U, IU, QD, QOD, MS, MSO4, MgSO4)",
        method="Finds the abbreviation tokens that The Joint Commission prohibits. 'U' and 'u' "
        "count only after a number and 'MS' only before a number.",
        citations=(
            Citation(
                JC,
                "NPG.14.01.01 EP 4",
                "follows its list of prohibited abbreviations, acronyms, symbols, and dose designations",
                "prohibited",
            ),
            Citation(ISMP_GUIDE, "13c", "Never use the abbreviation U", "Never"),
        ),
        inputs=("dom_text",),
        check=text_check(_abbreviations, lambda m: f"error-prone abbreviation '{_token(m)}'"),
        params=AbbreviationParams,
        false_positives="IU, QD, and other tokens can have other meanings outside medication "
        "text. Set scope to medication text.",
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.dose_unit_spacing",
        domain=DOMAIN,
        title="Space between dose and unit",
        method="Finds numbers that a unit follows without a space (10mg, 5mL).",
        citations=(
            Citation(
                CUI,
                "MEDi-041",
                "Separate the dose amount from the dose units with a space",
                "Mandatory",
            ),
            Citation(
                ISMP_LIST,
                "p. 7",
                "Place adequate space between the dose and unit of measure",
                "Place",
            ),
            Citation(
                ISMP_GUIDE,
                "6",
                "Always leave a space between the end of the drug name, the dose or strength",
                "Always",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            lambda p: re.compile(
                rf"(?<![\w.,])\d[\d,]*(?:\.\d+)?(?:{alternation(p.units)})(?![A-Za-z])"
            ),
            lambda m: f"no space between dose and unit in '{m.group(0)}'",
        ),
        params=UnitParams,
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.name_dose_spacing",
        domain=DOMAIN,
        title="Space between drug name and dose",
        method="Finds words of three or more letters that a dose with a unit follows without "
        "a space (propranolol20 mg).",
        citations=(
            Citation(
                ISMP_LIST,
                "p. 6",
                "Place adequate space between the drug name, dose, and unit of measure",
                "Place",
            ),
            Citation(
                ISMP_GUIDE,
                "27",
                "require a space between the drug name and strength/dose",
                "require",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            lambda p: re.compile(rf"\b[A-Za-z]{{3,}}\d[\d,]*(?:\.\d+)?{_unit_after(p)}"),
            lambda m: f"no space between drug name and dose in '{m.group(0)}'",
        ),
        params=UnitParams,
        false_positives="Product codes with letters and digits before a unit.",
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.thousands_separator",
        domain=DOMAIN,
        title="Comma in numbers of 1,000 and above",
        method="Finds numbers with four or more digits in a row that a unit follows (5000 units).",
        citations=(
            Citation(
                CUI,
                "MEDi-017",
                "Use a comma to break up numeric values of one thousand and above",
                "Mandatory",
            ),
            Citation(ISMP_LIST, "p. 7", "Use commas for dosing units at or above 1,000", "Use"),
            Citation(
                ISMP_GUIDE,
                "13e",
                "Include properly spaced commas for dose numbers expressed in thousands or millions",
                "Include",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            _number_pattern(r"(?<![\w.,])\d{4,}(?:\.\d+)?(?![\d,])"),
            lambda m: f"no thousands separator in '{m.group(0)}'",
        ),
        params=NumberParams,
        false_positives="ISMP notes that some countries use commas as decimal marks.",
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.unit_period",
        domain=DOMAIN,
        title="No full stop after a unit abbreviation",
        method="Finds unit abbreviations followed by a full stop and then a lowercase letter, "
        "digit, or parenthesis (mg. daily). A full stop that ends a sentence is not reported.",
        citations=(
            Citation(
                CUI,
                "MEDi-024",
                "Do not put a full stop after abbreviations for units (for example mg and mL)",
                "Mandatory",
            ),
            Citation(
                ISMP_GUIDE,
                "13g",
                "Do not include a period after dosage unit abbreviations",
                "Do not",
            ),
        ),
        inputs=("dom_text",),
        check=text_check(
            lambda p: re.compile(rf"(?<![\w.])(?:{alternation(p.units)})\.(?=\s*[a-z0-9(])"),
            lambda m: f"full stop after the unit '{m.group(0)}'",
        ),
        params=UnitParams,
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.brackets",
        domain=DOMAIN,
        title="No brackets in medication lines",
        method="Reports medication lines (elements in scope) that contain ( ) [ ] { }.",
        citations=(
            Citation(
                CUI,
                "MEDi-028",
                "Use alternatives such as a dash or a black dot ( ● ) instead of brackets",
                "Mandatory",
            ),
        ),
        inputs=("dom_text", "dom_structure"),
        check=text_check(
            lambda p: re.compile(r"[()\[\]{}]"),
            lambda m: "brackets in a medication line",
            per_run=True,
        ),
        params=ScopedParams,
        requires_scope=True,
        false_positives="ISMP guideline 21 puts a reference drug name in parentheses after the "
        "intended product, which this NHS rule reports.",
    ),
    Rule(
        id="medical.confusable_symbols",
        domain=DOMAIN,
        title="No symbols that can be misread in medication lines",
        method="Reports medication lines (elements in scope) that contain @ | < > / \\ & or °.",
        citations=(
            Citation(
                CUI,
                "MEDi-026",
                "Do not use symbols that may be confused with numbers or otherwise misinterpreted",
                "Mandatory",
            ),
            Citation(ISMP_GUIDE, "13s", "Do not use > or < signs", "Do not"),
        ),
        inputs=("dom_text", "dom_structure"),
        check=text_check(
            lambda p: re.compile(r"[@|<>/\\&°]"),
            lambda m: "symbol that can be misread",
            per_run=True,
        ),
        params=ScopedParams,
        requires_scope=True,
        license=NO_ISMP_TEXT,
    ),
    Rule(
        id="medical.tall_man",
        domain=DOMAIN,
        title="FDA tall man lettering",
        method="Finds the established names of the FDA tall man list that are not written in "
        "the recommended form (hydroxyzine instead of hydrOXYzine).",
        citations=(
            Citation(
                "fda-tall-man",
                "list of established drug names",
                "FDA will request the manufacturer voluntarily revise their labels and labeling to use TML",
                "voluntary",
            ),
            Citation(
                ISMP_GUIDE,
                "5",
                "Use bolded, UPPeRCASe tall man letters (e.g., vinCRIStine, vinBLAStine)",
                "Use",
            ),
        ),
        inputs=("dom_text",),
        check=_tall_man,
        params=ScopedParams,
        false_positives="The NHS CUI guidance (MEDi-002) displays generic names in lowercase and "
        "does not adopt tall man lettering. Do not enable this rule for NHS CUI conformance.",
        license=License(
            note="Bundles the FDA tall man list, a U.S. government work in the public domain."
        ),
    ),
)
