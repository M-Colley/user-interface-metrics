"""
Reference distributions.

UIM ships the AIM 2 evaluation of the ALEXA_500 dataset (427 desktop
screenshots of popular websites captured at 1280 x 800 pixels in 2023) so
that a result can be placed in the distribution of real websites. The
distribution only exists for image-based desktop metrics that were part of
that evaluation; for other results the functions return ``None``.
"""

import functools
import importlib.resources
from io import StringIO
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    import pandas as pd

DATASET = "alexa500"
DATASET_DESCRIPTION = (
    "ALEXA_500: 427 desktop screenshots (1280 x 800 px) of top websites, evaluated with AIM 2 "
    "on 2023-06-10 (https://github.com/aalto-ui/aim)."
)


@functools.cache
def reference_table(dataset: str = DATASET) -> "pd.DataFrame":
    """Per-screenshot results of the reference dataset (one row per screenshot)."""
    import pandas as pd  # imported lazily: pandas adds about 1 s to "import uim"

    text = (
        importlib.resources.files("uim.data")
        .joinpath("reference", dataset, "results.csv")
        .read_text(encoding="utf-8")
    )
    return pd.read_csv(StringIO(text))


def reference_values(result_id: str, dataset: str = DATASET) -> np.ndarray | None:
    """Finite reference values of one result (for example ``"m4_0"``), or None."""
    table = reference_table(dataset)
    if result_id not in table.columns:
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
    if value is None or not np.isfinite(value):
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
        "n": int(ref.size),
        "edges": edges.round(6).tolist(),
        "counts": counts.astype(int).tolist(),
        "quartiles": q.round(6).tolist(),
        "min": lo,
        "max": hi,
    }
