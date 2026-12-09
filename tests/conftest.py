import os
import sys
from pathlib import Path

# Make `tests.common` importable and run metrics from a source checkout.
ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

os.environ.setdefault("KERAS_BACKEND", "torch")


import pytest  # noqa: E402


def require_weights(name: str) -> None:
    """Skip a test unless the model weights are cached or downloads are allowed."""
    from uim import weights

    spec = weights.WEIGHTS[name]
    cached = (weights.cache_dir() / spec.filename).is_file()
    if not cached and os.environ.get("UIM_ALLOW_DOWNLOADS") != "1":
        pytest.skip(f"weights '{name}' not cached; set UIM_ALLOW_DOWNLOADS=1 to download")
