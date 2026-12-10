"""
Multi-duration saliency model (Fosco et al., 2020) in PyTorch: Xception
encoder, squeeze-and-excitation LSTM over three time steps, and a
convolutional decoder shared by the time steps.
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

N_TIMESTEPS: int = 3
# The H5 file stores the Keras 2.2.4 LSTM whose default recurrent activation is hard_sigmoid.
RECURRENT_ACTIVATION: str = "sigmoid"


class MDEAM(nn.Module):
    """Input (n, 3, 240, 320), output (n, 3, 1, 480, 640): one heatmap per time step."""

    def __init__(self, conv_filters: int = 256, lstm_filters: int = 512):
        super().__init__()
        self.encoder = XceptionEncoder()
        self.layers = nn.ModuleDict(dict(self.encoder.layers))
        L = self.layers
        L["se_dense1"] = Dense(2048, lstm_filters)
        L["se_lstm"] = LSTM(lstm_filters, lstm_filters, RECURRENT_ACTIVATION)
        L["se_dense2"] = Dense(lstm_filters, 2048)
        cin = 2048
        for i, f in enumerate(
            [conv_filters] * 2 + [conv_filters // 2] * 2 + [conv_filters // 4] * 2
        ):
            L[f"dec_c{i + 1}"] = Conv(cin, f, 3, dilation=2)
            cin = f
        L["dec_out"] = Conv(cin, 1, 1)

    def forward(self, x, capture: dict | None = None):
        L = self.layers
        enc = self.encoder(x, capture)
        # Squeeze-and-excitation weights per time step; the LSTM input is the same at each step
        s = torch.relu(L["se_dense1"](enc.mean(dim=(2, 3))))
        s = L["se_lstm"](s[:, None].expand(-1, N_TIMESTEPS, -1))
        s = torch.sigmoid(L["se_dense2"](s))  # (n, t, 2048)
        if capture is not None:
            capture["se"] = s
        n = enc.shape[0]
        x = (s[..., None, None] * enc[:, None]).flatten(0, 1)  # (n * t, 2048, r, c)

        for i, up in ((1, 2), (3, 2), (5, 4)):
            x = torch.relu(L[f"dec_c{i + 1}"](torch.relu(L[f"dec_c{i}"](x))))
            x = legacy_bilinear_upsample(x, up)
        x = torch.relu(L["dec_out"](x))
        return x.unflatten(0, (n, N_TIMESTEPS))


@functools.cache
def load_mdeam() -> MDEAM:
    """Build MD-EAM and load the pretrained weights (cached per process)."""
    model = MDEAM()
    aliases = {
        **RESIDUAL_ALIASES,
        r"lstm_\d+": ["se_lstm"],
        r"time_distributed_\d+": [
            "se_dense1",
            "se_dense2",
            *(f"dec_c{i}" for i in range(1, 7)),
            "dec_out",
        ],
    }
    load_keras_weights(model, weights.fetch("mdeam"), aliases)
    return model.eval()


def predict_mdeam(batch: np.ndarray) -> np.ndarray:
    """Heatmaps (n, 3, rows * 2, columns * 2, 1) for preprocessed images (n, 240, 320, 3)."""
    x = torch.from_numpy(np.ascontiguousarray(batch.astype("float32").transpose(0, 3, 1, 2)))
    with torch.inference_mode():
        return load_mdeam()(x).permute(0, 1, 3, 4, 2).numpy()
