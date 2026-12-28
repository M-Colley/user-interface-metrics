"""
Download the CMU Pronouncing Dictionary (NLTK corpus cmudict) with retries.

textstat counts the syllables of m35 with this corpus and downloads it on first
use with a single request. The workflows run this script first and cache
~/nltk_data, so that a short outage of the download server does not fail them.

Usage:
    uv run python scripts/download_cmudict.py
"""

import sys
import time
from pathlib import Path

import nltk

ATTEMPTS = 5


def main() -> int:
    try:
        nltk.data.find("corpora/cmudict")
        return 0
    except LookupError:
        pass
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(10 * 2**attempt)
        if nltk.download("cmudict", download_dir=str(Path.home() / "nltk_data")):
            return 0
    print(f"Could not download cmudict in {ATTEMPTS} attempts.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
