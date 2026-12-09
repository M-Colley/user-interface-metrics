"""
Capture web pages with Playwright.

A capture produces a screenshot of the first viewport (the input of the
image-based metrics) and, optionally, a snapshot of the rendered document
(the input of DOM-based metrics such as target size and text size).

Desktop pages are rendered at 1280 x 800 CSS pixels and mobile pages at
390 x 844 CSS pixels with touch and mobile emulation, both at a device pixel
ratio of 1 so that one screenshot pixel equals one CSS pixel. Animations are
disabled and ``prefers-reduced-motion: reduce`` is emulated to make captures
repeatable. Consent banners and pop-ups are captured as rendered.

Requires the ``capture`` extra and a browser: run ``playwright install chromium``
once, or use an installed Chrome with ``browser_channel="chrome"``.
"""

import base64
import datetime as dt
import functools
import ipaddress
import socket
import urllib.parse
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

from uim.common.constants import VIEWPORTS, GUIType
from uim.exceptions import CaptureError, ValidationError

# Collects what the DOM-based metrics need. Runs in the page.
DOM_SNAPSHOT_JS = r"""
(opts) => {
  // Boxes and font sizes are reported in screenshot pixels: CSS pixels times the page scale.
  // Mobile browsers zoom out pages that are wider than the screen (scale < 1).
  const vw = opts.width, vh = opts.height;
  const s = window.visualViewport ? window.visualViewport.scale : 1;
  // Convert any CSS color (rgb, hsl, oklch, color(), ...) to sRGB by drawing one pixel.
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  const colorCache = new Map();
  const parseColor = (value) => {
    if (!value) return null;
    if (colorCache.has(value)) return colorCache.get(value);
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = 'rgba(0, 0, 0, 0)';
    ctx.fillStyle = value;
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    const rgba = [d[0], d[1], d[2], d[3] / 255];
    colorCache.set(value, rgba);
    return rgba;
  };
  const background = (el) => {
    const layers = [];
    let image = false;
    for (let node = el; node && node.nodeType === 1; node = node.parentElement) {
      const cs = getComputedStyle(node);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') image = true;
      const c = parseColor(cs.backgroundColor);
      if (c && c[3] > 0) {
        layers.push(c);
        if (c[3] >= 1) break;
      }
    }
    let rgb = [255, 255, 255];
    for (let i = layers.length - 1; i >= 0; i--) {
      const [r, g, b, a] = layers[i];
      rgb = [r * a + rgb[0] * (1 - a), g * a + rgb[1] * (1 - a), b * a + rgb[2] * (1 - a)];
    }
    return { rgb, image };
  };
  const visible = (cs, r) =>
    cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0 &&
    r.width > 0 && r.height > 0;
  const inViewport = (r) => r.bottom * s > 0 && r.right * s > 0 && r.top * s < vh && r.left * s < vw;
  // An element is obscured if another element (a modal, banner, or overlay) is on top at its center.
  const obscured = (el, r) => {
    const cx = Math.min(Math.max(r.left + r.width / 2, 0), vw / s - 1);
    const cy = Math.min(Math.max(r.top + r.height / 2, 0), vh / s - 1);
    if (!inViewport(r)) return false;
    const top = document.elementFromPoint(cx, cy);
    return top !== null && !el.contains(top) && !top.contains(el);
  };
  const box = (el, r) => ({
    x: r.left * s, y: r.top * s, width: r.width * s, height: r.height * s,
    in_viewport: inViewport(r), obscured: obscured(el, r),
  });

  const targets = [];
  const selector = 'a[href], button, input:not([type="hidden"]), select, textarea, summary, ' +
    '[role="button"], [role="link"], [role="checkbox"], [role="radio"], [role="switch"], ' +
    '[role="tab"], [role="menuitem"], [role="option"]';
  for (const el of document.querySelectorAll(selector)) {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (!visible(cs, r) || el.closest('[aria-hidden="true"]')) continue;
    if (el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
    if (r.width * s < 2 || r.height * s < 2) continue;  // visually hidden (screen-reader only)
    targets.push({
      tag: el.tagName.toLowerCase(),
      role: el.getAttribute('role'),
      inline: cs.display === 'inline' && el.parentElement !== null &&
        /^(P|LI|TD|DD|SPAN|LABEL|BLOCKQUOTE)$/.test(el.parentElement.tagName),
      label: (el.innerText || el.getAttribute('aria-label') || el.getAttribute('title') || '')
        .replace(/\s+/g, ' ').trim().slice(0, 80),
      ...box(el, r),
    });
  }

  const texts = [];
  const chunks = [];
  let total = 0;
  const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const content = node.nodeValue.replace(/\s+/g, ' ').trim();
    if (!content) continue;
    const el = node.parentElement;
    if (!el || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|SVG)$/i.test(el.tagName)) continue;
    const cs = getComputedStyle(el);
    const range = document.createRange();
    range.selectNodeContents(node);
    const r = range.getBoundingClientRect();
    if (!visible(cs, r)) continue;
    const bg = background(el);
    texts.push({
      chars: content.length,
      font_size: parseFloat(cs.fontSize) * s,
      css_font_size: parseFloat(cs.fontSize),
      font_weight: parseInt(cs.fontWeight, 10) || 400,
      color: parseColor(cs.color),
      background: bg.rgb,
      background_image: bg.image,
      ...box(el, r),
    });
    if (total < opts.maxText) {
      chunks.push(content);
      total += content.length + 1;
    }
  }

  const images = [];
  for (const img of document.images) {
    const r = img.getBoundingClientRect();
    const cs = getComputedStyle(img);
    if (!visible(cs, r)) continue;
    images.push({ alt: img.getAttribute('alt'), role: img.getAttribute('role'), ...box(img, r) });
  }

  // Prose blocks for readability measures (outermost blocks only, to avoid duplicates)
  const proseSelector = 'p, li, blockquote, dd, figcaption';
  const prose = [];
  let proseTotal = 0;
  for (const el of document.querySelectorAll(proseSelector)) {
    if (el.parentElement && el.parentElement.closest(proseSelector)) continue;
    const r = el.getBoundingClientRect();
    if (!visible(getComputedStyle(el), r)) continue;
    const content = (el.innerText || '').replace(/\s+/g, ' ').trim();
    if (!content || proseTotal >= opts.maxText) continue;
    prose.push(content);
    proseTotal += content.length;
  }

  const meta = document.querySelector('meta[name="viewport"]');
  const root = document.documentElement;
  return {
    url: location.href,
    title: document.title,
    lang: root.lang || null,
    viewport_meta: meta ? meta.getAttribute('content') : null,
    viewport: { width: vw, height: vh },
    page_scale: s,
    device_pixel_ratio: window.devicePixelRatio,
    scroll_width: Math.max(root.scrollWidth, document.body ? document.body.scrollWidth : 0),
    scroll_height: Math.max(root.scrollHeight, document.body ? document.body.scrollHeight : 0),
    client_width: root.clientWidth,
    targets,
    texts,
    images,
    text: chunks.join(' ').slice(0, opts.maxText),
    prose,
  };
}
"""


@dataclass
class Capture:
    """Result of capturing one web page."""

    url: str
    final_url: str
    gui_type: GUIType
    image: str
    dom: dict[str, Any] | None
    captured_at: str
    user_agent: str
    status: int | None = None
    title: str = ""
    full_page_image: str | None = None


@functools.lru_cache(maxsize=256)
def _host_is_public(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        return ip.is_global
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        return True  # let the browser report the DNS error
    return all(ipaddress.ip_address(info[4][0]).is_global for info in infos)


def validate_url(url: str, allow_private: bool = True) -> str:
    """
    Check that a URL uses http(s) and, unless allowed, does not target a private network.

    Blocking private addresses protects a public server against server-side
    request forgery. The check covers the initial URL and every request the
    page makes (see :func:`capture`); DNS rebinding between the check and the
    request is not covered.
    """
    url = url.strip()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValidationError("URL must start with http:// or https:// and contain a host name")
    if not allow_private and not _host_is_public(parsed.hostname):
        raise ValidationError("URL resolves to a private, loopback, or reserved address")
    return url


def _user_agent(browser_version: str, gui_type: GUIType) -> str:
    major = browser_version.split(".")[0]
    if gui_type is GUIType.MOBILE:
        return (
            "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) "
            f"Chrome/{major}.0.0.0 Mobile Safari/537.36"
        )
    return (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
        f"Chrome/{major}.0.0.0 Safari/537.36"
    )


def _context_options(browser: Any, gui_type: GUIType) -> dict[str, Any]:
    width, height = VIEWPORTS[gui_type]
    return {
        "viewport": {"width": width, "height": height},
        "screen": {"width": width, "height": height},
        "device_scale_factor": 1,
        "is_mobile": gui_type is GUIType.MOBILE,
        "has_touch": gui_type is GUIType.MOBILE,
        "user_agent": _user_agent(browser.version, gui_type),
        "locale": "en-US",
        "color_scheme": "light",
        "reduced_motion": "reduce",
    }


def _launch(playwright: Any, browser_channel: str | None, headless: bool) -> Any:
    try:
        return playwright.chromium.launch(channel=browser_channel, headless=headless)
    except Exception as err:
        raise CaptureError(
            f"Could not start the browser ({err}). Run 'playwright install chromium' "
            "or set browser_channel='chrome' to use an installed Chrome."
        ) from err


def _capture_page(
    browser: Any,
    url: str,
    gui_type: GUIType,
    full_page: bool,
    collect_dom: bool,
    timeout_ms: int,
    settle_ms: int,
    allow_private: bool,
    max_text: int,
) -> Capture:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    context = browser.new_context(**_context_options(browser, gui_type))
    try:
        if not allow_private:

            def guard(route: Any) -> None:
                host = urllib.parse.urlparse(route.request.url).hostname or ""
                if route.request.url.startswith(("http:", "https:")) and not _host_is_public(host):
                    route.abort("blockedbyclient")
                else:
                    route.continue_()

            context.route("**/*", guard)
        page = context.new_page()
        page.set_default_timeout(timeout_ms)
        try:
            response = page.goto(url, wait_until="load", timeout=timeout_ms)
        except PlaywrightTimeoutError:
            response = None  # take the screenshot of what has rendered so far
        except PlaywrightError as err:
            raise CaptureError(f"Could not load {url}: {err.message.splitlines()[0]}") from err
        try:
            page.wait_for_load_state("networkidle", timeout=min(10_000, timeout_ms))
        except PlaywrightTimeoutError:
            pass  # pages with long polling never become idle
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(settle_ms)
        shot = page.screenshot(type="png", animations="disabled", caret="hide")
        full = (
            page.screenshot(type="png", full_page=True, animations="disabled", caret="hide")
            if full_page
            else None
        )
        width, height = VIEWPORTS[gui_type]
        dom = (
            page.evaluate(DOM_SNAPSHOT_JS, {"maxText": max_text, "width": width, "height": height})
            if collect_dom
            else None
        )
        return Capture(
            url=url,
            final_url=page.url,
            gui_type=gui_type,
            image=base64.b64encode(shot).decode("ascii"),
            dom=dom,
            captured_at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            user_agent=page.evaluate("navigator.userAgent"),
            status=None if response is None else response.status,
            title=page.title(),
            full_page_image=None if full is None else base64.b64encode(full).decode("ascii"),
        )
    finally:
        context.close()


def capture_many(
    urls: Iterable[str],
    gui_type: GUIType | int | str = GUIType.DESKTOP,
    *,
    full_page: bool = False,
    collect_dom: bool = True,
    timeout_ms: int = 30_000,
    settle_ms: int = 1_500,
    browser_channel: str | None = None,
    allow_private: bool = True,
    headless: bool = True,
    max_text: int = 200_000,
) -> Iterator[Capture | CaptureError]:
    """
    Capture several pages with one browser instance.

    Yields a :class:`Capture` per URL, or the :class:`CaptureError` raised for it.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as err:
        from uim.registry import missing_dependency

        raise missing_dependency(err, "URL capture") from err
    gt = GUIType.parse(gui_type)
    with sync_playwright() as p:
        browser = _launch(p, browser_channel, headless)
        try:
            for url in urls:
                try:
                    checked = validate_url(url, allow_private)
                    yield _capture_page(
                        browser,
                        checked,
                        gt,
                        full_page,
                        collect_dom,
                        timeout_ms,
                        settle_ms,
                        allow_private,
                        max_text,
                    )
                except (CaptureError, ValidationError) as err:
                    yield CaptureError(str(err))
        finally:
            browser.close()


def capture(url: str, gui_type: GUIType | int | str = GUIType.DESKTOP, **kwargs: Any) -> Capture:
    """
    Capture one web page.

    Keyword arguments are those of :func:`capture_many`.

    Raises:
        ValidationError: invalid or blocked URL
        CaptureError: the browser could not start or the page could not be loaded
    """
    validate_url(url, kwargs.get("allow_private", True))
    result = next(capture_many([url], gui_type, **kwargs))
    if isinstance(result, CaptureError):
        raise result
    return result
