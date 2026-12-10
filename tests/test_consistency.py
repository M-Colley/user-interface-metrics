"""
Tests for the cross-screen consistency checks (uim.consistency).
"""

import json

import pytest
from typer.testing import CliRunner

from tests.metrics.dom_fixtures import item
from uim.cli import app
from uim.consistency import compare, normalize_url

NAV, HEADER, MAIN = 0, 1, 2


def landmarks(nav_x=0.0, main_x=100.0):
    return [
        item(nav_x, 60, 1280 - nav_x, 40, role="navigation", label="Main"),
        item(0, 0, 1280, 60, role="banner", label=""),
        item(main_x, 100, 800, 600, role="main", label=""),
    ]


def link(href, name, landmark=NAV, icon=None, icon_only=False):
    return item(
        0,
        0,
        80,
        20,
        href=href,
        name=name,
        text="" if icon_only else name,
        landmark=landmark,
        icon=icon,
        icon_only=icon_only,
    )


def page(links=(), buttons=(), labels=(), lms=None, boxes=(), icons=(), fields=(), lang="en"):
    return {
        "lang": lang,
        "targets": list(links),
        "buttons": [item(0, 0, 80, h, css_height=h, text=t, font_size=14) for t, h in buttons],
        "fields": list(fields),
        "boxes": list(boxes),
        "landmarks": lms if lms is not None else landmarks(),
        "labels": [item(0, 0, 80, 20, text=t, group=1) for t in labels],
        "icons": list(icons),
    }


def check(report, check_id):
    return next(c for c in report.checks if c.id == check_id)


def test_normalize_url():
    assert normalize_url("https://Example.org/docs/#intro") == "https://example.org/docs"
    assert normalize_url("https://example.org") == "https://example.org/"
    assert normalize_url("mailto:info@example.org") is None
    assert normalize_url(None) is None


def test_needs_two_v2_pages():
    with pytest.raises(ValueError, match="two pages"):
        compare([page()])
    with pytest.raises(ValueError, match="capture the page again"):
        compare([page(), {"targets": []}])


def test_consistent_pages():
    a = page(
        links=[link("https://x.org/a", "Docs"), link("https://x.org/b", "Pricing")],
        buttons=[("Sign in", 32), ("Buy", 40)],
        boxes=[item(120, 200, 600, 40, kind="text")],
    )
    report = compare([a, json.loads(json.dumps(a))], ["home", "docs"])
    values = {c.id: (c.value, c.judgment) for c in report.checks}
    assert values == {
        "button_heights": (2, "good"),
        "button_near_duplicates": (0, "good"),
        "field_heights": (None, None),
        "field_near_duplicates": (None, None),
        "button_labels": (0, "good"),
        "landmark_positions": (0, "good"),
        "grid_left_edges": (1.0, None),
        "grid_widths": (1.0, None),
        "navigation_order": (0, "good"),
        "identification": (0, "good"),
        "abbreviations": (0, "good"),
    }
    assert [p["name"] for p in report.to_dict()["pages"]] == ["home", "docs"]
    assert report.environment["python"]


def test_inconsistent_pages():
    a = page(
        links=[
            link("https://x.org/a", "Docs"),
            link("https://x.org/b", "Pricing"),
            link("https://x.org/c", "Contact", landmark=HEADER),
        ],
        buttons=[("Sign in", 32), ("Buy", 40), ("More", 48)],
        labels=["Info"],
        boxes=[item(120, 200, 600, 40, kind="text")],
    )
    b = page(
        links=[
            link("https://x.org/b", "Pricing"),
            link("https://x.org/a", "Docs"),
            link("https://x.org/c#form", "Contact us", landmark=HEADER),
        ],
        buttons=[("Sign in", 36), ("Cancel", 24)],
        labels=["Information"],
        lms=landmarks(nav_x=8.0),
        boxes=[item(140, 200, 560, 40, kind="text")],
    )
    report = compare([a, b], ["home", "docs"])
    assert check(report, "button_heights").value == 5  # 24, 32, 36, 40, 48
    assert check(report, "button_heights").judgment == "bad"
    assert check(report, "button_near_duplicates").value == 2
    assert check(report, "button_near_duplicates").details == (
        "32 and 36 px (+12 %); 36 and 40 px (+11 %)"
    )
    assert check(report, "button_labels").value == 1  # Sign in: 32 and 36 px
    assert check(report, "landmark_positions").value == 1
    assert "navigation 'main'" in check(report, "landmark_positions").details
    assert check(report, "grid_left_edges").value == 2.0
    assert check(report, "navigation_order").value == 1
    assert check(report, "identification").value == 1
    assert "Contact" in check(report, "identification").details
    assert check(report, "abbreviations").value == 1


def test_button_height_bands():
    pages = [page(buttons=[("A", 24), ("B", 32)]), page(buttons=[("C", 40), ("D", 48)])]
    heights = check(compare(pages), "button_heights")
    assert (heights.value, heights.judgment) == (4, "normal")
    assert heights.details.startswith("24 px: 1; 32 px: 1 (+33 %); 40 px: 1 (+25 %)")


def test_icon_identification():
    icons = [item(0, 0, 16, 16, key="svg:1")]
    a = page(links=[link(None, "Search", landmark=HEADER, icon=0, icon_only=True)], icons=icons)
    b = page(links=[link(None, "Find", landmark=HEADER, icon=0, icon_only=True)], icons=icons)
    found = check(compare([a, b]), "identification")
    assert found.value == 1 and "icon svg:1" in found.details


def test_non_english_pages_skip_abbreviations():
    a, b = page(labels=["Info"], lang="de"), page(labels=["Information"], lang="de")
    assert check(compare([a, b]), "abbreviations").value is None


def test_cli_with_snapshot_files(tmp_path):
    a = page(buttons=[("OK", 32)])
    b = page(buttons=[("OK", 40)])
    files = []
    for name, dom in (("a_dom", a), ("b_dom", b)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(dom), encoding="utf-8")
        files.append(str(path))
    out = tmp_path / "report.json"
    result = CliRunner().invoke(app, ["consistency", *files, "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert "Button labels with different sizes: 1" in result.output
    report = json.loads(out.read_text(encoding="utf-8"))
    assert [p["name"] for p in report["pages"]] == ["a", "b"]


def test_unlabeled_landmarks_need_equal_counts():
    def nav(x, y):
        return item(x, y, 100, 40, role="navigation", label="")

    # Inside main (100 to 900, 100 to 700): article navigation boxes, 2 and 1 per page
    a = page(lms=[*landmarks(), nav(120, 300), nav(400, 300), nav(0, 750)])
    b = page(lms=[*landmarks(), nav(600, 300), nav(50, 750)])
    result = check(compare([a, b]), "landmark_positions")
    assert result.value == 1  # only the navigation outside main is matched, and it moved
    assert "navigation 1: left 0 to 50 px" in result.details
    assert "navigation in main (2, 1 per page)" in result.details
