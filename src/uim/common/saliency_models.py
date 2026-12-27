"""
PyTorch building blocks for the UMSI (m9) and MD-EAM (m30) saliency models.

The pretrained models were trained with Keras 2 and TensorFlow. This module
reproduces their numerics in plain PyTorch and reads their legacy H5 weight
files with pyfive (pure Python HDF5 reader), so neither TensorFlow, Keras,
nor h5py is needed.

Keras semantics that are replicated exactly:

- "same" padding is asymmetric (extra pixel at the bottom and right),
  also for strided convolutions and pooling (max pooling pads with -inf)
- weight layouts: kernels HWIO to OIHW, depthwise kernels HWC1 to C1HW,
  dense kernels (in, out) to (out, in)
- separable convolution is depthwise followed by pointwise
- BatchNorm epsilon is the stored value
- bilinear UpSampling2D samples at ``dst * in / out`` (TF 1.x, no half-pixel offset)
- LSTM gate order i, f, c, o
"""

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

BN_EPSILON: float = 1e-3  # Keras 2 Xception default


# ----------------------------------------------------------------------------
# Weights
# ----------------------------------------------------------------------------


def _decode(value) -> str:
    return value.decode() if isinstance(value, bytes) else str(value)


def read_keras_h5(path: str | Path) -> dict[str, dict[str, np.ndarray]]:
    """Read a legacy Keras 2 H5 weight file: {layer name: {variable base name: array}}."""
    import pyfive

    layers: dict[str, dict[str, np.ndarray]] = {}
    with pyfive.File(str(path)) as f:
        group = f["model_weights"] if "model_weights" in f else f
        for raw in group.attrs["layer_names"]:
            name = _decode(raw)
            layer = group[name]
            variables = {}
            for weight_name in layer.attrs["weight_names"]:
                weight_name = _decode(weight_name)
                key = weight_name.split("/")[-1].split(":")[0]
                variables[key] = np.asarray(layer[weight_name][()], dtype=np.float32)
            if variables:
                layers[name] = variables
    return layers


def _tensor(a: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(np.ascontiguousarray(a))


def load_keras_weights(
    model: nn.Module,
    path: str | Path,
    aliases: Mapping[str, Sequence[str]] | None = None,
    ignore: Sequence[str] = (),
) -> None:
    """
    Load H5 weights into ``model.layers`` (an ``nn.ModuleDict`` keyed by Keras layer names).

    ``aliases`` maps a regular expression to layer names. H5 layers that match,
    sorted by numeric suffix, are assigned in order (auto-numbered Keras names).
    Raises on missing, unused, or shape-mismatched weights.
    """
    h5 = read_keras_h5(path)
    renamed: dict[str, str] = {}
    for pattern, targets in (aliases or {}).items():
        found = sorted(
            (n for n in h5 if re.fullmatch(pattern, n)),
            key=lambda n: int(cast(re.Match[str], re.search(r"(\d+)$", n)).group(1)),
        )
        if len(found) != len(targets):
            raise ValueError(f"{pattern}: {len(found)} H5 layers, {len(targets)} targets")
        renamed.update(zip(found, targets, strict=True))

    layers = cast(nn.ModuleDict, model.layers)
    loaded: set[str] = set()
    for name, variables in h5.items():
        if name in ignore:
            continue
        target = renamed.get(name, name)
        cast(Any, layers[target]).load_keras(variables)
        loaded.add(target)
    missing = [n for n, m in layers.items() if hasattr(m, "load_keras") and n not in loaded]
    if missing:
        raise ValueError(f"No H5 weights for layers: {missing}")


def _assign(param: torch.Tensor, value: np.ndarray, layout: Sequence[int] | None = None) -> None:
    tensor = _tensor(value)
    if layout is not None:
        tensor = tensor.permute(*layout)
    if tuple(tensor.shape) != tuple(param.shape):
        raise ValueError(f"shape {tuple(tensor.shape)} != {tuple(param.shape)}")
    param.data.copy_(tensor)


# ----------------------------------------------------------------------------
# Layers
# ----------------------------------------------------------------------------


def same_padding(size: int, kernel: int, stride: int, dilation: int = 1) -> tuple[int, int]:
    """TF "same" padding (before, after) along one axis."""
    out = -(-size // stride)
    total = max((out - 1) * stride + (kernel - 1) * dilation + 1 - size, 0)
    return total // 2, total - total // 2


def _pad_same(x: torch.Tensor, kernel: int, stride: int, dilation: int, value: float = 0.0):
    top, bottom = same_padding(x.shape[2], kernel, stride, dilation)
    left, right = same_padding(x.shape[3], kernel, stride, dilation)
    if top or bottom or left or right:
        x = F.pad(x, (left, right, top, bottom), value=value)
    return x


class Conv(nn.Module):
    """Keras Conv2D / DepthwiseConv2D (groups == in_channels) with "same" or "valid" padding."""

    def __init__(
        self,
        cin: int,
        cout: int,
        kernel: int,
        stride: int = 1,
        dilation: int = 1,
        groups: int = 1,
        bias: bool = True,
        padding: str = "same",
    ):
        super().__init__()
        self.kernel, self.stride, self.dilation = kernel, stride, dilation
        self.same = padding == "same"
        self.groups = groups
        self.conv = nn.Conv2d(cin, cout, kernel, stride, 0, dilation, groups=groups, bias=bias)

    def forward(self, x):
        if self.same:
            x = _pad_same(x, self.kernel, self.stride, self.dilation)
        return self.conv(x)

    def load_keras(self, w: Mapping[str, np.ndarray]) -> None:
        kernel = w["kernel"] if "kernel" in w else w["depthwise_kernel"]
        # HWIO to OIHW; depthwise HWC1 to C1HW
        _assign(self.conv.weight, kernel, (2, 3, 0, 1) if self.groups > 1 else (3, 2, 0, 1))
        if self.conv.bias is not None:
            _assign(self.conv.bias, w["bias"])


class SepConv(nn.Module):
    """Keras SeparableConv2D without bias: depthwise 3x3 then pointwise 1x1."""

    def __init__(self, cin: int, cout: int):
        super().__init__()
        self.depthwise = Conv(cin, cin, 3, groups=cin, bias=False)
        self.pointwise = Conv(cin, cout, 1, bias=False)

    def forward(self, x):
        return self.pointwise(self.depthwise(x))

    def load_keras(self, w: Mapping[str, np.ndarray]) -> None:
        self.depthwise.load_keras({"kernel": w["depthwise_kernel"]})
        self.pointwise.load_keras({"kernel": w["pointwise_kernel"]})


class BatchNorm(nn.BatchNorm2d):
    """Keras BatchNormalization (inference), channels first tensors."""

    def __init__(self, channels: int, eps: float = BN_EPSILON):
        super().__init__(channels, eps=eps)

    def load_keras(self, w: Mapping[str, np.ndarray]) -> None:
        _assign(self.weight, w["gamma"])
        _assign(self.bias, w["beta"])
        _assign(cast(torch.Tensor, self.running_mean), w["moving_mean"])
        _assign(cast(torch.Tensor, self.running_var), w["moving_variance"])


class Dense(nn.Linear):
    """Keras Dense."""

    def load_keras(self, w: Mapping[str, np.ndarray]) -> None:
        _assign(self.weight, w["kernel"], (1, 0))
        _assign(self.bias, w["bias"])


class LSTM(nn.Module):
    """Keras 2 LSTM (gate order i, f, c, o) with selectable recurrent activation."""

    def __init__(self, cin: int, units: int, recurrent_activation: str = "sigmoid"):
        super().__init__()
        self.units = units
        self.recurrent_activation = recurrent_activation
        self.kernel = nn.Parameter(torch.zeros(cin, 4 * units), requires_grad=False)
        self.recurrent_kernel = nn.Parameter(torch.zeros(units, 4 * units), requires_grad=False)
        self.bias = nn.Parameter(torch.zeros(4 * units), requires_grad=False)

    def _gate(self, x):
        if self.recurrent_activation == "hard_sigmoid":  # Keras 2.2.4 default
            return torch.clamp(0.2 * x + 0.5, 0.0, 1.0)
        return torch.sigmoid(x)

    def forward(self, x):
        """x: (batch, time, features), ReLU cell activation, returns all steps."""
        h = x.new_zeros(x.shape[0], self.units)
        c = torch.zeros_like(h)
        outputs = []
        for t in range(x.shape[1]):
            z = x[:, t] @ self.kernel + h @ self.recurrent_kernel + self.bias
            i, f, g, o = z.chunk(4, dim=-1)
            c = self._gate(f) * c + self._gate(i) * torch.relu(g)
            h = self._gate(o) * torch.relu(c)
            outputs.append(h)
        return torch.stack(outputs, dim=1)

    def load_keras(self, w: Mapping[str, np.ndarray]) -> None:
        _assign(self.kernel, w["kernel"])
        _assign(self.recurrent_kernel, w["recurrent_kernel"])
        _assign(self.bias, w["bias"])


def max_pool_same(x: torch.Tensor, kernel: int = 3, stride: int = 1) -> torch.Tensor:
    """Keras MaxPooling2D(padding="same")."""
    return F.max_pool2d(_pad_same(x, kernel, stride, 1, value=float("-inf")), kernel, stride)


def legacy_bilinear_upsample(x: torch.Tensor, factor: int) -> torch.Tensor:
    """Keras 2.2 / TF 1.x bilinear UpSampling2D on NCHW tensors (``src = dst * in / out``)."""
    for axis in (2, 3):
        # Output position f * i + k lies a fraction k / f between input i and i + 1
        # (the last input is repeated at the border)
        nxt = torch.cat(
            [x.narrow(axis, 1, x.shape[axis] - 1), x.narrow(axis, x.shape[axis] - 1, 1)], axis
        )
        x = torch.stack([torch.lerp(x, nxt, k / factor) for k in range(factor)], axis + 1)
        x = x.flatten(axis, axis + 1)
    return x


# ----------------------------------------------------------------------------
# Xception encoder
# ----------------------------------------------------------------------------

_FLOW_BLOCKS = [  # (block, separable filters, shortcut filters, stride)
    (2, (128, 128), 128, 2),
    (3, (256, 256), 256, 2),
    (4, (728, 728), 728, 1),
    (13, (728, 1024), 1024, 1),
]


class XceptionEncoder(nn.Module):
    """
    Xception without classifier, AIM strides (total stride 8). Input (n, 3, rows, columns),
    output (n, 2048, rows / 8, columns / 8). Layer names follow Keras 2 Xception.
    """

    def __init__(self):
        super().__init__()
        self.layers = nn.ModuleDict()
        L = self.layers
        L["block1_conv1"] = Conv(3, 32, 3, stride=2, bias=False, padding="valid")
        L["block1_conv1_bn"] = BatchNorm(32)
        L["block1_conv2"] = Conv(32, 64, 3, bias=False, padding="valid")
        L["block1_conv2_bn"] = BatchNorm(64)
        cin = 64
        for idx, (block, filters, shortcut, _) in enumerate(_FLOW_BLOCKS, start=1):
            L[f"res{idx}_conv"] = Conv(
                cin, shortcut, 1, stride=_FLOW_BLOCKS[idx - 1][3], bias=False
            )
            L[f"res{idx}_bn"] = BatchNorm(shortcut)
            c = cin
            for i, f in enumerate(filters, start=1):
                L[f"block{block}_sepconv{i}"] = SepConv(c, f)
                L[f"block{block}_sepconv{i}_bn"] = BatchNorm(f)
                c = f
            cin = shortcut
            if block == 4:
                for b in range(5, 13):
                    for i in (1, 2, 3):
                        L[f"block{b}_sepconv{i}"] = SepConv(728, 728)
                        L[f"block{b}_sepconv{i}_bn"] = BatchNorm(728)
        for i, (c, f) in enumerate(((1024, 1536), (1536, 2048)), start=1):
            L[f"block14_sepconv{i}"] = SepConv(c, f)
            L[f"block14_sepconv{i}_bn"] = BatchNorm(f)

    def _sep(self, x, name, rec, act_first):
        if act_first:
            x = torch.relu(x)
        x = self.layers[name](x)
        rec(name, x)
        x = self.layers[f"{name}_bn"](x)
        rec(f"{name}_bn", x)
        return x

    def forward(self, x, capture: dict | None = None):
        L = self.layers

        def rec(name, t):
            if capture is not None:
                capture[name] = t

        for name in ("block1_conv1", "block1_conv2"):
            x = L[name](x)
            x = torch.relu(L[f"{name}_bn"](x))
            rec(f"{name}_act", x)
        n_add = 0

        def add(a, b):
            nonlocal n_add
            n_add += 1
            out = a + b
            rec(f"add_{n_add}", out)
            return out

        def flow(x, block, idx):
            res = L[f"res{idx}_bn"](L[f"res{idx}_conv"](x))
            _, filters, _, stride = _FLOW_BLOCKS[idx - 1]
            y = x
            for i in range(1, len(filters) + 1):
                y = self._sep(y, f"block{block}_sepconv{i}", rec, block != 2 or i > 1)
            return add(max_pool_same(y, 3, stride), res)

        for idx, block in ((1, 2), (2, 3), (3, 4)):
            x = flow(x, block, idx)
        for block in range(5, 13):
            y = x
            for i in (1, 2, 3):
                y = self._sep(y, f"block{block}_sepconv{i}", rec, True)
            x = add(y, x)
        x = flow(x, 13, 4)
        for i in (1, 2):
            x = torch.relu(self._sep(x, f"block14_sepconv{i}", rec, False))
            rec(f"block14_sepconv{i}_act", x)
        return x


RESIDUAL_ALIASES: dict[str, list[str]] = {
    r"conv2d_\d+": [f"res{i}_conv" for i in range(1, 5)],
    r"batch_normalization_\d+": [f"res{i}_bn" for i in range(1, 5)],
}
