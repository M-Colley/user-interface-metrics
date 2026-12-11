"""
Driver distraction: NHTSA Visual-Manual Driver Distraction Guidelines and the Alliance DF-T principles.

Both documents recommend that these tasks are not available to the driver while
driving. A screenshot does not show whether the vehicle moves: enable the rules
for captures of the state that the driver sees while driving.
"""

import urllib.parse

from pydantic import Field

from uim.standards.document import Document
from uim.standards.model import Citation, Rule, ScopedParams, Viewing, Violation

DOMAIN = "automotive"
NHTSA = "nhtsa-visual-manual"
AAM = "aam-dft"


class VideoParams(ScopedParams):
    iframe_hosts: list[str] = Field(
        default_factory=lambda: ["youtube.com", "youtube-nocookie.com", "vimeo.com"],
        description="Hosts of embedded video players (iframe, embed, object).",
    )


class ImageParams(ScopedParams):
    min_size_px: float = Field(
        64.0, gt=0, description="Images narrower or lower than this count as icons or symbols."
    )


class FieldParams(ScopedParams):
    types: list[str] = Field(
        default_factory=lambda: (
            ["text", "search", "email", "url", "password", "textarea"] + ["contenteditable"]
        ),
        description="Field types that accept manual text entry. Telephone and number fields "
        "are excluded because digit-based dialing is not manual text entry (NHTSA IV.A.14).",
    )


def _host(doc: Document, element: int) -> str:
    attrs = doc.elements[element].attrs if 0 <= element < len(doc.elements) else {}
    return urllib.parse.urlparse(attrs.get("src") or attrs.get("data") or "").hostname or ""


def _video(doc: Document, params: VideoParams, viewing: Viewing) -> tuple[list[Violation], int]:
    doc.require_section()
    players = ("video", "iframe", "embed", "object")
    items = [m for m in doc.scoped(doc.media, params) if not m.hidden and m.tag in players]
    found = []
    for m in items:
        host = _host(doc, m.element)
        embedded = any(host == h or host.endswith("." + h) for h in params.iframe_hosts)
        if m.tag == "video" or embedded:
            found.append(doc.violation(m, f"video ({m.tag}) displayed while driving"))
    return found, len(items)


def _scrolling(
    doc: Document, params: ScopedParams, viewing: Viewing
) -> tuple[list[Violation], int]:
    doc.require_section()
    runs = doc.scoped(doc.runs, params)
    found = [
        doc.violation(r, f"text moves without driver control ({r.moving})")
        for r in runs
        if r.moving
    ]
    return found, len(runs)


def _images(doc: Document, params: ImageParams, viewing: Viewing) -> tuple[list[Violation], int]:
    doc.require_section()
    kinds = ("img", "svg", "canvas")
    items = [
        m
        for m in doc.scoped(doc.media, params)
        if not m.hidden and (m.tag in kinds or m.role == "img")
    ]
    found = [
        doc.violation(m, f"image of {m.box[2]:.0f} x {m.box[3]:.0f} px displayed while driving")
        for m in items
        if m.box[2] >= params.min_size_px and m.box[3] >= params.min_size_px
    ]
    return found, len(items)


def _text_entry(
    doc: Document, params: FieldParams, viewing: Viewing
) -> tuple[list[Violation], int]:
    doc.require_section()
    items = [f for f in doc.scoped(doc.fields, params) if f.type in params.types]
    found = [
        doc.violation(f, f"enabled {f.type} field while driving") for f in items if not f.disabled
    ]
    return found, len(items)


RULES = (
    Rule(
        id="automotive.video",
        domain=DOMAIN,
        title="No video while driving",
        method="Reports visible video elements and embedded players of the configured hosts.",
        citations=(
            Citation(
                NHTSA,
                "V.F.3",
                "Displaying (or permitting the display of) video including, but not limited to, video-based entertainment and video-based communications",
                "should",
            ),
            Citation(
                AAM,
                "Principle 4.1, criterion",
                "While the vehicle is in motion, the following should not be visible to the driver",
                "should",
            ),
        ),
        inputs=("dom_structure", "dom_geometry"),
        check=_video,
        params=VideoParams,
        false_positives="NHTSA V.F.3 exempts video required by an FMVSS, the rear-view image while "
        "reversing, and navigation maps. Exclude them with the 'exclude' selector.",
    ),
    Rule(
        id="automotive.scrolling_text",
        domain=DOMAIN,
        title="No automatically scrolling text while driving",
        method="Reports text inside a marquee element or inside an element with an endlessly "
        "repeating CSS or Web Animations animation of its position (transform, left, margin, "
        "text-indent).",
        citations=(
            Citation(
                NHTSA,
                "V.F.5",
                "The display of scrolling (either horizontally or vertically) text that is moving at a pace not controlled by the driver.",
                "should",
            ),
            Citation(
                AAM,
                "Principle 4.1",
                "automatically-scrolling text) should be disabled while the vehicle is in motion",
                "should",
            ),
        ),
        inputs=("dom_text", "dom_style"),
        check=_scrolling,
        params=ScopedParams,
        false_positives="Captures emulate prefers-reduced-motion: reduce, and pages that stop "
        "animations under this preference are not reported. Text that scripts move without "
        "animations is not detected.",
    ),
    Rule(
        id="automotive.images",
        domain=DOMAIN,
        title="No graphical or photographic images while driving",
        method="Reports visible images, SVG graphics, and canvases that are at least min_size_px "
        "wide and high. Smaller graphics count as symbols and icons.",
        citations=(
            Citation(
                NHTSA,
                "V.F.4",
                "Displaying (or permitting the display of) non-video graphical or photographic images.",
                "should",
            ),
        ),
        inputs=("dom_structure", "dom_geometry"),
        check=_images,
        params=ImageParams,
        advisory=True,
        false_positives="NHTSA V.F.4 exempts maps and other driving-related images, standardized "
        "symbols and icons, and images that help select an item and disappear when the task "
        "ends. UIM cannot tell these cases apart. CSS background images are not checked.",
    ),
    Rule(
        id="automotive.text_entry",
        domain=DOMAIN,
        title="No manual text entry for messaging or browsing while driving",
        method="Reports enabled text fields.",
        citations=(
            Citation(
                NHTSA,
                "V.F.2",
                "Manual text entry by the driver for the purpose of text-based messaging, other communication, or internet browsing.",
                "should",
            ),
        ),
        inputs=("dom_structure",),
        check=_text_entry,
        params=FieldParams,
        advisory=True,
        false_positives="The lock-out covers messaging, communication, and browsing only. UIM "
        "cannot tell the purpose of a field, for example a destination search.",
    ),
)
