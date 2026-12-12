# Migrating from AIM

UIM 3.0 continues AIM 2. The metric implementations keep their interface, and the result IDs keep their names. This page maps the AIM 2 components to UIM and lists the changes that affect results.

## Components

| AIM 2 | UIM |
| --- | --- |
| `backend/aim/metrics/m<N>/` | `src/uim/metrics/m<N>/`, imported as `uim.metrics.m<N>` |
| `aim.metrics.interfaces.AIMMetricInterface` | `uim.metrics.interfaces.UIMMetricInterface` |
| `metrics.json` (all metrics) | `metadata.json` in each metric folder |
| `backend/aim/segmentation/` | `uim.segmentation` |
| `backend/evaluator.py` | `uim batch` and `uim.evaluation.evaluate_directory` |
| `backend/screenshoter.py` | `uim capture` and `uim.capture` |
| `backend/server.py` with Tornado and MongoDB | `uim serve` with FastAPI; results are stored as files when `UIM_STORE_DIR` is set |
| `backend/data/evaluations/ALEXA_500/results.csv` | `src/uim/data/`, used through `uim.reference` |
| Docker Compose with MongoDB and mongo-express | `compose.yaml` with one service |

## Porting a custom metric

An AIM 2 metric runs in UIM after three changes:

1. Copy the folder `m<N>` to `src/uim/metrics/` and replace the imports from `aim.` with `uim.`.
2. Rename the base class `AIMMetricInterface` to `UIMMetricInterface`.
3. Move the entry of the metric from `metrics.json` into `metadata.json` in the metric folder and add the fields `dom_required`, `gui_types`, and `references`. [Contributing](contributing.md#adding-a-metric) describes the schema.

The method `execute_metric(gui_image, gui_type, gui_segments, gui_url)` keeps its signature. UIM passes the DOM snapshot as `gui_dom` to metrics that accept this argument.

## WebSocket protocol

The `execute` message keeps its fields `input`, `url`, `data`, `filename`, and `metrics`, and adds `gui_type`. AIM 2 answered with `results` messages. UIM answers with one `result` message per metric, which contains the values together with their percentiles, labels, and runtime. Every session ends with `done` or `error`. [Web application and API](web-api.md#websocket-api) documents all messages.

## Changes in results

- m1 measures a canonical PNG encoding (RGB, libpng filter heuristic, libdeflate compression level 6). On the test screenshots, it is 15 % to 24 % lower than in AIM 2, which measured the uploaded file. The size is identical on all platforms.
- m5 and m6 return 0 for images whose edge count does not change between thresholds, as AIM 2 did under NumPy 1. The AIM 2 code returns NaN for these images under NumPy 2.
- m7 and m8 change by at most 1.3e-4 relative, because they use the constants of the original MATLAB implementation.
- m12 counts one cluster less where AIM 2 counted the seed color twice (2 of 41 test screenshots). It returns 0 for GUIs without a color above the size threshold, where AIM 2 raised an error.
- m16 converts hue with the factor 360/255 (AIM 2: 359/255). Mean hue changes by up to 3.24 degrees.
- m19 changes by up to 0.059 (0.4 %), following the m12 fix.
- m19 returns None for GUIs without a dynamic cluster, where AIM 2 returned 0. The ratio is undefined for these GUIs.
- m20 keeps its distance values. Version 3.0 is a reimplementation from the equations of Cohen-Or et al. (2006) and agrees with AIM 2 within a relative 1.1e-14. Exact ties between templates are resolved deterministically. The harmonized image rounds shifted hues to the nearest hue code, keeps hues on sector borders, and keeps the RGB values of pixels with unshifted hues.
- m21, m22, and m25 depend on the text boxes of RapidOCR. On the test screenshots, m21 changes by up to 9 alignment points and m22 by up to 0.055. m24 is unchanged.
- Transparent pixels count as white in all metrics.
- NIMA (m18) on the CPU reproduces the AIM 2 values.
- The result IDs of m30 are consecutive (`m30_0` to `m30_5`). AIM 2 used `m30_0` and `m30_2` to `m30_6`.
- Percentiles refer to the Tranco datasets by default and cover all numeric results, including DOM metrics and mobile results. `--reference alexa500` selects the ALEXA_500 set of AIM 2.
- Image metrics report labels for desktop GUIs only.
- m10 is named Color preference. Version 3.0 takes the colors from Table S1 of Palmer and Schloss (2010) and maps pixels in CIELAB. A white page scores 0.705 (AIM 2: 0.461). On ALEXA_500, the values correlate with AIM 2 at Spearman ρ = 0.23.
- m28 returns a regularity of 0.5 for a single object and computes homogeneity from whole objects per quadrant.
- m13 has no judgments.
- The other image metrics reproduce the AIM 2 values within a relative difference of 10<sup>-9</sup>.
