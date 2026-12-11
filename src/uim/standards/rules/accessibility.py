"""
Accessibility baseline: WCAG 2.2 success criteria that the UIM metrics do not cover yet.

m31 to m38 already measure contrast, target size, text size, reflow,
readability, icons, and use of color. These rules add text alternatives of
images, page titles, and the language of the page, following W3C ACT rules.
EN 301 549 V4.1.1 requires the same criteria for web pages.
"""

from uim.standards.document import Document
from uim.standards.model import Citation, Params, Rule, ScopedParams, Viewing, Violation

DOMAIN = "accessibility"
WCAG = "wcag-22"
ACT = "w3c-act-rules"
EN = "en-301-549"


def _image_alt(
    doc: Document, params: ScopedParams, viewing: Viewing
) -> tuple[list[Violation], int]:
    doc.require_section()
    items = []
    for m in doc.scoped(doc.media, params):
        role = (m.role or "").strip().lower()
        if m.hidden or role in ("presentation", "none"):
            continue
        if m.tag == "img" and role != "img" and m.alt == "":
            continue  # marked as decorative
        if m.tag == "img" or role == "img":
            items.append(m)
    found = [
        doc.violation(m, "image without an accessible name") for m in items if not m.name.strip()
    ]
    return found, len(items)


def _page_title(doc: Document, params: Params, viewing: Viewing) -> tuple[list[Violation], int]:
    doc.require_dom()
    if str(doc.dom.get("title") or "").strip():
        return [], 1
    return [Violation("html > head > title", None, "", "the page has no title or an empty one")], 1


def _page_lang(doc: Document, params: Params, viewing: Viewing) -> tuple[list[Violation], int]:
    doc.require_dom()
    if str(doc.dom.get("lang") or "").strip():
        return [], 1
    return [
        Violation("html", None, "", "the html element has no lang attribute or an empty one")
    ], 1


RULES = (
    Rule(
        id="accessibility.image_alt",
        domain=DOMAIN,
        title="Images have a text alternative",
        method="Reports visible img elements and elements with role img that have no accessible "
        'name (aria-labelledby, aria-label, alt, or title). Images with alt="" or role none or '
        "presentation are decorative and not checked.",
        citations=(
            Citation(
                WCAG,
                "SC 1.1.1 Non-text Content",
                "All non-text content that is presented to the user has a text alternative",
                "Level A",
            ),
            Citation(ACT, "23a2a8", "Image has non-empty accessible name", "ACT rule"),
            Citation(
                EN,
                "9.1.1.1",
                "the web page shall satisfy WCAG 2.2 Success Criterion 1.1.1 Non-text content.",
                "shall",
            ),
        ),
        inputs=("dom_structure",),
        check=_image_alt,
        params=ScopedParams,
        false_positives="UIM approximates the accessible name and does not check whether the "
        "alternative describes the image.",
    ),
    Rule(
        id="accessibility.page_title",
        domain=DOMAIN,
        title="The page has a title",
        method="Reports pages whose document title is missing or empty.",
        citations=(
            Citation(
                WCAG,
                "SC 2.4.2 Page Titled",
                "Web pages have titles that describe topic or purpose.",
                "Level A",
            ),
            Citation(ACT, "2779a5", "HTML page has non-empty title", "ACT rule"),
            Citation(
                EN,
                "9.2.4.2",
                "the web page shall satisfy WCAG 2.2 Success Criterion 2.4.2 Page Titled.",
                "shall",
            ),
        ),
        inputs=("dom_structure",),
        check=_page_title,
        params=Params,
        false_positives="Whether the title describes the page is not checked.",
    ),
    Rule(
        id="accessibility.page_lang",
        domain=DOMAIN,
        title="The page declares its language",
        method="Reports pages whose html element has no lang attribute or an empty one.",
        citations=(
            Citation(
                WCAG,
                "SC 3.1.1 Language of Page",
                "The default human language of each web page can be programmatically determined.",
                "Level A",
            ),
            Citation(ACT, "b5c3f8", "HTML page has lang attribute", "ACT rule"),
            Citation(
                EN,
                "9.3.1.1",
                "the web page shall satisfy WCAG 2.2 Success Criterion 3.1.1 Language of Page.",
                "shall",
            ),
        ),
        inputs=("dom_structure",),
        check=_page_lang,
        params=Params,
        false_positives="Whether the language code is valid and correct is not checked.",
    ),
)
