"""
Metric:
    Abbreviation consistency


Description:
    Checks whether the interface abbreviates the same term in one place and
    writes it in full in another place. The metric reads the visible text of
    interactive targets and of labels (headings, table headers, legends, and
    similar elements). It skips links in running text, links whose nearest
    landmark is main, and texts of more than 6 words, because these belong to
    the page content. Controls and headings in main and links in landmarks
    nested in main (for example a navigation menu) count.

    Abbreviations come from three sources. (1) A dictionary of common
    interface abbreviations (abbreviations_en.json, for example "Info" for
    "information" and "Jan" for "January"). UIM authors compiled the
    dictionary. It favors precision over recall: ambiguous words (for example
    "no", "min", "sec") count only with a trailing period. Lexicalized
    short forms such as "app" are not listed. For a dictionary entry, only
    its listed expansions count as full forms. (2) A period rule for words
    outside the dictionary: a token of 3 to 5 letters with a trailing period
    that is a truncation or a contraction of a longer word on the page. The
    rule counts only if all such words share one stem (for example
    "approximate" and "approximately"); "Gen." next to "general" and
    "generation" is ambiguous and skipped. Two-letter forms such as "Dr." or
    "Sr." are conventional titles and count only through the dictionary.
    (3) Acronyms of 3 to 6 capital letters whose letters are the initials of
    the capitalized words of another complete target text (for example
    "SEO" and "Search Engine Optimization"). Stop words and the acronym
    itself in parentheses may surround the words. Two-letter acronyms and
    sentence-case word sequences are skipped, because they matched by chance
    on real pages (for example "AI" and "an issue"). In text with lowercase
    letters, a capitalized token (for example "HR") is an acronym and is not
    matched against the dictionary. Letters after a period, slash, or at
    sign belong to domain names, paths, or addresses and are skipped.

    Result 1 counts terms that occur in both forms. Result 2 counts groups
    (menus, lists, tables) in which one item abbreviates a term and another
    item writes the same term in full, or another member of the same closed
    set (months or weekdays, for example "Jan" next to "February"). News
    style guides abbreviate only the longer month names; the metric reports
    such mixes as well. Mahajan and Shneiderman (1997) found in a 60-subject
    experiment that inconsistent terminology slowed performance by 10 to 25
    percent. Smith and Mosier (1986) recommend complete words over
    abbreviations (2.0/16) and one simple abbreviation rule (1.0/19, 1.0/20,
    2.0/18). The metric checks neither the rule nor the legibility of the
    abbreviations.

    Limitations. The metric covers English. For other page languages all
    numeric results are None. The dictionary is incomplete. The period rule
    and the acronym rule are heuristics without validation. The metric does
    not test whether abbreviations are expanded for users (WCAG 2.2 SC
    3.1.4, AAA).

    The helpers find_conflicts and ui_texts are public interfaces that
    other modules import.


References:
    1.  Smith, S. L., and Mosier, J. N. (1986). Guidelines for Designing User
        Interface Software (ESD-TR-86-278). The MITRE Corporation.
        Guidelines 1.0/19, 1.0/20, 2.0/16, and 2.0/18.
        https://hcibib.org/sam/

    2.  Ehrenreich, S. L. (1985). Computer abbreviations: Evidence and
        synthesis. Human Factors, 27(2), 143-155.
        doi: https://doi.org/10.1177/001872088502700202

    3.  Mahajan, R., and Shneiderman, B. (1997). Visual and textual
        consistency checking tools for graphical user interfaces. IEEE
        Transactions on Software Engineering, 23(11), 722-735.
        doi: https://doi.org/10.1109/32.637386

    4.  W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2. Success
        Criterion 3.1.4 Abbreviations (AAA).
        https://www.w3.org/WAI/WCAG22/Understanding/abbreviations.html


Change log:
    v1.1 (2026-12-09)
      * Skip links in running text (targets with in_text), links whose
        nearest landmark is main, and texts of more than 6 words.
      * Dictionary entries count only their listed expansions; the period
        rule needs candidate words of one stem; acronyms need a complete
        target text as full form.

    v1.0 (2026-12-09)
      * Initial implementation (UIM)
"""

import json
import re
from collections import defaultdict
from collections.abc import Sequence
from functools import lru_cache
from importlib import resources
from typing import Any

from uim.common import dom_utils
from uim.common.constants import GUI_TYPE_DESKTOP
from uim.metrics.interfaces import UIMMetricInterface

__author__ = "Mark Colley"
__date__ = "2026-12-09"
__version__ = "1.1"

# A period that directly precedes a letter (GOV.UK, e.g.) is not an abbreviation period.
# Letters after a period, slash, or at sign belong to domain names, paths, or addresses.
TOKEN_RE = re.compile(r"(?<![./@])[A-Za-z]+(?:\.(?![A-Za-z]))?")
STOPWORDS = frozenset({"of", "and", "the", "for", "to", "in", "on", "a", "&"})
# Texts with more words are running text or titles, not interface labels
MAX_WORDS: int = 6


@lru_cache(maxsize=1)
def load_dictionary() -> dict[str, tuple[tuple[str, ...], bool, str | None]]:
    """Map each abbreviation to (expansions, period_required, closed set such as "month")."""
    raw = json.loads(
        resources.files("uim.metrics.m41")
        .joinpath("abbreviations_en.json")
        .read_text(encoding="utf-8")
    )
    return {
        k: (tuple(v["expansions"]), bool(v.get("period_required")), v.get("set"))
        for k, v in raw.items()
    }


def _tokens(text: str) -> list[tuple[str, str]]:
    """Tokens as (written, lowercase letters)."""
    return [(t, t.rstrip(".").lower()) for t in TOKEN_RE.findall(text)]


def _is_subsequence(short: str, word: str) -> bool:
    it = iter(word)
    return all(c in it for c in short)


def _period_expansions(letters: str, words: dict[str, set[str]]) -> list[str]:
    """
    Words of at least len + 2 letters that the letters truncate or contract.

    Returns no words if the candidates do not share one stem, that is, if
    the shortest candidate is not a prefix of all others.
    """
    n = len(letters)
    found = sorted(
        (
            w
            for w in words
            if len(w) >= n + 2
            and w[0] == letters[0]
            and (w.startswith(letters) or (w[-1] == letters[-1] and _is_subsequence(letters, w)))
        ),
        key=len,
    )
    if found and all(w.startswith(found[0]) for w in found):
        return found
    return []


def _acronym_key(words: list[tuple[str, str]]) -> tuple[str, str] | None:
    """
    (initials, full form) of a complete text that could expand an acronym.

    The text must consist of 3 to 6 capitalized content words, stop words,
    and optionally the acronym in capitals (for example "Department of Motor
    Vehicles (DMV)"). Returns None for other texts.
    """
    content = [k for k, (_, letters) in enumerate(words) if letters not in STOPWORDS]
    initials = "".join(words[k][1][0] for k in content)
    # Drop a trailing or leading copy of the acronym, as in "Search Engine Optimization (SEO)"
    for k in (content[-1:] + content[:1]) if len(content) > 3 else []:
        written = words[k][0].rstrip(".")
        rest = [c for c in content if c != k]
        if written.isupper() and written.lower() == "".join(words[c][1][0] for c in rest):
            content = rest
            initials = written.lower()
            break
    if not 3 <= len(content) <= 6 or not all(words[k][0][0].isupper() for k in content):
        return None  # Title Case names only
    form = " ".join(w.rstrip(".") for w, _ in words[content[0] : content[-1] + 1])
    return initials, form


class _Scan:
    """Abbreviations and full forms found in a list of texts."""

    def __init__(self, texts: Sequence[tuple[str, bool]]):
        dictionary = load_dictionary()
        expansion_set = {e: entry[2] for entry in dictionary.values() for e in entry[0]}
        tokens = [_tokens(t) for t, _ in texts]
        word_forms: dict[str, set[str]] = defaultdict(set)
        for toks in tokens:
            for written, letters in toks:
                word_forms[letters].add(written.rstrip("."))
        # lowercase letters -> form as written, per text
        self.words: list[dict[str, str]] = [
            {letters: written.rstrip(".") for written, letters in toks} for toks in tokens
        ]
        # abbreviation as written -> full forms as written that occur in the texts
        self.abbreviations: dict[str, set[str]] = {}
        # per text: (abbreviation as written, lowercase expansions, closed set or None)
        self.text_abbreviations: dict[int, list[tuple[str, set[str], str | None]]] = defaultdict(
            list
        )
        # per text: (full form as written, closed set) for expansions in a closed set
        self.text_set_words: dict[int, list[tuple[str, str]]] = defaultdict(list)
        for i, toks in enumerate(tokens):
            # In all-capital text (often text-transform: uppercase) the case carries no
            # information. Elsewhere a capitalized token such as HR is an acronym.
            all_caps = all(w.rstrip(".").isupper() for w, _ in toks)
            for idx, (written, letters) in enumerate(toks):
                core = written.rstrip(".")
                period = written.endswith(".")
                closed = expansion_set.get(letters)
                if closed:
                    self.text_set_words[i].append((core, closed))
                if len(core) >= 2 and core.isupper() and not all_caps:
                    continue  # handled by the acronym rule
                expansions: set[str] = set()
                closed_set = None
                found = False
                entry = dictionary.get(letters)
                if entry and (period or not entry[1]):
                    found = True
                    expansions |= set(entry[0])
                    closed_set = entry[2]
                sentence_end = idx == len(toks) - 1 and len(toks) >= 4
                if entry is None and period and 3 <= len(letters) <= 5 and not sentence_end:
                    for e in _period_expansions(letters, word_forms):
                        found = True
                        expansions.add(e)
                if found:
                    forms = set().union(*(word_forms.get(e, set()) for e in expansions))
                    self.abbreviations.setdefault(written, set()).update(forms)
                    self.text_abbreviations[i].append((written, expansions, closed_set))
        self._scan_acronyms(texts, tokens)

    def _scan_acronyms(self, texts, tokens) -> None:
        target_ids = [i for i, (_, is_target) in enumerate(texts) if is_target]
        expansions: dict[str, list[tuple[int, str]]] = defaultdict(list)
        for j in target_ids:
            key = _acronym_key(tokens[j])
            if key:
                expansions[key[0]].append((j, key[1]))
        for i in target_ids:
            raw = [w.rstrip(".") for w, _ in tokens[i]]
            if len(raw) >= 2 and all(w.isupper() for w in raw):
                continue  # all-capital text such as a transformed label
            for acronym in {w for w in raw if 3 <= len(w) <= 6 and w.isupper()}:
                forms = {form for j, form in expansions.get(acronym.lower(), []) if j != i}
                if forms:
                    self.abbreviations.setdefault(acronym, set()).update(forms)


def ui_texts(dom: dict[str, Any]) -> list[tuple[str, bool, Any]]:
    """
    Interface label texts of a DOM snapshot as (text, is_target, group).

    Takes the whitespace-collapsed visible text of targets and labels. Skips
    links in running text (``in_text``), links whose nearest landmark is
    main (content links), and texts of more than MAX_WORDS words.
    """
    landmarks = dom.get("landmarks") or []
    main = {i for i, lm in enumerate(landmarks) if lm.get("role") == "main"}
    items = []
    for collection in ("targets", "labels"):
        for it in dom[collection]:
            link = it.get("tag") == "a" or it.get("role") == "link"
            if it.get("in_text") or (
                collection == "targets" and link and it.get("landmark") in main
            ):
                continue
            text = " ".join((it.get("text") or "").split())
            if text and len(text.split()) <= MAX_WORDS:
                items.append((text, collection == "targets", it.get("group")))
    return items


def find_conflicts(texts: Sequence[str]) -> list[tuple[str, str]]:
    """
    Terms that occur both abbreviated and in full in ``texts``.

    Returns sorted unique (abbreviation as written, full form as written)
    pairs. Acronyms count when the full form occurs in another text.
    """
    scan = _Scan([(t, True) for t in texts if t])
    return sorted({(a, f) for a, forms in scan.abbreviations.items() for f in forms})


def _mixed_groups(scan: _Scan, groups: dict[Any, list[int]]) -> list[tuple[str, str]]:
    """
    (abbreviation, full form) of the first mixing item pair of each group.

    A group mixes forms if one item abbreviates a term and another item
    writes the same term in full, or another member of the same closed set
    in full (for example "Jan" and "February").
    """
    mixed = []
    for items in groups.values():
        if len(items) < 2:
            continue
        pair = None
        for i in items:
            for written, expansions, closed_set in scan.text_abbreviations.get(i, []):
                for j in items:
                    if j == i:
                        continue
                    same = sorted(expansions & scan.words[j].keys())
                    if same:
                        pair = (written, scan.words[j][same[0]])
                        break
                    if closed_set:
                        member = next(
                            (w for w, s in scan.text_set_words.get(j, []) if s == closed_set),
                            None,
                        )
                        if member:
                            pair = (written, member)
                            break
                if pair:
                    break
            if pair:
                break
        if pair:
            mixed.append(pair)
    return mixed


def _detail(pairs: list[tuple[str, str]], mixed: list[tuple[str, str]]) -> str:
    entries = [f"{a} / {f}" for a, f in pairs] + [f"{a} / {f} (same group)" for a, f in mixed]
    return dom_utils.join_details(entries)


class Metric(UIMMetricInterface):
    """
    Metric: Abbreviation consistency.
    """

    @staticmethod
    def execute_metric(
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
        gui_dom: dict[str, Any] | None = None,
    ) -> list[int | str | None]:
        """
        Execute the metric.

        Kwargs:
            gui_dom: DOM snapshot from uim.capture (required)

        Returns:
            Results (list of measures)
            - Abbreviations (int; distinct, case-folded; None if no texts or not English)
            - Terms both abbreviated and written in full (int)
            - Groups mixing abbreviated and full labels (int)
            - Inconsistent terms (str)
        """
        dom = dom_utils.require_dom(gui_dom, "targets", "labels")
        lang = dom.get("lang")
        if lang and not lang.lower().startswith("en"):
            code = re.split(r"[-_]", lang.lower())[0]
            return [None, None, None, f"Not applicable: page language {code}"]

        items = ui_texts(dom)
        texts = [(text, is_target) for text, is_target, _ in items]
        item_groups = [group for _, _, group in items]
        if not texts:
            return [None, None, None, "No texts"]

        scan = _Scan(texts)
        pairs = sorted({(a, f) for a, forms in scan.abbreviations.items() for f in forms})
        terms = {a.rstrip(".").casefold() for a, _ in pairs}
        groups: dict[Any, list[int]] = defaultdict(list)
        for i, g in enumerate(item_groups):
            if g is not None:
                groups[g].append(i)
        mixed = _mixed_groups(scan, groups)
        keys = {a.rstrip(".").casefold() for a in scan.abbreviations}
        return [len(keys), len(terms), len(mixed), _detail(pairs, mixed)]
