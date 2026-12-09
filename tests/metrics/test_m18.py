"""
Tests for m18 (NIMA).
"""

import pytest

pytest.importorskip("torch")
pytest.importorskip("torchvision")

from tests.common.utils import load_input
from tests.conftest import require_weights
from uim.metrics.m18.m18_nima import Metric

pytestmark = pytest.mark.slow


@pytest.mark.parametrize(
    ["input_value", "expected_results"],
    [
        ("aalto.fi_website.png", [5.256207, 1.615887]),
        ("myhelsinki.fi_website.png", [5.702414, 1.650632]),
        ("wikipedia.org_website.png", [4.52608, 1.9907]),
        ("black.png", [3.789549, 2.257092]),
    ],
)
def test_nima_desktop(input_value: str, expected_results: list[float]) -> None:
    """NIMA mean and standard deviation match the AIM 2 reference values (CPU inference)."""
    require_weights("nima")
    result = Metric.execute_metric(load_input(input_value))
    assert result is not None
    assert result == pytest.approx(expected_results, abs=1e-5)
