# Installation

UIM requires Python 3.12 or newer and is tested on Python 3.12 to 3.15. It runs on Linux, macOS, and Windows.

## From PyPI

```sh
pip install "user-interface-metrics[all]"
playwright install chromium
```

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
| `segmentation` | GUI element detection for metrics that need segments | RapidOCR, OpenVINO |
| `ml` | NIMA (m18 and m42), UMSI (m9), and MD-EAM (m30) | PyTorch, pyfive |
| `text` | Readability (m35) | textstat |
| `server` | Web application | FastAPI, Uvicorn, plus `capture` |
| `standards` | CSS selectors in the [domain standards checks](standards.md) | Beautiful Soup, Soup Sieve |
| `all` | All of the above | |

A metric whose dependencies are missing reports an error that names the extra to install. The other metrics still run.

The web application computes the metrics that need segments only if the `segmentation` extra is installed. The Docker image installs both extras.

On Python 3.15, the `segmentation` extra builds pyclipper, a dependency of RapidOCR, from source, because pyclipper 1.4.0 has no wheels for Python 3.15 ([fonttools/pyclipper#68](https://github.com/fonttools/pyclipper/pull/68)). The build needs a C++ compiler: the Microsoft C++ Build Tools on Windows, the Xcode command line tools on macOS, or g++ on Linux.

## Browser for URL capture

URL capture uses Chromium through Playwright. `playwright install chromium` downloads a Chromium build that matches the installed Playwright version. To use an installed Google Chrome instead, pass `--browser-channel chrome` on the command line or set `UIM_BROWSER_CHANNEL=chrome`.

## Model weights

NIMA, UMSI, and MD-EAM need pretrained weights (about 290 MB in total). UIM downloads them on first use from the AIM repository and from idealo/image-quality-assessment (m42) at pinned commits and verifies their SHA-256 checksums. To download them in advance, run:

```sh
uim download-models
```

The weights are stored in the user cache folder. Set `UIM_WEIGHTS_DIR` to use another folder, for example a shared cache on a cluster.

OpenVINO runs the text detection of the segmentation extra. By default, OpenVINO sends a usage event to Google Analytics when it is imported and stores a client ID in the user profile. UIM sets `OPENVINO_TELEMETRY_OPTOUT=1` before it imports OpenVINO, unless the variable is already set. With this setting, OpenVINO sends nothing and writes no files. UIM itself collects no usage data.

PyTorch installs CUDA builds on Linux by default. CPU builds are smaller and reproduce the AIM reference values exactly:

```sh
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

## Dictionary for m35

m35 counts syllables with the CMU Pronouncing Dictionary. textstat downloads it from the [NLTK data repository](https://github.com/nltk/nltk_data) when m35 first computes a score. To download it in advance, for example for offline use, run:

```sh
python -m nltk.downloader cmudict
```

## Docker

The Docker image contains the web application, Chromium, and the `server` and `text` extras:

```sh
docker compose up --build
```

The application is then available at <http://localhost:8888>. To include the deep learning metrics, set the build argument `UIM_EXTRAS=server,text,ml` in `compose.yaml`. Settings are read from a `.env` file; `.env.example` documents all of them.
