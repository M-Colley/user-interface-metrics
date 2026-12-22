# Contributing

Contributions are welcome: bug reports, fixes, new metrics, reference data, and documentation.

## Development setup

```sh
git clone https://github.com/M-Colley/user-interface-metrics.git
cd user-interface-metrics
uv sync --all-extras
uv run playwright install chromium
uv run pre-commit install
```

## Checks

```sh
uv run ruff check --fix
uv run ruff format
uv run ty check
uv run pytest
uv run python scripts/gen_metrics_reference.py
```

`tests/test_dom_regression.py` runs all DOM metrics on the snapshots in `tests/data/dom/` and compares the results with the golden values in `tests/data/dom/expected.json`. Integers and strings must match exactly, and floats must match within a relative tolerance of 1e-9. Visualizations are not compared. After a deliberate change of a DOM metric, run `uv run python scripts/update_dom_expected.py` and review the diff of `expected.json` in the pull request. `tests/data/dom/SOURCES.md` lists URL, capture date, viewport, license, and attribution of each snapshot. `uv run python scripts/build_dom_fixtures.py --clean` recaptures them with image and media requests blocked and skips pages that robots.txt does not allow. Recapturing changes the golden values.

The workflow `.github/workflows/nightly.yml` runs every day and on request. The job `live-dom-check` captures the sites in `tests/data/nightly_sites.txt` at desktop and mobile size and runs all DOM metrics with `scripts/nightly_dom_check.py`. The script skips sites whose robots.txt does not allow the visit or cannot be fetched (RFC 9309) and lists them as `skipped_robots` in the summary. The job fails if a metric raises an exception. Failed captures and skipped sites are warnings. The job uploads a JSON summary as an artifact. The job `latest-dependencies` runs `uv lock --upgrade` without committing the lock file, and then the test suite, to detect breaking releases of dependencies. Run the live check locally with `uv run python scripts/nightly_dom_check.py --limit 3`.

Tests that need model weights are skipped unless the weights are cached. `UIM_ALLOW_DOWNLOADS=1 uv run pytest -m slow` downloads them. The frontend has its own checks:

```sh
cd frontend
npm ci
npm test
npm run build
```

## Adding a metric

1. Take the next free ID `m<N>` and create the folder `src/uim/metrics/m<N>/` with an empty `__init__.py`, the implementation `m<N>_<name>.py`, and `metadata.json`.
2. Implement a class `Metric(UIMMetricInterface)` with a static method `execute_metric(gui_image, gui_type=GUI_TYPE_DESKTOP, gui_segments=None, gui_url=None, gui_dom=None)`. It returns a list of values in the order of `results` in `metadata.json`. Use established libraries, such as NumPy, SciPy, scikit-image, and OpenCV, for standard algorithms.
3. Start the module with the docstring sections used by all metrics: Metric, Description, References (with DOIs), and Change log.
4. Describe the metric in `metadata.json`. `tests/test_registry.py` checks the schema:

    | Field | Content |
    | --- | --- |
    | `id`, `name`, `description` | Identification and a one-sentence description |
    | `category` | One of the categories in `src/uim/data/categories.json` |
    | `evidence`, `relevance` | Ratings from 0 to 5 of the empirical evidence and the practical relevance |
    | `speed` | 0 (slow), 1 (medium), or 2 (fast) |
    | `segmentation_required`, `dom_required` | Inputs the metric needs |
    | `gui_types` | `desktop`, `mobile`, or both |
    | `license` | License of the code, models, and data the metric uses, as an object (see below) |
    | `references` | Citations with `citation`, `url`, and `doi` |
    | `results` | One entry per returned value with `id` (`m<N>_<index>`), `index`, `type` (`int`, `float`, or `b64` for images), `name`, `description`, and optional `scores` |

    The `license` object has the fields `spdx`, `commercial_use`, and `note`. `spdx` is the SPDX expression that covers all components of the metric, for example `MIT AND Apache-2.0`, or `NOASSERTION` if a component has a custom license or none. `commercial_use` is `true` if the licenses of all components allow commercial use. It is `false` if one component is non-commercial or unlicensed, because code without a license is all rights reserved. `note` is required when `commercial_use` is `false` and names the restricted component and its source. Record every third-party component in `THIRD_PARTY_NOTICES.md`.

5. Add `tests/metrics/test_m<N>.py` with expected values for the shared test images in `tests/data`. State in the test how the expected values were obtained, for example from an independent implementation or from the original publication.
6. Run `python scripts/gen_metrics_reference.py` and commit the updated `docs/metrics.md` and `README.md`.

## Metrics in a separate package

An add-on package can provide metrics that need large dependencies or models. It registers a package of metrics in the entry point group `uim.metrics`:

```toml
[project.entry-points."uim.metrics"]
biomech = "uim_biomech.uim_metrics"
```

UIM finds the metrics of every installed package with such an entry point. The entry point name is the name of the add-on and matches `[a-z][a-z0-9_]*`. Each metric is a folder of the registered package with the layout of a built-in metric: `metadata.json` and `<folder>_<name>.py` with a `Metric` class. The folder name matches the same pattern. The metric ID is `<add-on>.<folder>`, for example `biomech.reach`. Its results have the IDs `biomech.reach_0`, `biomech.reach_1`, and so on. The `id` fields in `metadata.json` use these IDs. A `categories.json` in the registered package adds categories with `name` and `icon`. The `metadata.json` of an add-on metric has the same `license` object as a built-in metric. UIM treats an add-on metric without a `license` object as not allowed for commercial use, so `--commercial-only` excludes it.

An add-on can supply reference values for the percentiles of its results. The file `reference/<dataset>.csv` in the registered package, for example `reference/tranco-2026-12-mobile.csv`, holds one row per page of that dataset and one column per result ID, for example `biomech.reach_0`. UIM reads the file for the datasets that it ships (see `uim.reference.available_datasets`). A result without a column has no percentile.

UIM lists the metrics of add-ons after the built-in metrics. Reports record the name and version of each add-on. `uim metrics` lists metrics without importing their implementations, so importing the registered package must not load heavy dependencies. UIM skips an add-on that fails to load and issues a warning.

## Changes to metric values

A change that alters metric values needs an entry in `CHANGELOG.md` with the reason and the size of the change. The reference data in `src/uim/data` must be recomputed in the same pull request when a fix changes values of an AIM metric.

## Pull requests

Keep each pull request to one topic, update tests and documentation, and make sure that CI passes. Documentation uses American English and cites sources with DOIs.

## Reporting bugs

Include the UIM version (`uim version`), the operating system, the Python version, the command or code, and the screenshot or URL that shows the problem.
