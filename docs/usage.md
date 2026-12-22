# Usage

## Command line

`uim --help` lists all commands. Each command has its own `--help`.

### List metrics

```sh
uim metrics                      # all metrics
uim metrics --gui-type mobile    # metrics defined for mobile GUIs
uim metrics --json               # full metadata
uim metrics --commercial-only    # metrics whose licenses allow commercial use
```

`uim metrics` marks metrics with `no commercial use`. These metrics use code, weights, or data that is non-commercial or has no license (m9, m18, and m30). The `license` field of each metric in `uim metrics --json` gives the SPDX expression and the restricted component ([Third-party notices](https://github.com/M-Colley/user-interface-metrics/blob/main/THIRD_PARTY_NOTICES.md)).

The list includes the metrics of installed add-ons, which have IDs such as `biomech.reach` ([Contributing](contributing.md#metrics-in-a-separate-package)).

### Evaluate a screenshot or a URL

```sh
uim evaluate screenshot.png
uim evaluate screenshot.png -m m1,m4,m13 -o report.json --images out/
uim evaluate https://example.org --gui-type mobile -o report.json
```

`-m` selects metrics by ID. Without `-m`, UIM runs every metric that applies to the input: image metrics for screenshots, and image and DOM metrics for URLs. `--commercial-only` restricts the default selection to metrics whose licenses allow commercial use. With `-m`, a restricted metric is an error. `uim batch` has the same option. `-o` writes the full report as JSON. `--images` writes the input image and the image results, such as saliency maps, to a folder.

Screenshots are scaled and cropped to the canonical viewport of the GUI type before evaluation (see [Methods](methods.md#normalization)). `--no-normalize` skips this step.

### Capture pages for later analysis

```sh
uim capture https://example.org https://example.com -o shots/ --dom
uim capture urls.txt -o shots/ --gui-type mobile --dom --full-page
```

For each URL, `uim capture` writes `<name>.png` (the first viewport), `<name>_dom.json` with `--dom`, and `<name>_full.png` with `--full-page`. The name joins the host without `www.`, the path, and the query, for example `gov.uk_browse_benefits`. With `--dom`, capture also hovers up to 10 icon-only controls without a static tooltip to detect tooltips that scripts show on hover; `--tooltip-probes 0` disables this. A text file with one URL per line can replace the list of URLs.

Captured files can be evaluated later with the same results as a live evaluation:

```sh
uim evaluate shots/example.org.png --dom shots/example.org_dom.json -o report.json
```

Storing captures makes an analysis reproducible, because live pages change between visits.

### Check consistency across pages

```sh
uim consistency https://example.org https://example.org/about https://example.org/contact
uim consistency shots/*_dom.json -o consistency.json
```

`uim consistency` compares two or more pages of one interface, captured live or stored with `uim capture --dom`. Capture all pages with the same GUI type. The command reports:

| Check | Judgment |
| --- | --- |
| Distinct button heights on all pages | good up to 3, normal 4, bad from 5 (UIM convention) |
| Pairs of adjacent button heights less than 15 % apart | good if 0 (UIM convention) |
| Distinct form field heights on all pages | good up to 3, normal 4, bad from 5 (UIM convention) |
| Pairs of adjacent form field heights less than 15 % apart | good if 0 (UIM convention) |
| Button labels with different sizes | good if 0 |
| Repeated landmarks (header, navigation, search, footer, sidebars) that move between pages | good if 0 |
| Left edges and widths of the text blocks in the main content, all pages relative to one page | descriptive; 1 means one shared grid |
| Page pairs whose shared navigation links appear in a different order (WCAG 2.2 SC 3.2.3) | good if 0 |
| Repeated components with different accessible names on different pages (WCAG 2.2 SC 3.2.4) | good if 0 |
| Terms abbreviated on one page and written in full on another (English) | good if 0 |

The same checks are available in Python:

```python
from uim.consistency import compare, compare_urls

report = compare_urls(["https://example.org", "https://example.org/about"])
for check in report.checks:
    print(check.name, check.value, check.judgment, check.details)
```

### Evaluate a folder

```sh
uim batch shots/ -o results/ --jobs 4 --plot
```

`uim batch` evaluates every PNG, JPEG, and WebP file in a folder and writes:

- `results.csv`: one row per screenshot, one column per numeric result, and one runtime column per metric (`m<N>_time`).
- `quantiles.csv`: the 25th, 50th, and 75th percentile of every column.
- `<result>_histogram.png`: one histogram per result, with `--plot`.

A DOM snapshot `<name>_dom.json` next to `<name>.png`, as written by `uim capture --dom`, enables the DOM metrics for that screenshot.

The table is saved after every screenshot. Running the same command again resumes and skips screenshots that already have a complete row. Screenshots listed in an `exclude.txt` file in the input folder are skipped. `--jobs` sets the number of worker processes.

### Reference distributions

UIM places each numeric result in a reference distribution and reports the percentile. The web application shows the distribution as a histogram. Each dataset is a folder in `uim/data/reference/<name>/` with `results.csv`, `quantiles.csv`, and `provenance.json`.

The default dataset depends on the GUI type. Desktop uses `tranco-2026-12-desktop` and mobile uses `tranco-2026-12-mobile`. Both contain pages sampled from the Tranco list and captured with UIM. If the default dataset is not installed, desktop falls back to `alexa500` (AIM 2 evaluation of ALEXA_500, 2023). Mobile then has no reference, and its results have no percentile.

Percentiles apply to all numeric results, including DOM metrics and mobile results. An add-on can supply reference values for its own metrics ([Contributing](contributing.md#metrics-in-a-separate-package)). Judgments are unchanged. DOM metrics are always judged. Image metrics are judged for desktop GUIs only.

`--reference NAME` selects another dataset in `uim evaluate` and `uim batch`. An unknown name is an error that lists the available datasets. `uim batch` records the dataset in the column `reference_dataset` of `results.csv`.

```sh
uim evaluate shot.png --reference alexa500
```

In Python, the argument `reference` of `uim.evaluate` does the same. `report.reference_dataset` holds the dataset that was used, or `None`. `uim.reference.available_datasets()` lists the installed datasets, and `uim.reference.describe(name)` returns a description with the sampling and capture details.

```python
report = uim.evaluate("shot.png", reference="alexa500")
```

The web API takes the same choices. `POST /api/evaluate` and the WebSocket `execute` message accept an optional `reference`. `GET /api/references` lists the datasets with descriptions. `GET /api/reference/{result_id}` returns the histogram and takes the query parameters `dataset` and `gui_type` (`desktop` or `mobile`, default `desktop`). Without `dataset`, it uses the default of the GUI type and answers 404 if the dataset has no such result.

### Check domain standards

```sh
uim rules --domain medical
uim capture https://example.org -o shots/ --standards
uim check shots/example.org_dom.json --domain medical --param medical.brackets:scope=.medication-line
uim evaluate https://example.org --standards standards.toml -o report.json
```

`uim check` runs optional rules from medical, automotive, aviation, military, nuclear, space, maritime, and accessibility standards. No rule runs unless options or a configuration file select it. [Domain standards](standards.md) lists the rules with their sources and clauses and describes the configuration.

### Other commands

| Command | Purpose |
| --- | --- |
| `uim serve` | Start the web application ([Web application and API](web-api.md)) |
| `uim download-models` | Download and verify the deep learning weights |
| `uim version` | Print the version |

## Python API

```python
import uim

report = uim.evaluate("screenshot.png", metrics=["m1", "m4"])
report = uim.evaluate(url="https://example.org", gui_type="mobile")
```

`uim.evaluate` accepts a file path, bytes, a PIL image, or a Base64 string as `image`, or a `url`. Its main keyword arguments are:

| Argument | Meaning |
| --- | --- |
| `metrics` | Metric IDs as a list or comma-separated string; default: all applicable metrics |
| `gui_type` | `"desktop"` (1280 × 800) or `"mobile"` (390 × 844) |
| `normalize` | Scale and crop to the canonical viewport (default `True`) |
| `dom` | DOM snapshot of a captured screenshot, for DOM metrics |
| `capture_options` | Options for URL capture, for example `{"browser_channel": "chrome"}` |
| `on_result` | Callback called with each `MetricResult` as soon as it is available |
| `commercial_only` | Select only metrics whose licenses allow commercial use; an explicitly requested restricted metric raises `ValidationError` (default `False`) |
| `reference` | Reference dataset for percentiles; default: the dataset of the GUI type (see [Reference distributions](#reference-distributions)) |
| `raise_errors` | Raise the first metric error; by default, errors are recorded in the report |
| `standards` | Configuration of the [domain standards checks](standards.md); the results are in `report.standards` (default `None`: no checks) |

The returned `Evaluation` contains one `MetricResult` per metric in `report.metrics`. Each `MetricResult` has `results` (a list of `ResultValue` with `id`, `name`, `type`, `value`, `percentile`, `judgment`, and `label`), `execution_time`, and `error`. A failing metric records its error and does not stop the other metrics.

```python
for metric in report.metrics.values():
    if metric.error:
        print(metric.metric_id, "failed:", metric.error)
        continue
    for result in metric.results:
        print(result.id, result.value, result.percentile, result.label)

report.to_dict()  # JSON-serializable report
report.to_record()  # flat dict for a pandas row
report.save_images("out/")
```

Individual metrics can be called directly through the registry:

```python
from uim import get_metric

spec = get_metric("m4")
values = spec.execute(image_base64)
```

Batch evaluation is available as `uim.evaluation.evaluate_directory`, and capture as `uim.capture.capture` and `uim.capture.capture_many`.
