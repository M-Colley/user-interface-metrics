"""
Batch evaluation of screenshot folders.

Writes ``results.csv`` (one row per screenshot, one column per numeric result
and per-metric runtime) and ``quantiles.csv`` (25th, 50th, and 75th
percentiles), and optionally one histogram per result. Re-running the same
command resumes: screenshots that already have a complete row are skipped.
A DOM snapshot ``<name>_dom.json`` next to ``<name>.png``, as written by
``uim capture --dom``, enables the DOM metrics for that screenshot.

Derived from the AIM evaluator by Markku Laine (Aalto University). Changes:
screenshots are matched by file name when resuming (AIM 2 skipped the first
N files of an unsorted listing), NumPy results are kept (AIM 2 dropped
values whose type was not exactly ``float`` or ``int``), metric errors are
recorded per screenshot, and screenshots can be evaluated in parallel.
"""

import datetime as dt
import json
import logging
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import pandas as pd

from uim.common.constants import EVALUATOR_EXCLUDE_FILENAME, GUIType
from uim.environment import environment

log = logging.getLogger(__name__)

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
# DOM snapshot next to a screenshot, as written by "uim capture --dom"
DOM_SUFFIX = "_dom.json"
FIRST_COLUMNS = ["filename", "evaluation_date", "uim_version", "total_evaluation_time"]


def list_screenshots(input_dir: Path) -> list[Path]:
    """Screenshots in a folder, sorted by name, without those listed in exclude.txt."""
    exclude_file = input_dir / EVALUATOR_EXCLUDE_FILENAME
    excluded = set()
    if exclude_file.is_file():
        excluded = {line.strip() for line in exclude_file.read_text().splitlines() if line.strip()}
    return sorted(
        p
        for p in input_dir.iterdir()
        if p.suffix.lower() in IMAGE_SUFFIXES and p.name not in excluded
    )


def _evaluate_file(
    path: Path,
    metrics: list[str] | None,
    gui_type: str,
    normalize: bool,
    commercial_only: bool,
    reference: str | None = None,
) -> dict[str, Any]:
    import uim

    dom_file = path.with_name(path.stem + DOM_SUFFIX)  # written by uim capture --dom
    dom = json.loads(dom_file.read_text(encoding="utf-8")) if dom_file.is_file() else None
    report = uim.evaluate(
        path,
        metrics=metrics,
        gui_type=gui_type,
        normalize=normalize,
        dom=dom,
        commercial_only=commercial_only,
        reference=reference,
    )
    row = {
        "filename": path.name,
        "evaluation_date": dt.date.today().isoformat(),
        "uim_version": report.uim_version,
        "total_evaluation_time": round(report.duration, 4),
    }
    if report.segmentation_time is not None:
        row["segmentation_time"] = report.segmentation_time
    row.update(report.to_record())
    return row


def _order_columns(df: pd.DataFrame) -> pd.DataFrame:
    def key(col: str) -> tuple[int, int, str]:
        if col in FIRST_COLUMNS:
            return (0, FIRST_COLUMNS.index(col), col)
        head, _, tail = col.partition("_")
        number = int(head[1:]) if head[:1] == "m" and head[1:].isdigit() else 10_000
        return (1, number, tail)

    return df[sorted(df.columns, key=key)]


def save_tables(rows: list[dict[str, Any]], output_dir: Path) -> pd.DataFrame:
    """Write results.csv, quantiles.csv, and environment.json; return the results table."""
    df = _order_columns(pd.DataFrame(rows)).sort_values("filename")
    df.to_csv(output_dir / "results.csv", index=False)
    (output_dir / "environment.json").write_text(
        json.dumps(environment(), indent=2) + "\n", encoding="utf-8"
    )
    numeric = df.select_dtypes("number")
    if not numeric.empty:
        numeric.quantile([0.25, 0.5, 0.75]).round(4).to_csv(
            output_dir / "quantiles.csv", index=True, index_label="quantile"
        )
    return df


def plot_histograms(df: pd.DataFrame, output_dir: Path, bins: int = 30) -> list[Path]:
    """One histogram per numeric result column (runtime columns excluded)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from uim import registry

    names = {r["id"]: r["name"] for s in registry.list_metrics() for r in s.results}
    written = []
    for col in df.select_dtypes("number").columns:
        if col not in names:
            continue
        values = df[col].dropna()
        if values.empty:
            continue
        fig, ax = plt.subplots(figsize=(7, 5), dpi=100)
        ax.hist(values, bins=bins, color="#5B4B8A")
        ax.set_xlabel(f"{names[col]} ({col})")
        ax.set_ylabel("Frequency")
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        path = output_dir / f"{col}_histogram.png"
        fig.savefig(path)
        plt.close(fig)
        written.append(path)
    return written


def evaluate_directory(
    input_dir: Path | str,
    output_dir: Path | str,
    metrics: Iterable[str] | None = None,
    gui_type: GUIType | str = "desktop",
    normalize: bool = True,
    jobs: int = 1,
    plot: bool = False,
    progress: Callable[[int, int, str], None] | None = None,
    commercial_only: bool = False,
    reference: str | None = None,
) -> pd.DataFrame:
    """
    Evaluate all screenshots in a folder.

    Args:
        input_dir: Folder with PNG/JPEG/WebP screenshots
        output_dir: Folder for results.csv, quantiles.csv, and histograms
        metrics: Metric ids (default: all metrics applicable to images)
        gui_type: "desktop" or "mobile"
        normalize: Scale and crop to the canonical viewport (as in the web application)
        jobs: Number of worker processes
        plot: Write one histogram per result
        progress: Called with (done, total, filename) after each screenshot
        commercial_only: Select only metrics whose licenses allow commercial use
        reference: Reference dataset for percentiles (recorded as ``reference_dataset``)

    A ``<stem>_dom.json`` next to ``<stem>.png`` (from ``uim capture --dom``) is passed as DOM.
    """
    input_dir, output_dir = Path(input_dir), Path(output_dir)
    metric_list = list(metrics) if metrics is not None else None
    if commercial_only:
        from uim import registry

        registry.resolve_metrics(metric_list, commercial_only=True)  # fail before any work
    if reference is not None:
        from uim.api import resolve_reference

        resolve_reference(reference, GUIType.parse(gui_type))  # fail before any work
    output_dir.mkdir(parents=True, exist_ok=True)
    gt = GUIType.parse(gui_type).name.lower()

    rows: list[dict[str, Any]] = []
    results_csv = output_dir / "results.csv"
    if results_csv.is_file():
        previous = pd.read_csv(results_csv)
        error_cols = [c for c in previous.columns if c.endswith("_error")]
        complete = previous[previous[error_cols].isna().all(axis=1)] if error_cols else previous
        rows = complete.to_dict(orient="records")
    done = {row["filename"] for row in rows}
    todo = [p for p in list_screenshots(input_dir) if p.name not in done]
    total = len(done) + len(todo)
    log.info("%d screenshots to evaluate, %d already done", len(todo), len(done))

    def record(row: dict[str, Any]) -> None:
        rows.append(row)
        save_tables(rows, output_dir)  # checkpoint after every screenshot
        if progress is not None:
            progress(len(rows), total, row["filename"])

    if jobs <= 1:
        for path in todo:
            try:
                record(_evaluate_file(path, metric_list, gt, normalize, commercial_only, reference))
            except Exception as err:
                log.error("Failed to evaluate %s: %s", path.name, err)
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            futures = {
                pool.submit(
                    _evaluate_file, p, metric_list, gt, normalize, commercial_only, reference
                ): p
                for p in todo
            }
            for future in as_completed(futures):
                try:
                    record(future.result())
                except Exception as err:
                    log.error("Failed to evaluate %s: %s", futures[future].name, err)

    df = save_tables(rows, output_dir) if rows else pd.DataFrame()
    if plot and not df.empty:
        plot_histograms(df, output_dir)
    return df
