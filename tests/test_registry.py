"""
Consistency checks for metric metadata and the registry.
"""

import json

import pytest

from uim import registry

CATEGORIES = {c["name"] for c in registry.categories()}
# Built-in metrics; installed add-ons have their own tests
SPECS = [s for s in registry.list_metrics() if s.addon is None]


def test_metrics_are_discovered():
    ids = [s.id for s in SPECS]
    assert ids == sorted(ids, key=lambda i: int(i[1:]))
    assert {"m1", "m4", "m21"} <= set(ids)


@pytest.mark.parametrize("spec", SPECS, ids=[s.id for s in SPECS])
def test_metadata_schema(spec):
    meta = spec.metadata
    assert meta["id"] == spec.id
    assert meta["name"] and meta["description"]
    assert meta["category"] in CATEGORIES
    for key in ("evidence", "relevance"):
        assert 0 <= meta[key] <= 5
    assert meta["speed"] in (0, 1, 2)
    assert isinstance(meta["segmentation_required"], bool)
    assert isinstance(meta["dom_required"], bool)
    assert set(meta["gui_types"]) <= {"desktop", "mobile"} and meta["gui_types"]
    assert meta["references"], "every metric cites at least one reference"
    for ref in meta["references"]:
        assert ref["citation"]
    for index, result in enumerate(meta["results"]):
        assert result["id"] == f"{spec.id}_{index}"
        assert result["index"] == index
        assert result["type"] in ("int", "float", "str", "b64")
        for score in result.get("scores", []):
            assert len(score["range"]) == 2
            assert score["judgment"] in ("good", "normal", "bad")


def test_resolve_metrics():
    assert [s.id for s in registry.resolve_metrics("m4, m1,m4")] == ["m1", "m4"]
    assert len(registry.resolve_metrics("all")) == len(registry.list_metrics())
    with pytest.raises(KeyError):
        registry.resolve_metrics(["m999"])


def test_categories_cover_all_metrics():
    listed = {m for c in registry.categories() for m in c["metrics"]}
    assert listed == {s.id for s in registry.list_metrics()}


def test_metadata_is_json_serialisable():
    json.dumps({s.id: s.metadata for s in SPECS})
