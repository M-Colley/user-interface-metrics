"""
Tests for reference datasets, percentiles, and the ``reference`` argument.
"""

import json
import shutil
from types import SimpleNamespace

import pytest
from PIL import Image

import uim
from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR
from uim import api, reference, registry
from uim.common.constants import GUIType
from uim.evaluation import evaluate_directory
from uim.exceptions import ValidationError

IMAGE = DATA_TESTS_INPUT_VALUES_DIR / "aalto.fi_website.png"
TRANCO = {
    "dataset": "fake-desktop",
    "viewport": {"width": 1280, "height": 800},
    "tranco": {"tranco_list_id": "ABCDE", "tranco_date": "2026-12-01"},
    "captured": ["2026-12-03T10:00:00Z", "2026-12-05T11:00:00Z"],
    "uim_version": "3.1.0",
    "uim_commits": ["45e8d3430676048ad56e7d3fe886e22cab5687bf", "0123456789abcdef-dirty"],
}


def _make(root, name, provenance=None):
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "results.csv").write_text(
        "filename,m1_0,m4_0,m32_1\na,1,0.1,0.2\nb,2,0.2,0.4\nc,3,0.3,0.6\nd,4,0.4,0.8\n"
    )
    if provenance is not None:
        (folder / "provenance.json").write_text(json.dumps(provenance))


@pytest.fixture()
def root(tmp_path, monkeypatch):
    """Empty reference folder that replaces the packaged one."""
    monkeypatch.setattr(reference, "_root", lambda: tmp_path)
    monkeypatch.setattr(
        reference, "DEFAULT_DATASETS", {"desktop": "fake-desktop", "mobile": "fake-mobile"}
    )
    reference.reference_table.cache_clear()
    yield tmp_path
    reference.reference_table.cache_clear()


def test_missing_dataset_gives_none(root):
    assert reference.available_datasets() == []
    assert reference.reference_table("nope") is None
    assert reference.reference_values("m4_0", "nope") is None
    assert reference.percentile_rank("m4_0", 0.2, "nope") is None
    assert reference.histogram("m4_0", dataset="nope") is None
    assert reference.describe("nope") is None
    assert reference.reference_table("../etc") is None


def test_default_dataset_and_fallback(root):
    assert reference.default_dataset("desktop") is None
    _make(root, "alexa500")
    assert reference.default_dataset("desktop") == "alexa500"
    assert reference.default_dataset("mobile") is None
    _make(root, "fake-mobile")
    assert reference.default_dataset("mobile") == "fake-mobile"
    _make(root, "fake-desktop")
    assert reference.default_dataset("desktop") == "fake-desktop"
    assert reference.available_datasets() == ["alexa500", "fake-desktop", "fake-mobile"]


def test_describe(root):
    _make(root, "alexa500")
    _make(root, "fake-desktop", TRANCO)
    _make(root, "plain")
    assert reference.describe("alexa500") == reference.DATASET_DESCRIPTION
    text = reference.describe("fake-desktop")
    for part in ("4 pages", "1280 x 800 px", "ABCDE", "2026-12-01", "2026-12-03", "2026-12-05"):
        assert part in text
    assert "UIM 3.1.0 (commit 45e8d34, 0123456-dirty)" in text
    assert reference.describe("plain") == "plain: 4 pages."
    assert reference.histogram("m4_0", dataset="fake-desktop")["description"] == text


def test_percentile_for_dom_and_mobile_results(root):
    _make(root, "fake-mobile")
    spec = registry.get_metric("m32")
    assert spec.dom_required
    values = [0.5] * len(spec.results)
    results = {r.id: r for r in api._build_results(spec, values, GUIType.MOBILE, "fake-mobile")}
    assert results["m32_1"].percentile == 50.0
    assert results["m32_1"].judgment is not None  # DOM metrics are always judged
    without = api._build_results(spec, values, GUIType.MOBILE)
    assert all(r.percentile is None for r in without)


def test_text_results_have_no_percentile(root):
    _make(root, "fake-desktop")
    assert reference.percentile_rank("m4_0", "text", "fake-desktop") is None
    spec = next(s for s in registry.list_metrics() if any(r["type"] == "str" for r in s.results))
    values = ["text" if r["type"] == "str" else 1 for r in spec.results]
    results = api._build_results(spec, values, GUIType.DESKTOP, "fake-desktop")
    assert all(r.percentile is None for r in results if r.type == "str")


def test_judgment_of_image_metrics_unchanged(root):
    _make(root, "fake-desktop")
    spec = registry.get_metric("m4")
    desktop = api._build_results(spec, [0.25], GUIType.DESKTOP, "fake-desktop")[0]
    mobile = api._build_results(spec, [0.25], GUIType.MOBILE, "fake-desktop")[0]
    assert desktop.percentile == mobile.percentile == 50.0
    assert desktop.judgment is not None
    assert mobile.judgment is None


def test_evaluate_reference(root):
    _make(root, "fake-desktop")
    _make(root, "other")
    report = uim.evaluate(IMAGE, metrics="m4")
    assert report.reference_dataset == "fake-desktop"
    assert report.metrics["m4"].results[0].percentile is not None
    assert report.to_dict()["reference_dataset"] == "fake-desktop"
    assert report.to_record()["reference_dataset"] == "fake-desktop"
    assert uim.evaluate(IMAGE, metrics="m4", reference="other").reference_dataset == "other"
    phone = Image.new("RGB", (390, 844), "white")
    mobile = uim.evaluate(phone, metrics="m4", gui_type="mobile")
    assert mobile.reference_dataset is None
    assert mobile.to_dict()["reference_dataset"] is None
    assert mobile.metrics["m4"].results[0].percentile is None


def test_unknown_reference_raises(root):
    _make(root, "fake-desktop")
    with pytest.raises(ValidationError, match="fake-desktop"):
        uim.evaluate(IMAGE, metrics="m4", reference="nope")


def test_reference_must_match_gui_type(root):
    _make(root, "fake-desktop", {**TRANCO, "gui_type": "desktop"})
    assert reference.gui_type_of("fake-desktop") == "desktop"
    phone = Image.new("RGB", (390, 844), "white")
    with pytest.raises(ValidationError, match="desktop pages"):
        uim.evaluate(phone, metrics="m4", gui_type="mobile", reference="fake-desktop")


def test_evaluate_directory_passes_dom_and_reference(tmp_path, monkeypatch):
    shots = tmp_path / "shots"
    shots.mkdir()
    for stem in ("a", "b"):
        shutil.copy(IMAGE, shots / f"{stem}.png")
    (shots / "a_dom.json").write_text('{"nodes": 1}')
    calls = {}

    def fake_evaluate(path, **kwargs):
        calls[path.name] = kwargs
        return SimpleNamespace(
            uim_version="x",
            duration=0.0,
            segmentation_time=None,
            to_record=lambda: {"m1_0": 1},
        )

    monkeypatch.setattr(uim, "evaluate", fake_evaluate)
    evaluate_directory(shots, tmp_path / "out", metrics=["m1"])
    assert calls["a.png"]["dom"] == {"nodes": 1}
    assert calls["b.png"]["dom"] is None
    assert calls["a.png"]["reference"] is None
