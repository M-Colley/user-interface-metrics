"""
Integration tests for URL capture and the DOM snapshot against a local HTTP server.

Skipped if Playwright or a Chromium-based browser is unavailable. Set
UIM_BROWSER_CHANNEL (for example "chrome") to use an installed browser.
"""

import base64
import functools
import http.server
import io
import os
import threading

import numpy as np
import pytest
from PIL import Image

pytest.importorskip("playwright")

from uim.capture import _fit_to_viewport, capture, validate_url
from uim.common import image_utils
from uim.exceptions import CaptureError, ValidationError

pytestmark = pytest.mark.slow

PAGE = """<!doctype html>
<html lang="en"><head>
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<style>
  body { margin: 0; font: 16px sans-serif; color: oklch(0.3 0 0); }
  .big { position: absolute; left: 0; top: 0; width: 100px; height: 50px; }
  .tiny { position: absolute; top: 100px; width: 10px; height: 10px; display: block; }
  .grey { position: absolute; top: 200px; left: 0; font-size: 10px; color: #aaa; }
  #overlay { position: fixed; left: 0; top: 600px; width: 100%; height: 200px;
             background: #000; color: #fff; }
</style></head>
<body>
  <button class="big">Big</button>
  <a class="tiny" href="#a" style="left: 700px" aria-label="a"></a>
  <a class="tiny" href="#b" style="left: 712px" aria-label="b"></a>
  <p class="grey">Small grey text</p>
  <div tabindex="0" style="position:absolute; top:300px; width:300px; height:100px">Scroller</div>
  <button disabled style="position:absolute; top:420px">Disabled</button>
  <a href="#c" style="position:absolute; left:10px; top:650px">Under the banner</a>
  <div id="overlay">Cookie banner</div>
  <div style="position:absolute; top:900px; width:2000px; height:10px"></div>
</body></html>
"""

# 402 px wide content: mobile emulation zooms out to the page scale 390 / 402.
WIDE_PAGE = """<!doctype html>
<html lang="en"><head><meta name="viewport" content="width=device-width"></head>
<body style="margin: 0">
  <div style="width: 402px; height: 2000px; background: linear-gradient(#fff, #036)"></div>
</body></html>
"""


@pytest.fixture(scope="module")
def page_url(tmp_path_factory):
    root = tmp_path_factory.mktemp("site")
    (root / "index.html").write_text(PAGE, encoding="utf-8")
    noscale = PAGE.replace(", initial-scale=1, maximum-scale=1", "")
    (root / "noscale.html").write_text(noscale, encoding="utf-8")
    (root / "wide.html").write_text(WIDE_PAGE, encoding="utf-8")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    handler.log_message = lambda *args: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/index.html"
    server.shutdown()


@pytest.fixture(scope="module")
def channel(page_url):
    candidates = [os.environ.get("UIM_BROWSER_CHANNEL"), None, "chrome", "msedge"]
    for candidate in dict.fromkeys(candidates):
        try:
            capture(page_url, collect_dom=False, browser_channel=candidate, settle_ms=0)
            return candidate
        except CaptureError:
            continue
    pytest.skip("no Chromium-based browser available")


def test_desktop_capture_and_dom(page_url, channel):
    result = capture(page_url, browser_channel=channel, settle_ms=0)
    assert image_utils.image_size(result.image) == (1280, 800)
    dom = result.dom
    assert dom["lang"] == "en"
    assert dom["viewport"] == {"width": 1280, "height": 800}
    assert dom["scroll_width"] == 2000
    labels = {t["label"]: t for t in dom["targets"]}
    assert set(labels) == {
        "Big",
        "a",
        "b",
        "Under the banner",
    }  # no tabindex div, no disabled button
    assert labels["Under the banner"]["obscured"] is True
    assert not labels["Big"]["obscured"]
    texts = {round(t["font_size"]): t for t in dom["texts"]}
    assert texts[10]["color"][:3] == [170, 170, 170]
    big_text = next(t for t in dom["texts"] if t["font_size"] == 16 and not t["obscured"])
    assert big_text["color"][3] == 1 and max(big_text["color"][:3]) < 80  # oklch converted to sRGB


def test_mobile_capture(page_url, channel):
    result = capture(page_url, gui_type="mobile", browser_channel=channel, settle_ms=0)
    assert image_utils.image_size(result.image) == (390, 844)
    assert result.dom["viewport"]["width"] == 390
    assert result.dom["page_scale"] == 1  # initial-scale=1 keeps the page at scale 1
    assert "Mobile" in result.user_agent
    assert result.image_correction is None
    assert "image_correction" not in result.dom


def test_zoomed_page_gives_screenshot_of_viewport_size(page_url, channel):
    # Playwright captures floor(844 / (390 / 402)) = 869 CSS pixels of height at the page
    # scale 390 / 402, which Chromium renders as 843 pixels. UIM adds the missing row.
    url = page_url.replace("index.html", "wide.html")
    result = capture(url, gui_type="mobile", browser_channel=channel, settle_ms=0)
    assert result.dom["page_scale"] == pytest.approx(390 / 402)
    assert image_utils.image_size(result.image) == (390, 844)
    assert result.image_correction == {"browser_width": 390, "browser_height": 843}
    assert result.dom["image_correction"] == result.image_correction
    normalized = image_utils.crop_image(result.image, gui_type="mobile")  # no ValidationError
    assert normalized == result.image


def _png(pixels: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer, format="PNG")
    return buffer.getvalue()


def test_fit_to_viewport_repeats_edges_and_crops():
    pixels = np.random.default_rng(0).integers(0, 256, (843, 389, 3), dtype=np.uint8)
    image, correction = _fit_to_viewport(_png(pixels), 390, 844)
    fitted = np.asarray(image_utils.open_image(image))
    assert correction == {"browser_width": 389, "browser_height": 843}
    assert fitted.shape == (844, 390, 3)
    assert np.array_equal(fitted[:843, :389], pixels)
    assert np.array_equal(fitted[843, :389], pixels[842])  # last row repeated
    assert np.array_equal(fitted[:843, 389], pixels[:, 388])  # last column repeated

    image, correction = _fit_to_viewport(_png(pixels), 388, 842)
    assert correction == {"browser_width": 389, "browser_height": 843}
    assert np.array_equal(np.asarray(image_utils.open_image(image)), pixels[:842, :388])


def test_fit_to_viewport_keeps_matching_screenshots_and_rejects_large_differences():
    png = _png(np.zeros((843, 390, 3), dtype=np.uint8))
    image, correction = _fit_to_viewport(png, 390, 843)
    assert correction is None
    assert base64.b64decode(image) == png  # the browser's bytes are kept
    with pytest.raises(CaptureError, match="390 x 843 pixels instead of the viewport size"):
        _fit_to_viewport(png, 390, 845)
    _, correction = _fit_to_viewport(png, 390, 845, tolerance=2)
    assert correction == {"browser_width": 390, "browser_height": 843}


def test_evaluate_url_runs_dom_metrics(page_url, channel):
    import uim

    options = {"browser_channel": channel, "settle_ms": 0}
    desktop = uim.evaluate(url=page_url, metrics=["m32", "m33", "m36"], capture_options=options)
    assert all(mr.ok for mr in desktop.metrics.values()), {
        k: v.error for k, v in desktop.metrics.items()
    }
    n_targets, fail_share = desktop.metrics["m32"].values[:2]
    assert n_targets == 3  # Big, a, b; the link under the banner is obscured
    assert fail_share == pytest.approx(2 / 3)  # a and b are 10 px wide and 12 px apart
    mobile = uim.evaluate(url=page_url, metrics=["m34"], gui_type="mobile", capture_options=options)
    assert mobile.metrics["m34"].values == [1, 2000 - 390, 1]


def test_zoomed_out_page_maps_boxes_to_screenshot_pixels(page_url, channel):
    # Without initial-scale, Chrome zooms out to fit the 2000 px wide content (minimum scale 0.25)
    url = page_url.replace("index.html", "noscale.html")
    result = capture(url, gui_type="mobile", browser_channel=channel, settle_ms=0)
    dom = result.dom
    assert dom["page_scale"] == pytest.approx(0.25)
    big = next(t for t in dom["targets"] if t["label"] == "Big")
    assert (big["width"], big["height"]) == pytest.approx((25.0, 12.5))
    grey = next(t for t in dom["texts"] if t["css_font_size"] == 10)
    assert grey["font_size"] == pytest.approx(2.5)


@pytest.fixture
def image_site(tmp_path):
    """Local server with a page that embeds an image; records the requested paths."""
    (tmp_path / "index.html").write_text(
        '<!doctype html><html><body><img src="pic.png" width="50" height="50"></body></html>',
        encoding="utf-8",
    )
    buf = io.BytesIO()
    Image.new("RGB", (50, 50), "red").save(buf, "PNG")
    (tmp_path / "pic.png").write_bytes(buf.getvalue())
    requested: list[str] = []

    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            requested.append(self.path)
            super().do_GET()

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Handler, directory=str(tmp_path))
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}/index.html", requested
    server.shutdown()


def test_resource_types_can_be_blocked(image_site, channel):
    url, requested = image_site
    capture(url, collect_dom=False, browser_channel=channel, settle_ms=0)
    assert "/pic.png" in requested
    requested.clear()
    result = capture(
        url, collect_dom=False, browser_channel=channel, settle_ms=0, block_resources=("image",)
    )
    assert "/index.html" in requested
    assert "/pic.png" not in requested
    assert result.image


def test_private_addresses_can_be_blocked(page_url):
    with pytest.raises(ValidationError, match="private"):
        validate_url(page_url, allow_private=False)
    with pytest.raises(ValidationError):
        validate_url("file:///etc/passwd")


V2_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>v2</title>
<style>
  body { margin: 0; font: 16px sans-serif; color: #222; }
  p a.plain { color: #333; text-decoration: none; }
  p a.underlined { color: #0645ad; text-decoration: underline; }
  [role=tab] { border: 0; background: #fff; color: #555; padding: 8px 12px; font: inherit; }
  [role=tab][aria-selected=true] { color: #1a73e8; }
  .b1 { height: 24px } .b2 { height: 32px } .b3 { height: 40px } .b4 { height: 48px }
  .tip { position: absolute; background: #000; color: #fff; font-size: 12px; padding: 2px 4px; }
</style></head>
<body>
<header><nav aria-label="Main"><ul>
  <li><a href="/info">Info</a></li><li><a href="/about">About us</a></li>
  <li><a href="/contact" aria-current="page" style="font-weight: 700">Contact</a></li>
</ul></nav></header>
<main>
  <h1>Information</h1>
  <p>Read the <a class="plain" href="/a">plain link</a> and the <a class="underlined" href="/b">underlined
  link</a> in this sentence of running text.</p>
  <div role="tablist"><button role="tab" aria-selected="true">One</button><button role="tab"
    aria-selected="false">Two</button><button role="tab" aria-selected="false">Three</button></div>
  <button class="b1">Small</button><button class="b2">Medium</button>
  <button class="b3">Large</button><button class="b4">Huge</button>
  <button id="svgbtn"><svg width="20" height="20" viewBox="0 0 20 20"><title>Search</title>
    <path d="M2 2h16v16H2z"/></svg></button>
  <button id="jsbtn" aria-label="Settings"><svg width="20" height="20" viewBox="0 0 20 20">
    <circle cx="10" cy="10" r="8"/></svg></button>
  <button id="bare" aria-label="Close"><i>&#xe5cd;</i></button>
  <button id="noname"><svg width="20" height="20" viewBox="0 0 20 20"><path d="M2 2L18 18"
    stroke="#000" stroke-width="2"/></svg></button>
  <button aria-label="Menu"><span style="font-family: 'Material Icons'">menu</span></button>
  <p style="font-family: system-ui, sans-serif, 'Segoe UI Symbol'">Thanks to our <a
    href="/p">partners</a>.</p>
</main>
<footer><a href="/info">Information</a></footer>
<script>
  const b = document.getElementById('jsbtn');
  b.addEventListener('mouseenter', () => {
    const t = document.createElement('div');
    t.className = 'tip'; t.setAttribute('role', 'tooltip'); t.textContent = 'Settings';
    const r = b.getBoundingClientRect();
    t.style.left = r.left + 'px'; t.style.top = (r.bottom + 4) + 'px';
    document.body.appendChild(t);
    b.addEventListener('mouseleave', () => t.remove(), { once: true });
  });
</script>
</body></html>
"""


def test_snapshot_v2(page_url, channel, tmp_path):
    (tmp_path / "v2.html").write_text(V2_PAGE, encoding="utf-8")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    handler.log_message = lambda *args: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/v2.html"
        dom = capture(url, browser_channel=channel, settle_ms=0).dom
    finally:
        server.shutdown()
    assert dom["snapshot_version"] == 2
    by_id = {t["name"]: t for t in dom["targets"]}
    assert by_id["Search"]["icon_only"] and by_id["Search"]["tooltip"] == "svg-title"
    assert by_id["Settings"]["tooltip"] == "hover-role"  # rendered by a script on hover
    assert by_id["Close"]["icon_only"] and by_id["Close"]["tooltip"] is None
    assert by_id["Close"]["tooltip_probed"]
    assert dom["icons"][by_id["Close"]["icon"]]["kind"] == "font"
    assert dom["icons"][by_id["Menu"]["icon"]]["kind"] == "font"  # ligature icon font
    # Font stacks often end in a symbol font; a one-word link is no ligature icon
    assert by_id["partners"]["icon"] is None and not by_id["partners"]["icon_only"]
    nameless = [t for t in dom["targets"] if t["icon_only"] and not t["name"]]
    assert len(nameless) == 1
    assert by_id["Info"]["href"].endswith("/info") and by_id["Contact"]["state"] == "current"
    assert len(dom["icons"]) == 5 and len({i["key"] for i in dom["icons"]}) == 5
    plain, underlined = dom["text_links"]
    assert (plain["decoration"], underlined["decoration"]) == (False, True)
    in_text = {t["text"] for t in dom["targets"] if t["in_text"]}
    assert in_text == {"plain link", "underlined link"}  # nav items are no running text
    tab = next(s for s in dom["states"] if s["state"] == "selected")
    assert len(tab["peers"]) == 2 and tab["style"]["color"] != tab["peers"][0]["style"]["color"]
    assert tab["style"]["font_weight"] == tab["peers"][0]["style"]["font_weight"]
    heights = sorted({round(b["css_height"]) for b in dom["buttons"] if b["text"]})
    assert heights[-4:] == [24, 32, 40, 48]
    assert all(b["text"] not in {"One", "Two", "Three"} for b in dom["buttons"])  # tabs
    assert [lm["role"] for lm in dom["landmarks"]] == [
        "banner",
        "navigation",
        "main",
        "contentinfo",
    ]
    assert any(lb["text"] == "Information" and lb["tag"] == "h1" for lb in dom["labels"])
    assert {b["kind"] for b in dom["boxes"]} >= {"text", "control"}
    assert dom["tooltip_probes"]["probed"] >= 3


HOSTILE_PAGE = """<!doctype html><html><head><script>
HTMLCanvasElement.prototype.getContext = undefined;
const create = document.createElement.bind(document);
document.createElement = (tag) => (tag === "canvas" ? {} : create(tag));
</script></head><body style="color: oklch(0.5 0.1 200)"><p>Text</p><a href="#a">Link</a></body></html>
"""


def test_snapshot_survives_pages_that_replace_canvas(channel, tmp_path):
    (tmp_path / "hostile.html").write_text(HOSTILE_PAGE, encoding="utf-8")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    handler.log_message = lambda *args: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/hostile.html"
        dom = capture(url, browser_channel=channel, settle_ms=0, tooltip_probes=0).dom
    finally:
        server.shutdown()
    assert dom["texts"] and dom["targets"]


def test_capture_many_continues_after_a_page_error(page_url, channel, monkeypatch):
    from playwright.sync_api import Error as PlaywrightError

    import uim.capture

    original = uim.capture._capture_page

    def flaky(browser, url, *args):
        if url.endswith("?bad"):
            raise PlaywrightError("Page.evaluate: TypeError: boom")
        return original(browser, url, *args)

    monkeypatch.setattr(uim.capture, "_capture_page", flaky)
    first, second = uim.capture.capture_many(
        [f"{page_url}?bad", page_url], collect_dom=False, browser_channel=channel, settle_ms=0
    )
    assert isinstance(first, CaptureError) and "boom" in str(first)
    assert not isinstance(second, CaptureError)


STANDARDS_PAGE = """<!doctype html>
<html lang="en"><head><title>Orders</title><style>
  body { margin: 0; font: 20px sans-serif; }
  .ticker { animation: slide 4s linear infinite; white-space: nowrap; }
  @keyframes slide { from { transform: translateX(0); } to { transform: translateX(-50%); } }
  .narrow { width: 160px; }
  .up { text-transform: uppercase; font-style: italic; }
</style></head><body>
<main id="orders" class="medication list">
  <p class="line" style="color: red">Give 5.0 mg</p>
</main>
<div class="ticker">Breaking news</div>
<marquee>Moving text</marquee>
<p class="narrow">Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor.</p>
<p class="up">upper case</p>
<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" width="80" height="60">
<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" alt="" width="80" height="60">
<svg role="img" aria-label="Logo" width="40" height="40"><rect width="40" height="40"/></svg>
<svg role="img" width="40" height="40"><title>Map</title><rect width="40" height="40"/></svg>
<input type="text"><input type="tel"><textarea disabled></textarea>
<div contenteditable="true">Notes</div>
</body></html>
"""


def test_standards_section(channel, tmp_path):
    (tmp_path / "standards.html").write_text(STANDARDS_PAGE, encoding="utf-8")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    handler.log_message = lambda *args: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/standards.html"
        options = {"browser_channel": channel, "settle_ms": 0, "tooltip_probes": 0}
        plain = capture(url, **options).dom
        dom = capture(url, collect_dom=False, collect_standards=True, **options).dom
    finally:
        server.shutdown()
    assert "standards" not in plain  # opt-in: the default snapshot is unchanged
    section = dom["standards"]
    assert section["version"] == 1 and "error" not in section
    elements = section["elements"]
    runs = {r["text"]: r for r in section["runs"]}
    give = runs["Give 5.0 mg"]
    assert elements[give["el"]]["tag"] == "p"
    main = elements[elements[give["el"]]["parent"]]
    assert main["attrs"] == {"id": "orders", "class": "medication list"}
    assert "style" not in elements[give["el"]]["attrs"]
    assert give["color"][:3] == [255, 0, 0] and give["background"] == [255, 255, 255]
    assert 0.6 < give["cap_height"] / give["font_size"] < 0.8
    assert runs["Breaking news"]["moving"] == "slide"
    assert runs["Moving text"]["moving"] == "marquee"
    assert runs["upper case"]["text_transform"] == "uppercase"
    assert runs["upper case"]["font_style"] == "italic"
    assert runs["Give 5.0 mg"]["moving"] is None
    narrow = next(b for b in section["blocks"] if b["text"].startswith("Lorem"))
    assert narrow["lines"] >= 3 and 0 < narrow["char_width"] < 20
    assert narrow["width"] == 160
    media = [(m["tag"], m["alt"], m["name"]) for m in section["media"]]
    assert media == [
        ("img", None, ""),
        ("img", "", ""),
        ("svg", None, "Logo"),
        ("svg", None, "Map"),
    ]
    fields = [(f["type"], f["disabled"]) for f in section["inputs"]]
    assert fields == [
        ("text", False),
        ("tel", False),
        ("textarea", True),
        ("contenteditable", False),
    ]

    from uim import standards

    report = standards.check(
        dom,
        rules=["medical.trailing_zero", "automotive.scrolling_text", "accessibility.image_alt"],
        params={"medical.trailing_zero": {"scope": "#orders"}},
    )
    assert {k: v.status for k, v in report.results.items()} == {
        "medical.trailing_zero": "fail",
        "automotive.scrolling_text": "fail",
        "accessibility.image_alt": "fail",
    }
    violation = report.results["medical.trailing_zero"].violations[0]
    assert violation.locator == "main#orders > p:nth-of-type(1)"
