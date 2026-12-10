"""
Tests for the readability metric (m35).
"""

import pytest

pytest.importorskip("textstat")

from tests.metrics.dom_fixtures import blank_image
from uim.metrics.m35.m35_readability import Metric, sentences

SIMPLE = "The cat sat on the mat. The dog ran to the cat. " * 12
COMPLEX = (
    "Notwithstanding considerable methodological heterogeneity, contemporary investigations "
    "demonstrate that organisational interventions substantially influence institutional "
    "performance characteristics. "
) * 10


def test_simple_text_is_easier_than_complex_text():
    simple = Metric.execute_metric(blank_image(), gui_dom={"lang": "en", "prose": [SIMPLE]})
    hard = Metric.execute_metric(blank_image(), gui_dom={"lang": "en-GB", "prose": [COMPLEX]})
    assert simple[2] >= 100 and hard[2] >= 100
    assert simple[0] > 90 > 30 > hard[0]
    assert simple[1] < 9 < hard[1]


def test_short_or_non_english_text_is_not_scored():
    assert Metric.execute_metric(blank_image(), gui_dom={"prose": ["Too short."]})[:2] == [
        None,
        None,
    ]
    german = {"lang": "de", "prose": [SIMPLE]}
    assert Metric.execute_metric(blank_image(), gui_dom=german)[:2] == [None, None]


def test_only_blocks_with_sentence_punctuation_count():
    links = ["Universal Credit account: sign in", "Personal tax account: sign in or set up"]
    quoted = ['He said "Stop."', "Is it (really)?", "Wait\u2026"]
    assert sentences(links + quoted + ["The cat sat. "]) == [*quoted, "The cat sat."]
    # 100 link labels alone are no prose
    dom = {"lang": "en", "prose": links * 50}
    assert Metric.execute_metric(blank_image(), gui_dom=dom) == [None, None, 0]
    dom["prose"] += [SIMPLE]  # mixed page: only the sentences are scored
    assert Metric.execute_metric(blank_image(), gui_dom=dom)[1] < 9
