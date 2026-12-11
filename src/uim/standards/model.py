"""
Data model of the domain standards checks: sources, citations, rules, and results.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

if TYPE_CHECKING:
    from uim.standards.document import Document

# review: an advisory rule found candidates that need a manual decision
Status = Literal["pass", "fail", "review", "not_applicable", "error"]
STATUSES: tuple[Status, ...] = ("pass", "fail", "review", "not_applicable", "error")


class NotApplicable(Exception):
    """A rule cannot run on this input, for example because a scope selector is missing."""


@dataclass(frozen=True)
class License:
    """License of the code and bundled data of a rule (not of the cited standard)."""

    spdx: str = "MIT"
    commercial_use: bool = True
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"spdx": self.spdx, "commercial_use": self.commercial_use}
        if self.note:
            data["note"] = self.note
        return data


@dataclass(frozen=True)
class Source:
    """A published standard, regulation, or guideline that rules cite."""

    id: str
    title: str
    publisher: str
    version: str
    date: str
    url: str
    terms: str
    short: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "short": self.short or self.title,
            "title": self.title,
            "publisher": self.publisher,
            "version": self.version,
            "date": self.date,
            "url": self.url,
            "terms": self.terms,
        }


@dataclass(frozen=True)
class Citation:
    """
    The clause of a source that a rule implements.

    ``quote`` is a short excerpt of the clause and ``level`` is its normative
    wording as printed, for example "shall", "should", or "Mandatory".
    """

    source: str
    clause: str
    quote: str
    level: str

    def to_dict(self) -> dict[str, str]:
        return {
            "source": self.source,
            "clause": self.clause,
            "quote": self.quote,
            "level": self.level,
        }


@dataclass(frozen=True)
class Violation:
    """One element that breaks a rule. ``box`` is (x, y, width, height) in screenshot pixels."""

    locator: str
    box: tuple[float, float, float, float] | None
    text: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        box = None
        if self.box is not None:
            box = dict(
                zip(("x", "y", "width", "height"), (round(v, 1) for v in self.box), strict=True)
            )
        return {"locator": self.locator, "box": box, "text": self.text, "detail": self.detail}


def _selector(value: str | None) -> str | None:
    """Validate a CSS selector with Soup Sieve when the configuration is read."""
    if value is None:
        return None
    try:
        import soupsieve
    except ImportError as err:
        from uim.registry import missing_dependency

        raise missing_dependency(err, "CSS selectors in standards checks") from err
    try:
        soupsieve.compile(value)
    except soupsieve.SelectorSyntaxError as err:
        raise ValueError(
            f"invalid CSS selector {value!r}: {err.args[0] if err.args else err}"
        ) from None
    return value


Selector = Annotated[str | None, AfterValidator(_selector)]


class Params(BaseModel):
    """Parameters of a rule. Subclasses add fields; unknown keys are rejected."""

    model_config = ConfigDict(extra="forbid")


class ScopedParams(Params):
    """Parameters of rules that can be limited to parts of the page."""

    scope: Selector = Field(
        None, description="CSS selector of the elements to check (default: the whole page)."
    )
    exclude: Selector = Field(None, description="CSS selector of elements to skip.")


def param_info(params: type[Params]) -> dict[str, dict[str, Any]]:
    """JSON schema of each parameter, with the default value (also of default factories)."""
    schema = params.model_json_schema().get("properties", {})
    try:
        defaults = params().model_dump(mode="json")
    except ValueError:  # a parameter without a default
        defaults = {}
    return {k: {**v, "default": defaults.get(k, v.get("default"))} for k, v in schema.items()}


@dataclass(frozen=True)
class Viewing:
    """Viewing conditions for rules that convert pixels to visual angle."""

    distance_mm: float = 711.2
    pixel_density_ppi: float = 96.0


Check = Callable[["Document", Any, Viewing], tuple[list[Violation], int]]


@dataclass(frozen=True)
class Rule:
    """
    A check of one requirement of a domain standard.

    ``check`` returns the violations and the number of items it examined, or
    raises :class:`NotApplicable`. ``inputs`` names the parts of the capture it
    reads: ``dom_text``, ``dom_style``, ``dom_geometry``, and ``dom_structure``.
    Advisory rules depend on a judgment that UIM cannot make (for example, the
    purpose of a text field) and report candidates for manual review.
    """

    id: str
    domain: str
    title: str
    method: str
    citations: tuple[Citation, ...]
    inputs: tuple[str, ...]
    check: Check
    params: type[Params] = Params
    advisory: bool = False
    requires_scope: bool = False
    false_positives: str = ""
    license: License = field(default_factory=License)

    @property
    def commercial_use(self) -> bool:
        return self.license.commercial_use

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "domain": self.domain,
            "title": self.title,
            "method": self.method,
            "advisory": self.advisory,
            "requires_scope": self.requires_scope,
            "inputs": list(self.inputs),
            "citations": [c.to_dict() for c in self.citations],
            "params": param_info(self.params),
            "false_positives": self.false_positives,
            "license": self.license.to_dict(),
        }


@dataclass
class RuleResult:
    """Outcome of one rule on one capture."""

    rule: Rule
    status: Status
    violations: list[Violation] = field(default_factory=list)
    checked: int = 0
    message: str = ""
    params: dict[str, Any] = field(default_factory=dict)

    @property
    def violation_count(self) -> int:
        return len(self.violations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule": self.rule.id,
            "domain": self.rule.domain,
            "title": self.rule.title,
            "advisory": self.rule.advisory,
            "status": self.status,
            "checked": self.checked,
            "violation_count": self.violation_count,
            "message": self.message,
            "params": self.params,
            "citations": [{"source": c.source, "clause": c.clause} for c in self.rule.citations],
            "violations": [v.to_dict() for v in self.violations],
        }


@dataclass
class StandardsReport:
    """Results of the selected rules on one capture."""

    results: dict[str, RuleResult]
    viewing: Viewing
    sources: dict[str, Source] = field(default_factory=dict)

    def summary(self) -> dict[str, int]:
        counts = dict.fromkeys(STATUSES, 0)
        for r in self.results.values():
            counts[r.status] += 1
        return {**counts, "violations": sum(r.violation_count for r in self.results.values())}

    @property
    def failed(self) -> bool:
        """True if a rule that is not advisory found violations."""
        return any(r.status == "fail" for r in self.results.values())

    def to_dict(self) -> dict[str, Any]:
        return {
            "viewing": {
                "distance_mm": self.viewing.distance_mm,
                "pixel_density_ppi": self.viewing.pixel_density_ppi,
            },
            "summary": self.summary(),
            "rules": {k: v.to_dict() for k, v in self.results.items()},
            "sources": {k: v.to_dict() for k, v in self.sources.items()},
        }
