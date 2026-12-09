"""Benchmark the runtime of UIM metrics on one GUI image.

Each metric runs ``--warmup`` times without timing (imports, lazy model and
table loading) and then ``--repeat`` times with timing. The decoded-image cache
of ``uim.common.image_utils`` is cleared before every timed run, so each timing
includes image decoding. Metrics that need GUI segments or a DOM are skipped
unless they are named in ``--metrics``. Metrics with missing optional
dependencies are reported as skipped.

Examples:
    PYTHONPATH=src python scripts/benchmark_metrics.py
    PYTHONPATH=src python scripts/benchmark_metrics.py --metrics m6,m12,m20 --repeat 3
    PYTHONPATH=src python scripts/benchmark_metrics.py --csv timings.csv
"""

import argparse
import csv
import statistics
import sys
import time
from pathlib import Path

from uim import registry
from uim.common import image_utils
from uim.common.constants import GUIType
from uim.exceptions import MissingDependencyError

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGE = ROOT / "tests" / "data" / "input_values" / "aalto.fi_website.png"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--metrics",
        default=None,
        help="Comma-separated metric ids (for example m1,m4,m20). Default: all metrics "
        "that need neither GUI segments nor a DOM.",
    )
    parser.add_argument("--repeat", type=int, default=5, help="Timed runs per metric (default 5).")
    parser.add_argument(
        "--warmup", type=int, default=1, help="Untimed runs per metric (default 1)."
    )
    parser.add_argument(
        "--image", type=Path, default=DEFAULT_IMAGE, help="GUI image (default: aalto.fi)."
    )
    parser.add_argument(
        "--gui-type", default="desktop", choices=["desktop", "mobile"], help="GUI type."
    )
    parser.add_argument("--csv", type=Path, default=None, help="Write the table to a CSV file.")
    args = parser.parse_args(argv)
    if args.repeat < 1 or args.warmup < 0:
        parser.error("--repeat must be >= 1 and --warmup must be >= 0")
    return args


def select_metrics(selection: str | None) -> list[registry.MetricSpec]:
    if selection:
        return registry.resolve_metrics(selection)
    return [
        spec
        for spec in registry.list_metrics()
        if not spec.segmentation_required and not spec.dom_required
    ]


def clear_image_cache() -> None:
    cache_clear = getattr(getattr(image_utils, "rgb_array", None), "cache_clear", None)
    if cache_clear is not None:
        cache_clear()


def time_metric(
    spec: registry.MetricSpec, gui_image: str, gui_type: GUIType, repeat: int, warmup: int
) -> list[float]:
    for _ in range(warmup):
        spec.execute(gui_image, gui_type=gui_type)
    timings = []
    for _ in range(repeat):
        clear_image_cache()
        start = time.perf_counter()
        spec.execute(gui_image, gui_type=gui_type)
        timings.append(time.perf_counter() - start)
    return timings


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    gui_type = GUIType.parse(args.gui_type)
    gui_image = image_utils.read_image(args.image)
    rows: list[dict[str, str]] = []

    print(f"image: {args.image.name}, gui type: {gui_type.name.lower()}, repeat: {args.repeat}")
    print(f"{'metric':<7} {'median_s':>10} {'min_s':>10} {'max_s':>10}  name")
    for spec in select_metrics(args.metrics):
        try:
            timings = time_metric(spec, gui_image, gui_type, args.repeat, args.warmup)
        except MissingDependencyError as err:
            print(f"{spec.id:<7} {'skipped':>10} {'':>10} {'':>10}  {spec.name} ({err})")
            rows.append({"metric": spec.id, "name": spec.name, "status": "skipped"})
            continue
        median, low, high = statistics.median(timings), min(timings), max(timings)
        print(f"{spec.id:<7} {median:>10.4f} {low:>10.4f} {high:>10.4f}  {spec.name}")
        rows.append(
            {
                "metric": spec.id,
                "name": spec.name,
                "status": "ok",
                "median_s": f"{median:.6f}",
                "min_s": f"{low:.6f}",
                "max_s": f"{high:.6f}",
                "repeat": str(args.repeat),
            }
        )

    if args.csv is not None:
        fields = ["metric", "name", "status", "median_s", "min_s", "max_s", "repeat"]
        with args.csv.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
