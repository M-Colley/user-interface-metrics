# Changelog

All notable changes to this project are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/). Version 3.0.0 is the first release of User Interface Metrics (UIM). Earlier versions were released as Aalto Interface Metrics (AIM) at <https://github.com/aalto-ui/aim>.

## [Unreleased]

## [3.3.1] - 2026-12-28

### Changed

- m30 has a new model in `mdeam_model.py`. It reuses the building blocks in `saliency_models.py`. The rest was written from the weight file and the outputs of the previous model, without reading the previous file. The outputs are bit-identical on the 41 test images.

### Removed

- `multiduration_models.py`. It was a PyTorch port of an AIM file that derives from diviz-mit/multiduration-saliency, which has no license. Versions 3.0.0 to 3.3.0 contain it. The statement of version 3.3.0 that UIM implements m30 itself was wrong for this file.

### Fixed

- A metric that imports an optional dependency while it runs failed with a `ModuleNotFoundError` if the dependency was missing. It now raises a `MissingDependencyError` that names the extra to install. This affected m35 without the `text` extra.

## [3.3.0] - 2026-12-23

### Added

- Add-on packages can supply reference values for the percentiles of their results in `reference/<dataset>.csv`. CONTRIBUTING.md describes the file. Before, results of add-on metrics had no percentile.

### Changed

- m30 has a new implementation written for UIM. On the test screenshots, the results are bit-identical to those of the previous implementation. The previous implementation derived from the AIM file m30_mdeam.py, whose author, Yao Wang, agreed to the MIT license for it.
- The license note of m30 cites the GPLv3 code release of the authors (DaRUS-3361). It records that the authors give no license for the checkpoint.
- m30 cites Fosco et al. (2020), whose multi-duration architecture MD-EAM uses.
- m7 (Subband entropy) and m8 (Feature congestion) are 3 to 11 times faster. On the desktop screenshot of the Wikipedia main page, m7 takes 4.0 s (before: 17.2 s) and m8 takes 3.6 s (before: 38.8 s). OpenCV computes the convolutions, and NumPy replaces two Python loops over all pixels. On 91 test screenshots and case studies, the m7 values are identical and the m8 values agree to a relative difference of 8.4e-10. The m8 image is identical for 56 of them. In a sample of 18 images, the largest change of a pixel is one gray level.

### Fixed

- m30 failed with a `ValueError` for screenshots more than 240 times as tall as wide or more than 320 times as wide as tall.
- The m30 overlays show the screenshot when the predicted map is constant. Before, they were black, and NumPy warned about invalid values.
- The license notes of m18 and m30, `weights.py`, and `THIRD_PARTY_NOTICES.md` name the origins of the weights. The m18 weights come from huangeddie/ML-Aesthetics-NIMA, of which delldu/ImageNima is a fork. Yao Wang added the m30 checkpoint to AIM in June 2023 (commit d5b53bb). The m30 note also states that the checkpoint was trained on data derived from MASSVIS, which allows research and educational use only. The m42 note states that its Apache-2.0 license does not settle the terms of AVA. The `commercial_use` flags are unchanged.

## [3.2.0] - 2026-12-12

### Added

- Optional checks of domain-specific UI standards: `uim.standards`, `uim check`, and `uim rules`. 36 rules in eight domains (medical, automotive, aviation, military, nuclear, space, maritime, and accessibility) implement clauses of 16 sources. The sources include the NHS CUI Medication Line guidance, the ISMP guidelines, The Joint Commission NPG.14.01.01, the FDA tall man list, the NHTSA driver distraction guidelines, 14 CFR 25.1322, MIL-STD-1472H, NUREG-0700 Rev. 4, NASA-STD-3001 Vol. 2 Rev. F, IMO MSC.191(79), WCAG 2.2, and EN 301 549 V4.1.1. Each rule cites the version and clause of its sources. No rule runs unless CLI options, a TOML or JSON file, or the Python API select it. Results list each violation with a CSS locator, a box, and a text excerpt. Rules on character size convert pixels to visual angle with a configurable viewing distance and pixel density. `docs/standards.md` lists the rules, the excluded requirements with reasons, and the sources.
- `uim capture --standards` and `capture(..., collect_standards=True)` add the inputs of the standards rules to the DOM snapshot as the section `standards` (version 1). The DOM snapshot is unchanged without the option. `uim.evaluate(..., standards=...)` and `uim evaluate --standards` add the results to the report as `standards`.
- The extra `standards` installs Beautiful Soup and Soup Sieve (both MIT), which match the CSS selectors of the standards rules. Add-on packages can register rules through the entry point group `uim.standards`.
- Regression tests run all DOM metrics on fixed DOM snapshots of openly licensed pages (`tests/data/dom/`) and compare them with golden values. `scripts/update_dom_expected.py` recomputes the values. A nightly workflow runs the DOM metrics on live sites with `scripts/nightly_dom_check.py` and runs the tests with the latest dependencies.
- `uim.capture.capture` and `capture_many` accept `block_resources`, a collection of resource types whose requests are blocked, for example `("image", "media")`. `uim.capture.robots_status` checks the robots.txt of a URL as specified in RFC 9309. It matches the rules with Protego (BSD-3-Clause), a new dependency of the `capture` extra.
- `uim batch` and `uim.evaluation.evaluate_directory` pass a DOM snapshot `<name>_dom.json` next to `<name>.png` to the metrics, so folders captured with `uim capture --dom` get DOM metric results.
- Add-on packages can provide metrics through the entry point group `uim.metrics`. Their metric IDs have the form `<add-on>.<metric>`, for example `biomech.reach`. Reports record the version of each add-on. CONTRIBUTING.md describes the package layout.
- Every metric has a `license` field in `metadata.json` with the SPDX expression, a `commercial_use` flag, and a note on the restricted component. m9, m18, and m30 do not allow commercial use, because their code or weights are non-commercial or unlicensed. The metrics reference shows the license of each metric.
- `--commercial-only` on `uim metrics`, `uim evaluate`, and `uim batch`, and the argument `commercial_only` of `uim.evaluate`, `registry.list_metrics`, and `registry.resolve_metrics` select metrics whose licenses allow commercial use. An explicitly requested restricted metric raises an error. Add-on metrics without a `license` field count as restricted.
- Reference datasets for percentiles. The defaults are `tranco-2026-12-desktop` for desktop and `tranco-2026-12-mobile` for mobile. Without them, desktop uses `alexa500` and mobile has no reference. `--reference` on `uim evaluate` and `uim batch`, the argument `reference` of `uim.evaluate`, and the field `reference` of the server requests select a dataset. `Evaluation.reference_dataset`, the JSON report, and the batch `results.csv` record the dataset. `uim.reference` provides `available_datasets`, `default_dataset`, and `describe`. The Tranco datasets contain 700 desktop and 700 mobile home pages, sampled from Tranco list 8PNVV and captured on 11 December 2026 with `scripts/build_corpus.py`. The mobile page of openedition.org was captured again on 12 December 2026 after the capture fix below. Their `provenance.json` records the sampling, the exclusions, and the commit that computed the values. The methods page describes the sample.
- `GET /api/references` lists the reference datasets. `GET /api/reference/{result_id}` takes the parameters `dataset` and `gui_type`, and its response includes a description of the dataset.
- m42 predicts aesthetic quality with the NIMA MobileNet weights of idealo/image-quality-assessment (Apache-2.0, trained on the AVA photographs). It allows commercial use. m18 is unchanged. m42 reproduces the Keras 2.1.6 model of the weights: its probabilities agree with the same model in Keras 3.16 within 3e-7. On the six example images of the idealo README, the mean scores have the same rank order and differ by 0.15 on average (maximum 0.34). On ALEXA_500, m42 and m18 correlate at Spearman ρ = 0.71.
- CI and pre-commit check the types of `src/uim` with ty.

### Changed

- Percentiles are computed for all numeric results, including DOM metrics and mobile results. Judgments are unchanged. The web application shows the reference histogram only when the evaluation has a reference dataset, and names the dataset.
- The fallback of `uim.__version__` without package metadata is `0+unknown` (before: `3.0.0`).
- m10 (Color preference) 3.0 takes the CIE 1931 xyY coordinates of the 32 colors from Table S1 of Palmer and Schloss (2010) and the mean ratings digitized from Fig. 1C (`scripts/digitize_m10_ratings.py`). Pixels map to the nearest color in CIELAB. The metric is MIT licensed and allows commercial use. The colors of the previous table had no documented source and mapped white to Light Green (0.461). White now maps to Light Cyan (0.705). On ALEXA_500, the values correlate with version 2.2 at Spearman ρ = 0.23. The m10 column of the reference data and the judgment ranges are recomputed.
- m20 (Color harmony) 3.0 is a reimplementation from the equations of Cohen-Or et al. (2006). It replaces code adapted from an unlicensed repository, is MIT licensed, and allows commercial use. Template, orientation, and distance agree with version 2.0 on all 41 test images and all 427 ALEXA_500 screenshots (relative difference of at most 1.1e-14). The harmonized image rounds shifted hues to the nearest hue code, keeps hues on sector borders, and keeps the RGB values of pixels with unshifted hues. Before, every pixel was converted back from 8-bit HSV, which changes most colors by up to 6 levels per channel.
- m1 (PNG file size) is identical on all platforms. It encodes the PNG with one filter per row, chosen by the libpng heuristic, and compresses with libdeflate through the `deflate` package (pinned to 0.9.0). Before, the Pillow encoder used the zlib or zlib-ng build of the platform, and the size varied by up to 1.7 % between platforms. On the test screenshots, the values are 1.8 %, 0.9 %, and 5.6 % lower. The m1 column of the ALEXA_500 reference data is recomputed (median change 2.1 %, maximum 18.2 % over 427 screenshots).
- `UIMMetricInterface.execute_metric` is annotated to take `gui_url: str` and to return `Sequence[MetricValue]`. These types match the values that the registry passes and that the metrics return.

### Fixed

- The DOM snapshot converts colors on an `OffscreenCanvas`. It works on pages that replace `document.createElement` or `HTMLCanvasElement.prototype.getContext`.
- `capture_many` reports a Playwright error on one page as a `CaptureError` and continues with the next URL.
- Mobile captures of zoomed pages have the viewport size. Playwright rounds the screenshot area down to whole CSS pixels, so a page of 402 CSS pixels width gave 390 × 843 pixels, and the evaluation rejected the screenshot as too small. Capture now repeats the last row or column of the screenshot and crops excess pixels. `Capture.image_correction`, the key `image_correction` of the DOM snapshot, and the output of `uim capture` record the size that the browser returned. Captures that already had the viewport size are unchanged. The mobile Tranco dataset now includes openedition.org, whose first screenshot had this error.

## [3.1.0] - 2026-12-10

### Added

- m39 and `uim consistency` count near-duplicate heights: pairs of adjacent button or form field heights less than 15 % apart (m39_7, m39_8). The limit lies below the smallest step between adjacent button sizes in Bootstrap 5.3 (23 %) and IBM Carbon (20 %).
- The height summaries of m39 and `uim consistency` show the step from the previous height, for example `44 px: 2 (+10 %, near-duplicate)`.

### Changed

- Distinct button and form field heights (m39, `uim consistency`): up to 3 are good, 4 normal, and 5 or more bad. Before, 4 or more were bad.

## [3.0.0] - 2026-12-10

### Added

- Python package `uim` (distribution `user-interface-metrics`) with a command line interface (`uim`), a Python API (`uim.evaluate`), and a FastAPI server with REST and WebSocket endpoints.
- Mobile GUI type with a 390 × 844 viewport for capture, normalization, and metrics ([aalto-ui/aim#11](https://github.com/aalto-ui/aim/issues/11)).
- DOM snapshots of captured pages and five DOM metrics: m32 target size, m33 text size, m34 mobile viewport and reflow, m35 readability, and m36 text contrast.
- DOM snapshot version 2 with icons, buttons, form fields, links in text, state indicators, layout boxes, landmarks, labels, and abbreviations. Capture hovers up to 10 icon-only controls per page to detect tooltips that scripts show on hover (`--tooltip-probes`, `UIM_TOOLTIP_PROBES`).
- Five DOM metrics on snapshot version 2: m37 icons (accessible names, tooltips, non-text contrast, perimetric complexity, edge density, and naming consistency), m38 use of color (links in text and state indicators), m39 component consistency (button and field heights), m40 alignment (layout complexity and near misses), and m41 abbreviation consistency.
- `uim consistency` and `uim.consistency.compare` check several pages of one interface for consistent button and field sizes, landmark positions, content grid, navigation order (WCAG 2.2 SC 3.2.3), identification (SC 3.2.4), and abbreviations.
- Five image metrics: m26 mirror symmetry and m27 quadtree decomposition, based on [aalto-ui/aim#75](https://github.com/aalto-ui/aim/pull/75) and [aalto-ui/aim#77](https://github.com/aalto-ui/aim/pull/77) by Amir Hossein Kargaran with corrections; m28 layout aesthetics after Ngo et al. (2003); m29 fractal dimension; and m31 image-based text contrast.
- `uim capture` for screenshots and DOM snapshots, and `uim evaluate --dom` to evaluate stored captures.
- `uim batch` with resumption by file name, parallel workers, and error columns per metric.
- `uim download-models` with SHA-256 verification of all model weights.
- One `metadata.json` per metric with references and DOIs, and a generated metrics reference.
- Reference histograms at `GET /api/reference/{result_id}` and a percentile for each result.
- Docker image with Chromium, GitHub Actions CI, Dependabot, and a documentation site.
- `UIM_WARM_UP` loads the OCR models when the server starts, and `UIM_OCR_THREADS` sets the number of OCR threads.
- Reports record the versions of Python and of the packages that can change metric values (`environment`). Batch evaluations write them to `environment.json`.
- Scripts to reproduce the case studies (`scripts/case_studies.py`), recompute reference data (`scripts/update_reference.py`), and verify metric references against their DOI records (`scripts/check_references.py`).
- Case studies of GOV.UK, Wikipedia, and OpenStreetMap on desktop and mobile, with checks across three pages per site (`docs/case-studies.md`, data in `case-studies/`). The case study script reads a sites file with further pages per site (`--sites`).

### Changed

- Playwright replaces Selenium and ChromeDriver for URL capture.
- RapidOCR on OpenVINO replaces PaddleOCR in the GUI element detection. On the test screenshots, m21 changes by up to 9 alignment points and m22 by up to 0.055. m24 is unchanged.
- Faster metrics, as median time on the aalto.fi test screenshot: m6 from 7.7 s to 0.07 s, m10 from 2.6 s to 0.19 s, m11 from 0.40 s to 0.05 s, m12 from 41 s to 0.14 s, m16 from 1.2 s to 0.06 s, m19 from 40 s to 0.14 s, m20 from 316 s to 1.4 s, and m23 from 1.0 s to 0.5 s.
- Once the OCR engine is loaded, GUI element detection takes 1.8 s (AIM 2: 8.8 s). The component detection and merge stages are vectorized and give identical output.
- All image metrics except m9, m21, m22, and m30 accept mobile GUIs.
- m20 resolves exact ties between harmonic templates deterministically.
- `import uim` no longer imports pandas, which reduces the import time from 1.3 s to 0.3 s.
- NIMA (m18), UMSI (m9), and MD-EAM (m30) run on PyTorch without TensorFlow, Keras, h5py, or torchvision. pyfive reads the HDF5 weights. The results differ from AIM 2 by at most 4.1e-5 (m9), 3.4e-7 (m30), and 1e-6 (m18).
- FastAPI replaces Tornado. The server stores inputs and results as files when `UIM_STORE_DIR` is set and needs no MongoDB.
- The frontend uses Vue 3, Vite 8, and Chart.js 4. It offers a GUI type selector, exports results as JSON and CSV, and keeps partial results after errors.
- UIM requires Python 3.12 or newer, supports NumPy 2, and is tested on Python 3.12 to 3.15.
- On Python 3.15, the `segmentation` extra needs a C++ compiler, because pyclipper has no wheels for Python 3.15 yet ([fonttools/pyclipper#68](https://github.com/fonttools/pyclipper/pull/68)).
- m1 measures the size of a canonical PNG encoding: RGB, Pillow, zlib compression level 6. AIM 2 measured the file as uploaded, so its values depended on the encoder and the color type of the screenshot tool. On the test screenshots, m1 is 10 % to 23 % lower than in AIM 2. The compressed size varies between zlib builds and processors, by up to 1.7 % on the test screenshots.
- m7 and m8 use the constants of RGB2Lab.m from the original MATLAB implementation of Rosenholtz et al. (2007): the 4-digit sRGB-to-XYZ matrix and the white point 108.883 (AIM 2: 108.833). Values change by at most 1.3e-4 relative to AIM 2.
- The lock file pins CPU builds of PyTorch on Linux and Windows. The Docker image installs the locked versions and uses Python 3.14.
- The `server` extra no longer includes the `segmentation` extra. The Docker image installs both.
- `uim capture` names its files after the host without `www.`, the path, and the query of the URL, for example `gov.uk_browse_benefits.png`. Pages of one site no longer overwrite each other.
- m10 is named Color preference. Its scores are min-max scaled mean ratings from Fig. 1C of Palmer and Schloss (2010). The weighted affective valence estimates of Fig. 1D correlate with these ratings at r = .89.
- m13 has no good or bad judgments, because its source papers give no formula and no thresholds.
- m19 returns None for GUIs without a dynamic cluster (AIM 2: 0), because the ratio is undefined.
- m35 scores only text blocks that end with sentence punctuation. Link lists without punctuation formed one long sentence and gave grade levels above 40.
- m28 follows Ngo et al. (2000) more closely: regularity is 0.5 for a single object (Eq. 24), spacing regularity is bounded to [0, 1], and homogeneity assigns whole objects to the quadrant of their center. Values change for layouts with one object and for homogeneity.
- Image metrics report percentiles and labels for desktop GUIs only, because the reference data and label ranges come from desktop screenshots.
- The result IDs of m30 are consecutive (`m30_0` to `m30_5`). AIM 2 skipped `m30_1`.

### Fixed

- The frontend validates URLs, file types, file sizes, and image dimensions before upload and shows server errors ([aalto-ui/aim#43](https://github.com/aalto-ui/aim/issues/43)).
- The y-axis maximum of reference histograms is 1.2 times the highest bin, rounded up ([aalto-ui/aim#53](https://github.com/aalto-ui/aim/issues/53)).
- Reference histograms render for every result that has reference data ([aalto-ui/aim#54](https://github.com/aalto-ui/aim/issues/54)).
- The Docker image builds again ([aalto-ui/aim#87](https://github.com/aalto-ui/aim/issues/87)).
- The batch evaluator resumes by file name. AIM 2 skipped the first files of an unsorted folder listing.
- m16 converted hue with the factor 359/255. It now uses 360/255. Mean hue changes by up to 3.24 degrees.
- m12 counted the seed color of a cluster twice and raised `IndexError` for GUIs without a color above the size threshold. m19 changes by up to 0.059 as a consequence.
- m5 and m6 returned NaN under NumPy 2 for images whose edge count does not change between thresholds. They return 0, as AIM 2 did under NumPy 1.
- GUI element detection labeled filled regions as blocks under NumPy 2 because of an integer overflow. On the mobile aalto.fi test screenshot, it found 51 elements. The fixed detection finds 17.
- m21 failed on GUIs without segments, and m22 wrapped negative coordinates to the opposite border.
- m8 stored image pyramids in class attributes, so concurrent evaluations overwrote each other.
- All metrics composite transparent pixels on white. AIM 2 dropped the alpha channel in most metrics, so transparent pixels counted with their stored color.
- `THIRD_PARTY_NOTICES.md` lists the correct license of every third-party component. The UMSI weights (m9) are licensed for non-commercial research only. The code or data behind m10, m18, m20, and m30 has no license.
- m9 and m30 failed with Matplotlib 3.9 and newer, which removed `cm.get_cmap`.
- The batch evaluator keeps NumPy results. AIM 2 dropped values whose type was not exactly `float` or `int`.
- The score descriptions of m5 were inverted. High values mean that weak edges dominate (low figure-ground contrast).
- OpenVINO sent a usage event to Google Analytics when UIM imported it for text detection. UIM now sets `OPENVINO_TELEMETRY_OPTOUT=1` unless the variable is set.

### Removed

- MongoDB, mongo-express, the Selenium screenshot tool, the webpack build, and the AIM branding of the web application. The application credits AIM in its footer.
