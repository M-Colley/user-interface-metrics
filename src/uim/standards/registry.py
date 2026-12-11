"""
Registry of the domain standards rules: built-in rule modules and add-ons.

An add-on registers a module in the entry point group ``uim.standards``, for
example ``rail = "uim_rail.standards"``. The module defines ``RULES``, a
sequence of :class:`~uim.standards.model.Rule`, and optionally ``SOURCES``, a
sequence of :class:`~uim.standards.model.Source`. Every citation must name a
known source. Rule ids have the form ``<domain>.<name>``. A broken add-on or
a duplicate id is skipped with a warning.
"""

import functools
import importlib
import importlib.metadata
import re
import warnings
from collections.abc import Iterable
from types import ModuleType

from uim.exceptions import ValidationError
from uim.standards.model import Rule, Source
from uim.standards.sources import SOURCES

ENTRY_POINT_GROUP = "uim.standards"
BUILTIN_MODULES = (
    "accessibility",
    "automotive",
    "aviation",
    "maritime",
    "medical",
    "military",
    "nuclear",
    "space",
)
_RULE_ID = re.compile(r"^([a-z][a-z0-9_]*)\.[a-z][a-z0-9_]*$")


def _problem(rule: Rule, sources: dict[str, Source], rules: dict[str, Rule]) -> str | None:
    m = _RULE_ID.match(rule.id)
    if not m or m.group(1) != rule.domain:
        return f"the id must have the form '{rule.domain}.<name>' in lowercase"
    if rule.id in rules:
        return "a rule with this id exists"
    if not rule.citations:
        return "the rule cites no source"
    unknown = sorted({c.source for c in rule.citations} - set(sources))
    if unknown:
        return f"unknown sources {unknown}"
    return None


def _add(
    module: ModuleType, sources: dict[str, Source], rules: dict[str, Rule], strict: bool
) -> None:
    for source in getattr(module, "SOURCES", ()):
        if source.id in sources and sources[source.id] != source:
            message = f"Skipped the source '{source.id}' of {module.__name__}: the id exists"
            if strict:
                raise ValueError(message)
            warnings.warn(message, stacklevel=4)
            continue
        sources[source.id] = source
    for rule in module.RULES:
        problem = _problem(rule, sources, rules)
        if problem is None:
            rules[rule.id] = rule
            continue
        message = f"Skipped the rule '{rule.id}' of {module.__name__}: {problem}"
        if strict:
            raise ValueError(message)
        warnings.warn(message, stacklevel=4)


@functools.cache
def _load() -> tuple[dict[str, Rule], dict[str, Source]]:
    sources = {s.id: s for s in SOURCES}
    rules: dict[str, Rule] = {}
    for name in BUILTIN_MODULES:
        _add(importlib.import_module(f"uim.standards.rules.{name}"), sources, rules, strict=True)
    eps = sorted(importlib.metadata.entry_points(group=ENTRY_POINT_GROUP), key=lambda e: e.name)
    for ep in eps:
        try:
            _add(ep.load(), sources, rules, strict=False)
        except Exception as err:  # a broken add-on must not break UIM
            warnings.warn(
                f"Skipped the standards add-on '{ep.name}' ({ep.value}): {err!r}", stacklevel=3
            )
    return rules, sources


def list_rules(
    domain: str | Iterable[str] | None = None, commercial_only: bool = False
) -> list[Rule]:
    """Rules in registry order, optionally of some domains and with commercial use allowed."""
    wanted = {domain} if isinstance(domain, str) else set(domain) if domain is not None else None
    if wanted is not None:
        unknown = sorted(wanted - set(domains()))
        if unknown:
            raise ValidationError(
                f"Unknown domains {unknown}. Known domains: {', '.join(domains())}"
            )
    return [
        r
        for r in _load()[0].values()
        if (wanted is None or r.domain in wanted) and (r.commercial_use or not commercial_only)
    ]


def get_rule(rule_id: str) -> Rule:
    """A rule by id, for example ``"medical.trailing_zero"``."""
    try:
        return _load()[0][rule_id.strip().lower()]
    except KeyError:
        raise ValidationError(
            f"Unknown rule '{rule_id}'. Run 'uim rules' to list the rules."
        ) from None


def domains() -> list[str]:
    """Domains in registry order."""
    return list(dict.fromkeys(r.domain for r in _load()[0].values()))


def sources() -> dict[str, Source]:
    """Sources that the rules cite, by id."""
    return dict(_load()[1])
