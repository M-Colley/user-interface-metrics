# Installation

UIM requires Python 3.12 or newer. It runs on Linux, macOS, and Windows.

## From source

```sh
git clone https://github.com/M-Colley/user-interface-metrics.git
cd user-interface-metrics
pip install -e ".[all]"
playwright install chromium
```

With [uv](https://docs.astral.sh/uv/), `uv sync --all-extras` creates a virtual environment with all extras and the development tools.

## Optional extras

The base package computes all image metrics that need no deep learning. Extras add the remaining features:

| Extra | Adds | Dependencies |
| --- | --- | --- |
| `capture` | Screenshots and DOM snapshots of URLs | Playwright |
| `segmentation` | GUI element detection for metrics that need segments | RapidOCR, ONNX Runtime |
| `ml` | NIMA (m18), UMSI (m9), and MD-EAM (m30) | PyTorch, Keras 3 |
| `text` | Readability (m35) | textstat |
| `server` | Web application | FastAPI, Uvicorn, plus `capture` and `segmentation` |
| `all` | All of the above | |

A metric whose dependencies are missing reports an error that names the extra to install. The other metrics still run.

## Browser for URL capture

URL capture uses Chromium through Playwright. `playwright install chromium` downloads a Chromium build that matches the installed Playwright version. To use an installed Google Chrome instead, pass `--browser-channel chrome` on the command line or set `UIM_BROWSER_CHANNEL=chrome`.

## Model weights

NIMA, UMSI, and MD-EAM need pretrained weights (about 270 MB in total). UIM downloads them on first use from the AIM repository at a pinned commit and verifies their SHA-256 checksums. To download them in advance, run:

```sh
uim download-models
```

The weights are stored in the user cache folder. Set `UIM_WEIGHTS_DIR` to use another folder, for example a shared cache on a cluster.

PyTorch installs CUDA builds on Linux by default. CPU builds are smaller and reproduce the AIM reference values exactly:

```sh
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

## Docker

The Docker image contains the web application, Chromium, and the `server` and `text` extras:

```sh
docker compose up --build
```

The application is then available at <http://localhost:8888>. To include the deep learning metrics, set the build argument `UIM_EXTRAS=server,text,ml` in `compose.yaml`. Settings are read from a `.env` file; `.env.example` documents all of them.
