"""
Helpers for tests that need UI segmentation.

Segmentation runs RapidOCR. Tests that call it are skipped when rapidocr or
its bundled models are not installed (``requires_ocr``). Results are cached
per process, so several tests can share one segmentation of the same input.

The JSON fixtures in ``tests/data/segments`` hold the segmentation of real
GUIs without the visualization (``img_b64``). Metrics that need segments can
use them without running OCR. The file name states the GUI type.

Regenerate the fixtures and the expected visualizations after a deliberate
change of the segmentation with::

    python -m tests.segmentation.utils  # from the repository root, with uim importable
"""

import copy
import functools
import json
import platform
from pathlib import Path
from typing import Any

import pytest

from tests.common.constants import (
    DATA_DIR,
    DATA_TESTS_EXPECTED_RESULTS_DIR,
    DATA_TESTS_INPUT_VALUES_DIR,
)
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.segmentation.model import Segmentation, ocr_models_available

SEGMENTS_DIR: Path = DATA_DIR / "segments"

# The expected segments come from x86-64. On ARM64, GUI element detection finds slightly
# different elements (docs/methods.md), so tests that compare with them are skipped there.
x86_64_reference = pytest.mark.skipif(
    platform.machine().lower() in {"arm64", "aarch64"},
    reason="expected segments come from x86-64; element detection differs slightly on ARM64",
)

requires_ocr = pytest.mark.skipif(
    not ocr_models_available(),
    reason="rapidocr with its bundled OCR models or OpenVINO is not installed",
)

# (input image, GUI type) -> fixture file in SEGMENTS_DIR
SEGMENTS_FIXTURES: dict[tuple[str, int], str] = {
    ("aalto.fi_website.png", GUI_TYPE_DESKTOP): "aalto.fi_website.desktop.json",
    ("uied_mobile.png", GUI_TYPE_MOBILE): "uied_mobile.mobile.json",
}

# (input image, GUI type) -> expected visualizations (identical images)
EXPECTED_VISUALIZATIONS: dict[tuple[str, int], list[str]] = {
    ("interfacemetrics_aalto.png", GUI_TYPE_DESKTOP): [
        "seg_0_interfacemetrics_aalto.png",
        "m25_0_interfacemetrics_aalto.png",
    ],
    ("uied_mobile.png", GUI_TYPE_MOBILE): [
        "seg_0_uied_mobile.png",
        "m25_0_uied_mobile.png",
    ],
    ("white.png", GUI_TYPE_DESKTOP): ["seg_0_white.png"],
}


@functools.cache
def _segment(input_value: str, gui_type: int) -> dict[str, Any]:
    gui_image: str = image_utils.read_image(DATA_TESTS_INPUT_VALUES_DIR / input_value)
    return Segmentation.execute(gui_image=gui_image, gui_type=gui_type)


def segment_input(input_value: str, gui_type: int) -> dict[str, Any]:
    """Segment a test input image (cached; returns a copy)."""
    return copy.deepcopy(_segment(input_value, gui_type))


def load_segments(filename: str) -> dict[str, Any]:
    """Load a segmentation fixture from tests/data/segments."""
    return json.loads((SEGMENTS_DIR / filename).read_text(encoding="utf-8"))


def without_visualization(segments: dict[str, Any]) -> dict[str, Any]:
    """Segments and image shape as stored in the JSON fixtures."""
    return {"segments": segments["segments"], "img_shape": list(segments["img_shape"])}


def regenerate_reference_data() -> None:
    """Write the segmentation fixtures and the expected visualizations."""
    SEGMENTS_DIR.mkdir(exist_ok=True)
    for (input_value, gui_type), filename in SEGMENTS_FIXTURES.items():
        data = without_visualization(_segment(input_value, gui_type))
        text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        (SEGMENTS_DIR / filename).write_bytes(text.encode("utf-8"))
        print(f"wrote {SEGMENTS_DIR / filename}")
    for (input_value, gui_type), filenames in EXPECTED_VISUALIZATIONS.items():
        for filename in filenames:
            path = DATA_TESTS_EXPECTED_RESULTS_DIR / filename
            image_utils.write_image(_segment(input_value, gui_type)["img_b64"], path)
            print(f"wrote {path}")


if __name__ == "__main__":
    regenerate_reference_data()
