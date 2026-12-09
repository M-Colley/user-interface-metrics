# Changelog

All notable changes to this project are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/). Version 3.0.0 is the first release of User Interface Metrics (UIM). Earlier versions were released as Aalto Interface Metrics (AIM) at <https://github.com/aalto-ui/aim>.

## [3.0.0] - Unreleased

### Added

- Python package `uim` (distribution `user-interface-metrics`) with a command line interface (`uim`), a Python API (`uim.evaluate`), and a FastAPI server with REST and WebSocket endpoints.
- Mobile GUI type with a 390 × 844 viewport for capture, normalization, and metrics ([aalto-ui/aim#11](https://github.com/aalto-ui/aim/issues/11)).
- DOM snapshots of captured pages and five DOM metrics: m32 target size, m33 text size, m34 mobile viewport and reflow, m35 readability, and m36 text contrast.
- Five image metrics: m26 mirror symmetry and m27 quadtree decomposition, based on [aalto-ui/aim#75](https://github.com/aalto-ui/aim/pull/75) and [aalto-ui/aim#77](https://github.com/aalto-ui/aim/pull/77) by Amir Hossein Kargaran with corrections; m28 layout aesthetics after Ngo et al. (2003); m29 fractal dimension; and m31 image-based text contrast.
- `uim capture` for screenshots and DOM snapshots, and `uim evaluate --dom` to evaluate stored captures.
- `uim batch` with resumption by file name, parallel workers, and error columns per metric.
- `uim download-models` with SHA-256 verification of all model weights.
- One `metadata.json` per metric with references and DOIs, and a generated metrics reference.
- Reference histograms at `GET /api/reference/{result_id}` and a percentile for each result.
- Docker image with Chromium, GitHub Actions CI, Dependabot, and a documentation site.
- `UIM_WARM_UP` loads the OCR models when the server starts, and `UIM_OCR_THREADS` sets the number of OCR threads.
- Scripts to reproduce the case studies (`scripts/case_studies.py`), recompute reference data (`scripts/update_reference.py`), and verify metric references against their DOI records (`scripts/check_references.py`).

### Changed

- Playwright replaces Selenium and ChromeDriver for URL capture.
- RapidOCR on ONNX Runtime replaces PaddleOCR in the GUI element detection. On the test screenshots, m21 changes by up to 9 alignment points and m22 by up to 0.055. m24 is unchanged.
- Faster metrics, as median time on the aalto.fi test screenshot: m6 from 7.7 s to 0.07 s, m10 from 2.6 s to 0.19 s, m11 from 0.40 s to 0.05 s, m12 from 41 s to 0.14 s, m16 from 1.2 s to 0.06 s, m19 from 40 s to 0.14 s, m20 from 316 s to 1.4 s, and m23 from 1.0 s to 0.5 s.
- GUI element detection takes 1.8 s instead of 8.8 s once the OCR engine is loaded. The component detection and merge stages are vectorized and give identical output.
- All image metrics except m9, m21, m22, and m30 accept mobile GUIs.
- m20 resolves exact ties between harmonic templates deterministically.
- `import uim` no longer imports pandas, which reduces the import time from 1.3 s to 0.3 s.
- NIMA (m18) runs on PyTorch with CPU inference by default, which reproduces the AIM 2 values.
- FastAPI replaces Tornado. The server stores inputs and results as files when `UIM_STORE_DIR` is set and needs no MongoDB.
- The frontend uses Vue 3, Vite, and Chart.js 4. It offers a GUI type selector, exports results as JSON and CSV, and keeps partial results after errors.
- UIM requires Python 3.12 or newer and supports NumPy 2.
- Image metrics report percentiles and labels for desktop GUIs only, because the reference data and label ranges come from desktop screenshots.
- The result IDs of m30 are consecutive (`m30_0` to `m30_5`). AIM 2 skipped `m30_1`.

### Fixed

- The frontend validates URLs, file types, file sizes, and image dimensions before upload and shows server errors ([aalto-ui/aim#43](https://github.com/aalto-ui/aim/issues/43)).
- The y-axis maximum of reference histograms is 1.2 times the highest bin, rounded up ([aalto-ui/aim#53](https://github.com/aalto-ui/aim/issues/53)).
- Reference histograms render for every result that has reference data ([aalto-ui/aim#54](https://github.com/aalto-ui/aim/issues/54)).
- The Docker image builds again ([aalto-ui/aim#87](https://github.com/aalto-ui/aim/issues/87)).
- The batch evaluator resumes by file name. AIM 2 skipped the first files of an unsorted folder listing.
- m16 converted hue with a factor of 359/255 instead of 360/255. Mean hue changes by up to 3.24 degrees.
- m12 counted the seed color of a cluster twice and raised `IndexError` for GUIs without a color above the size threshold. m19 changes by up to 0.059 as a consequence.
- m5 and m6 returned NaN under NumPy 2 for images whose edge count does not change between thresholds. They return 0, as AIM 2 did under NumPy 1.
- GUI element detection labeled filled regions as blocks under NumPy 2 because of an integer overflow. On the mobile aalto.fi test screenshot, it found 51 instead of 17 elements.
- m21 failed on GUIs without segments, and m22 wrapped negative coordinates to the opposite border.
- m8 stored image pyramids in class attributes, so concurrent evaluations overwrote each other.
- All metrics composite transparent pixels on white. AIM 2 dropped the alpha channel in most metrics, so transparent pixels counted with their stored color.
- The batch evaluator keeps NumPy results. AIM 2 dropped values whose type was not exactly `float` or `int`.

### Removed

- MongoDB, mongo-express, the Selenium screenshot tool, the webpack build, and the AIM branding of the web application. The application credits AIM in its footer.
