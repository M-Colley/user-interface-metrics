"""
Integration tests for URL capture and the DOM snapshot against a local HTTP server.

Skipped if Playwright or a Chromium-based browser is unavailable. Set
UIM_BROWSER_CHANNEL (for example "chrome") to use an installed browser.
"""

import functools
import http.server
import os
import threading

import pytest

pytest.importorskip("playwright")

from uim.capture import capture, validate_url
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


@pytest.fixture(scope="module")
def page_url(tmp_path_factory):
    root = tmp_path_factory.mktemp("site")
    (root / "index.html").write_text(PAGE, encoding="utf-8")
    noscale = PAGE.replace(", initial-scale=1, maximum-scale=1", "")
    (root / "noscale.html").write_text(noscale, encoding="utf-8")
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


def test_private_addresses_can_be_blocked(page_url):
    with pytest.raises(ValidationError, match="private"):
        validate_url(page_url, allow_private=False)
    with pytest.raises(ValidationError):
        validate_url("file:///etc/passwd")
