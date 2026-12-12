# User Interface Metrics (UIM)

[![CI](https://github.com/M-Colley/user-interface-metrics/actions/workflows/ci.yml/badge.svg)](https://github.com/M-Colley/user-interface-metrics/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/M-Colley/user-interface-metrics/blob/main/LICENSE)
[![PyPI](https://img.shields.io/pypi/v/user-interface-metrics)](https://pypi.org/project/user-interface-metrics/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25044837.svg)](https://doi.org/10.5281/zenodo.25044837)

User Interface Metrics (UIM) is the successor of [Aalto Interface Metrics (AIM)](https://github.com/aalto-ui/aim) by the User Interfaces group at Aalto University (Oulasvirta et al., 2018). UIM computes quantitative metrics of graphical user interfaces (GUIs) from screenshots and live web pages. The metrics cover visual complexity, color perception, aesthetics, visual saliency, accessibility, and consistency. UIM reports each numeric result with its percentile in a reference dataset. By default, the reference datasets contain 700 desktop and 699 mobile home pages sampled from the Tranco list of popular domains in December 2026.

UIM keeps all AIM metrics and the AIM reference set. Each metric's documentation cites the publication that defines it.

## What is new compared to AIM

UIM 3.0 builds on AIM 2 at upstream commit [89cee07](https://github.com/aalto-ui/aim/commit/89cee07f5809a7fb26d11d16822ed0738318b377) (June 2023).

- **Package:** UIM is a Python package with a command line interface, a Python API, and a web application (FastAPI and Vue 3). The web application needs no database.
- **Mobile GUIs:** UIM evaluates mobile GUIs at 390 × 844 CSS pixels next to desktop GUIs at 1280 × 800 CSS pixels ([aalto-ui/aim#11](https://github.com/aalto-ui/aim/issues/11)).
- **16 new metrics:** m26 to m29 measure mirror symmetry, quadtree decomposition, layout aesthetics (Ngo et al.), and fractal dimension. m31 measures text contrast in the image. The DOM metrics m32 to m41 check target size, text size, text contrast, reflow, and readability against the Web Content Accessibility Guidelines (WCAG) 2.2. They also rate icons, links and states that differ only in color, the number of button sizes, alignment, and the consistency of abbreviations. m42 predicts aesthetic quality with the NIMA weights of idealo (Apache-2.0).
- **Domain standards:** optional rules check captured pages against clauses of medical, automotive, aviation, military, nuclear, space, maritime, and accessibility standards. Each rule cites the version and clause of its source ([Domain standards](https://m-colley.github.io/user-interface-metrics/standards/)).
- **Checks across pages:** `uim consistency` compares several pages of one interface: button and field sizes, the positions of repeated landmarks, the content grid, the order of navigation links, the names of repeated components, and abbreviations.
- **Corrected values:** bug fixes change the values of several AIM metrics, for example m12, m16, and m19, and of the GUI element detection under NumPy 2. m1 measures a canonical PNG encoding.
- **Speed:** vectorized code speeds up eight metrics. m20 takes 1.4 s (AIM 2: 316 s).
- **Dependencies:** UIM runs on Python 3.12 to 3.15 with NumPy 2. Playwright replaces Selenium and ChromeDriver. RapidOCR on OpenVINO replaces PaddlePaddle, which fixes the Docker build ([aalto-ui/aim#87](https://github.com/aalto-ui/aim/issues/87)). PyTorch replaces TensorFlow 1 and Keras 2.
- **Reproducibility:** a lock file pins all dependencies. Reports record the versions of Python and of the packages that can change metric values. `uim download-models` verifies the model weights.
- **Web application:** the web application validates image size and type before upload and shows server errors ([aalto-ui/aim#43](https://github.com/aalto-ui/aim/issues/43)). Reference histograms always render and scale their y-axis to the data ([aalto-ui/aim#53](https://github.com/aalto-ui/aim/issues/53), [aalto-ui/aim#54](https://github.com/aalto-ui/aim/issues/54)).
- **Documentation:** a metrics reference with score ranges and citations, a migration guide, and case studies of GOV.UK, Wikipedia, and OpenStreetMap.

[CHANGELOG.md](https://github.com/M-Colley/user-interface-metrics/blob/main/CHANGELOG.md) lists all changes, including each bug fix and its effect on metric values. The [migration guide](https://m-colley.github.io/user-interface-metrics/migration/) maps AIM 2 commands and results to UIM.

## Installation

UIM requires Python 3.12 or newer and is tested on Python 3.12 to 3.15. Install it from PyPI:

```sh
pip install "user-interface-metrics[all]"
playwright install chromium
```

For development, install it from a clone of this repository:

```sh
git clone https://github.com/M-Colley/user-interface-metrics.git
cd user-interface-metrics
pip install -e ".[all]"
playwright install chromium
```

The base package computes all image metrics that need no deep learning. Optional extras add the remaining features:

| Extra | Adds | Dependencies |
| --- | --- | --- |
| `capture` | Screenshots and DOM snapshots of URLs | Playwright |
| `segmentation` | GUI element detection for metrics that need segments | RapidOCR, OpenVINO |
| `ml` | NIMA (m18 and m42), UMSI (m9), and MD-EAM (m30) | PyTorch, pyfive |
| `text` | Readability (m35) | textstat |
| `server` | Web application | FastAPI, Uvicorn, plus `capture` and `segmentation` |
| `standards` | CSS selectors in the [domain standards checks](https://m-colley.github.io/user-interface-metrics/standards/) | Beautiful Soup, Soup Sieve |
| `all` | All of the above | |

The deep learning metrics download their weights (about 290 MB) on first use. `uim download-models` downloads and verifies them in advance.

## Quick start

Command line:

```sh
uim metrics                                    # list the metrics
uim evaluate screenshot.png -m m1,m4,m13       # evaluate a screenshot
uim evaluate https://example.org --gui-type mobile -o report.json
uim batch screenshots/ -o results/ --jobs 4    # evaluate a folder
uim consistency https://example.org https://example.org/about   # compare pages
uim serve --frontend-dir frontend/dist         # start the web application
```

Python:

```python
import uim

report = uim.evaluate(url="https://example.org", gui_type="mobile")
for metric in report.metrics.values():
    for result in metric.results:
        print(result.id, result.name, result.value, result.percentile)
```

Docker:

```sh
docker compose up --build    # then open http://localhost:8888
```

## Metrics

<!-- metrics:start -->
| ID | Metric | Category | Input | GUI types | Speed | License |
| --- | --- | --- | --- | --- | --- | --- |
| m1 | [PNG file size](https://m-colley.github.io/user-interface-metrics/metrics/#m1-png-file-size) | Color Perception | Image | desktop, mobile | fast | MIT |
| m2 | [JPEG file size](https://m-colley.github.io/user-interface-metrics/metrics/#m2-jpeg-file-size) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m3 | [Distinct RGB values](https://m-colley.github.io/user-interface-metrics/metrics/#m3-distinct-rgb-values) | Color Perception | Image | desktop, mobile | fast | MIT |
| m4 | [Contour density](https://m-colley.github.io/user-interface-metrics/metrics/#m4-contour-density) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m5 | [Figure-ground contrast](https://m-colley.github.io/user-interface-metrics/metrics/#m5-figure-ground-contrast) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m6 | [Contour congestion](https://m-colley.github.io/user-interface-metrics/metrics/#m6-contour-congestion) | Perceptual Fluency | Image | desktop, mobile | medium | MIT |
| m7 | [Subband entropy](https://m-colley.github.io/user-interface-metrics/metrics/#m7-subband-entropy) | Perceptual Fluency | Image | desktop, mobile | medium | MIT |
| m8 | [Feature congestion](https://m-colley.github.io/user-interface-metrics/metrics/#m8-feature-congestion) | Perceptual Fluency | Image | desktop, mobile | medium | MIT |
| m9 | [UMSI (Unified Model of Saliency and Importance)](https://m-colley.github.io/user-interface-metrics/metrics/#m9-umsi-unified-model-of-saliency-and-importance) | Perceptual Fluency | Image | desktop | medium | NOASSERTION, no commercial use |
| m10 | [Color preference](https://m-colley.github.io/user-interface-metrics/metrics/#m10-color-preference) | Color Perception | Image | desktop, mobile | fast | MIT |
| m11 | [Static clusters](https://m-colley.github.io/user-interface-metrics/metrics/#m11-static-clusters) | Color Perception | Image | desktop, mobile | fast | MIT |
| m12 | [Dynamic clusters](https://m-colley.github.io/user-interface-metrics/metrics/#m12-dynamic-clusters) | Color Perception | Image | desktop, mobile | medium | MIT |
| m13 | [Luminance standard deviation](https://m-colley.github.io/user-interface-metrics/metrics/#m13-luminance-standard-deviation) | Color Perception | Image | desktop, mobile | fast | MIT |
| m14 | [LAB average and standard deviation](https://m-colley.github.io/user-interface-metrics/metrics/#m14-lab-average-and-standard-deviation) | Color Perception | Image | desktop, mobile | fast | MIT |
| m15 | [Colorfulness (Hasler and Süsstrunk)](https://m-colley.github.io/user-interface-metrics/metrics/#m15-colorfulness-hasler-and-susstrunk) | Color Perception | Image | desktop, mobile | fast | MIT |
| m16 | [HSV average and standard deviation](https://m-colley.github.io/user-interface-metrics/metrics/#m16-hsv-average-and-standard-deviation) | Color Perception | Image | desktop, mobile | fast | MIT |
| m17 | [Distinct values of Hue, Saturation, and Value](https://m-colley.github.io/user-interface-metrics/metrics/#m17-distinct-values-of-hue-saturation-and-value) | Color Perception | Image | desktop, mobile | fast | MIT |
| m18 | [NIMA (Neural IMage Assessment)](https://m-colley.github.io/user-interface-metrics/metrics/#m18-nima-neural-image-assessment) | Aesthetics | Image | desktop, mobile | fast | NOASSERTION, no commercial use |
| m19 | [Distinct RGB values per dynamic cluster](https://m-colley.github.io/user-interface-metrics/metrics/#m19-distinct-rgb-values-per-dynamic-cluster) | Color Perception | Image | desktop, mobile | medium | MIT |
| m20 | [Color harmony](https://m-colley.github.io/user-interface-metrics/metrics/#m20-color-harmony) | Color Perception | Image | desktop, mobile | slow | MIT |
| m21 | [Grid quality](https://m-colley.github.io/user-interface-metrics/metrics/#m21-grid-quality) | Perceptual Fluency | Image + segments | desktop | fast | MIT AND Apache-2.0 |
| m22 | [White space](https://m-colley.github.io/user-interface-metrics/metrics/#m22-white-space) | Perceptual Fluency | Image + segments | desktop | fast | MIT AND Apache-2.0 |
| m23 | [Color blindness](https://m-colley.github.io/user-interface-metrics/metrics/#m23-color-blindness) | Accessibility | Image | desktop, mobile | fast | MIT AND BSD-3-Clause |
| m24 | [AIM legacy segmentation](https://m-colley.github.io/user-interface-metrics/metrics/#m24-aim-legacy-segmentation) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m25 | [UIED segmentation](https://m-colley.github.io/user-interface-metrics/metrics/#m25-uied-segmentation) | Perceptual Fluency | Image + segments | desktop, mobile | fast | MIT AND Apache-2.0 |
| m26 | [Mirror symmetry (contour pixel)](https://m-colley.github.io/user-interface-metrics/metrics/#m26-mirror-symmetry-contour-pixel) | Perceptual Fluency | Image | desktop, mobile | fast | MIT |
| m27 | [Quadtree decomposition](https://m-colley.github.io/user-interface-metrics/metrics/#m27-quadtree-decomposition) | Aesthetics | Image | desktop, mobile | medium | MIT |
| m28 | [Layout aesthetics (Ngo et al.)](https://m-colley.github.io/user-interface-metrics/metrics/#m28-layout-aesthetics-ngo-et-al) | Aesthetics | Image + segments | desktop, mobile | fast | MIT AND Apache-2.0 |
| m29 | [Fractal dimension](https://m-colley.github.io/user-interface-metrics/metrics/#m29-fractal-dimension) | Aesthetics | Image | desktop, mobile | fast | MIT |
| m30 | [MD-EAM (Multi-Duration Element Attention Model)](https://m-colley.github.io/user-interface-metrics/metrics/#m30-md-eam-multi-duration-element-attention-model) | Perceptual Fluency | Image | desktop | medium | NOASSERTION, no commercial use |
| m31 | [Text contrast (image-based)](https://m-colley.github.io/user-interface-metrics/metrics/#m31-text-contrast-image-based) | Accessibility | Image + segments | desktop, mobile | fast | MIT AND Apache-2.0 |
| m32 | [Target size](https://m-colley.github.io/user-interface-metrics/metrics/#m32-target-size) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m33 | [Text size](https://m-colley.github.io/user-interface-metrics/metrics/#m33-text-size) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m34 | [Mobile viewport and reflow](https://m-colley.github.io/user-interface-metrics/metrics/#m34-mobile-viewport-and-reflow) | Accessibility | URL (DOM) | mobile | fast | MIT |
| m35 | [Readability](https://m-colley.github.io/user-interface-metrics/metrics/#m35-readability) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m36 | [Text contrast (DOM-based)](https://m-colley.github.io/user-interface-metrics/metrics/#m36-text-contrast-dom-based) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m37 | [Icons](https://m-colley.github.io/user-interface-metrics/metrics/#m37-icons) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m38 | [Use of color](https://m-colley.github.io/user-interface-metrics/metrics/#m38-use-of-color) | Accessibility | URL (DOM) | desktop, mobile | fast | MIT |
| m39 | [Component consistency](https://m-colley.github.io/user-interface-metrics/metrics/#m39-component-consistency) | Consistency | URL (DOM) | desktop, mobile | fast | MIT |
| m40 | [Alignment](https://m-colley.github.io/user-interface-metrics/metrics/#m40-alignment) | Consistency | URL (DOM) | desktop, mobile | fast | MIT |
| m41 | [Abbreviation consistency](https://m-colley.github.io/user-interface-metrics/metrics/#m41-abbreviation-consistency) | Consistency | URL (DOM) | desktop, mobile | fast | MIT |
| m42 | [NIMA aesthetics (MobileNet)](https://m-colley.github.io/user-interface-metrics/metrics/#m42-nima-aesthetics-mobilenet) | Aesthetics | Image | desktop, mobile | fast | MIT AND Apache-2.0 |
<!-- metrics:end -->

## Documentation

The documentation at <https://m-colley.github.io/user-interface-metrics/> covers installation, usage, the web API, the methods behind capture and normalization, the full metrics reference with score ranges and citations, the domain standards checks, and case studies of three websites.

## Citation

If you use UIM, cite the version you used ([CITATION.cff](https://github.com/M-Colley/user-interface-metrics/blob/main/CITATION.cff)), the AIM paper, and the publications of the metrics you report. The metrics reference lists them. The entry below cites UIM 3.1.0. The DOI [10.5281/zenodo.25044837](https://doi.org/10.5281/zenodo.25044837) resolves to the latest version, and its Zenodo page lists the DOI of each version.

```bibtex
@software{colley2026uim,
  author  = {Colley, Mark},
  title   = {User Interface Metrics (UIM)},
  version = {3.1.0},
  year    = {2026},
  doi     = {10.5281/zenodo.25049308},
  url     = {https://github.com/M-Colley/user-interface-metrics},
  license = {MIT}
}

@inproceedings{oulasvirta2018aim,
  author    = {Oulasvirta, Antti and De Pascale, Samuli and Koch, Janin and Langerak, Thomas and Jokinen, Jussi and Todi, Kashyap and Laine, Markku and Kristhombuge, Manoj and Zhu, Yuxi and Miniukovich, Aliaksei and Palmas, Gregorio and Weinkauf, Tino},
  title     = {Aalto Interface Metrics (AIM): A Service and Codebase for Computational GUI Evaluation},
  booktitle = {Adjunct Proceedings of the 31st Annual ACM Symposium on User Interface Software and Technology},
  series    = {UIST '18 Adjunct},
  pages     = {16--19},
  year      = {2018},
  publisher = {ACM},
  doi       = {10.1145/3266037.3266087}
}
```

## License

UIM is released under the [MIT License](https://github.com/M-Colley/user-interface-metrics/blob/main/LICENSE). The copyright of the AIM code remains with the User Interfaces group at Aalto University. [THIRD_PARTY_NOTICES.md](https://github.com/M-Colley/user-interface-metrics/blob/main/THIRD_PARTY_NOTICES.md) lists the licenses of adapted code and of the model weights, which UIM downloads separately.
