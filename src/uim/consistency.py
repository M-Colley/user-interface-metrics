"""
Consistency across the screens of one interface.

The checks compare the DOM snapshots (version 2, see :mod:`uim.capture`) of
two or more pages that were captured with the same GUI type. They extend
the single-page metrics m37 (icons), m39 (component consistency), and m41
(abbreviation consistency) to a set of pages and add checks that need
several pages:

- Repeated landmarks (header, navigation, search, footer, sidebars) keep
  their horizontal position and width across pages. SHERLOCK compared the
  margins of dialog boxes in the same way (Mahajan and Shneiderman, 1997).
- The text blocks in the main content share left edges and widths across
  pages (a common grid). The main content area may differ between page
  types, for example a full-width home page; the details report it.
- Navigation links that repeat across pages appear in the same relative
  order (WCAG 2.2 SC 3.2.3, Consistent Navigation).
- Links to the same destination and icons with the same glyph in the same
  repeated landmark have the same accessible names on all pages (WCAG 2.2
  SC 3.2.4, Consistent Identification).

The limits for distinct and near-duplicate heights are UIM conventions
without empirical validation (see m39). The other judgments follow WCAG
2.2 Level AA or report differences without a threshold.

References:
    Mahajan, R., and Shneiderman, B. (1997). Visual and textual consistency
    checking tools for graphical user interfaces. IEEE Transactions on
    Software Engineering, 23(11), 722-735. doi:10.1109/32.637386

    W3C (2023). Web Content Accessibility Guidelines (WCAG) 2.2.
    https://www.w3.org/TR/WCAG22/
"""

import itertools
import math
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass, field
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from uim.common import dom_utils
from uim.environment import environment
from uim.metrics.m39.m39_component_consistency import (
    BAD_MIN_HEIGHTS,
    GOOD_MAX_HEIGHTS,
    MAX_BUTTON_HEIGHT,
    MIN_BUTTON_HEIGHT,
    NEAR_DUPLICATE_PERCENT,
    cluster_steps,
    cluster_values,
    count_distinct,
    distribution,
    height_judgment,
    inconsistent_labels,
    label_groups,
    size_text,
)
from uim.metrics.m41.m41_abbreviations import find_conflicts, ui_texts

__all__ = ["Check", "ConsistencyReport", "compare", "compare_urls", "normalize_url"]

TOLERANCE_PX: float = 1.0
REPEATED_ROLES = frozenset({"banner", "navigation", "search", "contentinfo", "complementary"})
LANDMARK_ROLES = REPEATED_ROLES | {"main"}
SNAPSHOT_FIELDS = ("targets", "buttons", "fields", "boxes", "landmarks", "labels", "icons")
MAX_DETAILS: int = 8


@dataclass
class Check:
    """Result of one consistency check."""

    id: str
    name: str
    value: int | float | None
    judgment: str | None  # good, normal, bad, or None for descriptive values
    description: str
    details: str = ""


@dataclass
class ConsistencyReport:
    """Checks over a set of pages."""

    pages: list[dict[str, Any]]
    checks: list[Check]
    environment: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "pages": self.pages,
            "checks": [asdict(c) for c in self.checks],
            "environment": self.environment,
        }


def normalize_url(href: str | None) -> str | None:
    """HTTP(S) URL without fragment and trailing slash; None for other schemes."""
    if not href:
        return None
    parts = urlsplit(href)
    if parts.scheme not in ("http", "https"):
        return None
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme, parts.netloc.lower(), path, parts.query, ""))


def _name(item: dict[str, Any]) -> str:
    return " ".join(str(item.get("name") or "").split()).casefold()


def _css(item: dict[str, Any], scale: float) -> tuple[float, float, float, float]:
    """Box as left, top, right, bottom in CSS pixels."""
    x, y = item["x"] / scale, item["y"] / scale
    return x, y, x + item["width"] / scale, y + item["height"] / scale


def _scale(dom: dict[str, Any]) -> float:
    return float(dom.get("page_scale") or 1.0)


def _listed(entries: list[str]) -> str:
    text = "; ".join(entries[:MAX_DETAILS])
    if len(entries) > MAX_DETAILS:
        text += f"; and {len(entries) - MAX_DETAILS} more"
    return text


def _count_check(
    check_id: str, name: str, description: str, count: int, entries: list[str], judgment_bad: str
) -> Check:
    return Check(
        check_id,
        name,
        count,
        "good" if count == 0 else judgment_bad,
        description,
        _listed(entries),
    )


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------


def _height_checks(
    check_id: str, noun: str, heights: list[float], description: str, per_page: str = ""
) -> list[Check]:
    """Distinct heights and near-duplicate heights of one component type on all pages."""
    name = f"Distinct {noun} heights"
    near_id = check_id.replace("_heights", "_near_duplicates")
    near_name = f"Near-duplicate {noun} heights"
    near_description = (
        f"Pairs of adjacent {noun} heights on all pages less than {NEAR_DUPLICATE_PERCENT:g} % "
        "apart (UIM convention without empirical validation)."
    )
    if not heights:
        return [
            Check(check_id, name, None, None, description),
            Check(near_id, near_name, None, None, near_description),
        ]
    clusters = cluster_values(heights)
    details = "; ".join(distribution(heights, clusters))
    if per_page:
        details += f". Per page: {per_page}"
    pairs = [
        f"{round(low)} and {round(high)} px (+{math.floor(step)} %)"
        for low, high, step in cluster_steps(heights, clusters)
        if step < NEAR_DUPLICATE_PERCENT
    ]
    count = len(clusters)
    return [
        Check(check_id, name, count, height_judgment(count), description, details),
        Check(
            near_id,
            near_name,
            len(pairs),
            "bad" if pairs else "good",
            near_description,
            _listed(pairs),
        ),
    ]


def check_button_heights(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> list[Check]:
    per_page = [
        [
            float(b["css_height"])
            for b in d["buttons"]
            if MIN_BUTTON_HEIGHT <= float(b["css_height"]) <= MAX_BUTTON_HEIGHT
        ]
        for d in doms
    ]
    description = (
        f"Distinct button heights on all pages (clusters of {TOLERANCE_PX:g} px). Up to "
        f"{GOOD_MAX_HEIGHTS} are good and {BAD_MIN_HEIGHTS} or more bad "
        "(UIM convention without empirical validation)."
    )
    counts = ", ".join(
        f"{n} {count_distinct(p) if p else 0}" for n, p in zip(names, per_page, strict=True)
    )
    heights = [h for page in per_page for h in page]
    return _height_checks("button_heights", "button", heights, description, counts)


def check_field_heights(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> list[Check]:
    heights = [float(f["css_height"]) for d in doms for f in d["fields"]]
    description = (
        "Distinct heights of text fields and selects on all pages. Up to "
        f"{GOOD_MAX_HEIGHTS} are good and {BAD_MIN_HEIGHTS} or more bad "
        "(UIM convention without empirical validation)."
    )
    return _height_checks("field_heights", "form field", heights, description)


def check_button_labels(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> Check:
    buttons = [b for d in doms for b in d["buttons"]]
    found = inconsistent_labels(buttons)
    groups = label_groups(buttons)
    spelled: dict[str, str] = {}
    for b in buttons:
        text = " ".join(str(b.get("text") or "").split())
        spelled.setdefault(text.casefold(), text)
    entries = [f"{spelled.get(label, label)} ({size_text(groups[label])})" for label in found]
    return _count_check(
        "button_labels",
        "Button labels with different sizes",
        "Labels used on buttons of different heights or font sizes on any page (button "
        "concordance of SHERLOCK).",
        len(found),
        entries,
        "bad",
    )


def _inside(box: dict[str, Any], outer: dict[str, Any], slack: float = TOLERANCE_PX) -> bool:
    return (
        box["x"] >= outer["x"] - slack
        and box["y"] >= outer["y"] - slack
        and box["x"] + box["width"] <= outer["x"] + outer["width"] + slack
        and box["y"] + box["height"] <= outer["y"] + outer["height"] + slack
    )


def _keyed_landmarks(dom: dict[str, Any]) -> tuple[dict[int, str], dict[int, str]]:
    """
    Keys of the landmarks of one page: (index -> key, index -> unlabeled group).

    A labeled landmark is keyed by role and label. An unlabeled landmark is
    keyed by its group and its order in that group. The group is the role,
    with "in main" added for landmarks inside the box of the main landmark
    (for example navigation boxes of an article).
    """
    lms = dom["landmarks"]
    main = next((lm for lm in lms if lm.get("role") == "main" and lm.get("width")), None)
    keys: dict[int, str] = {}
    groups: dict[int, str] = {}
    counts: dict[str, int] = defaultdict(int)
    for i, lm in enumerate(lms):
        if lm.get("role") not in LANDMARK_ROLES or not lm.get("width"):
            continue
        label = " ".join(str(lm.get("label") or "").split()).casefold()
        if label:
            keys[i] = f"{lm['role']} '{label}'"
            continue
        inner = main is not None and lm is not main and _inside(lm, main)
        group = f"{lm['role']} in main" if inner else lm["role"]
        counts[group] += 1
        keys[i] = f"{group} {counts[group]}"
        groups[i] = group
    return keys, groups


def _unlabeled_counts(doms: Sequence[dict[str, Any]]) -> dict[str, list[int]]:
    """Unlabeled landmarks per group and page."""
    per_page = [Counter(_keyed_landmarks(d)[1].values()) for d in doms]
    return {g: [c[g] for c in per_page] for g in sorted({g for c in per_page for g in c})}


def _ambiguous_groups(doms: Sequence[dict[str, Any]]) -> frozenset[str]:
    """
    Groups of unlabeled landmarks that cannot be matched by order, because
    their number differs between pages.
    """
    return frozenset(g for g, n in _unlabeled_counts(doms).items() if len(set(n)) > 1)


def _landmark_keys(dom: dict[str, Any], ambiguous: frozenset[str] = frozenset()) -> dict[int, str]:
    """Landmark index -> key; unlabeled landmarks of ``ambiguous`` groups get no key."""
    keys, groups = _keyed_landmarks(dom)
    return {i: k for i, k in keys.items() if groups.get(i) not in ambiguous}


def _landmarks(
    dom: dict[str, Any], roles: frozenset[str], ambiguous: frozenset[str] = frozenset()
) -> dict[str, dict[str, Any]]:
    """First landmark per key, for landmarks with one of ``roles``."""
    keyed: dict[str, dict[str, Any]] = {}
    for i, key in _landmark_keys(dom, ambiguous).items():
        if dom["landmarks"][i]["role"] in roles:
            keyed.setdefault(key, dom["landmarks"][i])
    return keyed


def _unmatched_note(doms: Sequence[dict[str, Any]], ambiguous: frozenset[str]) -> str:
    counts = _unlabeled_counts(doms)
    parts = [
        f"{g} ({', '.join(str(n) for n in counts[g])} per page)"
        for g in sorted(ambiguous)
        if g.split()[0] in REPEATED_ROLES
    ]
    return f"Unlabeled landmarks not matched: {'; '.join(parts)}" if parts else ""


def _spread(doms: Sequence[dict[str, Any]], key: str, pages: list[dict[str, dict[str, Any]]]):
    """Left and right edges (CSS px) of the landmark ``key`` on the pages that have it."""
    boxes = [_css(p[key], _scale(doms[i])) for i, p in enumerate(pages) if key in p]
    return [b[0] for b in boxes], [b[2] for b in boxes]


def check_landmark_positions(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> Check:
    ambiguous = _ambiguous_groups(doms)
    pages = [_landmarks(d, REPEATED_ROLES, ambiguous) for d in doms]
    entries = []
    compared = 0
    for key in sorted({k for p in pages for k in p}):
        lefts, rights = _spread(doms, key, pages)
        if len(lefts) < 2:
            continue
        compared += 1
        if max(lefts) - min(lefts) > TOLERANCE_PX or max(rights) - min(rights) > TOLERANCE_PX:
            entries.append(
                f"{key}: left {min(lefts):.0f} to {max(lefts):.0f} px, "
                f"right {min(rights):.0f} to {max(rights):.0f} px"
            )
    return Check(
        "landmark_positions",
        "Landmarks that move between pages",
        len(entries) if compared else None,
        None if not compared else ("good" if not entries else "bad"),
        f"Repeated landmarks (header, navigation, search, footer, sidebars) on two or more "
        f"pages whose left or right edge differs by more than {TOLERANCE_PX:g} CSS px between "
        "pages (margin analysis of SHERLOCK). Unlabeled landmarks are matched by order "
        "only if all pages have the same number of them.",
        "; ".join(filter(None, [_listed(entries), _unmatched_note(doms, ambiguous)])),
    )


def _content_text_boxes(dom: dict[str, Any]) -> list[tuple[float, float, float, float]]:
    """Text boxes inside the main landmark (the whole page without one), in CSS pixels."""
    scale = _scale(dom)
    main = next((lm for lm in dom["landmarks"] if lm.get("role") == "main"), None)
    area = _css(main, scale) if main else None
    result = []
    for b in dom["boxes"]:
        if b.get("kind") != "text":
            continue
        box = _css(b, scale)
        if area and not (
            box[0] >= area[0] - TOLERANCE_PX
            and box[2] <= area[2] + TOLERANCE_PX
            and box[1] >= area[1] - TOLERANCE_PX
            and box[3] <= area[3] + TOLERANCE_PX
        ):
            continue
        result.append(box)
    return result


def _grid_check(
    doms: Sequence[dict[str, Any]], check_id: str, name: str, what: str, value: Callable
) -> Check:
    pages = [[value(b) for b in _content_text_boxes(d)] for d in doms]
    pages = [p for p in pages if p]
    description = (
        f"Distinct {what} of the text blocks in the main content on all pages divided by "
        f"the mean number per page (clusters of {TOLERANCE_PX:g} px). 1 means that all "
        "pages use the same values. Descriptive."
    )
    if len(pages) < 2:
        return Check(check_id, name, None, None, description)
    union = count_distinct([v for p in pages for v in p])
    mean = sum(count_distinct(p) for p in pages) / len(pages)
    details = f"{union} on all pages, {mean:.1f} per page"
    mains = [_landmarks(d, frozenset({"main"})) for d in doms]
    lefts, rights = _spread(doms, "main 1", mains)
    if len(lefts) >= 2 and (
        max(lefts) - min(lefts) > TOLERANCE_PX or max(rights) - min(rights) > TOLERANCE_PX
    ):
        details += (
            f"; main content from {min(lefts):.0f} to {max(lefts):.0f} px (left) and "
            f"{min(rights):.0f} to {max(rights):.0f} px (right)"
        )
    return Check(check_id, name, round(union / mean, 3), None, description, details)


def check_grid(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> list[Check]:
    return [
        _grid_check(
            doms, "grid_left_edges", "Left edges across pages", "left edges", lambda b: b[0]
        ),
        _grid_check(doms, "grid_widths", "Widths across pages", "widths", lambda b: b[2] - b[0]),
    ]


def _navigation_links(dom: dict[str, Any]) -> list[str]:
    landmarks = dom["landmarks"]
    links: list[str] = []
    for t in dom["targets"]:
        k = t.get("landmark")
        if k is None or not 0 <= k < len(landmarks) or landmarks[k].get("role") != "navigation":
            continue
        url = normalize_url(t.get("href"))
        if url and url not in links:
            links.append(url)
    return links


def check_navigation_order(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> Check:
    sequences = [_navigation_links(d) for d in doms]
    entries = []
    compared = 0
    for (i, a), (j, b) in itertools.combinations(enumerate(sequences), 2):
        shared = set(a) & set(b)
        if len(shared) < 2:
            continue
        compared += 1
        order_a = [u for u in a if u in shared]
        order_b = [u for u in b if u in shared]
        if order_a != order_b:
            k = next(n for n, (x, y) in enumerate(zip(order_a, order_b, strict=True)) if x != y)
            entries.append(
                f"{names[i]} vs {names[j]}: {urlsplit(order_a[k]).path or '/'} at position "
                f"{k + 1} vs {urlsplit(order_b[k]).path or '/'}"
            )
    return Check(
        "navigation_order",
        "Page pairs with a different navigation order",
        len(entries) if compared else None,
        None if not compared else ("good" if not entries else "bad"),
        "Pairs of pages on which navigation links that both pages share appear in a "
        "different relative order (WCAG 2.2 SC 3.2.3, Level AA).",
        _listed(entries),
    )


def check_identification(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> Check:
    # (landmark, component) -> page -> accessible names on that page
    found: dict[str, dict[int, set[str]]] = defaultdict(lambda: defaultdict(set))
    spelled: dict[str, str] = {}  # case-folded name -> first spelling
    ambiguous = _ambiguous_groups(doms)
    for p, d in enumerate(doms):
        landmarks, icons, keys = d["landmarks"], d["icons"], _landmark_keys(d, ambiguous)
        for t in d["targets"]:
            k = t.get("landmark")
            if k not in keys or landmarks[k].get("role") not in REPEATED_ROLES or not _name(t):
                continue
            spelled.setdefault(_name(t), " ".join(str(t["name"]).split()))
            url = normalize_url(t.get("href"))
            if url:
                found[f"{keys[k]}: link {url}"][p].add(_name(t))
            icon = t.get("icon")
            if t.get("icon_only") and icon is not None and icons[icon].get("key"):
                found[f"{keys[k]}: icon {icons[icon]['key']}"][p].add(_name(t))
    entries = []
    compared = 0
    for key, by_page in sorted(found.items()):
        if len(by_page) < 2:
            continue
        compared += 1
        variants = {frozenset(v) for v in by_page.values()}
        if len(variants) > 1:
            shown = " | ".join(sorted("/".join(sorted(spelled[n] for n in v)) for v in variants))
            entries.append(f"{key}: {shown}")
    return Check(
        "identification",
        "Components identified differently",
        len(entries) if compared else None,
        None if not compared else ("good" if not entries else "bad"),
        "Links to the same destination and icon-only controls with the same glyph in the "
        "same repeated landmark (header, navigation, search, footer, sidebars) whose "
        "accessible names differ between pages (WCAG 2.2 SC 3.2.4, Level AA).",
        _listed(entries),
    )


def check_abbreviations(doms: Sequence[dict[str, Any]], names: Sequence[str]) -> Check:
    english = [d for d in doms if not d.get("lang") or str(d["lang"]).lower().startswith("en")]
    description = (
        "Terms that are abbreviated on one page and written in full on the same or another "
        "page, in the labels of targets and headings (English pages only; see m41)."
    )
    if not english:
        return Check("abbreviations", "Terms abbreviated and in full", None, None, description)
    pairs = find_conflicts([text for d in english for text, _, _ in ui_texts(d)])
    terms = {a.rstrip(".").casefold() for a, _ in pairs}
    return _count_check(
        "abbreviations",
        "Terms abbreviated and in full",
        description,
        len(terms),
        [f"{a} / {f}" for a, f in pairs],
        "bad",
    )


CHECKS: tuple[Callable[..., Check | list[Check]], ...] = (
    check_button_heights,
    check_field_heights,
    check_button_labels,
    check_landmark_positions,
    check_grid,
    check_navigation_order,
    check_identification,
    check_abbreviations,
)


def compare(
    doms: Sequence[dict[str, Any]], names: Sequence[str] | None = None
) -> ConsistencyReport:
    """
    Run all consistency checks on the DOM snapshots of two or more pages.

    ``names`` label the pages in the details (default: Page 1, Page 2, ...).
    """
    if len(doms) < 2:
        raise ValueError("Consistency checks need at least two pages")
    for dom in doms:
        dom_utils.require_dom(dom, *SNAPSHOT_FIELDS)
    names = list(names) if names else [f"Page {i + 1}" for i in range(len(doms))]
    checks: list[Check] = []
    for run in CHECKS:
        result = run(doms, names)
        checks.extend(result if isinstance(result, list) else [result])
    pages = [
        {"name": n, "url": d.get("url"), "title": d.get("title"), "viewport": d.get("viewport")}
        for n, d in zip(names, doms, strict=True)
    ]
    return ConsistencyReport(pages, checks, environment())


def compare_urls(
    urls: Iterable[str], gui_type: Any = "desktop", **capture_options: Any
) -> ConsistencyReport:
    """Capture each URL (see :func:`uim.capture.capture_many`) and compare the pages."""
    from uim.capture import capture_many, url_slug

    urls = list(urls)
    doms, names = [], []
    for url, result in zip(
        urls, capture_many(urls, gui_type, collect_dom=True, **capture_options), strict=True
    ):
        if isinstance(result, Exception):
            raise result
        doms.append(result.dom)
        names.append(url_slug(url))
    return compare(doms, names)
