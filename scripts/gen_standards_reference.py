"""
Generate the rule and source tables of the domain standards page (docs/standards.md)
from the rule registry. The rest of the page is written by hand.

    python scripts/gen_standards_reference.py          # update the tables
    python scripts/gen_standards_reference.py --check  # exit 1 if the tables are out of date
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uim import standards  # noqa: E402

DOCS_PAGE = ROOT / "docs" / "standards.md"
BLOCKS = {
    "rules": ("<!-- rules:start -->", "<!-- rules:end -->"),
    "details": ("<!-- details:start -->", "<!-- details:end -->"),
    "sources": ("<!-- sources:start -->", "<!-- sources:end -->"),
}
DOMAIN_NAMES = {
    "accessibility": "Accessibility",
    "automotive": "Automotive",
    "aviation": "Aviation",
    "maritime": "Maritime",
    "medical": "Medical",
    "military": "Military",
    "nuclear": "Nuclear",
    "space": "Space",
}


def cell(text: object) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ")


def kind(rule: standards.Rule) -> str:
    flags = [
        f for f, on in (("advisory", rule.advisory), ("needs scope", rule.requires_scope)) if on
    ]
    return ", ".join(flags)


def source_label(source: standards.Source) -> str:
    """Linked short name of a source, with its version unless the name contains it."""
    label = f"[{cell(source.short)}]({source.url})"
    return label if source.version in source.short else f"{label}, {cell(source.version)}"


def rules_table(rules: list[standards.Rule], sources: dict[str, standards.Source]) -> list[str]:
    lines = [
        "| Rule | Requirement | Source and version | Clause | Level | Type |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rules:
        cites = r.citations
        src = "<br>".join(source_label(sources[c.source]) for c in cites)
        lines.append(
            f"| [`{r.id}`](#{r.id.replace('.', '')}) | {cell(r.title)} | {src} "
            f"| {'<br>'.join(cell(c.clause) for c in cites)} "
            f"| {'<br>'.join(cell(c.level) for c in cites)} | {kind(r)} |"
        )
    return lines


def default(value: object) -> str:
    if value is None:
        return "none"
    return f"`{json.dumps(value, ensure_ascii=False)}`"


def rule_details(rule: standards.Rule, sources: dict[str, standards.Source]) -> list[str]:
    lines = [f"#### `{rule.id}`", "", f"{rule.title}. {rule.method}", ""]
    if rule.advisory:
        lines += [
            "Advisory: the rule reports candidates for manual review (status `review`).",
            "",
        ]
    for c in rule.citations:
        src = sources[c.source]
        lines.append(f'- {src.short}, {c.clause} ({c.level}): "{c.quote}"')
    lines += ["", f"Inputs: {', '.join(rule.inputs)}.", ""]
    props = rule.to_dict()["params"]
    if props:
        lines += ["| Parameter | Default | Description |", "| --- | --- | --- |"]
        for name, prop in props.items():
            lines.append(
                f"| `{name}` | {cell(default(prop.get('default')))} "
                f"| {cell(prop.get('description'))} |"
            )
        lines.append("")
    if rule.false_positives:
        lines += [f"Limitations: {rule.false_positives}", ""]
    return lines


def details(rules: list[standards.Rule], sources: dict[str, standards.Source]) -> list[str]:
    lines: list[str] = []
    for domain in standards.domains():
        lines += [f"### {DOMAIN_NAMES.get(domain, domain.title())}", ""]
        for r in (r for r in rules if r.domain == domain):
            lines += rule_details(r, sources)
    return lines[:-1] if lines and lines[-1] == "" else lines


def sources_table(sources: dict[str, standards.Source]) -> list[str]:
    lines = [
        "| Source | Publisher | Version | Date | Terms of the source |",
        "| --- | --- | --- | --- | --- |",
    ]
    for s in sources.values():
        lines.append(
            f"| [{cell(s.title)}]({s.url}) | {cell(s.publisher)} | {cell(s.version)} "
            f"| {s.date} | {cell(s.terms)} |"
        )
    return lines


def render(page: str) -> str:
    rules = standards.list_rules()
    sources = standards.sources()
    content = {
        "rules": rules_table(rules, sources),
        "details": details(rules, sources),
        "sources": sources_table(sources),
    }
    for key, (start, end) in BLOCKS.items():
        i, j = page.index(start), page.index(end)
        page = f"{page[: i + len(start)]}\n{chr(10).join(content[key])}\n{page[j:]}"
    return page


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Only check that the page is current")
    args = parser.parse_args()
    current = DOCS_PAGE.read_text(encoding="utf-8")
    updated = render(current)
    if updated == current:
        return 0
    if args.check:
        print(f"outdated: {DOCS_PAGE.relative_to(ROOT)}")
        return 1
    DOCS_PAGE.write_text(updated, encoding="utf-8", newline="\n")
    print(f"updated: {DOCS_PAGE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
