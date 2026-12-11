"""
Document model of a DOM snapshot for the standards checks.

``uim capture --dom --standards`` (or ``collect_standards=True``) adds the
section ``standards`` to the DOM snapshot. It holds the visible text runs,
prose blocks, media, and text fields, and the elements that contain them
with their tag, attributes, and parent. CSS selectors from the configuration
are matched against this element tree after the capture, with Soup Sieve.
"""

import re
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from uim.exceptions import ValidationError
from uim.standards.model import NotApplicable, ScopedParams, Violation

STANDARDS_SNAPSHOT_VERSION = 1
EXCERPT_CHARS = 120

Box = tuple[float, float, float, float]
_CSS_IDENT = re.compile(r"^[A-Za-z_][\w-]*$")


def _box(d: dict[str, Any]) -> Box:
    return (
        float(d.get("x", 0)),
        float(d.get("y", 0)),
        float(d.get("width", 0)),
        float(d.get("height", 0)),
    )


@dataclass(frozen=True)
class Element:
    tag: str
    attrs: dict[str, str]
    parent: int
    nth: int


@dataclass(frozen=True)
class TextRun:
    """The text of one text node and the computed style of its parent element."""

    element: int
    text: str
    box: Box
    font_size: float
    cap_height: float | None
    font_style: str
    text_transform: str
    color: tuple[float, ...] | None
    background: tuple[float, ...]
    background_image: bool
    moving: str | None

    @property
    def rendered(self) -> str:
        """The text as displayed after CSS ``text-transform``."""
        if self.text_transform == "uppercase":
            return self.text.upper()
        if self.text_transform == "lowercase":
            return self.text.lower()
        if self.text_transform == "capitalize":
            return re.sub(r"(?<!\w)(\w)", lambda m: m.group(1).upper(), self.text)
        return self.text


@dataclass(frozen=True)
class Block:
    """A prose block (p, li, blockquote, dd, figcaption) with its line metrics."""

    element: int
    text: str
    chars: int
    lines: int
    width: float
    char_width: float
    box: Box


@dataclass(frozen=True)
class Media:
    """An image, video, canvas, embedded frame, or element with role img."""

    element: int
    tag: str
    role: str | None
    alt: str | None
    name: str
    hidden: bool
    box: Box


@dataclass(frozen=True)
class Field:
    """A text field: input of a text type, textarea, or contenteditable element."""

    element: int
    type: str
    disabled: bool
    box: Box


def _run(d: dict[str, Any]) -> TextRun:
    color = d.get("color")
    return TextRun(
        element=int(d.get("el", -1)),
        text=str(d.get("text", "")),
        box=_box(d),
        font_size=float(d.get("font_size") or 0.0),
        cap_height=None if d.get("cap_height") is None else float(d["cap_height"]),
        font_style=str(d.get("font_style", "normal")),
        text_transform=str(d.get("text_transform", "none")),
        color=tuple(color) if color else None,
        background=tuple(d.get("background") or (255, 255, 255)),
        background_image=bool(d.get("background_image", False)),
        moving=d.get("moving"),
    )


def _block(d: dict[str, Any]) -> Block:
    return Block(
        element=int(d.get("el", -1)),
        text=str(d.get("text", "")),
        chars=int(d.get("chars", 0)),
        lines=int(d.get("lines", 0)),
        width=float(d.get("width", 0.0)),
        char_width=float(d.get("char_width") or 0.0),
        box=_box(d),
    )


def _media(d: dict[str, Any]) -> Media:
    return Media(
        element=int(d.get("el", -1)),
        tag=str(d.get("tag", "")),
        role=d.get("role"),
        alt=d.get("alt"),
        name=str(d.get("name") or ""),
        hidden=bool(d.get("hidden", False)),
        box=_box(d),
    )


def _field(d: dict[str, Any]) -> Field:
    return Field(
        element=int(d.get("el", -1)),
        type=str(d.get("type", "text")),
        disabled=bool(d.get("disabled", False)),
        box=_box(d),
    )


def excerpt(text: str, start: int = 0, end: int | None = None) -> str:
    """Up to EXCERPT_CHARS characters of ``text`` around ``text[start:end]``."""
    end = len(text) if end is None else end
    if len(text) <= EXCERPT_CHARS:
        return text
    pad = max((EXCERPT_CHARS - (end - start)) // 2, 0)
    lo = max(start - pad, 0)
    hi = min(lo + EXCERPT_CHARS, len(text))
    return ("…" if lo > 0 else "") + text[lo:hi] + ("…" if hi < len(text) else "")


class Document:
    """A DOM snapshot as seen by the rules."""

    def __init__(self, dom: dict[str, Any] | None) -> None:
        self.dom: dict[str, Any] = dom or {}
        section = self.dom.get("standards")
        self.has_section = isinstance(section, dict)
        section = section if isinstance(section, dict) else {}
        # The capture records an error instead of the section if its script failed
        self.section_error: str | None = section.get("error")
        if self.has_section and section.get("version") != STANDARDS_SNAPSHOT_VERSION:
            raise ValidationError(
                f"Unsupported standards snapshot version {section.get('version')!r} "
                f"(expected {STANDARDS_SNAPSHOT_VERSION}); capture the page again"
            )
        self.elements = [
            Element(
                str(e.get("tag", "")).lower(),
                {str(k): str(v) for k, v in (e.get("attrs") or {}).items()},
                int(e.get("parent", -1)),
                int(e.get("nth", 1)),
            )
            for e in section.get("elements", [])
        ]
        self.runs = [_run(d) for d in section.get("runs", [])]
        self.blocks = [_block(d) for d in section.get("blocks", [])]
        self.media = [_media(d) for d in section.get("media", [])]
        self.fields = [_field(d) for d in section.get("inputs", [])]
        self._within_cache: dict[str, list[bool]] = {}

    @property
    def has_dom(self) -> bool:
        return bool(self.dom)

    def require_dom(self) -> None:
        if not self.has_dom:
            raise NotApplicable("needs a DOM snapshot: evaluate a URL or pass a DOM snapshot")

    def require_section(self) -> None:
        if self.section_error:
            raise NotApplicable(
                f"the capture of the 'standards' section failed: {self.section_error}"
            )
        if not self.has_section:
            raise NotApplicable(
                "needs the 'standards' section of the DOM snapshot: capture with "
                "'uim capture --dom --standards' or collect_standards=True"
            )

    # -- Selectors ----------------------------------------------------------

    @cached_property
    def _soup(self) -> tuple[Any, dict[int, int]]:
        try:
            from bs4 import BeautifulSoup
        except ImportError as err:
            from uim.registry import missing_dependency

            raise missing_dependency(err, "CSS selectors in standards checks") from err
        soup = BeautifulSoup("", "html.parser")
        tags: list[Any] = []
        for i, el in enumerate(self.elements):
            tag = soup.new_tag(el.tag or "div", attrs=el.attrs)
            (tags[el.parent] if 0 <= el.parent < i else soup).append(tag)
            tags.append(tag)
        return soup, {id(t): i for i, t in enumerate(tags)}

    def matches(self, selector: str) -> set[int]:
        """Indices of the elements that match a CSS selector."""
        import soupsieve

        soup, index = self._soup
        try:
            found = soupsieve.select(selector, soup)
        except soupsieve.SelectorSyntaxError as err:
            raise ValidationError(f"Invalid CSS selector {selector!r}: {err}") from err
        return {index[id(t)] for t in found if id(t) in index}

    def within(self, selector: str) -> list[bool]:
        """For each element: True if it or an ancestor matches the selector."""
        if selector not in self._within_cache:
            matched = self.matches(selector)
            flags: list[bool] = []
            for i, el in enumerate(self.elements):
                flags.append(i in matched or (0 <= el.parent < i and flags[el.parent]))
            self._within_cache[selector] = flags
        return self._within_cache[selector]

    def scoped[T: (TextRun, Block, Media, Field)](
        self, items: list[T], params: ScopedParams
    ) -> list[T]:
        """The items inside ``params.scope`` (default: all) and outside ``params.exclude``."""
        inside = self.within(params.scope) if params.scope else None
        outside = self.within(params.exclude) if params.exclude else None
        kept = []
        for item in items:
            i = item.element
            known = 0 <= i < len(self.elements)
            if inside is not None and not (known and inside[i]):
                continue
            if outside is not None and known and outside[i]:
                continue
            kept.append(item)
        return kept

    # -- Results ------------------------------------------------------------

    def locator(self, index: int) -> str:
        """CSS selector path of an element, starting at the nearest ancestor with an id."""
        parts = []
        i = index
        seen = 0
        while 0 <= i < len(self.elements) and seen <= len(self.elements):
            el = self.elements[i]
            ident = el.attrs.get("id", "")
            if _CSS_IDENT.match(ident):
                parts.append(f"{el.tag}#{ident}")
                break
            parts.append(
                el.tag if el.tag in ("html", "body") else f"{el.tag}:nth-of-type({el.nth})"
            )
            i = el.parent
            seen += 1
        return " > ".join(reversed(parts))

    def violation(
        self,
        item: TextRun | Block | Media | Field,
        detail: str,
        span: tuple[int, int] | None = None,
    ) -> Violation:
        text = getattr(item, "text", "") or getattr(item, "name", "")
        shown = excerpt(text, *span) if span else excerpt(text)
        return Violation(self.locator(item.element), item.box, shown, detail)
