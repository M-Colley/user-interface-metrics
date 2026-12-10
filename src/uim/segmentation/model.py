#!/usr/bin/env python

"""
Model:
    UI segmentation and element detection


Description:
    A GUI element detection toolkit that leverages old-fashioned computer
    vision algorithms for non-text region extraction, and deep learning
    models to perform text detection and recognition.


Funding information and contact:
    This work was funded by Technology Industries of Finland in a three-year
    project grant on self-optimizing web services. The principal investigator
    is Antti Oulasvirta (antti.oulasvirta@aalto.fi) of Aalto University.


References:
    1.  Xie, M., Feng, S., Xing, Z., Chen, J., and Chen, C. (2020). UIED: A
        Hybrid Tool for GUI Element Detection. In Proceedings of the 28th ACM
        Joint Meeting on European Software Engineering Conference and
        Symposium on the Foundations of Software Engineering (ESEC/FSE '20),
        pp. 1655-1659. ACM. doi: https://doi.org/10.1145/3368089.3417940

    2.  Chen, J., Xie, M., Xing, Z., Chen, C., Xu, X., Zhu, L., and Li, G.
        (2020). Object Detection for Graphical User Interface: Old Fashioned
        or Deep Learning or a Combination? In Proceedings of the 28th ACM
        Joint Meeting on European Software Engineering Conference and
        Symposium on the Foundations of Software Engineering (ESEC/FSE '20),
        pp. 1202-1214. ACM. doi: https://doi.org/10.1145/3368089.3409691


Change log:
    v2.1 (2026-12-09), modified for UIM by Mark Colley, 2026
      * OCR inference on OpenVINO (CPU, f32 precision) in every
        environment. v2.0 used ONNX Runtime, which has no wheels for
        Python 3.15. Both engines give the same text boxes and texts on the
        test images.
      * The OCR models are loaded when the engine is created (rapidocr 3.10
        would load them on the first call)

    v2.0 (2026-12-09), modified for UIM by Mark Colley, 2026
      * Text detection and recognition with RapidOCR (PP-OCR models on ONNX
        Runtime, bundled with the rapidocr wheel). Upstream used PaddleOCR 2.6.
        The detection post-processing uses the PaddleOCR defaults (box
        threshold 0.6, unclip ratio 1.5, no dilation, text score >= 0.5).
      * One OCR engine per process, created on first use and shared by all
        calls (upstream created a PaddleOCR model for every image)
      * Removed the unused TensorFlow CNN classifier and the OpenCV debug
        windows
      * Faster flood fills, boundaries, and box relations (see
        image_seg_utils.py and merge_seg_utils.py)

    v1.0 (2022-08-05)
      * Initial implementation
"""

# ----------------------------------------------------------------------------
# Imports
# ----------------------------------------------------------------------------

# Standard library modules
import importlib.util
import os
import threading
from pathlib import Path
from typing import Any

# Third-party modules
import cv2
import numpy as np
from PIL import Image
from pydantic import HttpUrl

# First-party modules
from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP, GUI_TYPE_MOBILE
from uim.segmentation.image_seg_utils import (
    Component,
    binarization,
    compo_block_recognition,
    compo_filter,
    component_detection,
    compos_update,
    corners2json,
    merge_intersected_compos,
    nesting_inspection,
    resize_by_longest_edge,
    rm_contained_compos_not_in_block,
    rm_line,
)
from uim.segmentation.merge_seg_utils import (
    Element,
    check_containment,
    merge_text_line_to_paragraph,
    reassign_ids,
    refine_elements,
    refine_texts,
    remove_top_bar,
    save_elements,
    show_elements,
)
from uim.segmentation.text_seg_utils import (
    Text,
    text2json,
    text_cvt_ocr_format_rapidocr,
)

# ----------------------------------------------------------------------------
# Metadata
# ----------------------------------------------------------------------------

__author__ = "Amir Hossein Kargaran, Markku Laine, Mark Colley"
__date__ = "2026-12-09"
__email__ = "markku.laine@aalto.fi"
__version__ = "2.1"


# ----------------------------------------------------------------------------
# OCR engine
# ----------------------------------------------------------------------------

# Model files bundled with the rapidocr wheel (rapidocr/models). UIM never
# downloads OCR models.
_OCR_MODEL_FILES: dict[str, str] = {
    "Det": "PP-OCRv6_det_small.onnx",
    "Cls": "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    "Rec": "PP-OCRv6_rec_small.onnx",
}

# RapidOCR parameters. The text detection post-processing and the score
# threshold follow the PaddleOCR defaults that the AIM pipeline used.
_OCR_PARAMS: dict[str, Any] = {
    "Global.log_level": "error",
    "Global.use_cls": True,
    "Global.text_score": 0.5,
    "Det.limit_side_len": 736,
    "Det.limit_type": "min",
    "Det.thresh": 0.3,
    "Det.box_thresh": 0.6,
    "Det.unclip_ratio": 1.5,
    "Det.use_dilation": False,
    "Det.score_mode": "fast",
}

# OpenVINO runs the OCR models on the CPU in every environment, so all
# platforms and Python versions use the same inference engine. The f32
# precision is set explicitly: OpenVINO defaults to bf16 on CPUs with AMX or
# AVX512-BF16 and to f16 on ARM CPUs, which would make the text boxes depend
# on the hardware.
_OCR_OPENVINO_PARAMS: dict[str, Any] = {
    "EngineConfig.openvino.inference_precision_hint": "f32",
    "EngineConfig.openvino.performance_hint": "LATENCY",
}

# OpenVINO threads per inference. More threads than performance cores slow
# inference down on hybrid CPUs. Override with UIM_OCR_THREADS.
_OCR_MAX_THREADS: int = 8

_ocr_engine: Any = None
_ocr_lock = threading.Lock()


def _ocr_num_threads() -> int:
    """OpenVINO inference threads: UIM_OCR_THREADS, at most the CPU count."""
    cpu_count = os.cpu_count() or 1
    value = os.environ.get("UIM_OCR_THREADS")
    if value:
        # rapidocr ignores thread counts above the CPU count
        return min(max(1, int(value)), cpu_count)
    return min(_OCR_MAX_THREADS, cpu_count)


def _ocr_model_paths() -> dict[str, Path]:
    """Paths of the OCR models in the installed rapidocr package (raises ImportError)."""
    spec = importlib.util.find_spec("rapidocr")
    if spec is None or spec.origin is None:
        raise ModuleNotFoundError("No module named 'rapidocr'", name="rapidocr")
    model_dir = Path(spec.origin).resolve().parent / "models"
    return {task: model_dir / name for task, name in _OCR_MODEL_FILES.items()}


def ocr_models_available() -> bool:
    """
    Check whether rapidocr with its bundled OCR models and OpenVINO are
    installed, without importing them.
    """
    try:
        model_paths = _ocr_model_paths()
    except ImportError:
        return False
    return importlib.util.find_spec("openvino") is not None and all(
        path.is_file() for path in model_paths.values()
    )


def _load_ocr_models(engine: Any) -> None:
    """
    Load the detection, classification, and recognition models. rapidocr
    3.10 loads them on the first call; loading them here makes
    get_ocr_engine() a complete warm-up and reports model errors early.
    """
    for name in ("_load_det_model", "_load_cls_model", "_load_rec_model"):
        loader = getattr(engine, name, None)
        if loader is not None:
            loader()


def _create_ocr_engine() -> Any:
    # OpenVINO sends a usage event to Google Analytics on import and stores a client ID in the
    # user profile unless telemetry is off. UIM turns it off unless the variable is set.
    os.environ.setdefault("OPENVINO_TELEMETRY_OPTOUT", "1")
    try:
        model_paths = _ocr_model_paths()
        import openvino  # noqa: F401 (inference engine of RapidOCR)
        from rapidocr import EngineType, RapidOCR
    except ImportError as err:
        from uim.registry import missing_dependency

        raise missing_dependency(err, "Segmentation") from err

    missing = [str(path) for path in model_paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            f"OCR models not found: {', '.join(missing)}. UIM uses the models bundled with "
            f"the rapidocr wheel (tested with rapidocr 3.10.1) and does not download models."
        )
    # Explicit model paths: RapidOCR only downloads models when no path is given
    params: dict[str, Any] = {f"{task}.model_path": str(path) for task, path in model_paths.items()}
    params.update({f"{task}.engine_type": EngineType.OPENVINO for task in model_paths})
    params.update(_OCR_OPENVINO_PARAMS)
    params["EngineConfig.openvino.inference_num_threads"] = _ocr_num_threads()
    engine = RapidOCR(params={**_OCR_PARAMS, **params})
    _load_ocr_models(engine)
    return engine


def get_ocr_engine() -> Any:
    """
    Return the shared RapidOCR engine of this process.

    The engine is created and its models are compiled for OpenVINO on the
    first call (several seconds); later calls reuse it. Call this function
    at start-up to load the models ahead of the first segmentation.
    """
    global _ocr_engine
    if _ocr_engine is None:
        with _ocr_lock:
            if _ocr_engine is None:
                _ocr_engine = _create_ocr_engine()
    return _ocr_engine


def run_ocr(img_bgr: np.ndarray) -> list[Text]:
    """
    Detect and recognize text lines.

    Calls are serialized because RapidOCR does not document thread safety.
    OpenVINO parallelizes each call internally.

    Args:
        img_bgr: Image in OpenCV (BGR) format

    Returns:
        Text lines
    """
    engine = get_ocr_engine()
    with _ocr_lock:
        result = engine(img_bgr)
    return text_cvt_ocr_format_rapidocr(
        getattr(result, "boxes", None), getattr(result, "txts", None)
    )


# ----------------------------------------------------------------------------
# Segmentation
# ----------------------------------------------------------------------------


class Segmentation:
    """
    UI segmentation and element detection.

    Reference:
        Based on Xie et al.'s Python implementation available at
        https://github.com/MulongXie/UIED (see LICENSE).
    """

    # Private constants
    _KEY_PARAMS_DESKTOP: dict = {
        "min-grad": 10,
        "ffl-block": 5,
        "min-ele-area": 300,
        "merge-contained-ele": True,
        "merge-line-to-paragraph": True,
        "remove-bar": False,
        "threshold-rec-min-evenness": 0.7,
        "threshold-rec-max-dent-ratio": 0.25,
        "threshold-line-thickness": 8,
        "threshold-line-min-length": 0.95,
        "max-line-gap": 20,
        "intersection-bias": 2,
        "max-text-height-ratio": 0.3,
        "resize": 800,
    }

    _KEY_PARAMS_MOBILE: dict = {
        "min-grad": 5,
        "ffl-block": 5,
        "min-ele-area": 20,
        "merge-contained-ele": True,
        "merge-line-to-paragraph": True,
        "remove-bar": False,
        "threshold-rec-min-evenness": 0.7,
        "threshold-rec-max-dent-ratio": 0.25,
        "threshold-line-thickness": 8,
        "threshold-line-min-length": 0.95,
        "max-line-gap": 10,
        "intersection-bias": 2,
        "max-text-height-ratio": 0.3,
        "resize": 800,
    }

    # Private methods
    @classmethod
    def compo_detection(
        cls,
        img: np.ndarray,
        img_resized: np.ndarray,
        key_params: dict,
    ) -> dict:
        # Step 1: Pre-processing: img -> get binary map
        grey: np.ndarray = cv2.cvtColor(img_resized, cv2.COLOR_BGR2GRAY)
        binary: np.ndarray = binarization(img_resized, grad_min=int(key_params["min-grad"]))

        # Step 2: Element detection
        binary = rm_line(
            binary,
            max_line_thickness=key_params["threshold-line-thickness"],
            min_line_length_ratio=key_params["threshold-line-min-length"],
        )
        uicompos: list[Component] = component_detection(
            binary, min_obj_area=int(key_params["min-ele-area"])
        )

        # Step 3: Results refinement
        uicompos = compo_filter(
            uicompos,
            min_area=int(key_params["min-ele-area"]),
            img_shape=binary.shape,
        )
        uicompos = merge_intersected_compos(uicompos)
        uicompos = compo_block_recognition(binary, uicompos)
        if key_params["merge-contained-ele"]:
            uicompos = rm_contained_compos_not_in_block(uicompos)
        uicompos = compos_update(uicompos, img_resized.shape)

        # Step 4: Nesting inspection (check if big compos have nesting element)
        uicompos += nesting_inspection(
            grey,
            uicompos,
            ffl_block=key_params["ffl-block"],
            line_thickness=key_params["threshold-line-thickness"],
            min_rec_evenness=key_params["threshold-rec-min-evenness"],
            max_dent_ratio=key_params["threshold-rec-max-dent-ratio"],
        )
        uicompos = compos_update(uicompos, img_resized.shape)

        # Step 5: Resize to the input image and save the detection result
        uicompos = [uic.resize(img.shape[0] / img_resized.shape[0]) for uic in uicompos]
        compo_json: dict = corners2json(uicompos, img.shape)
        return compo_json

    @classmethod
    def text_detection(cls, img: np.ndarray) -> dict:
        """
        Detect and recognize text lines with the shared OCR engine.

        Args:
            img: Image in OpenCV (BGR) format

        Returns:
            Text lines (``{"img_shape": ..., "texts": [...]}``)
        """
        texts: list[Text] = run_ocr(img)
        text_json: dict = text2json(texts, img.shape)
        return text_json

    @classmethod
    def merge(
        cls,
        img: np.ndarray,
        compo_json: dict,
        text_json: dict,
        key_params: dict,
    ) -> tuple[np.ndarray, dict]:
        # Load text and non-text compo
        ele_id: int = 0
        compos: list[Element] = []
        for compo in compo_json["segments"]:
            element: Element = Element(
                ele_id,
                (
                    compo["column_min"],
                    compo["row_min"],
                    compo["column_max"],
                    compo["row_max"],
                ),
                compo["class"],
                compo["subclass"],
            )
            compos.append(element)
            ele_id += 1
        texts: list[Element] = []
        for text in text_json["texts"]:
            element = Element(
                ele_id,
                (
                    text["column_min"],
                    text["row_min"],
                    text["column_max"],
                    text["row_max"],
                ),
                "Text",
                text_content=text["content"],
            )
            texts.append(element)
            ele_id += 1

        # Refine elements
        texts = refine_texts(
            texts,
            img.shape,
            max_height_ratio=key_params["max-text-height-ratio"],
        )
        elements: list[Element] = refine_elements(
            compos,
            texts,
            intersection_bias=(
                key_params["intersection-bias"],
                key_params["intersection-bias"],
            ),
            containment_ratio=0.8,
        )

        if key_params["remove-bar"]:
            elements = remove_top_bar(elements, img_height=img.shape[0])

        if key_params["merge-line-to-paragraph"]:
            elements = merge_text_line_to_paragraph(
                elements, max_line_gap=key_params["max-line-gap"]
            )
        elements = reassign_ids(elements)
        elements = check_containment(
            elements,
            bias=(
                key_params["intersection-bias"],
                key_params["intersection-bias"],
            ),
        )

        # Save all merged elements and draw them on the input image
        components: dict = save_elements(elements, img.shape)
        board: np.ndarray = show_elements(img, elements)
        return board, components

    @classmethod
    def execute(
        cls,
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_url: HttpUrl | None = None,
    ) -> dict[str, Any]:
        """
        Detect UI elements. See :func:`uim.segmentation.segment` for the
        output schema.

        Args:
            gui_image: GUI image (PNG) encoded in Base64
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            gui_url: GUI URL (unused)

        Returns:
            Segments, image shape, and visualization
        """
        # Decode the image; RGB conversion drops alpha without compositing, as in AIM
        img_rgb: Image.Image = image_utils.open_image(gui_image).convert("RGB")

        # Convert to OpenCV format (BGR)
        img_cv: np.ndarray = cv2.cvtColor(np.asarray(img_rgb), cv2.COLOR_RGB2BGR)

        # Select Parameters
        key_params: dict = (
            cls._KEY_PARAMS_MOBILE if gui_type == GUI_TYPE_MOBILE else cls._KEY_PARAMS_DESKTOP
        )

        # Resize Input image
        img_cv_resized: np.ndarray = resize_by_longest_edge(img_cv, key_params["resize"])

        # Text detection
        text_json: dict = cls.text_detection(img_cv)

        # Image detection
        compo_json: dict = cls.compo_detection(img_cv, img_cv_resized, key_params)

        # Merge
        components: dict[str, Any]
        board_bgr: np.ndarray
        board_bgr, components = cls.merge(img_cv, compo_json, text_json, key_params)

        # Convert board to PNG encoded in Base64
        board_rgb: np.ndarray = cv2.cvtColor(board_bgr, cv2.COLOR_BGR2RGB)
        components["img_b64"] = image_utils.to_png_image_base64(Image.fromarray(board_rgb))

        return components
