"""
Image utility functions.

Images travel through UIM as PNG files encoded in Base64 (the format AIM 2
used on the wire and in its metric interface). The helpers below convert
between that representation, files, raw bytes, PIL images, and NumPy arrays.

Derived from the AIM image utilities by Markku Laine (Aalto University).
"""

import base64
import binascii
import functools
import pathlib
import struct
import zlib
from io import BytesIO

import deflate
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from uim.common.constants import (
    IMAGE_BACKGROUND_COLOR,
    IMAGE_COMPRESS_LEVEL_PNG,
    IMAGE_QUALITY_JPEG,
    MAX_INPUT_PIXELS,
    VIEWPORTS,
    GUIType,
)
from uim.exceptions import ValidationError

Image.MAX_IMAGE_PIXELS = MAX_INPUT_PIXELS

ImageSource = str | bytes | pathlib.Path | Image.Image

# ----------------------------------------------------------------------------
# Encoding and decoding
# ----------------------------------------------------------------------------


def read_image(filepath: pathlib.Path | str) -> str:
    """Read an image file and return its bytes encoded in Base64."""
    return base64.b64encode(pathlib.Path(filepath).read_bytes()).decode("ascii")


def write_image(image_base64: str, filepath: pathlib.Path | str) -> None:
    """Write an image encoded in Base64 to a file."""
    pathlib.Path(filepath).write_bytes(base64.b64decode(image_base64))


def strip_data_url(data: str) -> str:
    """Return the Base64 payload of a ``data:`` URL, or the input if it is not a data URL."""
    if data.startswith("data:"):
        header, _, payload = data.partition(",")
        if ";base64" not in header:
            raise ValidationError("Data URL must be Base64 encoded")
        return payload
    return data


def b64decode_strict(image_base64: str) -> bytes:
    """Decode Base64 and raise a ValidationError for malformed input."""
    try:
        return base64.b64decode(strip_data_url(image_base64), validate=True)
    except (binascii.Error, ValueError) as err:
        raise ValidationError(f"Invalid Base64 image data: {err}") from err


def open_image(image_base64: str) -> Image.Image:
    """Decode a Base64 image into a PIL image."""
    try:
        img = Image.open(BytesIO(b64decode_strict(image_base64)))
        img.load()
    except (UnidentifiedImageError, OSError) as err:
        raise ValidationError(f"Unsupported or corrupt image: {err}") from err
    except Image.DecompressionBombError as err:
        raise ValidationError(str(err)) from err
    return img


def to_png_image_base64(
    pil_image: Image.Image,
    png_image_compress_level: int = IMAGE_COMPRESS_LEVEL_PNG,
) -> str:
    """Convert a PIL image to a PNG image encoded in Base64."""
    buffer = BytesIO()
    pil_image.save(buffer, format="PNG", compress_level=png_image_compress_level)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def deterministic_png_bytes(
    rgb: np.ndarray, compress_level: int = IMAGE_COMPRESS_LEVEL_PNG
) -> bytes:
    """
    Encode an RGB uint8 array of shape (height, width, 3) as PNG bytes that are identical on every platform.

    Each row uses the filter (None, Sub, Up, Average, Paeth) with the smallest
    sum of absolute differences, the libpng heuristic. Ties select the lowest
    filter type. The filtered rows are compressed with libdeflate, whose output
    does not depend on the CPU architecture (NEWS of libdeflate 0.8).
    """
    height, width, _ = rgb.shape
    rows = rgb.reshape(height, width * 3).astype(np.int16)
    left = np.zeros_like(rows)
    left[:, 3:] = rows[:, :-3]
    up = np.zeros_like(rows)
    up[1:] = rows[:-1]
    upper_left = np.zeros_like(rows)
    upper_left[1:, 3:] = rows[:-1, :-3]
    estimate = left + up - upper_left
    dist_left, dist_up, dist_corner = (
        np.abs(estimate - left),
        np.abs(estimate - up),
        np.abs(estimate - upper_left),
    )
    paeth = np.where(
        (dist_left <= dist_up) & (dist_left <= dist_corner),
        left,
        np.where(dist_up <= dist_corner, up, upper_left),
    )
    filtered = np.stack(
        [rows, rows - left, rows - up, rows - ((left + up) >> 1), rows - paeth]
    ).astype(np.uint8)  # modulo 256
    cost = np.abs(filtered.view(np.int8).astype(np.int32)).sum(axis=2)
    filter_type = cost.argmin(axis=0)
    chosen = np.take_along_axis(filtered, filter_type[None, :, None], axis=0)[0]
    scanlines = np.concatenate([filter_type.astype(np.uint8)[:, None], chosen], axis=1)
    compressed = bytes(deflate.zlib_compress(scanlines.tobytes(), compress_level))

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    signature = bytes.fromhex("89504e470d0a1a0a")
    return signature + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")


def to_jpeg_image_base64(
    pil_image: Image.Image, jpeg_image_quality: int = IMAGE_QUALITY_JPEG
) -> str:
    """Convert a PIL image to a JPEG image encoded in Base64."""
    buffer = BytesIO()
    pil_image.save(buffer, format="JPEG", quality=jpeg_image_quality)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def has_alpha(img: Image.Image) -> bool:
    """Return True if the image has an alpha channel or a transparent color."""
    return img.mode in ("RGBA", "RGBa", "LA", "La", "PA") or "transparency" in img.info


def flatten_alpha(img: Image.Image) -> Image.Image:
    """
    Composite an image onto a white background and return an RGB image.

    PIL's ``convert("RGB")`` drops the alpha channel without compositing, so a
    transparent black pixel stays black. Compositing on white follows the
    documented behavior of the AIM metrics ("transparent -> white pixels").
    """
    if has_alpha(img):
        rgba = img.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (*IMAGE_BACKGROUND_COLOR, 255))
        return Image.alpha_composite(background, rgba).convert("RGB")
    return img.convert("RGB")


def rgb_image(image_base64: str) -> Image.Image:
    """Decode a Base64 image into an RGB PIL image with transparency composited on white."""
    return flatten_alpha(open_image(image_base64))


def convert_image(png_image_base64: str, jpeg_image_quality: int = IMAGE_QUALITY_JPEG) -> str:
    """Convert a PNG image to a JPEG image, both encoded in Base64."""
    return to_jpeg_image_base64(rgb_image(png_image_base64), jpeg_image_quality=jpeg_image_quality)


def base64_to_data(image_base64: str) -> np.ndarray:
    """Convert a Base64 image to an RGB uint8 array of shape (height, width, 3)."""
    return np.array(rgb_image(image_base64), dtype=np.uint8)


@functools.lru_cache(maxsize=4)
def rgb_array(image_base64: str) -> np.ndarray:
    """
    Cached, read-only RGB array of a Base64 image.

    Metrics evaluated on the same input share one decode. Copy the array
    before modifying it.
    """
    data = base64_to_data(image_base64)
    data.flags.writeable = False
    return data


def image_size(image_base64: str) -> tuple[int, int]:
    """Return (width, height) of a Base64 image without decoding the pixel data."""
    try:
        with Image.open(BytesIO(b64decode_strict(image_base64))) as img:
            return img.size
    except (UnidentifiedImageError, OSError) as err:
        raise ValidationError(f"Unsupported or corrupt image: {err}") from err


# ----------------------------------------------------------------------------
# Input normalization
# ----------------------------------------------------------------------------


def load_image(source: ImageSource) -> str:
    """
    Load an image from a path, raw bytes, a PIL image, a data URL, or Base64 text.

    Returns:
        PNG image encoded in Base64 (other formats are converted to PNG)
    """
    if isinstance(source, Image.Image):
        return to_png_image_base64(source)
    if isinstance(source, pathlib.Path) or (
        isinstance(source, str)
        and not source.startswith("data:")
        and len(source) < 4096
        and pathlib.Path(source).suffix.lower()
        in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
    ):
        raw = pathlib.Path(source).read_bytes()
    elif isinstance(source, bytes):
        raw = source
    else:
        raw = b64decode_strict(source)
    try:
        img = Image.open(BytesIO(raw))
        img.load()
    except Image.DecompressionBombError as err:
        raise ValidationError(str(err)) from err
    except (UnidentifiedImageError, OSError) as err:
        raise ValidationError(f"Unsupported or corrupt image: {err}") from err
    if img.format == "PNG":
        return base64.b64encode(raw).decode("ascii")
    return to_png_image_base64(img)


def crop_image(
    image_base64: str,
    png_image_compress_level: int = IMAGE_COMPRESS_LEVEL_PNG,
    gui_type: GUIType | int | str = GUIType.DESKTOP,
) -> str:
    """
    Normalize an image to the canonical viewport of its GUI type.

    Images smaller than the viewport are rejected. Transparent areas are
    composited on white. Larger images are scaled so that they cover the
    viewport and then cropped from the top-left corner, which keeps the
    above-the-fold region of full-page screenshots. Opaque PNG images that
    already match the viewport are returned unchanged.

    Args:
        image_base64: Image encoded in Base64
        png_image_compress_level: PNG compression level [0, 9]
        gui_type: GUI type that selects the viewport (desktop 1280 x 800, mobile 390 x 844)

    Returns:
        PNG image encoded in Base64

    Raises:
        ValidationError: the image is smaller than the viewport or cannot be decoded
    """
    target_w, target_h = VIEWPORTS[GUIType.parse(gui_type)]
    img = open_image(image_base64)
    img_w, img_h = img.size
    if img_w < target_w or img_h < target_h:
        raise ValidationError(
            f"Image is too small (min {target_w} x {target_h} pixels): {img_w} x {img_h} pixels"
        )
    is_png = img.format == "PNG"
    transparent = has_alpha(img)
    if transparent:
        img = flatten_alpha(img)  # transparent areas appear white, as in a browser
    if (img_w, img_h) == (target_w, target_h):
        if is_png and not transparent:
            return strip_data_url(image_base64)  # keep the original bytes (m1 and m2)
        return to_png_image_base64(img, png_image_compress_level=png_image_compress_level)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    scale = max(target_w / img_w, target_h / img_h)
    resized = img.resize(
        (max(target_w, round(img_w * scale)), max(target_h, round(img_h * scale))),
        Image.Resampling.LANCZOS,
    )
    cropped = resized.crop((0, 0, target_w, target_h))
    return to_png_image_base64(cropped, png_image_compress_level=png_image_compress_level)


def fit_image(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Scale and center-crop an image to ``size`` (used for previews and thumbnails)."""
    return ImageOps.fit(img, size, Image.Resampling.LANCZOS)


# ----------------------------------------------------------------------------
# Comparison
# ----------------------------------------------------------------------------


def idiff(image_a_base64: str, image_b_base64: str) -> float:
    """
    Perceived difference between two color images.

    Returns:
        Difference in [0, 1], where 0 = identical and 1 = completely different,
        computed as 1 - (1 + SSIM) / 2 with the mean structural similarity index
    """
    from skimage.metrics import structural_similarity

    a = base64_to_data(image_a_base64)
    b = base64_to_data(image_b_base64)
    if a.shape != b.shape:
        return 1.0
    data_range = max(int(a.max()), int(b.max())) - min(int(a.min()), int(b.min()))
    if data_range == 0:
        return 0.0 if np.array_equal(a, b) else 1.0
    s = structural_similarity(a, b, channel_axis=-1, data_range=data_range)
    return float(1 - (1 + s) / 2)
