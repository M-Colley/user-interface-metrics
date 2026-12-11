"""
Check that the generated metrics reference is up to date with the metadata.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_metrics_reference_is_current():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gen_metrics_reference.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"{result.stdout}Run: python scripts/gen_metrics_reference.py"


def test_standards_reference_is_current():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "gen_standards_reference.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"{result.stdout}Run: python scripts/gen_standards_reference.py"
