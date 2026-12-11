"""
Run the selected standards rules on a DOM snapshot.
"""

import json
import pathlib
from typing import Any

from uim.exceptions import MissingDependencyError, ValidationError
from uim.standards import registry
from uim.standards.config import StandardsConfig, load_config, parse_config
from uim.standards.document import Document
from uim.standards.model import NotApplicable, Params, Rule, RuleResult, StandardsReport, Viewing

ConfigSource = StandardsConfig | dict[str, Any] | str | pathlib.Path | None


def resolve_config(config: ConfigSource = None, **overrides: Any) -> StandardsConfig:
    """A configuration from an object, a mapping, or a TOML or JSON file, with overrides."""
    if isinstance(config, str | pathlib.Path):
        base = load_config(config)
    else:
        base = parse_config(config)
    if any(v is not None for v in overrides.values()):
        base = base.merged(**overrides)
    return base


def run_rule(rule: Rule, params: Params, doc: Document, viewing: Viewing) -> RuleResult:
    """Run one rule. Unexpected exceptions become the status ``error``."""
    values = params.model_dump(exclude_defaults=True)
    if rule.requires_scope and not getattr(params, "scope", None):
        return RuleResult(
            rule,
            "not_applicable",
            message="set the parameter 'scope' to a CSS selector of the elements this rule covers",
            params=values,
        )
    try:
        violations, checked = rule.check(doc, params, viewing)
    except NotApplicable as err:
        return RuleResult(rule, "not_applicable", message=str(err), params=values)
    except (MissingDependencyError, ValidationError):
        raise
    except Exception as err:  # one broken rule must not stop the others
        return RuleResult(rule, "error", message=repr(err), params=values)
    if violations:
        status = "review" if rule.advisory else "fail"
    elif checked:
        status = "pass"
    else:
        return RuleResult(rule, "not_applicable", message="no elements to check", params=values)
    return RuleResult(rule, status, violations, checked, params=values)


def check(
    dom: dict[str, Any] | str | pathlib.Path | None,
    config: ConfigSource = None,
    *,
    domains: list[str] | None = None,
    rules: list[str] | None = None,
    params: dict[str, dict[str, Any]] | None = None,
    viewing: Viewing | dict[str, float] | None = None,
    include_advisory: bool | None = None,
    commercial_only: bool | None = None,
) -> StandardsReport:
    """
    Check a DOM snapshot against domain standards rules.

    Nothing runs unless ``config``, ``domains``, ``rules``, or ``params`` select
    rules. The keyword arguments add to the configuration.

    Args:
        dom: DOM snapshot (mapping or JSON file) captured with the ``standards``
            section (``uim capture --dom --standards``). Without it, most rules
            report ``not_applicable``.
        config: :class:`StandardsConfig`, mapping, or TOML or JSON file
        domains: Domains whose rules run, for example ``["medical"]``
        rules: Rule ids to run, for example ``["space.contrast"]``
        params: Parameters by rule id, for example
            ``{"medical.brackets": {"scope": ".medication-line"}}``
        viewing: Viewing distance (mm) and pixel density (ppi) for visual angles
        include_advisory: Run the advisory rules of the selected domains
        commercial_only: Run only rules whose license allows commercial use

    Returns:
        :class:`StandardsReport` with one :class:`RuleResult` per selected rule
    """
    cfg = resolve_config(
        config,
        domains=domains,
        rules=rules,
        params=params,
        viewing=viewing,
        include_advisory=include_advisory,
        commercial_only=commercial_only,
    )
    if isinstance(dom, str | pathlib.Path):
        path = pathlib.Path(dom)
        try:
            dom = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as err:
            raise ValidationError(f"Cannot read the DOM snapshot {path}: {err}") from None
    if dom is not None and not isinstance(dom, dict):
        raise ValidationError("The DOM snapshot must be a JSON object")
    doc = Document(dom)
    viewing_conditions = cfg.viewing_conditions()
    results = {rule.id: run_rule(rule, p, doc, viewing_conditions) for rule, p in cfg.plan()}
    cited = {c.source for r in results.values() for c in r.rule.citations}
    known = registry.sources()
    return StandardsReport(results, viewing_conditions, {k: known[k] for k in known if k in cited})
