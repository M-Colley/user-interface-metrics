# Third-party notices

UIM is released under the MIT License (see `LICENSE`). It contains or downloads the following third-party code, models, and data. Each item keeps its own license.

## Code derived from AIM

All metrics m1 to m25 and m30, the segmentation pipeline, and the reference data set ALEXA_500 come from Aalto Interface Metrics (AIM), https://github.com/aalto-ui/aim, MIT License, Copyright (c) 2018-present, User Interfaces group, Aalto University. The imported snapshot is upstream commit `89cee07f5809a7fb26d11d16822ed0738318b377`. The metrics m26 and m27 build on the open AIM pull requests [#75](https://github.com/aalto-ui/aim/pull/75) and [#77](https://github.com/aalto-ui/aim/pull/77) by Amir Hossein Kargaran, contributed under the same license.

## Code adapted from other projects

| Component | Used in | Source | License |
| --- | --- | --- | --- |
| UIED GUI element detection (Xie et al., 2020) | `uim.segmentation`, m25 | https://github.com/MulongXie/UIED | Apache-2.0 |
| Color vision deficiency matrices (Machado et al., 2009) | m23 | https://github.com/color-science/color | BSD-3-Clause |
| Color vision deficiency simulation | m23 | https://github.com/DaltonLens/DaltonLens-Python | BSD-2-Clause |
| Color harmonization (Cohen-Or et al., 2006) | m20 | https://github.com/tartarskunk/ColorHarmonization | see source repository |
| Xception architecture (Chollet, 2017) | m30 | https://github.com/fchollet/deep-learning-models | MIT |
| Color preference data (WAVE) | m10 | https://github.com/SchlossVRL/ColorConceptAssociations, https://github.com/SchlossVRL/coloremoblues | see source repositories |

## Model weights

Weights are not part of the package. `uim download-models` downloads them from the AIM repository at the pinned commit and verifies their SHA-256 checksums (see `src/uim/weights.py`).

| Model | Used in | Origin | License |
| --- | --- | --- | --- |
| NIMA, DenseNet-121 backbone (Talebi and Milanfar, 2018) | m18 | https://github.com/delldu/ImageNima | see source repository |
| UMSI, Xception backbone (Fosco et al., 2020) | m9 | https://github.com/diviz-mit/predimportance-public | see source repository |
| MD-EAM (Fosco et al., 2020) | m30 | https://github.com/diviz-mit/multiduration-saliency | see source repository |
| RapidOCR text detection and recognition models (converted from PaddleOCR) | `uim.segmentation` | https://github.com/RapidAI/RapidOCR | Apache-2.0 |

## Frontend

The frontend depends on Vue, Vite, Chart.js, vue-chartjs, and Bootstrap (all MIT). `frontend/package-lock.json` lists the exact versions.
