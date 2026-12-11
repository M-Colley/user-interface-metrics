"""
Optional checks of domain-specific UI standards (medical, automotive, aviation,
military, nuclear, space, maritime, and accessibility).

Every rule cites the clause of a published standard that it implements. No
rule runs unless a configuration selects it. See ``docs/standards.md``.
"""

from uim.standards.config import StandardsConfig, load_config, parse_config
from uim.standards.model import (
    Citation,
    License,
    NotApplicable,
    Params,
    Rule,
    RuleResult,
    ScopedParams,
    Source,
    StandardsReport,
    Viewing,
    Violation,
)
from uim.standards.registry import domains, get_rule, list_rules, sources
from uim.standards.runner import check, resolve_config

__all__ = [
    "Citation",
    "License",
    "NotApplicable",
    "Params",
    "Rule",
    "RuleResult",
    "ScopedParams",
    "Source",
    "StandardsConfig",
    "StandardsReport",
    "Viewing",
    "Violation",
    "check",
    "domains",
    "get_rule",
    "list_rules",
    "load_config",
    "parse_config",
    "resolve_config",
    "sources",
]
