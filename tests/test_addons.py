"""
Metrics of add-on packages registered in the ``uim.metrics`` entry point group.
"""

import importlib
import importlib.metadata
import json
import sys

import pytest

from uim import environment, reference, registry
from uim.common.constants import GUIType

METRIC_CODE = """
class Metric:
    @staticmethod
    def execute_metric(gui_image, gui_type=0, gui_dom=None):
        return [len(gui_image), gui_dom]
"""


def metadata(metric_id: str, category: str = "Motor Effort") -> dict:
    return {
        "id": metric_id,
        "name": f"Test metric {metric_id}",
        "description": "Test metric of a fake add-on.",
        "category": category,
        "evidence": 1,
        "relevance": 1,
        "speed": 2,
        "segmentation_required": False,
        "dom_required": True,
        "gui_types": ["mobile"],
        "references": [{"citation": "Test", "url": "", "doi": ""}],
        "results": [
            {
                "id": f"{metric_id}_0",
                "index": 0,
                "type": "int",
                "name": "Length",
                "description": "",
            },
            {"id": f"{metric_id}_1", "index": 1, "type": "str", "name": "DOM", "description": ""},
        ],
    }


def clear_caches() -> None:
    for cached in (
        registry.addons,
        registry._registry,
        registry.categories,
        registry._load_class,
        environment.environment,
        reference.addon_table,
    ):
        cached.cache_clear()


@pytest.fixture
def install(tmp_path, monkeypatch):
    """Install fake add-ons: ``install(name, package, {folder: metadata}, categories)``."""
    entry_points: list[importlib.metadata.EntryPoint] = []
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(
        registry, "_entry_points", lambda: sorted(entry_points, key=lambda e: e.name)
    )

    def add(name, package, metrics=None, categories=None):
        parts = package.split(".")
        for depth in range(1, len(parts) + 1):
            folder = tmp_path.joinpath(*parts[:depth])
            folder.mkdir(exist_ok=True)
            (folder / "__init__.py").touch()
        root = tmp_path.joinpath(*parts)
        for folder, meta in (metrics or {}).items():
            (root / folder).mkdir()
            (root / folder / "__init__.py").touch()
            (root / folder / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
            (root / folder / f"{folder}_impl.py").write_text(METRIC_CODE, encoding="utf-8")
        if categories is not None:
            (root / "categories.json").write_text(json.dumps(categories), encoding="utf-8")
        entry_points.append(
            importlib.metadata.EntryPoint(name, package, registry.ENTRY_POINT_GROUP)
        )
        importlib.invalidate_caches()
        clear_caches()

    clear_caches()
    yield add
    for module in [m for m in sys.modules if m.split(".")[0].startswith("fake_")]:
        del sys.modules[module]
    monkeypatch.undo()
    clear_caches()


def test_addon_metrics_follow_builtin_metrics(install):
    folders = ("reach10", "reach2", "effort")
    install("fake", "fake_addon.metrics", {f: metadata(f"fake.{f}") for f in folders})
    ids = [s.id for s in registry.list_metrics()]
    assert ids[-3:] == ["fake.effort", "fake.reach2", "fake.reach10"]
    assert all(s.addon is None and s.number is not None for s in registry.list_metrics()[:-3])
    spec = registry.get_metric(" FAKE.reach2")
    assert (spec.addon, spec.number) == ("fake", None)
    assert [s.id for s in registry.resolve_metrics("fake.effort,m1")] == ["m1", "fake.effort"]
    assert registry.list_metrics(gui_type="mobile")[-1].id == "fake.reach10"


def test_addon_metric_executes(install):
    install("fake", "fake_exec.metrics", {"reach": metadata("fake.reach")})
    spec = registry.get_metric("fake.reach")
    assert spec.execute("abcd", gui_type=GUIType.MOBILE, gui_dom={"elements": []}) == [
        4,
        {"elements": []},
    ]


def test_addon_categories(install):
    install(
        "fake",
        "fake_cats.metrics",
        {"reach": metadata("fake.reach"), "time": metadata("fake.time", category="Motor Time")},
        categories=[{"name": "Motor Effort", "icon": "hand"}, {"name": "Unused"}],
    )
    cats = {c["name"]: c for c in registry.categories()}
    assert cats["Motor Effort"] == {
        "name": "Motor Effort",
        "icon": "hand",
        "metrics": ["fake.reach"],
    }
    assert cats["Motor Time"]["icon"] == "puzzle-piece"
    assert "Unused" not in cats
    assert [c["name"] for c in registry.categories()][-2:] == ["Motor Effort", "Motor Time"]


def test_broken_addons_are_skipped(install):
    install(
        "good",
        "fake_good.metrics",
        {"reach": metadata("good.reach"), "time": metadata("other.time")},
    )
    install("missing", "fake_missing_module_xyz")
    install("Bad-Name", "fake_bad.metrics", {"reach": metadata("Bad-Name.reach")})
    with pytest.warns(UserWarning) as record:
        ids = [s.id for s in registry.list_metrics()]
    messages = " | ".join(str(w.message) for w in record)
    assert "Skipped the add-on 'Bad-Name'" in messages
    assert "Skipped the metric good.time of the add-on 'good'" in messages
    assert "good.reach" in ids
    assert not any(i.startswith(("Bad-Name.", "missing.")) or i == "good.time" for i in ids)


def test_missing_addon_package_is_skipped(install, monkeypatch):
    install("fake", "fake_present.metrics", {"reach": metadata("fake.reach")})
    gone = importlib.metadata.EntryPoint(
        "gone", "fake_not_installed_xyz", registry.ENTRY_POINT_GROUP
    )
    entry_points = registry._entry_points()
    monkeypatch.setattr(registry, "_entry_points", lambda: [*entry_points, gone])
    clear_caches()
    with pytest.warns(UserWarning, match="Skipped the add-on 'gone'"):
        assert registry.get_metric("fake.reach").addon == "fake"


def test_environment_records_addon_versions(monkeypatch):
    addon = registry.Addon("fake", "fake_env.metrics", "uim-fake", "1.2.3", (), ())
    monkeypatch.setattr(registry, "addons", lambda: (addon,))
    environment.environment.cache_clear()
    try:
        assert environment.environment()["packages"]["uim-fake"] == "1.2.3"
    finally:
        environment.environment.cache_clear()


def test_addon_supplies_reference_values(install, tmp_path):
    install("fake", "fake_reference.metrics", {"reach": metadata("fake.reach")})
    dataset = reference.DEFAULT_DATASETS["mobile"]
    folder = tmp_path / "fake_reference" / "metrics" / "reference"
    folder.mkdir()
    (folder / f"{dataset}.csv").write_text("domain,fake.reach_0\na,1\nb,2\nc,\nd,4\n")
    assert reference.percentile_rank("fake.reach_0", 2, dataset) == 50.0
    histogram = reference.histogram("fake.reach_0", dataset=dataset)
    assert (histogram["n"], histogram["dataset"]) == (3, dataset)
    assert reference.percentile_rank("fake.reach_1", 2, dataset) is None  # no column
    assert reference.percentile_rank("fake.reach_0", 2, "alexa500") is None  # no file
    assert reference.percentile_rank("other.reach_0", 2, dataset) is None  # no add-on
    assert reference.percentile_rank("fake.reach_0", 2, "../metrics") is None  # no dataset


def test_broken_reference_values_of_an_addon_are_skipped(install, tmp_path):
    install("fake", "fake_broken.metrics", {"reach": metadata("fake.reach")})
    dataset = reference.DEFAULT_DATASETS["mobile"]
    folder = tmp_path / "fake_broken" / "metrics" / "reference"
    folder.mkdir()
    (folder / f"{dataset}.csv").write_text('domain,fake.reach_0\na,1,2,3\n"b')
    with pytest.warns(UserWarning, match="Skipped the reference values of the add-on 'fake'"):
        assert reference.percentile_rank("fake.reach_0", 2, dataset) is None


def test_addon_commercial_use_needs_license_entry(install):
    licensed = {"spdx": "Apache-2.0", "commercial_use": True}
    install(
        "fake",
        "fake_lic.metrics",
        {
            "open": {**metadata("fake.open"), "license": licensed},
            "silent": metadata("fake.silent"),
        },
    )
    allowed = [s.id for s in registry.list_metrics(commercial_only=True) if s.addon]
    assert allowed == ["fake.open"]
    assert not registry.get_metric("fake.silent").commercial_use
