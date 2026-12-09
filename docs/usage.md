# Usage

## Command line

`uim --help` lists all commands. Each command has its own `--help`.

### List metrics

```sh
uim metrics                      # all metrics
uim metrics --gui-type mobile    # metrics defined for mobile GUIs
uim metrics --json               # full metadata
```

### Evaluate a screenshot or a URL

```sh
uim evaluate screenshot.png
uim evaluate screenshot.png -m m1,m4,m13 -o report.json --images out/
uim evaluate https://example.org --gui-type mobile -o report.json
```

`-m` selects metrics by ID. Without `-m`, UIM runs every metric that applies to the input: image metrics for screenshots, and image and DOM metrics for URLs. `-o` writes the full report as JSON. `--images` writes the input image and the image results, such as saliency maps, to a folder.

Screenshots are scaled and cropped to the canonical viewport of the GUI type before evaluation (see [Methods](methods.md#normalization)). `--no-normalize` skips this step.

### Capture pages for later analysis

```sh
uim capture https://example.org https://example.com -o shots/ --dom
uim capture urls.txt -o shots/ --gui-type mobile --dom --full-page
```

For each URL, `uim capture` writes `<host>.png` (the first viewport), `<host>_dom.json` with `--dom`, and `<host>_full.png` with `--full-page`. A text file with one URL per line can replace the list of URLs.

Captured files can be evaluated later with the same results as a live evaluation:

```sh
uim evaluate shots/example.org.png --dom shots/example.org_dom.json -o report.json
```

Storing captures makes an analysis reproducible, because live pages change between visits.

### Evaluate a folder

```sh
uim batch shots/ -o results/ --jobs 4 --plot
```

`uim batch` evaluates every PNG, JPEG, and WebP file in a folder and writes:

- `results.csv`: one row per screenshot, one column per numeric result, and one runtime column per metric (`m<N>_time`).
- `quantiles.csv`: the 25th, 50th, and 75th percentile of every column.
- `<result>_histogram.png`: one histogram per result, with `--plot`.

The table is saved after every screenshot. Running the same command again resumes and skips screenshots that already have a complete row. Screenshots listed in an `exclude.txt` file in the input folder are skipped. `--jobs` sets the number of worker processes.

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
| `raise_errors` | Raise the first metric error; by default, errors are recorded in the report |

The returned `Evaluation` contains one `MetricResult` per metric in `report.metrics`. Each `MetricResult` has `results` (a list of `ResultValue` with `id`, `name`, `type`, `value`, `percentile`, `judgment`, and `label`), `execution_time`, and `error`. A failing metric records its error and does not stop the other metrics.

```python
for metric in report.metrics.values():
    if metric.error:
        print(metric.metric_id, "failed:", metric.error)
        continue
    for result in metric.results:
        print(result.id, result.value, result.percentile, result.label)

report.to_dict()         # JSON-serializable report
report.to_record()       # flat dict for a pandas row
report.save_images("out/")
```

Individual metrics can be called directly through the registry:

```python
from uim import get_metric

spec = get_metric("m4")
values = spec.execute(image_base64)
```

Batch evaluation is available as `uim.evaluation.evaluate_directory`, and capture as `uim.capture.capture` and `uim.capture.capture_many`.
