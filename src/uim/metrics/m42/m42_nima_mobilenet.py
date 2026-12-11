#!/usr/bin/env python
"""
Metric:
    NIMA aesthetics (MobileNet)
Description:
    The aesthetic quality of the GUI image as predicted by a Neural IMage
    Assessment (NIMA) model [1]. The model predicts the distribution of
    1 to 10 ratings that the photographs of the AVA data set [2] received
    from online raters. The results are the mean and the standard deviation
    of the predicted distribution. The model was trained on photographs.
    Its scores for GUIs have not been validated against human ratings of
    GUIs. m18 predicts the same quantities with a DenseNet-121 model.
Source:
    MobileNet [3] weights trained on AVA by idealo [4]
    (models/MobileNet/weights_mobilenet_aesthetic_0.07.hdf5), Apache-2.0
    license. The AVA training images are copyrighted by their
    photographers. UIM neither contains nor downloads AVA images.
References:
    1.  Talebi, H. and Milanfar, P. (2018). NIMA: Neural Image Assessment.
        IEEE Transactions on Image Processing, 27(8), 3998-4011.
        doi: https://doi.org/10.1109/TIP.2018.2831899
    2.  Murray, N., Marchesotti, L. and Perronnin, F. (2012). AVA: A
        Large-Scale Database for Aesthetic Visual Analysis. In Proceedings
        of the IEEE Conference on Computer Vision and Pattern Recognition
        (CVPR), 2408-2415.
        doi: https://doi.org/10.1109/CVPR.2012.6247954
    3.  Howard, A.G., Zhu, M., Chen, B., Kalenichenko, D., Wang, W.,
        Weyand, T., Andreetto, M. and Adam, H. (2017). MobileNets:
        Efficient Convolutional Neural Networks for Mobile Vision
        Applications. arXiv:1704.04861.
    4.  Lennan, C., Nguyen, H. and Tran, D. (2018). Image Quality
        Assessment. https://github.com/idealo/image-quality-assessment
Implementation notes:
    The input follows the prediction code of [4]: the whole image is
    resized to 224 x 224 pixels with nearest-neighbor sampling (Keras
    load_img default, aspect ratio not kept) and scaled to [-1, 1]. The
    training code of [4] resizes with the same sampling. m18 scales the
    short edge to 224 pixels and evaluates the center square.
    The weights file records Keras 2.1.6. Its MobileNet pads every 3 x 3
    convolution symmetrically by one pixel, and mobilenet.py reproduces
    this graph. Keras 2.2 and later pad strided convolutions only at the
    bottom and right. The code of [4] at the pinned commit builds the model
    with tf.keras 2.0 and thus with the later padding. On the six example
    images of [4], the later padding changes the mean score by up to 0.29.
Validation:
    The PyTorch port agrees with the same graph built from Keras 3.16
    layers (PyTorch backend) and the same weights file: the probabilities
    differ by at most 3e-7 and the mean scores by at most 1.2e-6 (six
    example images of [4] and two noise images).
    The README of [4] shows mean scores for six example images (figure
    committed on 2018-07-09, four minutes after the weights): 6.52, 5.58,
    5.53, 5.04, 4.92, and 4.29. This implementation gives 6.39, 5.58,
    5.48, 4.90, 4.68, and 4.63. The rank order is identical. The mean
    absolute difference is 0.15 (maximum 0.34). Bilinear, box, and Lanczos
    resampling, other sampling offsets, the later padding, and crops of
    256 x 256 images do not reproduce the figure either.
Change log:
    v1.0 (2026-12-11, UIM, Mark Colley)
      * Initial implementation
"""


# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import functools
import os
import threading
from typing import Any

# Third-party modules
import numpy as np
import torch
from PIL import Image

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.common.saliency_models import load_keras_weights
from uim.metrics.interfaces import UIMMetricInterface
from uim.metrics.m42.mobilenet import NimaMobileNet
from uim.weights import fetch

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Mark Colley"
__date__ = "2026-12-11"
__version__ = "1.0"


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------

_NUM_CLASSES: int = 10
_INPUT_SIZE: int = 224
_LOCK = threading.Lock()


def preprocess(image: Image.Image) -> torch.Tensor:
    """
    Resize the whole image to 224 x 224 pixels with nearest-neighbor sampling
    and scale it to [-1, 1]: a float tensor of shape (3, 224, 224).
    """
    image = image.resize((_INPUT_SIZE, _INPUT_SIZE), Image.Resampling.NEAREST)
    array = np.asarray(image, dtype=np.float32) / 127.5 - 1.0
    return torch.from_numpy(array).permute(2, 0, 1)


def _device() -> torch.device:
    requested = os.environ.get("UIM_DEVICE")
    return torch.device(requested) if requested else torch.device("cpu")


@functools.cache
def _model() -> tuple[NimaMobileNet, torch.device]:
    """MobileNet NIMA model with the aesthetic weights of idealo."""
    with _LOCK:
        model = NimaMobileNet(_NUM_CLASSES)
        load_keras_weights(model, fetch("nima_mobilenet"))
        device = _device()
        model = model.to(device).eval()
    return model, device


# ----------------------------------------------------------------------------
# Metric
# ----------------------------------------------------------------------------


class Metric(UIMMetricInterface):
    """
    Metric: NIMA aesthetics (MobileNet).
    """

    # Public methods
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
            - NIMA standard deviation score (float, [0, 4.5])
        """
        model, device = _model()
        img_rgb: Image.Image = image_utils.rgb_image(gui_image)
        batch = preprocess(img_rgb).unsqueeze(0).to(device)
        votes = torch.arange(1, _NUM_CLASSES + 1, dtype=torch.float32, device=device)
        with torch.inference_mode():
            scores = model(batch)
            mean = scores @ votes
            std = torch.sqrt((scores * (votes - mean.view(-1, 1)) ** 2).sum(dim=1))
        return [float(mean.item()), float(std.item())]
