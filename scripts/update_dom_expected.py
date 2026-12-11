"""
Recompute tests/data/dom/expected.json, the golden values of tests/test_dom_regression.py.

Run it after a deliberate change of a DOM metric, then review the diff of
expected.json.

Usage:
    uv run python scripts/update_dom_expected.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from tests.common import dom_regression as dr  # noqa: E402


def main() -> None:
    specs = dr.dom_metrics()
    expected = {}
    for name in dr.fixture_names():
        values = {s.id: dr.run(name, s) for s in specs}
        expected[name] = {k: v for k, v in values.items() if v is not None}
        print(name, len(expected[name]), "metrics", flush=True)
    dr.EXPECTED.write_text(json.dumps(expected, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(f"{len(expected)} fixtures written to {dr.EXPECTED}")


if __name__ == "__main__":
    main()
