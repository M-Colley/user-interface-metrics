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
uv run pytest
uv run python scripts/gen_metrics_reference.py
```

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
    | `references` | Citations with `citation`, `url`, and `doi` |
    | `results` | One entry per returned value with `id` (`m<N>_<index>`), `index`, `type` (`int`, `float`, or `b64` for images), `name`, `description`, and optional `scores` |

5. Add `tests/metrics/test_m<N>.py` with expected values for the shared test images in `tests/data`. State in the test how the expected values were obtained, for example from an independent implementation or from the original publication.
6. Run `python scripts/gen_metrics_reference.py` and commit the updated `docs/metrics.md` and `README.md`.

## Changes to metric values

A change that alters metric values needs an entry in `CHANGELOG.md` with the reason and the size of the change. The reference data in `src/uim/data` must be recomputed in the same pull request when a fix changes values of an AIM metric.

## Pull requests

Keep each pull request to one topic, update tests and documentation, and make sure that CI passes. Documentation uses American English and cites sources with DOIs.

## Reporting bugs

Include the UIM version (`uim version`), the operating system, the Python version, the command or code, and the screenshot or URL that shows the problem.
