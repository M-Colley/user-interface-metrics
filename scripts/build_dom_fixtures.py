"""
Build the DOM regression fixtures in tests/data/dom/.

Imports the case-study captures and captures the pages listed in SITES.
Each fixture is <name>.json.gz (DOM snapshot) and a screenshot <name>.png
for the metrics that read pixels. Writes SOURCES.md.

Usage:
    uv run python scripts/build_dom_fixtures.py [--no-capture] [--clean]

Without --clean, the script skips pages that are already captured (resume).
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
CASE = ROOT / "case-studies"

OGL = "Open Government Licence v3.0"
CCBYSA = "CC BY-SA 4.0"
PD = "Public domain (17 U.S.C. 105)"
WIKI = "?banner=none"

# (license, attribution, urls)
SITES: list[tuple[str, str, list[str]]] = [
    (
        OGL,
        "Crown copyright, GOV.UK",
        [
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
            f"https://de.wikipedia.org/wiki/Wikipedia:Hauptseite{WIKI}",
            f"https://fr.wikipedia.org/wiki/Wikip%C3%A9dia:Accueil_principal{WIKI}",
            f"https://ja.wikipedia.org/wiki/%E3%83%A1%E3%82%A4%E3%83%B3%E3%83%9A%E3%83%BC%E3%82%B8{WIKI}",
            f"https://ar.wikipedia.org/wiki/%D8%A7%D9%84%D8%B5%D9%81%D8%AD%D8%A9_%D8%A7%D9%84%D8%B1%D8%A6%D9%8A%D8%B3%D9%8A%D8%A9{WIKI}",
            f"https://fi.wikipedia.org/wiki/Wikipedia:Etusivu{WIKI}",
            f"https://es.wikipedia.org/wiki/Wikipedia:Portada{WIKI}",
            f"https://en.wikipedia.org/wiki/Helsinki{WIKI}",
        ],
    ),
    (PD, "U.S. General Services Administration", ["https://www.usa.gov/"]),
    (PD, "U.S. National Aeronautics and Space Administration", ["https://www.nasa.gov/"]),
    (PD, "U.S. National Institutes of Health", ["https://www.nih.gov/"]),
    (PD, "U.S. Centers for Disease Control and Prevention", ["https://www.cdc.gov/"]),
    (PD, "U.S. National Weather Service", ["https://www.weather.gov/"]),
]

CASE_LICENSES = {
    "gov.uk": (OGL, "Crown copyright, GOV.UK"),
    "en.wikipedia.org": (CCBYSA, "Wikipedia contributors, Wikimedia Foundation"),
    "openstreetmap.org": (
        "CC BY-SA 2.0 (website text and documentation)",
        "OpenStreetMap contributors",
    ),
}
VIEWPORTS = {"desktop": "1280x800", "mobile": "390x844"}


def slug(url: str) -> str:
    from urllib.parse import unquote

    from uim.capture import url_slug

    text = url_slug(unquote(url)).replace("banner_none", "").strip("_")
    return text[:60].rstrip("_")


def write(name: str, dom: dict, image: Path | str) -> None:
    """Write the compressed DOM and the screenshot (a file or Base64 PNG)."""
    with gzip.GzipFile(OUT / f"{name}.json.gz", "wb", mtime=0) as f:
        f.write(json.dumps(dom, ensure_ascii=False, separators=(",", ":")).encode())
    data = image.read_bytes() if isinstance(image, Path) else base64.b64decode(image)
    buf = io.BytesIO()
    Image.open(io.BytesIO(data)).convert("RGB").save(buf, "PNG", optimize=True)
    (OUT / f"{name}.png").write_bytes(buf.getvalue())


def save_rows(rows: list[dict]) -> None:
    (OUT / "sources.json").write_text(json.dumps(rows, indent=1) + "\n", "utf-8")


def row(name: str, url: str, date: str, gui: str, license_: str, who: str) -> dict:
    return dict(name=name, url=url, date=date, gui=gui, license=license_, who=who)


def import_case_studies(rows: list[dict]) -> None:
    for site_dir in sorted(p for p in CASE.iterdir() if p.is_dir()):
        license_, who = CASE_LICENSES[site_dir.name.split("_")[0]]
        seen = set()
        for gui in ("desktop", "mobile"):
            dom = json.loads((site_dir / gui / "dom.json").read_text(encoding="utf-8"))
            meta = json.loads((site_dir / gui / "capture.json").read_text(encoding="utf-8"))
            name = f"{slug(dom['url'])}_{gui}"
            if gui == "desktop":
                seen.add(dom["url"])
            write(name, dom, site_dir / gui / "screenshot.png")
            rows.append(row(name, dom["url"], meta["captured_at"][:10], gui, license_, who))
        for dom_file in sorted((site_dir / "pages").glob("*_dom.json")):
            dom = json.loads(dom_file.read_text(encoding="utf-8"))
            if dom["url"] in seen:
                continue
            name = f"{slug(dom['url'])}_desktop"
            png = dom_file.with_name(dom_file.name.removesuffix("_dom.json") + ".png")
            write(name, dom, png)
            rows.append(row(name, dom["url"], meta["captured_at"][:10], "desktop", license_, who))


def capture_new(rows: list[dict]) -> None:
    from uim.capture import capture_many
    from uim.exceptions import CaptureError

    done = {r["name"] for r in rows}
    for license_, who, urls in SITES:
        for gui in ("desktop", "mobile"):
            todo = [u for u in urls if f"{slug(u)}_{gui}" not in done]
            for url, cap in zip(todo, capture_many(todo, gui), strict=True):
                if isinstance(cap, CaptureError):
                    print(f"FAILED {gui} {url}: {cap}")
                    continue
                name = f"{slug(url)}_{gui}"
                write(name, cap.dom, cap.image)
                rows.append(row(name, cap.final_url, cap.captured_at[:10], gui, license_, who))
                save_rows(rows)
                print("ok", name, flush=True)
                gc.collect()


def write_sources(rows: list[dict]) -> None:
    lines = [
        "# DOM fixture sources",
        "",
        "`scripts/build_dom_fixtures.py` generates this table and the fixtures. "
        "Each fixture is a DOM snapshot (`<name>.json.gz`) and a screenshot (`<name>.png`) "
        "captured by `uim capture --dom`. A snapshot holds text, geometry, and computed styles, "
        "and no image data. The `ar` page is right-to-left.",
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
    ap.add_argument("--no-capture", action="store_true", help="only import the case studies")
    ap.add_argument("--clean", action="store_true", help="recapture all pages")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sources = OUT / "sources.json"
    if args.clean:
        for f in [*OUT.glob("*.json.gz"), *OUT.glob("*.png"), sources]:
            f.unlink(missing_ok=True)
    rows: list[dict] = json.loads(sources.read_text("utf-8")) if sources.is_file() else []
    if not rows:  # the case studies are imported once; later runs resume the capture
        import_case_studies(rows)
        save_rows(rows)
    if not args.no_capture:
        capture_new(rows)
    write_sources(rows)
    total = sum(f.stat().st_size for f in OUT.iterdir())
    print(Counter(r["license"] for r in rows))
    print(f"{len(rows)} fixtures, {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
