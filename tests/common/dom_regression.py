"""Run all DOM metrics on the fixtures in tests/data/dom/ (used by the test and the update script)."""

import base64
import gzip
import json
import math
from pathlib import Path
from typing import Any

from uim.registry import GUIType, MetricSpec, list_metrics

DATA = Path(__file__).resolve().parents[1] / "data" / "dom"
EXPECTED = DATA / "expected.json"
BLOB = "<base64>"  # placeholder for visualizations (PNG bytes depend on the encoder)


def fixture_names() -> list[str]:
    return sorted(p.name.removesuffix(".json.gz") for p in DATA.glob("*.json.gz"))


def gui_type(name: str) -> GUIType:
    return GUIType.parse(name.rsplit("_", 1)[1])


def load(name: str) -> tuple[dict[str, Any], str]:
    """DOM snapshot and Base64 screenshot of a fixture."""
    with gzip.open(DATA / f"{name}.json.gz", "rt", encoding="utf-8") as f:
        dom = json.load(f)
    return dom, base64.b64encode((DATA / f"{name}.png").read_bytes()).decode()


def dom_metrics() -> list[MetricSpec]:
    return [s for s in list_metrics() if s.dom_required]


def normalize(spec: MetricSpec, values: list[Any]) -> list[Any]:
    """JSON-compatible values; visualizations (type b64) become BLOB."""
    out: list[Any] = []
    for result, value in zip(spec.results, values, strict=True):
        if result["type"] == "b64":
            out.append(None if value is None else BLOB)
        elif value is None or isinstance(value, str):
            out.append(value)
        elif isinstance(value, bool):
            out.append(bool(value))
        elif result["type"] == "int":
            out.append(int(value))
        else:
            out.append(float(value))
    return out


def run(name: str, spec: MetricSpec) -> list[Any] | None:
    """Normalized values of one metric on one fixture (None if the metric skips the GUI type)."""
    gt = gui_type(name)
    if not spec.supports(gt):
        return None
    dom, image = load(name)
    values = spec.execute(image, gui_type=gt, gui_dom=dom)
    if values is None or len(values) != len(spec.results):
        raise AssertionError(f"{spec.id}: {None if values is None else len(values)} values")
    return normalize(spec, values)


def same(a: Any, b: Any) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12) or (a != a and b != b)
    return type(a) is type(b) and a == b
