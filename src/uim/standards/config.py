"""
Configuration of the domain standards checks: which rules run, with which parameters.

No rule runs unless the configuration selects it. ``domains`` selects all rules
of a domain. An entry in ``rules`` selects one rule and sets its parameters;
``enabled = false`` deselects a rule of a selected domain. Example TOML file::

    [standards]
    domains = ["medical", "accessibility"]

    [standards.viewing]
    distance_mm = 600
    pixel_density_ppi = 110

    [standards.rules."medical.brackets"]
    params = { scope = ".medication-line" }

    [standards.rules."medical.tall_man"]
    enabled = false
"""

import json
import pathlib
import tomllib
from typing import Any, Self

import pydantic
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from uim.exceptions import ValidationError
from uim.standards import registry
from uim.standards.model import Params, Rule, Viewing


class RuleConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    params: dict[str, Any] = Field(default_factory=dict)


class ViewingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    distance_mm: float = Field(
        Viewing.distance_mm, gt=0, description="Distance between the eyes and the display in mm."
    )
    pixel_density_ppi: float = Field(
        Viewing.pixel_density_ppi,
        gt=0,
        description="Screenshot pixels per inch on the display that the users look at.",
    )


class StandardsConfig(BaseModel):
    """Selection and parameters of the standards rules. Nothing is selected by default."""

    model_config = ConfigDict(extra="forbid")

    domains: list[str] = Field(default_factory=list, description="Domains whose rules run.")
    rules: dict[str, RuleConfig] = Field(
        default_factory=dict, description="Rules to run or skip, with their parameters."
    )
    viewing: ViewingConfig = Field(default_factory=ViewingConfig)
    include_advisory: bool = Field(
        True, description="Run the advisory rules of the selected domains."
    )
    commercial_only: bool = Field(
        False, description="Run only rules whose license allows commercial use."
    )

    @field_validator("rules", mode="before")
    @classmethod
    def _shorthand(cls, value: Any) -> Any:
        # "medical.tall_man" = false is short for { enabled = false }
        if isinstance(value, dict):
            return {
                str(k).strip().lower(): {"enabled": v} if isinstance(v, bool) else v
                for k, v in value.items()
            }
        return value

    @model_validator(mode="after")
    def _known(self) -> Self:
        registry.list_rules(self.domains or None)
        self.plan()
        return self

    def plan(self) -> list[tuple[Rule, Params]]:
        """The selected rules in registry order, with their validated parameters."""
        for rule_id in self.rules:
            registry.get_rule(rule_id)
        chosen = []
        for rule in registry.list_rules(commercial_only=self.commercial_only):
            entry = self.rules.get(rule.id)
            if entry is not None:
                selected = entry.enabled
            else:
                selected = rule.domain in self.domains and (
                    self.include_advisory or not rule.advisory
                )
            if not selected:
                continue
            try:
                params = rule.params.model_validate(entry.params if entry else {})
            except pydantic.ValidationError as err:
                raise ValidationError(
                    f"Invalid parameters of the rule '{rule.id}': {format_errors(err)}"
                ) from None
            chosen.append((rule, params))
        if self.commercial_only:
            restricted = [
                k
                for k, v in self.rules.items()
                if v.enabled and not registry.get_rule(k).commercial_use
            ]
            if restricted:
                raise ValidationError(
                    f"Rules {restricted} do not allow commercial use (commercial_only is set)"
                )
        return chosen

    @property
    def enabled(self) -> bool:
        """True if at least one rule is selected."""
        return bool(self.plan())

    def viewing_conditions(self) -> Viewing:
        return Viewing(self.viewing.distance_mm, self.viewing.pixel_density_ppi)

    def merged(
        self,
        *,
        domains: list[str] | None = None,
        rules: list[str] | None = None,
        params: dict[str, dict[str, Any]] | None = None,
        viewing: Viewing | dict[str, float] | None = None,
        include_advisory: bool | None = None,
        commercial_only: bool | None = None,
    ) -> "StandardsConfig":
        """
        A copy with more domains and rules selected and parameters set.

        Rules in ``rules`` and rules with ``params`` are selected unless the
        configuration disables them explicitly.
        """
        data = self.model_dump()
        data["domains"] = list(dict.fromkeys([*data["domains"], *(domains or [])]))
        for rule_id in rules or []:
            data["rules"].setdefault(registry.get_rule(rule_id).id, {})["enabled"] = True
        for rule_id, values in (params or {}).items():
            entry = data["rules"].setdefault(registry.get_rule(rule_id).id, {})
            entry["params"] = {**entry.get("params", {}), **values}
        if isinstance(viewing, Viewing):
            viewing = {
                "distance_mm": viewing.distance_mm,
                "pixel_density_ppi": viewing.pixel_density_ppi,
            }
        data["viewing"].update({k: v for k, v in (viewing or {}).items() if v is not None})
        if include_advisory is not None:
            data["include_advisory"] = include_advisory
        if commercial_only is not None:
            data["commercial_only"] = commercial_only
        return parse_config(data)


def format_errors(err: pydantic.ValidationError) -> str:
    """Pydantic errors on one line: 'location: message; ...'."""
    parts = []
    for e in err.errors():
        msg = str(e["msg"]).removeprefix("Value error, ")
        loc = ".".join(str(x) for x in e["loc"])
        parts.append(f"{loc}: {msg}" if loc else msg)
    return "; ".join(parts)


def parse_config(data: "StandardsConfig | dict[str, Any] | None") -> StandardsConfig:
    """Validate a configuration mapping; a top-level ``standards`` table is unwrapped."""
    if isinstance(data, StandardsConfig):
        return data
    data = dict(data or {})
    if isinstance(data.get("standards"), dict) and len(data) == 1:
        data = data["standards"]
    try:
        return StandardsConfig.model_validate(data)
    except pydantic.ValidationError as err:
        raise ValidationError(f"Invalid standards configuration: {format_errors(err)}") from None


def load_config(path: str | pathlib.Path) -> StandardsConfig:
    """
    Read a configuration from a TOML or JSON file.

    The settings may sit at the top level or in a ``standards`` table, and in
    ``pyproject.toml`` in the table ``[tool.uim.standards]``.
    """
    path = pathlib.Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as err:
        raise ValidationError(f"Cannot read the standards configuration {path}: {err}") from None
    try:
        data = json.loads(text) if path.suffix.lower() == ".json" else tomllib.loads(text)
    except (json.JSONDecodeError, tomllib.TOMLDecodeError) as err:
        raise ValidationError(f"Cannot parse the standards configuration {path}: {err}") from None
    if path.name == "pyproject.toml":
        data = data.get("tool", {}).get("uim", {}).get("standards", {})
    elif isinstance(data.get("standards"), dict):
        data = data["standards"]
    return parse_config(data)
