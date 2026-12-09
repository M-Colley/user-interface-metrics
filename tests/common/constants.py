"""
Constants for tests.
"""

from pathlib import Path

DATA_DIR: Path = Path(__file__).resolve().parents[1] / "data"
DATA_TESTS_INPUT_VALUES_DIR: Path = DATA_DIR / "input_values"
DATA_TESTS_EXPECTED_RESULTS_DIR: Path = DATA_DIR / "expected_results"
IDIFF_TOLERANCE: float = 0.0001
