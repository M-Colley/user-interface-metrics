"""
Tests for the abbreviation consistency metric (m41).
"""

import pytest

from tests.metrics.dom_fixtures import blank_image, item
from uim.metrics.m41.m41_abbreviations import Metric, find_conflicts, load_dictionary


def target(text, group=None):
    return item(0, 0, 50, 20, text=text, group=group)


def label(text, group=None):
    return item(0, 0, 50, 20, text=text, group=group)


def test_dictionary_loads():
    d = load_dictionary()
    assert d["info"] == (("information",), False, None)
    assert d["no"][1] is True
    assert d["jan"][2] == "month" and d["sat"][2] == "weekday"
    assert "app" not in d  # lexicalized
    assert len(d) >= 100


def test_dictionary_conflict():
    assert find_conflicts(["Info", "More information"]) == [("Info", "information")]


def test_period_required_for_ambiguous_keys():
    assert find_conflicts(["No", "number"]) == []
    assert find_conflicts(["No.", "number"]) == [("No.", "number")]


def test_period_rule_truncation_and_contraction():
    assert find_conflicts(["Approx. 5", "Approximately"]) == [("Approx.", "Approximately")]
    assert find_conflicts(["Mgr.", "Manager"]) == [("Mgr.", "Manager")]


def test_dictionary_entry_is_authoritative():
    # "Dec" is a month: words that only share its letters are no expansions
    assert find_conflicts(["Dec.", "Declaration", "domestic"]) == []
    assert find_conflicts(["Dec.", "December"]) == [("Dec.", "December")]


def test_period_rule_needs_one_stem():
    assert find_conflicts(["Gen.", "General", "Generation"]) == []  # ambiguous
    assert find_conflicts(["Accom.", "Accommodation", "Accommodations"]) == [
        ("Accom.", "Accommodation"),
        ("Accom.", "Accommodations"),
    ]


def test_acronym_needs_complete_text():
    assert find_conflicts(["DST", "The Defense of the Sampo Turku Art Museum"]) == []
    assert find_conflicts(["DMV", "Department of Motor Vehicles (DMV)"]) == [
        ("DMV", "Department of Motor Vehicles")
    ]


def test_running_text_and_long_texts_are_skipped():
    dom = {
        "lang": "en",
        "targets": [{**target("Info", 1), "in_text": True}, target("More information", 2)],
        "labels": [label("Read the info about our plans for the next year", 3)],
    }
    assert Metric.execute_metric(blank_image(), gui_dom=dom) == [0, 0, 0, ""]


def test_content_links_in_main_are_skipped():
    main = {"role": "main"}
    link = {**target("Info", 1), "tag": "a", "landmark": 0}
    dom = {"lang": "en", "landmarks": [main], "targets": [link, target("More information", 2)]}
    dom["labels"] = []
    assert Metric.execute_metric(blank_image(), gui_dom=dom)[:3] == [0, 0, 0]
    dom["targets"][0] = {**link, "tag": "button"}  # controls in main count
    assert Metric.execute_metric(blank_image(), gui_dom=dom)[:3] == [1, 1, 0]


def test_period_rule_ignores_sentence_end():
    assert find_conflicts(["Please read the manual.", "Man"]) == []
    assert find_conflicts(["We went there and ate cake.", "Cakes"]) == []


def test_acronym_expansion():
    assert find_conflicts(["FAQ", "Frequently Asked Questions"]) == [
        ("FAQ", "Frequently Asked Questions")
    ]
    assert find_conflicts(["FAQ", "Frequently asked questions"]) == []  # sentence case
    assert find_conflicts(["AI", "Report an issue"]) == []  # two letters
    assert find_conflicts(["Search Engine Optimization", "SEO"]) == [
        ("SEO", "Search Engine Optimization")
    ]
    assert find_conflicts(["Department of Motor Vehicles", "DMV"]) == [
        ("DMV", "Department of Motor Vehicles")
    ]
    assert find_conflicts(["FAQ", "Help"]) == []


def test_period_inside_a_name_is_ignored():
    assert find_conflicts(["GOV.UK", "Government"]) == []


def test_titles_domains_and_acronyms_are_skipped():
    assert find_conflicts(["John Smith Sr. said", "Srpski", "sister"]) == []  # two letters
    assert find_conflicts(["wikipedia.org", "Organization"]) == []  # domain name
    assert find_conflicts(["https://example.com/info", "Information"]) == []  # path
    assert find_conflicts(["Contact HR", "Price per hour"]) == []  # acronym in mixed case
    assert find_conflicts(["INFO", "More information"]) == [("INFO", "information")]


def test_group_rule_needs_same_term_or_closed_set():
    def groups(*texts):
        dom = {"targets": [target(t, 1) for t in texts], "labels": []}
        return Metric.execute_metric(blank_image(), gui_dom=dom)[2]

    assert groups("Repo", "Request") == 0  # different terms
    assert groups("Info", "Information") == 1  # same term
    assert groups("Jan", "February", "Mar.") == 1  # months
    assert groups("Mon", "Tuesday") == 1  # weekdays
    assert groups("Jan", "Tuesday") == 0  # different sets


def test_no_conflict_without_both_forms():
    assert find_conflicts(["Info", "Contact"]) == []
    assert find_conflicts(["Information", "Contact"]) == []
    assert find_conflicts([]) == []


def test_results():
    dom = {
        "lang": "en-US",
        "targets": [
            target("Info", 1),
            target("February", 1),
            target("Jan", 1),
            target("Contact", 2),
            target("FAQ", 2),
            target("Frequently Asked Questions", 2),
        ],
        "labels": [label("More information", 3)],
    }
    n, terms, groups, detail = Metric.execute_metric(blank_image(), gui_dom=dom)
    assert n == 3  # info, jan, faq
    assert terms == 2  # info, faq
    assert groups == 1
    assert "Info / information" in detail
    assert "FAQ / Frequently Asked Questions" in detail
    assert "(same group)" in detail


def test_clean_page():
    dom = {"targets": [target("Home", 1), target("Contact", 1)], "labels": []}
    assert Metric.execute_metric(blank_image(), gui_dom=dom) == [0, 0, 0, ""]


def test_no_texts():
    dom = {"targets": [target("")], "labels": []}
    assert Metric.execute_metric(blank_image(), gui_dom=dom)[:3] == [None, None, None]


def test_other_language():
    dom = {"lang": "de-DE", "targets": [target("Info")], "labels": []}
    assert Metric.execute_metric(blank_image(), gui_dom=dom) == [
        None,
        None,
        None,
        "Not applicable: page language de",
    ]


def test_requires_dom():
    with pytest.raises(ValueError, match="DOM"):
        Metric.execute_metric(blank_image())
    with pytest.raises(ValueError, match="labels"):
        Metric.execute_metric(blank_image(), gui_dom={"targets": []})
