"""
Tests for uim.common.dom_utils.
"""

import pytest

from uim.common import dom_utils


def test_join_details_cuts_between_entries():
    entries = [f"entry {i:02d}" for i in range(100)]
    text = dom_utils.join_details(entries, max_chars=50)
    shown = text.split("; and ")[0].split("; ")
    assert all(e in entries for e in shown)  # no entry is cut
    assert text.endswith(f"; and {100 - len(shown)} more")
    assert len(text) <= 50 + len("; and 100 more")


def test_join_details_short_lists():
    assert dom_utils.join_details([]) == ""
    assert dom_utils.join_details(["a", "b"]) == "a; b"
    long = "x" * 600
    assert dom_utils.join_details([long, "b"]) == long + "; and 1 more"  # first entry always


def test_require_dom():
    dom = {"targets": [], "labels": []}
    assert dom_utils.require_dom(dom, "targets") is dom
    with pytest.raises(ValueError, match="icons"):
        dom_utils.require_dom(dom, "targets", "icons")
