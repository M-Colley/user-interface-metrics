"""
Metric:
    MD-EAM (Multi-Duration Element Attention Model)


Description:
    Predicted distribution of visual attention after 0.5, 3, and 5 seconds of
    viewing. The model is the multi-duration saliency architecture of Fosco et
    al. (2020), which Wang et al. (2023) trained on information visualizations
    from MASSVIS.

    The results are heatmaps and heatmaps blended over the screenshot.


References:
    1.  Wang, Y., Bâce, M., and Bulling, A. (2023). Scanpath Prediction on
        Information Visualisations. IEEE Transactions on Visualization and
        Computer Graphics, 1-15.
        doi: https://doi.org/10.1109/TVCG.2023.3242293

    2.  Fosco, C., Newman, A., Sukhum, P., Zhang, Y.B., Zhao, N., Oliva, A.,
        and Bylinskii, Z. (2020). How Much Time Do You Have? Modeling
        Multi-Duration Saliency. In Proceedings of the IEEE/CVF Conference on
        Computer Vision and Pattern Recognition (CVPR), pp. 4472-4481.
        doi: https://doi.org/10.1109/CVPR42600.2020.00453


Change log:
    v2.0 (2026-12-14)
      * New implementation (UIM), with results identical to v1.0

    v1.0 (2023-06-09)
      * Initial implementation (AIM)
"""

from typing import Any, NamedTuple

import matplotlib
import numpy as np
from PIL import Image
from skimage.transform import resize

from uim.common import image_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

MODEL_ROWS: int = 240
MODEL_COLUMNS: int = 320
OUTPUT_SCALE: int = 2  # the model output has twice the input resolution
CHANNEL_MEANS: tuple[float, float, float] = (103.939, 116.779, 123.68)  # RGB order


class Letterbox(NamedTuple):
    """Placement of a screenshot in the model input and its inverse."""

    tall: bool
    placed_rows: int  # size of the screenshot in the model input
    placed_columns: int
    top: int  # offset in the model input
    left: int
    output_rows: int  # size of the resized model output
    output_columns: int
    crop_start: int  # first kept row (wide) or column (tall) of the output


def letterbox(width: int, height: int) -> Letterbox:
    """Compute the letterbox geometry for a screenshot of the given size."""
    out_rows = MODEL_ROWS * OUTPUT_SCALE
    out_columns = MODEL_COLUMNS * OUTPUT_SCALE
    if MODEL_COLUMNS * height > MODEL_ROWS * width:
        placed_columns = max(MODEL_ROWS * width // height, 1)
        output_columns = out_columns * height // out_rows
        return Letterbox(
            tall=True,
            placed_rows=MODEL_ROWS,
            placed_columns=placed_columns,
            top=0,
            left=(MODEL_COLUMNS - placed_columns) // 2,
            output_rows=height,
            output_columns=output_columns,
            crop_start=(output_columns - width) // 2,
        )
    placed_rows = max(MODEL_COLUMNS * height // width, 1)
    output_rows = out_rows * width // out_columns
    return Letterbox(
        tall=False,
        placed_rows=placed_rows,
        placed_columns=MODEL_COLUMNS,
        top=(MODEL_ROWS - placed_rows) // 2,
        left=0,
        output_rows=output_rows,
        output_columns=width,
        crop_start=(output_rows - height) // 2,
    )


def model_input(image: Image.Image, box: Letterbox) -> np.ndarray:
    """Build the mean-subtracted model input of shape (1, 240, 320, 3), float64."""
    placed = image.resize((box.placed_columns, box.placed_rows), Image.Resampling.BICUBIC)
    canvas = np.zeros((MODEL_ROWS, MODEL_COLUMNS, 3), dtype=np.uint8)
    canvas[
        box.top : box.top + box.placed_rows,
        box.left : box.left + box.placed_columns,
    ] = np.asarray(placed)
    data = canvas.astype(np.float64)
    for channel, mean in enumerate(CHANNEL_MEANS):
        data[..., channel] -= mean
    return data[np.newaxis]


def map_to_screenshot(saliency: np.ndarray, box: Letterbox, width: int, height: int) -> np.ndarray:
    """Resize a model output map to the screenshot and drop the letterbox margins."""
    resized = resize(saliency, (box.output_rows, box.output_columns))
    if box.tall:
        return resized[:, box.crop_start : box.crop_start + width]
    return resized[box.crop_start : box.crop_start + height, :]


def heatmap_image(saliency: np.ndarray) -> Image.Image:
    """Colour the raw saliency values with viridis, without normalization."""
    rgba = matplotlib.colormaps["viridis"](saliency)
    return Image.fromarray((rgba * 255).astype(np.uint8)).convert("RGB")


def overlay_image(saliency: np.ndarray, screenshot: np.ndarray) -> Image.Image:
    """Blend the min-max normalized heatmap over the screenshot."""
    low = saliency.min()
    high = saliency.max()
    if high == low:
        weight = np.zeros_like(saliency)
    else:
        weight = (saliency - low) / (high - low)
    color = matplotlib.colormaps["viridis"](weight)[..., :3]
    weight3 = weight[..., np.newaxis]
    blended = (color * 255.0) * weight3 + screenshot * (1 - weight3)
    return Image.fromarray(blended.astype(np.uint8)).convert("RGB")


class Metric(UIMMetricInterface):
    """
    Metric: MD-EAM (Multi-Duration Element Attention Model).
    """

    @classmethod
    def execute_metric(
        cls,
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
    ) -> list[int | float | str] | None:
        """
        Execute the metric.

        Args:
            gui_image: GUI image (PNG) encoded in Base64

        Kwargs:
            gui_type: GUI type, desktop = 0 (default), mobile = 1 (unused)
            gui_segments: GUI segments (unused)
            gui_url: GUI URL (unused)

        Returns:
            Results:
              - Heatmap after 0.5 s (PNG image encoded in Base64)
              - Heatmap after 3 s (PNG image encoded in Base64)
              - Heatmap after 5 s (PNG image encoded in Base64)
              - Overlay after 0.5 s (PNG image encoded in Base64)
              - Overlay after 3 s (PNG image encoded in Base64)
              - Overlay after 5 s (PNG image encoded in Base64)
        """
        from uim.metrics.m30.multiduration_models import predict_mdeam

        image = image_utils.rgb_image(gui_image)
        width, height = image.size
        box = letterbox(width, height)
        prediction = predict_mdeam(model_input(image, box))
        screenshot = np.asarray(image)
        maps = [
            map_to_screenshot(prediction[0, duration, :, :, 0], box, width, height)
            for duration in range(3)
        ]
        images = [heatmap_image(m) for m in maps]
        images += [overlay_image(m, screenshot) for m in maps]
        return [image_utils.to_png_image_base64(img) for img in images]
