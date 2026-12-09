"""
Utility functions for tests.
"""

from tests.common.constants import DATA_TESTS_EXPECTED_RESULTS_DIR, DATA_TESTS_INPUT_VALUES_DIR
from uim.common import image_utils


def load_input(filename: str) -> str:
    """Load a test input image (PNG) encoded in Base64."""
    return image_utils.read_image(DATA_TESTS_INPUT_VALUES_DIR / filename)


def load_expected_result(filename: str) -> str:
    """Load an expected result image (PNG) encoded in Base64."""
    return image_utils.read_image(DATA_TESTS_EXPECTED_RESULTS_DIR / filename)
