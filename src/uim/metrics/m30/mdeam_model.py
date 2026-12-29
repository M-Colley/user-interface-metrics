"""
MD-EAM model of metric m30 in PyTorch.

Architecture of Fosco, C., Newman, A., Sukhum, P., Zhang, Y.B., Zhao, N., Oliva, A.,
and Bylinskii, Z. (2020). How Much Time Do You Have? Modeling Multi-Duration Saliency.
CVPR 2020. https://doi.org/10.1109/CVPR42600.2020.00453

An Xception encoder feeds a temporal excitation module and a decoder. The module
derives one weight per feature channel and viewing duration from the pooled features.
All durations share the decoder.

The weight file stores no model configuration. Layer order and sizes follow from its
weight shapes. Activations, dilation, and upsampling reproduce the outputs of UIM 3.3.0.
"""

import functools

import numpy as np
import torch
from torch import nn

from uim import weights
from uim.common.saliency_models import (
    LSTM,
    RESIDUAL_ALIASES,
    Conv,
    Dense,
    XceptionEncoder,
    legacy_bilinear_upsample,
    load_keras_weights,
)

DURATIONS: int = 3  # 0.5 s, 3 s, 5 s
FEATURES: int = 2048  # encoder output channels
HIDDEN: int = 512  # LSTM input and state size

# Keras layer names and upsampling factor of each decoder stage
_STAGES = (
    (("time_distributed_30", "time_distributed_31"), 2),
    (("time_distributed_33", "time_distributed_34"), 2),
    (("time_distributed_36", "time_distributed_37"), 4),
)


class MDEAM(XceptionEncoder):
    """The encoder plus the MD-EAM layers, all keyed by their names in the weight file."""

    def __init__(self) -> None:
        super().__init__()
        self.layers["time_distributed_28"] = Dense(FEATURES, HIDDEN)
        # Keras 2.3.1 wrote the weight file; its default recurrent activation is sigmoid
        self.layers["lstm_3"] = LSTM(HIDDEN, HIDDEN, "sigmoid")
        self.layers["time_distributed_29"] = Dense(HIDDEN, FEATURES)
        cin = FEATURES
        for (names, _), cout in zip(_STAGES, (256, 128, 64), strict=True):
            for name in names:
                self.layers[name] = Conv(cin, cout, 3, dilation=2)
                cin = cout
        self.layers["time_distributed_39"] = Conv(cin, 1, 1)

    def forward(self, x: torch.Tensor, capture: dict | None = None) -> torch.Tensor:
        """Map images (n, 3, 240, 320) to heatmaps (n, durations, 480, 640)."""
        layers = self.layers
        features = super().forward(x, capture)

        # Temporal excitation: one channel weight vector per duration
        pooled = torch.relu(layers["time_distributed_28"](features.mean((2, 3))))
        states = layers["lstm_3"](pooled.unsqueeze(1).expand(-1, DURATIONS, -1))
        excitation = torch.sigmoid(layers["time_distributed_29"](states))

        # Shared decoder, durations folded into the batch axis
        y = (features.unsqueeze(1) * excitation[..., None, None]).flatten(0, 1)
        for names, factor in _STAGES:
            for name in names:
                y = torch.relu(layers[name](y))
            y = legacy_bilinear_upsample(y, factor)
        y = torch.relu(layers["time_distributed_39"](y))
        return y.reshape(x.shape[0], DURATIONS, *y.shape[2:])


@functools.cache
def load_mdeam() -> nn.Module:
    """Build MD-EAM with the pretrained weights, in eval mode, once per process."""
    model = MDEAM()
    load_keras_weights(model, weights.fetch("mdeam"), aliases=RESIDUAL_ALIASES)
    return model.eval()


def predict_mdeam(batch: np.ndarray) -> np.ndarray:
    """
    Predict the heatmaps after 0.5 s, 3 s, and 5 s of viewing.

    ``batch`` is (n, 240, 320, 3), mean subtracted. The result is float32 of shape
    (n, 3, 480, 640, 1).
    """
    # Contiguous memory matters: a permuted view changes the float32 rounding
    x = torch.tensor(batch, dtype=torch.float32).permute(0, 3, 1, 2).contiguous()
    with torch.inference_mode():
        maps = load_mdeam()(x)
    return maps.unsqueeze(-1).numpy()
