"""
Tests for the high-level API.
"""

import math

import numpy as np
import pytest

import uim
from tests.common.constants import DATA_TESTS_INPUT_VALUES_DIR
from uim.api import judge, sanitize_value
from uim.exceptions import ValidationError

IMAGE = DATA_TESTS_INPUT_VALUES_DIR / "aalto.fi_website.png"


def test_evaluate_path_and_records():
    report = uim.evaluate(IMAGE, metrics="m1,m4")
    assert list(report.metrics) == ["m1", "m4"]
    m4 = report.metrics["m4"].results[0]
    assert m4.value == pytest.approx(0.036322265625)
    assert 0 <= m4.percentile <= 100
    record = report.to_record()
    assert set(record) >= {"m1_0", "m4_0", "m1_time", "m4_time"}


def test_explicit_dom_metric_is_skipped_for_images():
    dom_metrics = [s.id for s in uim.list_metrics() if s.dom_required]
    if not dom_metrics:
        pytest.skip("no DOM metrics registered")
    report = uim.evaluate(IMAGE, metrics=[dom_metrics[0], "m1"])
    assert report.metrics[dom_metrics[0]].skipped
    assert report.metrics["m1"].ok


def test_all_selection_runs_only_applicable_metrics():
    report = uim.evaluate(IMAGE, metrics=["m1"], gui_type="desktop")
    assert all(not mr.skipped for mr in report.metrics.values())


def test_commercial_only_selects_allowed_metrics():
    report = uim.evaluate(IMAGE, metrics="m1,m4", commercial_only=True)
    assert list(report.metrics) == ["m1", "m4"]
    with pytest.raises(ValidationError, match="m9"):
        uim.evaluate(IMAGE, metrics="m1,m9", commercial_only=True)


def test_mobile_normalisation():
    from PIL import Image

    phone = Image.new("RGB", (1170, 2532), "white")  # 3x device pixel ratio screenshot
    report = uim.evaluate(phone, metrics=["m1"], gui_type="mobile")
    width, height = uim.common.image_utils.image_size(report.image)
    assert (width, height) == (390, 844)
    with pytest.raises(ValidationError, match="too small"):
        uim.evaluate(IMAGE, metrics=["m1"], gui_type="mobile")  # 1280 x 800 is not a phone screen


def test_requires_input():
    with pytest.raises(ValidationError):
        uim.evaluate()


def test_sanitize_value():
    assert sanitize_value(np.float64(1.5)) == 1.5 and type(sanitize_value(np.float64(1.5))) is float
    assert sanitize_value(np.int64(3)) == 3 and type(sanitize_value(np.int64(3))) is int
    assert sanitize_value(float("nan")) is None
    assert sanitize_value(math.inf) is None
    assert sanitize_value(True) == 1


def test_judge_handles_gaps_between_ranges():
    meta = {
        "scores": [
            {"range": [0, 0.5], "judgment": "good", "description": "Low"},
            {"range": [0.5001, 1.0], "judgment": "normal", "description": "Medium"},
            {"range": [1.0001, None], "judgment": "bad", "description": "High"},
        ]
    }
    assert judge(meta, 0.2) == ("good", "Low")
    assert judge(meta, 0.50005) == ("good", "Low")
    assert judge(meta, 0.7) == ("normal", "Medium")
    assert judge(meta, 5) == ("bad", "High")
    assert judge(meta, None) == (None, None)


def test_normalization_composites_transparency_on_white():
    from PIL import Image

    from uim.common import image_utils

    transparent = Image.new("RGBA", (1280, 800), (0, 0, 0, 0))
    normalized = image_utils.crop_image(image_utils.to_png_image_base64(transparent))
    assert image_utils.open_image(normalized).mode == "RGB"
    assert image_utils.rgb_array(normalized).min() == 255
    large = Image.new("RGBA", (2560, 1600), (0, 0, 0, 0))
    normalized = image_utils.crop_image(image_utils.to_png_image_base64(large))
    assert image_utils.rgb_array(normalized).min() == 255


def test_report_records_environment():
    from uim.environment import environment

    env = environment()
    assert env["python"].count(".") == 2
    assert "numpy" in env["packages"]
