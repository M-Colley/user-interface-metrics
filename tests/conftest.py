import os
import sys
from pathlib import Path

# Make `tests.common` importable and run metrics from a source checkout.
ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

os.environ.setdefault("KERAS_BACKEND", "torch")
