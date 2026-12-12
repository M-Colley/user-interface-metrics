"""
Model weights.

Deep learning metrics download their weights on first use, verify the
SHA-256 checksum, and cache them. The cache directory is
``$UIM_WEIGHTS_DIR`` if set, otherwise the operating system cache folder
(for example ``~/.cache/uim/weights`` on Linux).

To work offline, place the files listed in :data:`WEIGHTS` into
``$UIM_WEIGHTS_DIR``, or run ``uim download-models`` once with network access.
The files of m9, m18, and m30 are mirrored from the AIM repository at a fixed
commit, so the checksums identify exactly the models that AIM 2 used. The file
of m42 comes from idealo/image-quality-assessment at a fixed commit.
"""

import functools
import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

AIM_COMMIT = "89cee07f5809a7fb26d11d16822ed0738318b377"
_AIM_RAW = f"https://raw.githubusercontent.com/aalto-ui/aim/{AIM_COMMIT}/backend/aim/metrics"
_AIM_LFS = (
    f"https://media.githubusercontent.com/media/aalto-ui/aim/{AIM_COMMIT}/backend/aim/metrics"
)
IDEALO_COMMIT = "dceaf7c2d218bc6e80b21d6e147e3b56a21b7f31"
_IDEALO_RAW = f"https://raw.githubusercontent.com/idealo/image-quality-assessment/{IDEALO_COMMIT}"


@dataclass(frozen=True)
class WeightFile:
    """A downloadable model file."""

    filename: str
    url: str
    sha256: str
    size: int
    source: str
    used_by: str


WEIGHTS: dict[str, WeightFile] = {
    "nima": WeightFile(
        filename="nima_densenet121.pt",
        url=f"{_AIM_RAW}/m18/dense121_all.pt",
        sha256="eb62d6b0413f5f4e6a0216c3e843fab61740d48576f8e2daeb95f0b7fc928ac9",
        size=28_354_695,
        source="https://github.com/huangeddie/ML-Aesthetics-NIMA (DenseNet-121 trained on AVA, no license)",
        used_by="m18",
    ),
    "umsi": WeightFile(
        filename="umsi_xception_imp1k.h5",
        url=f"{_AIM_LFS}/m9/xception_cl_fus_aspp_imp1k_10kl-3cc0.1mse-5nss5bc_bs4_ep30_valloss-2.5774_full.h5",
        sha256="08ebe0f806ea906693249661a83ce9062d64a71275918c47178923891be5913e",
        size=120_194_112,
        source="http://predimportance.mit.edu (Fosco et al., UIST 2020)",
        used_by="m9",
    ),
    "mdeam": WeightFile(
        filename="mdeam_massvis.hdf5",
        url=f"{_AIM_LFS}/m30/massvis_bucket_500_2000_5000_kl10cc-5nss-1ccmatch3_ep06_valloss1.1899.hdf5",
        sha256="d092744b0606d05d20f7d9ddbb5e71f043cb880200b2dd386eb66d7a6a902285",
        size=124_041_192,
        source="https://github.com/aalto-ui/aim/commit/d5b53bb (Yao Wang, architecture of Fosco et al., CVPR 2020)",
        used_by="m30",
    ),
    "nima_mobilenet": WeightFile(
        filename="nima_mobilenet_ava.hdf5",
        url=f"{_IDEALO_RAW}/models/MobileNet/weights_mobilenet_aesthetic_0.07.hdf5",
        sha256="e563ad91b3d47410e45f7238f07ab8f6abd1bd0c4b18a4b0af9c681a21a91cb2",
        size=13_174_216,
        source="https://github.com/idealo/image-quality-assessment (MobileNet trained on AVA, Apache-2.0)",
        used_by="m42",
    ),
}


def cache_dir() -> Path:
    """Directory that holds downloaded weights."""
    env = os.environ.get("UIM_WEIGHTS_DIR")
    if env:
        return Path(env).expanduser()
    import pooch

    return Path(pooch.os_cache("uim")) / "weights"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


@functools.cache
def fetch(name: str) -> Path:
    """
    Return the local path of a weight file, downloading and verifying it if needed.

    Raises:
        KeyError: unknown weight name
        ValueError: a local file exists but its checksum does not match
    """
    spec = WEIGHTS[name]
    path = cache_dir() / spec.filename
    if path.is_file():
        actual = _sha256(path)
        if actual != spec.sha256:
            raise ValueError(
                f"Checksum mismatch for {path}: expected {spec.sha256}, got {actual}. "
                "Delete the file to download it again."
            )
        return path
    import pooch

    path.parent.mkdir(parents=True, exist_ok=True)
    downloaded = pooch.retrieve(
        url=spec.url,
        known_hash=f"sha256:{spec.sha256}",
        fname=spec.filename,
        path=path.parent,
        progressbar=False,
    )
    return Path(downloaded)


def fetch_all() -> dict[str, Path]:
    """Download all weight files."""
    return {name: fetch(name) for name in WEIGHTS}
