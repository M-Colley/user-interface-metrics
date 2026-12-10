"""
UMSI (Fosco et al., 2020) in PyTorch: Xception encoder, ASPP module with
global features, and a convolutional decoder. The classification head of
the original model is not needed for the heatmap and is omitted.
"""

import functools

import numpy as np
import torch
from torch import nn

from uim import weights
from uim.common.saliency_models import (
    RESIDUAL_ALIASES,
    BatchNorm,
    Conv,
    Dense,
    XceptionEncoder,
    legacy_bilinear_upsample,
    load_keras_weights,
)

ASPP_EPSILON: float = 1e-5
ASPP_RATES: tuple[int, ...] = (6, 12, 18)


class UMSI(nn.Module):
    """Input (n, 3, 240, 320), output (n, 1, 480, 640)."""

    def __init__(self):
        super().__init__()
        self.encoder = XceptionEncoder()
        self.layers = nn.ModuleDict(dict(self.encoder.layers))  # shared modules, Keras names
        L = self.layers
        L["global_conv"] = Conv(2048, 256, 3, stride=3, bias=False)
        L["global_BN"] = BatchNorm(256, ASPP_EPSILON)
        L["global_dense"] = Dense(256, 256)
        L["dense_fusion"] = Dense(256, 256)
        L["aspp_csep0"] = Conv(2048, 256, 1, bias=False)
        L["aspp0_BN"] = BatchNorm(256, ASPP_EPSILON)
        for r in ASPP_RATES:
            p = f"aspp_csepd{r}"
            L[f"{p}_depthwise"] = Conv(2048, 2048, 3, dilation=r, groups=2048, bias=False)
            L[f"{p}_depthwise_BN"] = BatchNorm(2048, ASPP_EPSILON)
            L[f"{p}_pointwise"] = Conv(2048, 256, 1, bias=False)
            L[f"{p}_pointwise_BN"] = BatchNorm(256, ASPP_EPSILON)
        L["concat_projection"] = Conv(1280, 256, 1, bias=False)
        L["concat_projection_BN"] = BatchNorm(256, ASPP_EPSILON)
        for name, cin, cout in (
            ("dec_c1", 256, 256),
            ("dec_c2", 256, 256),
            ("dec_c3", 256, 128),
            ("dec_c4", 128, 128),
            ("dec_c5", 128, 64),
        ):
            L[name] = Conv(cin, cout, 3, dilation=2)
        L["dec_c_out"] = Conv(64, 1, 1)

    def forward(self, x, capture: dict | None = None):
        L = self.layers
        enc = self.encoder(x, capture)

        g = torch.relu(L["global_BN"](L["global_conv"](enc))).mean(dim=(2, 3))
        g = L["dense_fusion"](L["global_dense"](g))
        g = g[:, :, None, None].expand(-1, -1, *enc.shape[2:])

        branches = [torch.relu(L["aspp0_BN"](L["aspp_csep0"](enc)))]
        for r in ASPP_RATES:
            p = f"aspp_csepd{r}"
            y = torch.relu(L[f"{p}_depthwise_BN"](L[f"{p}_depthwise"](enc)))
            branches.append(torch.relu(L[f"{p}_pointwise_BN"](L[f"{p}_pointwise"](y))))
        x = torch.cat([*branches, g], dim=1)
        x = L["concat_projection"](x)
        if capture is not None:
            capture["concat_projection"] = x
        x = torch.relu(L["concat_projection_BN"](x))

        x = torch.relu(L["dec_c2"](torch.relu(L["dec_c1"](x))))
        x = legacy_bilinear_upsample(x, 2)
        x = torch.relu(L["dec_c4"](torch.relu(L["dec_c3"](x))))
        x = legacy_bilinear_upsample(x, 2)
        x = legacy_bilinear_upsample(torch.relu(L["dec_c5"](x)), 4)
        return torch.relu(L["dec_c_out"](x))


@functools.cache
def load_umsi() -> UMSI:
    """Build UMSI and load the pretrained weights (cached per process)."""
    model = UMSI()
    load_keras_weights(model, weights.fetch("umsi"), RESIDUAL_ALIASES, ignore=("out_classif",))
    return model.eval()


def predict_umsi(batch: np.ndarray) -> np.ndarray:
    """Heatmaps (n, rows * 2, columns * 2, 1) for preprocessed images (n, 240, 320, 3)."""
    x = torch.from_numpy(np.ascontiguousarray(batch.astype("float32").transpose(0, 3, 1, 2)))
    with torch.inference_mode():
        return load_umsi()(x).permute(0, 2, 3, 1).numpy()
