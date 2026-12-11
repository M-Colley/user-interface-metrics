"""
Tests for m42 (NIMA aesthetics, MobileNet).
"""

import pytest

pytest.importorskip("torch")

import torch
from PIL import Image

from tests.common.utils import load_input
from tests.conftest import require_weights
from uim.metrics.m42.m42_nima_mobilenet import Metric, preprocess
from uim.metrics.m42.mobilenet import NimaMobileNet

pytestmark = pytest.mark.slow


def test_preprocess_resizes_whole_image() -> None:
    """The whole image is resized to 224 x 224 with nearest-neighbor sampling and scaled to [-1, 1]."""
    image = Image.new("RGB", (1280, 800), (255, 0, 0))
    image.paste((0, 0, 255), (0, 0, 640, 800))
    x = preprocess(image)
    assert x.shape == (3, 224, 224)
    assert x[:, 0, 0].tolist() == [-1.0, -1.0, 1.0]
    assert x[:, 0, -1].tolist() == [1.0, -1.0, -1.0]


def test_mobilenet_output_is_distribution() -> None:
    """Random weights: the network maps (N, 3, 224, 224) to 10 probabilities per image."""
    torch.manual_seed(0)
    model = NimaMobileNet().eval()
    with torch.inference_mode():
        p = model(torch.rand(2, 3, 224, 224) * 2 - 1)
    assert p.shape == (2, 10)
    assert torch.allclose(p.sum(dim=1), torch.ones(2))


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("aalto.fi_website.png", [5.240765, 1.558504]),
        ("myhelsinki.fi_website.png", [5.735888, 1.446595]),
        ("wikipedia.org_website.png", [4.841247, 1.576599]),
        ("black.png", [2.85141, 2.131796]),
    ],
)
def test_nima_mobilenet_desktop(input_value: str, expected_results: list[float]) -> None:
    """NIMA mean and standard deviation (CPU inference)."""
    require_weights("nima_mobilenet")
    result = Metric.execute_metric(load_input(input_value))
    assert result is not None
    assert result == pytest.approx(expected_results, abs=1e-5)
