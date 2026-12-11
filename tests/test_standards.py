"""
Domain standards checks: one violating and one conforming fixture per rule, plus the
registry, configuration, runner, API, and command line.
"""

import dataclasses
import json
import re
from collections.abc import Callable

import pytest
from typer.testing import CliRunner

import uim
from uim import standards as std
from uim.cli import app
from uim.exceptions import ValidationError
from uim.standards import registry
from uim.standards.checks import size_px_for, visual_angle_arcmin
from uim.standards.document import EXCERPT_CHARS, Document, excerpt

pytest.importorskip("soupsieve")
pytest.importorskip("bs4")

BLACK, WHITE = [0, 0, 0, 1], [255, 255, 255]


class Page:
    """Builder of DOM snapshots with a ``standards`` section."""

    def __init__(self) -> None:
        self.elements = [
            {"tag": "html", "attrs": {}, "parent": -1, "nth": 1},
            {"tag": "body", "attrs": {}, "parent": 0, "nth": 1},
        ]
        self.runs: list[dict] = []
        self.blocks: list[dict] = []
        self.media: list[dict] = []
        self.inputs: list[dict] = []

    def el(self, tag: str = "p", parent: int = 1, **attrs: str) -> int:
        nth = 1 + sum(e["parent"] == parent and e["tag"] == tag for e in self.elements)
        names = {k.rstrip("_").replace("_", "-"): v for k, v in attrs.items()}
        self.elements.append({"tag": tag, "attrs": names, "parent": parent, "nth": nth})
        return len(self.elements) - 1

    def text(self, text: str, tag: str = "p", parent: int = 1, attrs=None, **style) -> "Page":
        el = self.el(tag, parent, **(attrs or {}))
        run = {
            "el": el,
            "text": text,
            "x": 8,
            "y": 8 + 20 * len(self.runs),
            "width": 8 * len(text),
            "height": 18,
            "font_size": 16,
            "cap_height": 11.5,
            "font_style": "normal",
            "text_transform": "none",
            "color": BLACK,
            "background": WHITE,
            "background_image": False,
            "moving": None,
        }
        self.runs.append({**run, **style})
        return self

    def block(self, width: float, lines: int, char_width: float = 7.5) -> "Page":
        el = self.el("p")
        self.blocks.append(
            {"el": el, "text": "Lorem ipsum", "chars": 400, "lines": lines, "width": width}
            | {"char_width": char_width, "x": 0, "y": 0, "height": 18 * lines}
        )
        return self

    def medium(self, tag: str = "img", size: float = 100, **data) -> "Page":
        el = self.el(tag, **data.pop("attrs", {}))
        self.media.append(
            {"el": el, "tag": tag, "role": None, "alt": None, "name": "", "hidden": False}
            | {"x": 0, "y": 0, "width": size, "height": size}
            | data
        )
        return self

    def field(self, type: str = "text", disabled: bool = False) -> "Page":
        el = self.el("textarea" if type == "textarea" else "input")
        self.inputs.append({"el": el, "type": type, "disabled": disabled, "x": 0, "y": 0})
        return self

    def dom(self, title: str = "Orders", lang: str | None = "en") -> dict:
        return {
            "snapshot_version": 2,
            "title": title,
            "lang": lang,
            "standards": {
                "version": 1,
                "elements": self.elements,
                "runs": self.runs,
                "blocks": self.blocks,
                "media": self.media,
                "inputs": self.inputs,
            },
        }


def texts(*lines: str, **style) -> Callable[[Page], Page]:
    def build(page: Page) -> Page:
        for line in lines:
            page.text(line, **style)
        return page

    return build


def scoped(inside: str, outside: str = "") -> Callable[[Page], Page]:
    def build(page: Page) -> Page:
        med = page.el("div", class_="med")
        page.text(inside, parent=med)
        if outside:
            page.text(outside)
        return page

    return build


RED, AMBER, YELLOW, GREEN, CYAN = (
    [220, 0, 0, 1],
    [255, 160, 0, 1],
    [255, 230, 0, 1],
    [0, 160, 0, 1],
    [0, 200, 220, 1],
)


def alerts(**colors: list) -> Callable[[Page], Page]:
    """One text run per alert class, for example warning=RED."""

    def build(page: Page) -> Page:
        for cls, color in colors.items():
            page.text(
                cls.upper(), tag="span", attrs={"class_": cls}, color=color, background=[0, 0, 0]
            )
        return page

    return build


# rule id -> (params, violating page, conforming page). Every rule needs an entry.
CASES: dict[str, tuple[dict, Callable[[Page], Page], Callable[[Page], Page]]] = {
    "accessibility.image_alt": (
        {},
        lambda p: p.medium("img"),
        lambda p: p.medium("img", alt="Logo", name="Logo").medium("img", alt=""),
    ),
    "accessibility.page_title": ({}, lambda p: p, lambda p: p),
    "accessibility.page_lang": ({}, lambda p: p, lambda p: p),
    "automotive.video": (
        {},
        lambda p: p.medium("video", size=320),
        lambda p: p.medium("iframe", size=320, attrs={"src": "https://maps.example.org/embed"}),
    ),
    "automotive.scrolling_text": (
        {},
        texts("Breaking news", moving="ticker"),
        texts("Breaking news"),
    ),
    "automotive.images": (
        {},
        lambda p: p.medium("img", size=200),
        lambda p: p.medium("img", size=48),
    ),
    "automotive.text_entry": (
        {},
        lambda p: p.field("text"),
        lambda p: p.field("text", disabled=True).field("tel"),
    ),
    "aviation.alert_colors": (
        {"warning": ".warning", "caution": ".caution", "advisory": ".advisory"},
        alerts(warning=AMBER, caution=AMBER, advisory=GREEN),
        alerts(warning=RED, caution=AMBER, advisory=CYAN),
    ),
    "aviation.alert_color_reserved": (
        {"warning": ".warning"},
        alerts(warning=RED, other=RED),
        alerts(warning=RED, other=CYAN),
    ),
    "maritime.italic": ({}, texts("Heading 270", font_style="italic"), texts("Heading 270")),
    "maritime.alert_colors": (
        {"alarm": ".alarm", "warning": ".warning"},
        alerts(alarm=YELLOW, warning=YELLOW),
        alerts(alarm=RED, warning=YELLOW),
    ),
    "maritime.night_polarity": (
        {"night": True},
        texts("SOG 12.5 kn"),
        texts("SOG 12.5 kn", color=[200, 200, 200, 1], background=[10, 10, 10]),
    ),
    "medical.trailing_zero": (
        {},
        texts("Give 5.0 mg", "Give 0.50 mg"),
        texts("Give 5 mg", "Give 0.5 mg", "Give 1.05 mg", "Tube size 7.0"),
    ),
    "medical.leading_zero": ({}, texts("Give .5 mg"), texts("Give 0.5 mg", "Version 2.5")),
    "medical.error_prone_abbreviation": (
        {},
        texts("Insulin 10 U", "Digoxin 0.125 mg QD", "MS 10 mg", "MgSO4 2 g"),
        texts("Insulin 10 units", "Digoxin 0.125 mg daily", "USA", "MS Word", "IUD"),
    ),
    "medical.dose_unit_spacing": ({}, texts("Give 10mg", "Give 5mL"), texts("Give 10 mg", "50%")),
    "medical.name_dose_spacing": ({}, texts("propranolol20 mg"), texts("propranolol 20 mg")),
    "medical.thousands_separator": (
        {},
        texts("Heparin 5000 units"),
        texts("Heparin 5,000 units", "Room 1234"),
    ),
    "medical.unit_period": ({}, texts("Give 10 mg. daily"), texts("Give 10 mg. Then rest.")),
    "medical.brackets": (
        {"scope": ".med"},
        scoped("Heparin (subcutaneous) 5,000 units"),
        scoped("Heparin ● subcutaneous ● 5,000 units", outside="Notes (optional)"),
    ),
    "medical.confusable_symbols": (
        {"scope": ".med"},
        scoped("Paracetamol 1/2 tablet"),
        scoped("Paracetamol half tablet", outside="Dose < 4 g"),
    ),
    "medical.tall_man": (
        {},
        texts("hydroxyzine 25 mg"),
        texts("hydrOXYzine 25 mg", "HYDROmorphone 2 mg", "aspirin 75 mg"),
    ),
    "military.character_height": (
        {},
        texts("Range", cap_height=6),
        texts("Range", cap_height=11.5),
    ),
    "military.abbreviation_punctuation": ({}, texts("U.S.A. supply"), texts("USA supply", "e.g")),
    "military.numeric_grouping": ({}, texts("Serial 1234567"), texts("Serial 1,234,567", "1234")),
    "nuclear.character_height": (
        {},
        texts("Pump A", cap_height=11.5),
        texts("Pump A", cap_height=13),
    ),
    "nuclear.mixed_case": (
        {},
        texts("Open the valve before starting the pump", text_transform="uppercase"),
        texts("PUMP A RUNNING", "Open the valve before starting the pump"),
    ),
    "nuclear.abbreviation_punctuation": ({}, texts("S.P.D.S. status"), texts("SPDS status")),
    "nuclear.pure_blue": (
        {},
        texts("Flow", color=[0, 0, 255, 1], background=[0, 0, 0]),
        lambda p: p.text("Flow", color=[0, 0, 255, 1]).text(
            "Flow", color=[100, 149, 237, 1], background=[0, 0, 0]
        ),
    ),
    "nuclear.red_green": (
        {},
        texts("TRIP", color=[230, 0, 0, 1], background=[0, 170, 0]),
        texts("TRIP", color=[230, 0, 0, 1]),
    ),
    "nuclear.line_length": (
        {},
        lambda p: p.block(width=150, lines=8),
        lambda p: p.block(width=600, lines=4).block(width=150, lines=2),
    ),
    "space.character_height": ({}, texts("Cabin", cap_height=11), texts("Cabin", cap_height=12)),
    "space.contrast": ({}, texts("Cabin", color=[150, 150, 150, 1]), texts("Cabin")),
    "space.mixed_case": (
        {},
        texts("ALL CAPS TEXT HERE"),
        texts("NASA JSC", "Mixed case text here"),
    ),
    "space.leading_zero": ({}, texts("Gain .25"), texts("Gain 0.25", "Version 1.25")),
    "space.alert_colors": (
        {"warning": ".warning", "caution": ".caution", "advisory": ".advisory"},
        alerts(warning=RED, caution=AMBER, advisory=CYAN),
        alerts(warning=RED, caution=YELLOW, advisory=[40, 90, 255, 1]),
    ),
}


def run(rule_id: str, params: dict, build: Callable[[Page], Page], **dom_args) -> std.RuleResult:
    dom = build(Page()).dom(**dom_args)
    report = std.check(dom, rules=[rule_id], params={rule_id: params} if params else None)
    return report.results[rule_id]


def test_every_rule_has_fixtures():
    assert set(CASES) == {r.id for r in std.list_rules()}


@pytest.mark.parametrize("rule_id", sorted(CASES))
def test_violating_fixture(rule_id):
    params, bad, _ = CASES[rule_id]
    extra = {"title": " "} if rule_id.endswith("page_title") else {}
    extra |= {"lang": None} if rule_id.endswith("page_lang") else {}
    result = run(rule_id, params, bad, **extra)
    expected = "review" if result.rule.advisory else "fail"
    assert result.status == expected, (result.message, [v.detail for v in result.violations])
    assert result.violation_count >= 1 and result.checked >= 1
    for v in result.violations:
        assert v.locator and v.detail
        data = v.to_dict()
        assert set(data) == {"locator", "box", "text", "detail"}


@pytest.mark.parametrize("rule_id", sorted(CASES))
def test_conforming_fixture(rule_id):
    params, _, good = CASES[rule_id]
    result = run(rule_id, params, good)
    assert result.status == "pass", (result.message, [v.to_dict() for v in result.violations])
    assert result.checked >= 1


def test_violation_counts_and_details():
    params, bad, _ = CASES["medical.error_prone_abbreviation"]
    result = run("medical.error_prone_abbreviation", params, bad)
    assert [v.detail for v in result.violations] == [
        "error-prone abbreviation 'U'",
        "error-prone abbreviation 'QD'",
        "error-prone abbreviation 'MS'",
        "error-prone abbreviation 'MgSO4'",
    ]
    tall = run("medical.tall_man", {}, CASES["medical.tall_man"][1])
    assert tall.violations[0].detail == "FDA tall man form is 'hydrOXYzine'"
    assert tall.violations[0].text == "hydroxyzine 25 mg"
    assert tall.violations[0].box == (8.0, 8.0, 136.0, 18.0)


# -- Registry ----------------------------------------------------------------

# Sources whose terms do not allow reproduction beyond short quotations
COPYRIGHTED = {
    "nhs-cui-medication-line",
    "wcag-22",
    "w3c-act-rules",
    "ismp-error-prone-list",
    "ismp-electronic-guidelines",
    "jc-prohibited-abbreviations",
    "aam-dft",
    "imo-msc-191-79",
    "en-301-549",
}


def test_registry_rules_cite_known_sources():
    rules = std.list_rules()
    sources = std.sources()
    assert len(rules) == 36
    assert len({r.id for r in rules}) == len(rules)
    assert std.domains() == [
        "accessibility",
        "automotive",
        "aviation",
        "maritime",
        "medical",
        "military",
        "nuclear",
        "space",
    ]
    cited = {c.source for r in rules for c in r.citations}
    assert cited == set(sources), "every source is cited and every citation has a source"
    for r in rules:
        assert r.id.startswith(r.domain + ".")
        assert r.method and r.title and r.inputs
        for c in r.citations:
            assert c.clause and c.quote and c.level
            if c.source in COPYRIGHTED:
                assert len(re.findall(r"\S*\w\S*", c.quote)) <= 15, (r.id, c.quote)
        assert r.license.spdx == "MIT" and r.commercial_use
        assert r.to_dict()["citations"]
    for s in sources.values():
        assert s.url.startswith("https://") and s.version and s.date and s.terms


def test_registry_lookup_and_filters():
    assert std.get_rule(" Medical.Trailing_Zero ").id == "medical.trailing_zero"
    with pytest.raises(ValidationError, match="Unknown rule"):
        std.get_rule("medical.nope")
    with pytest.raises(ValidationError, match="Unknown domains"):
        std.list_rules("rail")
    assert {r.domain for r in std.list_rules(["space", "nuclear"])} == {"space", "nuclear"}
    assert len(std.list_rules(commercial_only=True)) == 36


def test_tall_man_data_matches_fda_list():
    from uim.standards.rules.medical import tall_man_forms

    forms = tall_man_forms()
    assert len(forms) == 43
    assert forms["hydroxyzine"] == "hydrOXYzine" and forms["ropinirole"] == "rOPINIRole"
    assert all(k == v.lower() for k, v in forms.items())


# -- Visual angle ------------------------------------------------------------


def test_visual_angle():
    # 1 CSS pixel at 28 in subtends about 1 arcmin (the CSS reference pixel)
    assert visual_angle_arcmin(1, 711.2, 96) == pytest.approx(1.279, abs=0.001)
    assert size_px_for(visual_angle_arcmin(12, 500, 110), 500, 110) == pytest.approx(12)
    angle = visual_angle_arcmin(12.5, 711.2, 96)
    assert 15.9 < angle < 16.1


# -- Document ----------------------------------------------------------------


def test_document_locator_scope_and_excerpt():
    page = Page()
    main = page.el("main", id="orders")
    page.text("Give 5.0 mg", parent=main)
    page.text("Give 5.0 mg", parent=page.el("div", class_="ad"))
    doc = Document(page.dom())
    assert doc.locator(doc.runs[0].element) == "main#orders > p:nth-of-type(1)"
    assert doc.locator(doc.runs[1].element) == "html > body > div:nth-of-type(1) > p:nth-of-type(1)"
    assert doc.scoped(doc.runs, std.ScopedParams(exclude=".ad")) == [doc.runs[0]]
    assert doc.scoped(doc.runs, std.ScopedParams(scope="#orders p")) == [doc.runs[0]]
    long = "x" * 300 + "5.0 mg" + "y" * 300
    shown = excerpt(long, 300, 306)
    assert "5.0 mg" in shown and len(shown) <= EXCERPT_CHARS + 2


def test_document_rejects_other_versions_and_reports_capture_errors():
    with pytest.raises(ValidationError, match="version"):
        Document({"standards": {"version": 99}})
    result = std.check({"standards": {"version": 1, "error": "boom"}}, rules=["space.contrast"])
    assert result.results["space.contrast"].status == "not_applicable"
    assert "boom" in result.results["space.contrast"].message


# -- Configuration -----------------------------------------------------------


def test_nothing_runs_by_default():
    assert not std.StandardsConfig().enabled
    assert std.check(Page().text("Give 5.0 mg").dom()).results == {}


def test_config_files(tmp_path):
    toml = tmp_path / "standards.toml"
    toml.write_text(
        """
[standards]
domains = ["medical"]
include_advisory = false

[standards.viewing]
distance_mm = 600

[standards.rules."medical.brackets"]
params = { scope = ".med" }

[standards.rules]
"medical.tall_man" = false
"space.contrast" = { params = { min_ratio = 4.5 } }
""",
        encoding="utf-8",
    )
    cfg = std.load_config(toml)
    plan = {rule.id: params for rule, params in cfg.plan()}
    assert "medical.tall_man" not in plan and "medical.trailing_zero" in plan
    assert plan["medical.brackets"].scope == ".med"
    assert plan["space.contrast"].min_ratio == 4.5
    assert cfg.viewing_conditions().distance_mm == 600
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[tool.uim.standards]\ndomains = ["space"]\n', encoding="utf-8")
    assert {r.domain for r, _ in std.load_config(pyproject).plan()} == {"space"}
    js = tmp_path / "standards.json"
    js.write_text(json.dumps({"rules": {"nuclear.red_green": {}}}), encoding="utf-8")
    assert [r.id for r, _ in std.load_config(js).plan()] == ["nuclear.red_green"]


def test_advisory_rules_can_be_left_out():
    ids = {r.id for r, _ in std.parse_config({"domains": ["automotive"]}).plan()}
    assert ids == {r.id for r in std.list_rules("automotive")}
    cfg = std.parse_config({"domains": ["automotive"], "include_advisory": False})
    assert {r.id for r, _ in cfg.plan()} == {"automotive.video", "automotive.scrolling_text"}
    explicit = cfg.merged(rules=["automotive.images"])
    assert "automotive.images" in {r.id for r, _ in explicit.plan()}


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"domains": ["rail"]}, "Unknown domains"),
        ({"rules": {"medical.nope": True}}, "Unknown rule"),
        ({"rules": {"space.contrast": {"params": {"min_ratio": 50}}}}, "space.contrast"),
        ({"rules": {"space.contrast": {"params": {"colour": 1}}}}, "colour"),
        ({"rules": {"medical.brackets": {"params": {"scope": "p[["}}}}, "invalid CSS selector"),
        ({"viewing": {"distance_mm": -1}}, "distance_mm"),
        ({"domain": ["space"]}, "domain"),
    ],
)
def test_invalid_configuration(data, message):
    with pytest.raises(ValidationError, match=message):
        std.parse_config(data)


def test_keyword_arguments_add_to_the_configuration():
    dom = Page().text("Give 5.0 mg", cap_height=6).dom()
    report = std.check(
        dom,
        {"domains": ["military"]},
        rules=["medical.trailing_zero"],
        params={"military.character_height": {"min_arcmin": 5}},
        viewing={"distance_mm": 400, "pixel_density_ppi": 96},
    )
    assert set(report.results) == {
        "medical.trailing_zero",
        "military.character_height",
        "military.abbreviation_punctuation",
        "military.numeric_grouping",
    }
    assert report.results["military.character_height"].status == "pass"
    assert report.results["military.character_height"].params == {"min_arcmin": 5}
    assert report.viewing.distance_mm == 400


# -- Runner and report -------------------------------------------------------


def test_rules_without_inputs_are_not_applicable():
    report = std.check(None, domains=["medical", "accessibility"])
    statuses = {k: v.status for k, v in report.results.items()}
    assert set(statuses.values()) == {"not_applicable"}
    assert "scope" in report.results["medical.brackets"].message
    without_section = std.check({"title": "x", "lang": "en"}, rules=["space.contrast"])
    assert "uim capture --dom --standards" in without_section.results["space.contrast"].message


def test_a_failing_rule_is_reported_as_error(monkeypatch):
    rule = std.get_rule("space.contrast")

    def broken(*args):
        raise RuntimeError("bug")

    rules, _ = registry._load()
    monkeypatch.setitem(rules, rule.id, dataclasses.replace(rule, check=broken))
    report = std.check(Page().text("x").dom(), rules=["space.contrast"])
    assert report.results["space.contrast"].status == "error"
    assert "bug" in report.results["space.contrast"].message


def test_report_dict():
    page = Page().text("Give 5.0 mg").text("ok", font_style="italic")
    report = std.check(page.dom(), rules=["medical.trailing_zero", "maritime.italic"])
    data = report.to_dict()
    assert data["summary"] == {
        "pass": 0,
        "fail": 2,
        "review": 0,
        "not_applicable": 0,
        "error": 0,
        "violations": 2,
    }
    assert set(data["sources"]) == {
        "jc-prohibited-abbreviations",
        "nhs-cui-medication-line",
        "ismp-electronic-guidelines",
        "ismp-error-prone-list",
        "imo-msc-191-79",
    }
    item = data["rules"]["medical.trailing_zero"]
    assert item["violation_count"] == 1 and item["checked"] == 2
    assert item["violations"][0]["box"] == {"x": 8.0, "y": 8.0, "width": 88.0, "height": 18.0}
    assert report.failed
    json.dumps(data)


# -- API ---------------------------------------------------------------------


def test_evaluate_runs_standards_only_when_configured(tmp_path):
    from PIL import Image

    shot = tmp_path / "shot.png"
    Image.new("RGB", (1280, 800), "white").save(shot)
    dom = Page().text("Give 5.0 mg").dom()
    plain = uim.evaluate(shot, metrics="m1", dom=dom)
    assert plain.standards is None and "standards" not in plain.to_dict()
    checked = uim.evaluate(shot, metrics="m1", dom=dom, standards={"domains": ["medical"]})
    assert checked.standards is not None
    assert checked.to_dict()["standards"]["rules"]["medical.trailing_zero"]["status"] == "fail"
    assert checked.metrics["m1"].values == plain.metrics["m1"].values


# -- Command line ------------------------------------------------------------

cli = CliRunner()


def test_cli_rules():
    listing = cli.invoke(app, ["rules", "--domain", "medical"])
    assert listing.exit_code == 0, listing.output
    assert "medical.brackets" in listing.output and "needs scope" in listing.output
    data = json.loads(cli.invoke(app, ["rules", "--json"]).output)
    assert len(data["rules"]) == 36 and "fda-tall-man" in data["sources"]
    assert cli.invoke(app, ["rules", "--domain", "rail"]).exit_code == 1


def test_cli_check(tmp_path):
    dom = tmp_path / "page_dom.json"
    page = Page()
    page.text("Heparin (sc) 5000 units", parent=page.el("div", class_="med"))
    dom.write_text(json.dumps(page.dom()), encoding="utf-8")
    nothing = cli.invoke(app, ["check", str(dom)])
    assert nothing.exit_code == 1 and "No rules selected" in nothing.output
    result = cli.invoke(
        app,
        [
            "check",
            str(dom),
            "-d",
            "medical",
            "-p",
            "medical.brackets:scope=.med",
            "-o",
            str(tmp_path / "r.json"),
        ],
    )
    assert result.exit_code == 0, result.output
    assert (
        "medical.brackets" in result.output
        and "brackets in a medication line: ( )" in result.output
    )
    report = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert report["rules"]["medical.brackets"]["params"] == {"scope": ".med"}
    strict = cli.invoke(app, ["check", str(dom), "-r", "medical.thousands_separator", "--strict"])
    assert strict.exit_code == 2
    advisory = cli.invoke(app, ["check", str(dom), "-r", "military.numeric_grouping", "--strict"])
    assert advisory.exit_code == 0
    number = cli.invoke(
        app, ["check", str(dom), "-p", "space.contrast:min_ratio=21", "--json", "--strict"]
    )
    assert json.loads(number.output)["rules"]["space.contrast"]["params"] == {"min_ratio": 21}
    bad = cli.invoke(app, ["check", str(dom), "-p", "space.contrast"])
    assert bad.exit_code != 0
