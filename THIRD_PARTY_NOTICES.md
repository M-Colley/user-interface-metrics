# Third-party notices

UIM is released under the MIT License (see `LICENSE`). It contains or downloads the following third-party code, models, and data. Each item keeps its own license.

## Code derived from AIM

All metrics m1 to m25, the segmentation pipeline, and the reference data set ALEXA_500 come from Aalto Interface Metrics (AIM), https://github.com/aalto-ui/aim, MIT License, Copyright (c) 2018-present, User Interfaces group, Aalto University. The imported snapshot is upstream commit `89cee07f5809a7fb26d11d16822ed0738318b377`. The metrics m26 and m27 build on the open AIM pull requests [#75](https://github.com/aalto-ui/aim/pull/75) and [#77](https://github.com/aalto-ui/aim/pull/77) by Amir Hossein Kargaran, contributed under the same license. UIM implements `m30/m30_mdeam.py` itself. `m30/multiduration_models.py` is a PyTorch port of the AIM file of the same name. The AIM file derives from `src/multiduration_models.py` of https://github.com/diviz-mit/multiduration-saliency. That repository has no license. Its authors hold all rights, so the MIT License of AIM does not cover their code. The m30 checkpoint also comes from AIM (see Model weights).

## Code adapted from other projects

| Component | Used in | Source | License |
| --- | --- | --- | --- |
| UIED GUI element detection (Xie et al., 2020) | `uim.segmentation`, m25 | https://github.com/MulongXie/UIED | Apache-2.0 |
| Color vision deficiency matrices (Machado et al., 2009) | m23 | https://github.com/colour-science/colour | BSD-3-Clause |
| Color vision deficiency simulation | m23 | https://github.com/DaltonLens/DaltonLens-Python | MIT |
| Xception architecture (Chollet, 2017) | m9, m30 | https://github.com/fchollet/deep-learning-models | MIT |
| DenseNet-121 architecture (Huang et al., 2017), `m18/densenet.py` | m18 | https://github.com/pytorch/vision | BSD-3-Clause, Copyright (c) Soumith Chintala 2016 |
| Visual clutter (Rosenholtz et al., 2007), Python port | m7, m8 | https://github.com/kargaranamir/visual-clutter | MIT |

## Model weights

Weights are not part of the package. `uim download-models` downloads them from the AIM repository (m9, m18, and m30) and from idealo/image-quality-assessment (m42) at pinned commits and verifies their SHA-256 checksums (see `src/uim/weights.py`).

| Model | Used in | Origin | License |
| --- | --- | --- | --- |
| NIMA, DenseNet-121 backbone (Talebi and Milanfar, 2018), trained on AVA (Murray et al., 2012) | m18 | https://github.com/huangeddie/ML-Aesthetics-NIMA (`weights/dense121_all.pt`), also in its fork https://github.com/delldu/ImageNima. Added to AIM in 2022 by a contributor who did not author the weights. | no license file; all rights reserved by the author |
| UMSI, Xception backbone (Fosco et al., 2020) | m9 | https://github.com/diviz-mit/predimportance-public | custom license of MIT and Adobe: non-commercial research use only |
| MD-EAM (Wang, Bâce, and Bulling, 2023), multi-duration architecture of Fosco et al. (2020), fine-tuned on MASSVIS-MDEFD, derived from MASSVIS | m30 | Added to https://github.com/aalto-ui/aim by Yao Wang in June 2023 (commit d5b53bb) | not stated by the authors, who publish their code under GPLv3 in DaRUS (https://doi.org/10.18419/DARUS-3361) without the checkpoint; MASSVIS images and annotations are for research and educational use only |
| NIMA, MobileNet backbone (Talebi and Milanfar, 2018; Howard et al., 2017), trained on AVA (Murray et al., 2012) by idealo | m42 | https://github.com/idealo/image-quality-assessment | Apache-2.0 |
| RapidOCR text detection and recognition models, converted from PaddleOCR models by the PaddlePaddle authors (Baidu) | `uim.segmentation` | https://github.com/RapidAI/RapidOCR, https://github.com/PaddlePaddle/PaddleOCR | Apache-2.0 |

The AVA photographs that the m18 and m42 weights were trained on are copyrighted by their photographers. UIM neither contains nor downloads them. The Apache-2.0 license of the m42 weights does not settle the terms of AVA.

## Data from publications

m10 uses the CIE 1931 xyY coordinates of Table S1 and the mean preference ratings of Fig. 1C of Palmer and Schloss (2010), PNAS 107(19), https://doi.org/10.1073/pnas.0906172107. UIM transcribed the coordinates and digitized the ratings from the figure (`src/uim/metrics/m10/palmer_schloss_2010.csv`, `scripts/digitize_m10_ratings.py`).

## Data from public authorities

`medical.tall_man` uses the established drug names and tall man forms of the FDA Name Differentiation Project (content current as of 2026-06-12), https://www.fda.gov/drugs/medication-errors-related-cder-regulated-drug-products/fda-name-differentiation-project. The list is a work of the U.S. government and in the public domain (`src/uim/standards/data/fda_tall_man.json`).

The domain standards rules cite clauses of standards, regulations, and guidelines and quote at most 15 words of copyrighted sources. UIM contains no other text or data from these sources. `docs/standards.md` lists the sources and their terms.

## Restrictions

The MIT License of UIM covers code whose authors licensed it under MIT or compatible terms. Four components of three metrics carry stronger restrictions:

- The UMSI weights (m9) are licensed for non-commercial research only.
- The NIMA weights (m18) have no license. Their author holds all rights. AIM redistributes them, but the contributor who added them did not author them, so the MIT License of AIM does not cover them.
- The authors of MD-EAM (m30) have not stated a license for its checkpoint. Yao Wang added the checkpoint to AIM in June 2023. The authors publish their code under GPLv3 without the checkpoint. The checkpoint was trained on data derived from MASSVIS, whose images and annotations are for research and educational use only.
- The model code of MD-EAM (m30), `m30/multiduration_models.py`, derives from diviz-mit/multiduration-saliency. That repository has no license.

Commercial use of these metrics requires permission from the respective authors. Their `metadata.json` files set `commercial_use` to false, and `--commercial-only` excludes them. All other metrics, the segmentation pipeline, the CLI, the server, and the frontend have permissive licenses.

## Frontend

The frontend depends on Vue, Vite, Chart.js, vue-chartjs, and Bootstrap (all MIT). `frontend/package-lock.json` lists the exact versions.
