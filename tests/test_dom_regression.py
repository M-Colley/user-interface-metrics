"""Regression test: DOM metrics on fixed DOM snapshots (tests/data/dom/SOURCES.md) match golden values."""

import json

import pytest

from tests.common import dom_regression as dr

EXPECTED = json.loads(dr.EXPECTED.read_text(encoding="utf-8")) if dr.EXPECTED.is_file() else {}
SPECS = {s.id: s for s in dr.dom_metrics()}


def test_fixtures_cover_expected_values():
    assert dr.fixture_names(), "no DOM fixtures"
    assert sorted(EXPECTED) == dr.fixture_names(), "run scripts/update_dom_expected.py"
    unknown = {m for values in EXPECTED.values() for m in values} - set(SPECS)
    assert not unknown, f"expected values of unknown metrics: {sorted(unknown)}"


@pytest.mark.parametrize("name", dr.fixture_names())
def test_dom_metrics_match_golden_values(name):
    problems = []
    for spec in SPECS.values():
        actual = dr.run(name, spec)  # raises if a metric fails or returns the wrong count
        want = EXPECTED.get(name, {}).get(spec.id)
        if actual is None or want is None:
            if actual != want:
                problems.append(f"{spec.id}: expected {want}, got {actual}")
            continue
        if len(actual) != len(want):
            problems.append(f"{spec.id}: {len(want)} expected values, got {len(actual)}")
            continue
        for i, (a, w) in enumerate(zip(actual, want, strict=True)):
            if not dr.same(a, w):
                problems.append(f"{spec.id}[{i}] ({spec.results[i]['name']}): {w!r} -> {a!r}")
    assert not problems, "\n".join(problems)
