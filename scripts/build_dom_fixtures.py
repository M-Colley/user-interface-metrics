"""
Build the DOM regression fixtures in tests/data/dom/.

Captures the pages listed in SITES at desktop and mobile size with image
and media requests blocked, so that the screenshots contain no photographs
or videos. Each fixture is <name>.json.gz (DOM snapshot) and a screenshot
<name>.png for the metrics that read pixels. Pages that robots.txt does
not allow (RFC 9309) are skipped. Writes sources.json and SOURCES.md.

Usage:
    uv run python scripts/build_dom_fixtures.py [--clean]

Without --clean, the script skips pages that are already captured (resume).
The script captures one page at a time.
"""

import argparse
import base64
import gc
import gzip
import io
import json
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tests" / "data" / "dom"

OGL = "Open Government Licence v3.0"
CCBYSA = "CC BY-SA 4.0"
PD = "Public domain (17 U.S.C. 105)"
WIKI = "?banner=none"
BLOCKED = ("image", "media")

# (license, attribution, urls)
SITES: list[tuple[str, str, list[str]]] = [
    (
        OGL,
        "Crown copyright, GOV.UK",
        [
            "https://www.gov.uk",
            "https://www.gov.uk/browse/benefits",
            "https://www.gov.uk/search/news-and-communications",
            "https://www.gov.uk/browse/driving",
            "https://www.gov.uk/bank-holidays",
            "https://www.gov.uk/foreign-travel-advice",
            "https://www.gov.uk/government/organisations",
        ],
    ),
    (
        CCBYSA,
        "Wikipedia contributors, Wikimedia Foundation",
        [
            f"https://en.wikipedia.org/wiki/Main_Page{WIKI}",
            f"https://en.wikipedia.org/wiki/Finland{WIKI}",
            f"https://en.wikipedia.org/wiki/Help:Contents{WIKI}",
            f"https://en.wikipedia.org/wiki/Helsinki{WIKI}",
            f"https://de.wikipedia.org/wiki/Wikipedia:Hauptseite{WIKI}",
            f"https://fr.wikipedia.org/wiki/Wikip%C3%A9dia:Accueil_principal{WIKI}",
            f"https://ja.wikipedia.org/wiki/%E3%83%A1%E3%82%A4%E3%83%B3%E3%83%9A%E3%83%BC%E3%82%B8{WIKI}",
            f"https://ar.wikipedia.org/wiki/%D8%A7%D9%84%D8%B5%D9%81%D8%AD%D8%A9_%D8%A7%D9%84%D8%B1%D8%A6%D9%8A%D8%B3%D9%8A%D8%A9{WIKI}",
            f"https://fi.wikipedia.org/wiki/Wikipedia:Etusivu{WIKI}",
            f"https://es.wikipedia.org/wiki/Wikipedia:Portada{WIKI}",
        ],
    ),
    (PD, "U.S. General Services Administration", ["https://www.usa.gov/"]),
    (PD, "U.S. National Aeronautics and Space Administration", ["https://www.nasa.gov/"]),
    (PD, "U.S. National Institutes of Health", ["https://www.nih.gov/"]),
    (PD, "U.S. Centers for Disease Control and Prevention", ["https://www.cdc.gov/"]),
    (PD, "U.S. National Weather Service", ["https://www.weather.gov/"]),
]

VIEWPORTS = {"desktop": "1280x800", "mobile": "390x844"}


def slug(url: str) -> str:
    from urllib.parse import unquote

    from uim.capture import url_slug

    text = url_slug(unquote(url)).replace("banner_none", "").strip("_")
    return text[:60].rstrip("_")


def write(name: str, dom: dict, image_b64: str) -> None:
    """Write the compressed DOM and the screenshot."""
    with gzip.GzipFile(OUT / f"{name}.json.gz", "wb", mtime=0) as f:
        f.write(json.dumps(dom, ensure_ascii=False, separators=(",", ":")).encode())
    buf = io.BytesIO()
    Image.open(io.BytesIO(base64.b64decode(image_b64))).convert("RGB").save(
        buf, "PNG", optimize=True
    )
    (OUT / f"{name}.png").write_bytes(buf.getvalue())


def save_rows(rows: list[dict]) -> None:
    (OUT / "sources.json").write_text(json.dumps(rows, indent=1) + "\n", "utf-8")


def capture_new(rows: list[dict]) -> None:
    from uim.capture import capture_many, robots_status
    from uim.exceptions import CaptureError

    done = {r["name"] for r in rows}
    skipped = {}
    for license_, who, urls in SITES:
        for url in urls:
            status = robots_status(url)
            if status != "allowed":
                skipped[url] = status
                print(f"SKIPPED {status} by robots.txt: {url}", flush=True)
        for gui in ("desktop", "mobile"):
            todo = [u for u in urls if u not in skipped and f"{slug(u)}_{gui}" not in done]
            captures = capture_many(todo, gui, block_resources=BLOCKED)
            for url, cap in zip(todo, captures, strict=True):
                if isinstance(cap, CaptureError):
                    print(f"FAILED {gui} {url}: {cap}")
                    continue
                name = f"{slug(url)}_{gui}"
                write(name, cap.dom, cap.image)
                rows.append(
                    dict(
                        name=name,
                        url=cap.final_url,
                        date=cap.captured_at[:10],
                        gui=gui,
                        license=license_,
                        who=who,
                    )
                )
                save_rows(rows)
                print("ok", name, flush=True)
                gc.collect()
    if skipped:
        print("skipped by robots.txt:", skipped)


def write_sources(rows: list[dict]) -> None:
    lines = [
        "# DOM fixture sources",
        "",
        "`scripts/build_dom_fixtures.py` generates this table and the fixtures. "
        "Each fixture is a DOM snapshot (`<name>.json.gz`) and a screenshot (`<name>.png`) "
        "captured by `uim capture --dom`. A snapshot holds text, geometry, and computed styles, "
        "and no image data.",
        "",
        "The capture blocked all image and media requests, so the screenshots contain no "
        "photographs or videos. The licenses below apply to the page text and layout. "
        "The script skipped pages that robots.txt did not allow. The `ar` page is right-to-left.",
        "",
        "| File | URL | Captured | Viewport | License | Attribution |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in sorted(rows, key=lambda r: r["name"]):
        lines.append(
            f"| {r['name']} | {r['url']} | {r['date']} | {VIEWPORTS[r['gui']]} "
            f"({r['gui']}) | {r['license']} | {r['who']} |"
        )
    (OUT / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--clean", action="store_true", help="recapture all pages")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sources = OUT / "sources.json"
    if args.clean:
        for f in [*OUT.glob("*.json.gz"), *OUT.glob("*.png"), sources]:
            f.unlink(missing_ok=True)
    rows: list[dict] = json.loads(sources.read_text("utf-8")) if sources.is_file() else []
    capture_new(rows)
    write_sources(rows)
    total = sum(f.stat().st_size for f in OUT.iterdir())
    print(Counter(r["license"] for r in rows))
    print(f"{len(rows)} fixtures, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
