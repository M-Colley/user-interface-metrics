"""
Recompute columns of the ALEXA_500 reference data.

Use this script after adding an image metric or after a fix that changes the
values of an existing metric. It evaluates the selected metrics on the
ALEXA_500 screenshots, replaces their columns in results.csv, recomputes
quantiles.csv, and records the provenance of every recomputed column,
including the metric version, in provenance.json.

The screenshots (about 290 MB) are in the AIM repository under
backend/data/screenshots/ALEXA_500/, for example:

    git clone --depth 1 --filter=blob:none --sparse https://github.com/aalto-ui/aim.git aim-data
    git -C aim-data sparse-checkout set backend/data/screenshots/ALEXA_500

    python scripts/update_reference.py aim-data/backend/data/screenshots/ALEXA_500 \
        --metrics m26,m27,m28,m29 --jobs 8
"""

import argparse
import datetime as dt
import importlib
import json
import tempfile
from pathlib import Path

import pandas as pd

import uim
from uim import registry
from uim.environment import environment
from uim.evaluation import evaluate_directory

REFERENCE_DIR = (
    Path(__file__).resolve().parents[1] / "src" / "uim" / "data" / "reference" / "alexa500"
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("screenshots", type=Path, help="Folder with the ALEXA_500 screenshots")
    parser.add_argument("--metrics", required=True, help="Comma-separated metric IDs to recompute")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    metrics = args.metrics.split(",")

    reference = pd.read_csv(REFERENCE_DIR / "results.csv")
    with tempfile.TemporaryDirectory() as tmp:
        new = evaluate_directory(args.screenshots, tmp, metrics=metrics, jobs=args.jobs)
    missing = set(reference["filename"]) - set(new["filename"])
    if missing:
        raise SystemExit(
            f"{len(missing)} reference screenshots were not evaluated: {sorted(missing)[:5]}"
        )

    prefixes = tuple(f"{m}_" for m in metrics)
    replaced = [c for c in new.columns if c.startswith(prefixes) and not c.endswith("_error")]
    errors = [c for c in new.columns if c.startswith(prefixes) and c.endswith("_error")]
    if errors and new[errors].notna().any().any():
        raise SystemExit(f"Metric errors in the new results; see columns {errors}")
    reference = reference.drop(columns=[c for c in replaced if c in reference.columns])
    reference = reference.merge(new[["filename", *replaced]], on="filename", how="left")
    reference.to_csv(REFERENCE_DIR / "results.csv", index=False, lineterminator="\n")
    numeric = reference.select_dtypes("number")
    numeric.quantile([0.25, 0.5, 0.75]).round(4).to_csv(
        REFERENCE_DIR / "quantiles.csv", index=True, index_label="quantile", lineterminator="\n"
    )

    provenance_file = REFERENCE_DIR / "provenance.json"
    provenance = json.loads(provenance_file.read_text("utf-8")) if provenance_file.is_file() else {}
    stamp = {
        "uim_version": uim.__version__,
        "date": dt.date.today().isoformat(),
        **environment(),
    }
    versions = {
        spec.id: getattr(importlib.import_module(spec.module_name), "__version__", None)
        for spec in registry.resolve_metrics(metrics)
    }
    for column in replaced:
        provenance[column] = {**stamp, "metric_version": versions[column.rsplit("_", 1)[0]]}
    provenance_file.write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", "utf-8", newline="\n"
    )
    print(f"Replaced {len(replaced)} columns: {', '.join(replaced)}")


if __name__ == "__main__":
    main()
