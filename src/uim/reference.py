"""
Reference distributions.

A reference dataset is a folder ``uim/data/reference/<name>/`` with
``results.csv`` (one row per page), ``quantiles.csv``, and ``provenance.json``.
Datasets that ship with UIM:

- ``tranco-2026-12-desktop`` and ``tranco-2026-12-mobile``: pages sampled from
  the Tranco list and captured with UIM. They are the defaults for desktop and
  mobile GUIs (:data:`DEFAULT_DATASETS`).
- ``alexa500``: the AIM 2 evaluation of the ALEXA_500 dataset (427 desktop
  screenshots captured at 1280 x 800 pixels in 2023). It is the fallback for
  desktop GUIs when the Tranco dataset is missing.

An add-on package can supply the values of its own metrics for these datasets
in ``reference/<name>.csv`` inside its registered package, with one row per
page and one column per result ID.

The lookup functions return ``None`` for a dataset that does not exist or a
result that the dataset does not contain. They never raise for either case.
"""

import functools
import importlib.resources
import json
import numbers
import warnings
from importlib.resources.abc import Traversable
from io import StringIO
from typing import TYPE_CHECKING, Any

import numpy as np

from uim import registry

if TYPE_CHECKING:
    import pandas as pd

DATASET = "alexa500"
DATASET_DESCRIPTION = (
    "ALEXA_500: 427 desktop screenshots (1280 x 800 px) of top websites, evaluated with AIM 2 "
    "on 2023-06-10 (https://github.com/aalto-ui/aim)."
)
DEFAULT_DATASETS = {
    "desktop": "tranco-2026-12-desktop",
    "mobile": "tranco-2026-12-mobile",
}


def _root() -> Traversable:
    return importlib.resources.files("uim.data").joinpath("reference")


def available_datasets() -> list[str]:
    """Names of the reference datasets (folders with a ``results.csv``), sorted."""
    root = _root()
    if not root.is_dir():
        return []
    return sorted(
        d.name for d in root.iterdir() if d.is_dir() and d.joinpath("results.csv").is_file()
    )


def default_dataset(gui_type: str) -> str | None:
    """
    Default reference dataset of a GUI type (``"desktop"`` or ``"mobile"``).

    Falls back to ``alexa500`` for desktop and to ``None`` for mobile when the
    default dataset is not available.
    """
    gui_type = str(getattr(gui_type, "name", gui_type)).lower()
    available = available_datasets()
    preferred = DEFAULT_DATASETS.get(gui_type)
    if preferred in available:
        return preferred
    return DATASET if gui_type == "desktop" and DATASET in available else None


def _dataset_dir(dataset: str) -> Traversable | None:
    """Folder of an available dataset. Other names (also paths) give ``None``."""
    if dataset not in available_datasets():
        return None
    return _root().joinpath(dataset)


def _provenance(dataset: str) -> dict[str, Any]:
    folder = _dataset_dir(dataset)
    path = folder.joinpath("provenance.json") if folder is not None else None
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _viewport(value: Any) -> str | None:
    if isinstance(value, dict) and {"width", "height"} <= value.keys():
        return f"{value['width']} x {value['height']} px"
    if isinstance(value, list | tuple) and len(value) == 2:
        return f"{value[0]} x {value[1]} px"
    return value if isinstance(value, str) and value else None


def gui_type_of(dataset: str) -> str | None:
    """GUI type of the pages in a dataset (``"desktop"`` or ``"mobile"``), or None."""
    if dataset == DATASET:
        return "desktop"
    value = _provenance(dataset).get("gui_type")
    return value if value in ("desktop", "mobile") else None


def describe(dataset: str) -> str | None:
    """One-sentence description of a dataset, or ``None`` if it does not exist."""
    table = reference_table(dataset)
    if table is None:
        return None
    if dataset == DATASET:
        return DATASET_DESCRIPTION
    prov = _provenance(dataset)
    parts = [f"{len(table)} pages"]
    if viewport := _viewport(prov.get("viewport")):
        parts.append(f"viewport {viewport}")
    tranco = prov.get("tranco")
    if isinstance(tranco, dict) and tranco.get("tranco_list_id"):
        date = f" of {tranco['tranco_date']}" if tranco.get("tranco_date") else ""
        parts.append(f"Tranco list {tranco['tranco_list_id']}{date}")
    captured = prov.get("captured")
    if isinstance(captured, list) and len(captured) == 2 and all(captured):
        first, last = (str(t)[:10] for t in captured)
        parts.append(f"captured {first}" if first == last else f"captured {first} to {last}")
    if prov.get("uim_version"):
        version = f"evaluated with UIM {prov['uim_version']}"
        commits = prov.get("uim_commits")
        if isinstance(commits, list) and commits:
            short = (c[:7] + ("-dirty" if c.endswith("-dirty") else "") for c in map(str, commits))
            version += f" (commit {', '.join(short)})"
        parts.append(version)
    return f"{dataset}: {', '.join(parts)}."


@functools.cache
def reference_table(dataset: str = DATASET) -> "pd.DataFrame | None":
    """Per-page results of a reference dataset (one row per page), or None."""
    import pandas as pd  # imported lazily: pandas adds about 1 s to "import uim"

    folder = _dataset_dir(dataset)
    if folder is None:
        return None
    return pd.read_csv(StringIO(folder.joinpath("results.csv").read_text(encoding="utf-8")))


@functools.cache
def addon_table(addon: str, dataset: str) -> "pd.DataFrame | None":
    """Per-page results of the metrics of an add-on for an available dataset, or None."""
    import pandas as pd

    package = next((a.package for a in registry.addons() if a.name == addon), None)
    if package is None or dataset not in available_datasets():
        return None
    path = importlib.resources.files(package) / "reference" / f"{dataset}.csv"
    if not path.is_file():
        return None
    try:
        return pd.read_csv(StringIO(path.read_text(encoding="utf-8")))
    except ValueError as err:  # includes the parser errors of pandas
        warnings.warn(
            f"Skipped the reference values of the add-on '{addon}' for {dataset}: {err!r}",
            stacklevel=2,
        )
        return None


def reference_values(result_id: str, dataset: str = DATASET) -> np.ndarray | None:
    """
    Finite reference values of one result (for example ``"m4_0"``), or None.

    Results of add-on metrics (for example ``"biomech.reach_0"``) use the table
    of the add-on.
    """
    addon, dot, _ = result_id.partition(".")
    table = addon_table(addon, dataset) if dot else reference_table(dataset)
    if table is None or result_id not in table.columns:
        return None
    import pandas as pd

    values = pd.to_numeric(table[result_id], errors="coerce").to_numpy(dtype=float)
    values = values[np.isfinite(values)]
    return values if values.size else None


def percentile_rank(
    result_id: str, value: float | int | None, dataset: str = DATASET
) -> float | None:
    """
    Percentage of reference screenshots with a value at or below ``value``.

    Uses the mean of the strict and weak ranks, so ties count half.
    """
    if not isinstance(value, numbers.Real) or not np.isfinite(value):
        return None
    ref = reference_values(result_id, dataset)
    if ref is None:
        return None
    below = np.count_nonzero(ref < value)
    equal = np.count_nonzero(ref == value)
    return float(100.0 * (below + 0.5 * equal) / ref.size)


def histogram(result_id: str, bins: int = 30, dataset: str = DATASET) -> dict[str, Any] | None:
    """Histogram of the reference distribution for plotting (bin edges and counts)."""
    ref = reference_values(result_id, dataset)
    if ref is None:
        return None
    lo, hi = float(ref.min()), float(ref.max())
    if lo == hi:
        lo, hi = lo - 0.5, hi + 0.5
    counts, edges = np.histogram(ref, bins=bins, range=(lo, hi))
    q = np.quantile(ref, [0.25, 0.5, 0.75])
    return {
        "dataset": dataset,
        "description": describe(dataset),
        "n": int(ref.size),
        "edges": edges.round(6).tolist(),
        "counts": counts.astype(int).tolist(),
        "quartiles": q.round(6).tolist(),
        "min": lo,
        "max": hi,
    }
