#!/usr/bin/env python

"""
Tests for the 'Segmentation'.
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any

# Third-party modules
import numpy as np
import pytest

from tests.common.constants import IDIFF_TOLERANCE
from tests.common.utils import load_expected_result, load_input
from tests.segmentation.utils import (
    EXPECTED_VISUALIZATIONS,
    SEGMENTS_FIXTURES,
    load_segments,
    requires_ocr,
    segment_input,
)

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.segmentation import image_seg_utils, model, segment
from uim.segmentation.model import Segmentation

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.0"


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

POSITION_KEYS: tuple[str, ...] = ("column_min", "row_min", "column_max", "row_max")


def check_schema(result: dict[str, Any], img_shape: tuple[int, int, int]) -> None:
    """Check the output schema documented in uim.segmentation.segment."""
    assert set(result) >= {"segments", "img_shape"}
    assert tuple(result["img_shape"]) == img_shape
    height, width = img_shape[:2]
    segments: list[dict[str, Any]] = result["segments"]
    ids = [element["id"] for element in segments]
    assert ids == list(range(len(segments)))
    classes = [element["class"] for element in segments]
    assert set(classes) <= {"Text", "Component", "Block"}
    # Non-text elements come first
    assert classes == sorted(classes, key=lambda c: c == "Text")
    for element in segments:
        position = element["position"]
        assert all(type(position[key]) is int for key in POSITION_KEYS)
        assert 0 <= position["column_min"] <= position["column_max"] <= width
        assert 0 <= position["row_min"] <= position["row_max"] <= height
        assert element["width"] == position["column_max"] - position["column_min"]
        assert element["height"] == position["row_max"] - position["row_min"]
        assert element["subclass"] is None
        assert ("text_content" in element) == (element["class"] == "Text")
        for child in element.get("children", []):
            assert child in ids and child != element["id"]
        if "parent" in element:
            assert element["id"] in segments[element["parent"]]["children"]
    # JSON serializable without custom encoders (no NumPy scalars)
    json.dumps({"segments": segments, "img_shape": list(result["img_shape"])})


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------


@pytest.mark.slow
@requires_ocr
@pytest.mark.parametrize(
    ["input_value", "gui_type", "img_shape"],
    [
        ("interfacemetrics_aalto.png", GUI_TYPE_DESKTOP, (800, 1280, 3)),
        ("white.png", GUI_TYPE_DESKTOP, (800, 1280, 3)),
        ("black.png", GUI_TYPE_DESKTOP, (800, 1280, 3)),
        ("uied_mobile.png", GUI_TYPE_MOBILE, (835, 521, 3)),
    ],
)
def test_segmentation_schema(
    input_value: str, gui_type: int, img_shape: tuple[int, int, int]
) -> None:
    """
    Test the output schema of the segmentation.

    Args:
        input_value: GUI image file name
        gui_type: GUI type
        img_shape: Expected image shape
    """
    result: dict[str, Any] = segment_input(input_value, gui_type)

    assert result is not None
    check_schema(result, img_shape)
    assert isinstance(result["img_b64"], str)
    if input_value in ("white.png", "black.png"):
        assert result["segments"] == []
    else:
        assert len(result["segments"]) > 10


@pytest.mark.slow
@requires_ocr
@pytest.mark.parametrize(
    ["input_value", "gui_type", "expected_result"],
    [(key[0], key[1], filenames[0]) for key, filenames in EXPECTED_VISUALIZATIONS.items()],
)
def test_segmentation_visualization(input_value: str, gui_type: int, expected_result: str) -> None:
    """
    Test the visualization of the segmentation.

    Args:
        input_value: GUI image file name
        gui_type: GUI type
        expected_result: Expected visualization file name
    """
    result: dict[str, Any] = segment_input(input_value, gui_type)

    assert result["img_b64"] is not None
    assert (
        image_utils.idiff(result["img_b64"], load_expected_result(expected_result))
        <= IDIFF_TOLERANCE
    )


@pytest.mark.slow
@requires_ocr
@pytest.mark.parametrize(
    ["input_value", "gui_type", "fixture"],
    [(key[0], key[1], filename) for key, filename in SEGMENTS_FIXTURES.items()],
)
def test_segmentation_matches_fixture(input_value: str, gui_type: int, fixture: str) -> None:
    """
    Test the segmentation against the stored JSON fixture. Positions may
    differ by 2 px to allow for small OCR differences between CPUs.

    Args:
        input_value: GUI image file name
        gui_type: GUI type
        fixture: Fixture file name
    """
    result: dict[str, Any] = segment_input(input_value, gui_type)
    expected: dict[str, Any] = load_segments(fixture)

    assert list(result["img_shape"]) == expected["img_shape"]
    assert [e["class"] for e in result["segments"]] == [e["class"] for e in expected["segments"]]
    positions = [[e["position"][k] for k in POSITION_KEYS] for e in result["segments"]]
    expected_positions = [[e["position"][k] for k in POSITION_KEYS] for e in expected["segments"]]
    assert np.array(positions).ravel().tolist() == pytest.approx(
        np.array(expected_positions).ravel().tolist(), abs=2
    )


@pytest.mark.parametrize(
    ["fixture", "img_shape"],
    [
        ("aalto.fi_website.desktop.json", (800, 1280, 3)),
        ("uied_mobile.mobile.json", (835, 521, 3)),
    ],
)
def test_segments_fixture_schema(fixture: str, img_shape: tuple[int, int, int]) -> None:
    """
    Test that the JSON fixtures follow the segmentation schema.

    Args:
        fixture: Fixture file name
        img_shape: Expected image shape
    """
    segments: dict[str, Any] = load_segments(fixture)

    assert "img_b64" not in segments
    check_schema(segments, img_shape)
    assert len(segments["segments"]) > 10


@pytest.mark.slow
@requires_ocr
def test_segment_api_and_engine_reuse() -> None:
    """
    Test the package-level entry point, the shared OCR engine, and
    concurrent calls.
    """
    gui_image: str = load_input("seg1.png")
    engine = model.get_ocr_engine()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: segment(gui_image, gui_type="desktop"), range(2)))

    assert model.get_ocr_engine() is engine
    assert results[0] is not None
    assert results[0]["segments"] == results[1]["segments"]
    assert results[0]["segments"] == Segmentation.execute(gui_image)["segments"]


@requires_ocr
def test_ocr_engine_uses_bundled_models(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Test that the OCR engine is created from the models bundled with
    rapidocr, so RapidOCR never downloads models.
    """
    import rapidocr

    captured: dict[str, Any] = {}

    class FakeRapidOCR:
        def __init__(self, params: dict[str, Any]) -> None:
            captured.update(params)

    monkeypatch.setattr(rapidocr, "RapidOCR", FakeRapidOCR)
    model._create_ocr_engine()

    for task in ("Det", "Cls", "Rec"):
        path = captured[f"{task}.model_path"]
        assert path.endswith(".onnx")
        assert model._ocr_model_paths()[task].samefile(path)


def test_is_block_sums_rows_as_integers() -> None:
    """
    A filled clip is not a block. Summing uint8 rows with Python's sum
    wrapped around at 256 with NumPy 2 and labeled it a block.
    """
    clip = np.full((100, 100), 255, dtype=np.uint8)
    assert not image_seg_utils.is_block(clip, thread=0.15)

    frame = np.zeros((100, 100), dtype=np.uint8)
    frame[[0, -1], :] = 255
    frame[:, [0, -1]] = 255
    assert image_seg_utils.is_block(frame, thread=0.15)


def test_relation_nms() -> None:
    """Test the vectorized box relations."""
    boxes = np.array(
        [
            [10, 10, 50, 50],  # 0
            [20, 20, 30, 30],  # 1: inside 0
            [40, 40, 80, 80],  # 2: intersects 0
            [100, 100, 120, 120],  # 3: apart
        ]
    )
    relation = image_seg_utils.relation_nms(boxes, boxes)

    assert relation[0].tolist() == [-1, 1, 2, 0]
    assert relation[1, 0] == -1
    assert relation[2, 0] == 2
    assert relation[3, 0] == 0


def test_rm_line() -> None:
    """Test that a thin full-width line is removed and text-like rows stay."""
    binary = np.zeros((60, 200), dtype=np.uint8)
    binary[10:12, :] = 255  # line
    binary[30:40, 20:40] = 255  # element

    result = image_seg_utils.rm_line(binary.copy(), 8, 0.95)

    assert not result[10:12].any()
    assert np.array_equal(result[30:40], binary[30:40])
