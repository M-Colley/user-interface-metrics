"""
MobileNet v1 with a NIMA head, as built by Keras 2.1.6 for idealo/image-quality-assessment.

Keras 2.1.6 semantics that are replicated exactly:

- a symmetric ``ZeroPadding2D((1, 1))`` before every 3 x 3 convolution, also
  for strided ones (later Keras versions pad asymmetrically)
- BatchNormalization epsilon 1e-3, ReLU6 activations
- global average pooling, then ``Dense(10)`` with softmax (dropout is
  inactive at inference)

The layers are keyed by their Keras names, so
:func:`uim.common.saliency_models.load_keras_weights` reads the HDF5 file
directly.
"""

import torch
import torch.nn.functional as F
from torch import nn

from uim.common.saliency_models import BatchNorm, Conv, Dense

# (output channels, stride) of the 13 depthwise separable blocks
BLOCKS: tuple[tuple[int, int], ...] = (
    (64, 1),
    (128, 2),
    (128, 1),
    (256, 2),
    (256, 1),
    (512, 2),
    (512, 1),
    (512, 1),
    (512, 1),
    (512, 1),
    (512, 1),
    (1024, 2),
    (1024, 1),
)


class NimaMobileNet(nn.Module):
    """MobileNet v1 (alpha 1.0) and a 10-class softmax head."""

    def __init__(self, num_classes: int = 10):
        super().__init__()
        layers: dict[str, nn.Module] = {
            "conv1": Conv(3, 32, 3, stride=2, bias=False, padding="valid"),
            "conv1_bn": BatchNorm(32),
        }
        cin = 32
        for i, (cout, stride) in enumerate(BLOCKS, start=1):
            layers[f"conv_dw_{i}"] = Conv(
                cin, cin, 3, stride=stride, groups=cin, bias=False, padding="valid"
            )
            layers[f"conv_dw_{i}_bn"] = BatchNorm(cin)
            layers[f"conv_pw_{i}"] = Conv(cin, cout, 1, bias=False, padding="valid")
            layers[f"conv_pw_{i}_bn"] = BatchNorm(cout)
            cin = cout
        layers["dense_1"] = Dense(cin, num_classes)
        self.layers = nn.ModuleDict(layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Class probabilities (N, 10) for images (N, 3, 224, 224) scaled to [-1, 1]."""
        m = self.layers
        x = F.relu6(m["conv1_bn"](m["conv1"](F.pad(x, (1, 1, 1, 1)))))
        for i in range(1, len(BLOCKS) + 1):
            x = F.relu6(m[f"conv_dw_{i}_bn"](m[f"conv_dw_{i}"](F.pad(x, (1, 1, 1, 1)))))
            x = F.relu6(m[f"conv_pw_{i}_bn"](m[f"conv_pw_{i}"](x)))
        x = x.mean(dim=(2, 3))
        return torch.softmax(m["dense_1"](x), dim=1)
