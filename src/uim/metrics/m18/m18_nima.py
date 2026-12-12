#!/usr/bin/env python

"""
Metric:
    NIMA (Neural IMage Assessment)


Description:
    The predicted technical and aesthetic qualities of images.


Source:
    Weights dense121_all.pt from
    https://github.com/huangeddie/ML-Aesthetics-NIMA (no license). The
    repository delldu/ImageNima is a fork of it.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Talebi, H. and Milanfar, P. (2018). NIMA: Neural Image Assessment.
        IEEE Transactions on Image Processing, 27(8), 3998-4011.
        doi: https://doi.org/10.1109/TIP.2018.2831899


Change log:
    v3.0 (2026-12-09, UIM, Mark Colley)
      * Load the model lazily on first use (v2 loaded it at import time)
      * Download and verify weights via uim.weights (no files in the source tree)
      * torch.load(weights_only=True); pure torch DenseNet-121 (no torchvision)
      * Inference under torch.inference_mode(); device from $UIM_DEVICE (default CPU)

    V2.0 (2022-06-16)
      * Change Model

    v1.0 (2022-06-05)
      * Initial implementation
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

import functools
import os
import threading
from typing import Any

import numpy as np
import torch
from PIL import Image
from torch import nn

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface
from uim.metrics.m18.densenet import densenet121
from uim.weights import fetch

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__version__ = "3.0"

# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------

_NUM_CLASSES: int = 10
_INPUT_SIZE: int = 224
_LOCK = threading.Lock()


def _preprocess(image: Image.Image) -> torch.Tensor:
    """
    Scale the smaller image edge to 224 pixels (bilinear, keeping the aspect
    ratio), keep the center square, and convert to a float tensor in [0, 1]
    with shape (3, 224, 224). The model only accepts square inputs. For a
    1280 x 800 screenshot, the central 800 x 800 region is evaluated.
    """
    width, height = image.size
    short, long = (width, height) if width <= height else (height, width)
    new_long = int(_INPUT_SIZE * long / short)
    size = (_INPUT_SIZE, new_long) if width <= height else (new_long, _INPUT_SIZE)
    image = image.resize(size, Image.Resampling.BILINEAR)
    left = int(round((size[0] - _INPUT_SIZE) / 2.0))
    top = int(round((size[1] - _INPUT_SIZE) / 2.0))
    image = image.crop((left, top, left + _INPUT_SIZE, top + _INPUT_SIZE))
    return torch.from_numpy(np.asarray(image, dtype=np.float32) / 255.0).permute(2, 0, 1)


def _device() -> torch.device:
    requested = os.environ.get("UIM_DEVICE")
    if requested:
        return torch.device(requested)
    # CPU by default: it reproduces the AIM 2 reference values exactly. CUDA
    # kernels change the scores by up to about 2e-3 (set UIM_DEVICE=cuda).
    return torch.device("cpu")


@functools.cache
def _model() -> tuple[nn.Module, torch.device]:
    """DenseNet-121 with a 10-class softmax head, weights from huangeddie/ML-Aesthetics-NIMA."""
    with _LOCK:
        model = densenet121()
        # torchvision types the DenseNet head as Linear; the replacement is a Sequential
        model.classifier = nn.Sequential(  # ty: ignore[invalid-assignment]
            nn.Linear(model.classifier.in_features, _NUM_CLASSES), nn.Softmax(dim=1)
        )
        state_dict = torch.load(fetch("nima"), map_location="cpu", weights_only=True)
        model.load_state_dict(state_dict)
        device = _device()
        model = model.to(device).eval()
    return model, device


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: NIMA (Neural IMage Assessment).
    """

    @staticmethod
    def execute_metric(
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
    ) -> list[int | float | str] | None:
        """
        Execute the metric.

        Args:
            gui_image: GUI image (PNG) encoded in Base64

        Kwargs:
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            gui_segments: GUI segments (defaults to None)
            gui_url: GUI URL (defaults to None)

        Returns:
            Results (list of measures)
            - NIMA mean score (float, [1, 10])
            - NIMA standard deviation score (float, [0, +inf))
        """
        model, device = _model()
        img_rgb: Image.Image = image_utils.rgb_image(gui_image)
        batch = _preprocess(img_rgb).unsqueeze(0).to(device)
        votes = torch.arange(1, _NUM_CLASSES + 1, dtype=torch.float32, device=device)
        with torch.inference_mode():
            scores = model(batch)
            mean = scores @ votes
            std = torch.sqrt((scores * (votes - mean.view(-1, 1)) ** 2).sum(dim=1))
        return [float(mean.item()), float(std.item())]
