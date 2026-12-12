"""
Capture web pages with Playwright.

A capture produces a screenshot of the first viewport (the input of the
image-based metrics) and, optionally, a snapshot of the rendered document
(the input of DOM-based metrics such as target size and text size).

Desktop pages are rendered at 1280 x 800 CSS pixels and mobile pages at
390 x 844 CSS pixels with touch and mobile emulation, both at a device pixel
ratio of 1 so that one screenshot pixel equals one CSS pixel. Animations are
disabled and ``prefers-reduced-motion: reduce`` is emulated to make captures
repeatable. Consent banners and pop-ups are captured as rendered. Every
screenshot of the first viewport has the viewport size (see
:func:`_fit_to_viewport`).

Requires the ``capture`` extra and a browser: run ``playwright install chromium``
once, or use an installed Chrome with ``browser_channel="chrome"``.
"""

import base64
import datetime as dt
import functools
import io
import ipaddress
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Collection, Iterable, Iterator
from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

from uim.common import image_utils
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
  // An OffscreenCanvas keeps working on pages that replace document.createElement or
  // HTMLCanvasElement.prototype.getContext.
  const ctx = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true });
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

  // Nearest block ancestor of an inline link if that block holds running text, that is, at
  // least 20 characters outside links (used for targets and for links in text)
  const textBlockOf = (a, cs) => {
    if (cs.display !== 'inline') return null;
    let block = a.parentElement;
    while (block && /^inline|^contents$/.test(getComputedStyle(block).display)) block = block.parentElement;
    if (!block) return null;
    let other = 0;
    const tw = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
    while (tw.nextNode() && other < 20) {
      const n = tw.currentNode;
      if (n.parentElement && !n.parentElement.closest('a')) other += n.nodeValue.replace(/\s+/g, '').length;
    }
    return other >= 20 ? block : null;
  };

  const targets = [];
  const targetEls = [];
  const selector = 'a[href], button, input:not([type="hidden"]), select, textarea, summary, ' +
    '[role="button"], [role="link"], [role="checkbox"], [role="radio"], [role="switch"], ' +
    '[role="tab"], [role="menuitem"], [role="option"]';
  for (const el of document.querySelectorAll(selector)) {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (!visible(cs, r) || el.closest('[aria-hidden="true"]')) continue;
    if (el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
    if (r.width * s < 2 || r.height * s < 2) continue;  // visually hidden (screen-reader only)
    targetEls.push(el);
    targets.push({
      tag: el.tagName.toLowerCase(),
      role: el.getAttribute('role'),
      inline: cs.display === 'inline' && el.parentElement !== null &&
        /^(P|LI|TD|DD|SPAN|LABEL|BLOCKQUOTE)$/.test(el.parentElement.tagName),
      in_text: el.tagName === 'A' && textBlockOf(el, cs) !== null,
      label: (el.innerText || el.getAttribute('aria-label') || el.getAttribute('title') || '')
        .replace(/\s+/g, ' ').trim().slice(0, 80),
      ...box(el, r),
    });
  }

  const texts = [];
  const chunks = [];
  const blockChars = new Map();  // characters of visible text per nearest block-level element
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
    let block = el;
    while (block.parentElement && /^inline|^contents$/.test(getComputedStyle(block).display)) {
      block = block.parentElement;
    }
    blockChars.set(block, (blockChars.get(block) || 0) + content.length);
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

  // ---- Snapshot version 2: icons, controls, states, layout boxes, landmarks, and labels ----
  const PUA = /[-]|[\uDB80-\uDBFF][\uDC00-\uDFFF]/;  // private use area (icon fonts)
  const ICON_FONT = /icon|symbol|awesome|glyph|fontello|ionicons|feather|remixicon|tabler|lucide|codicon|dashicons|octicon|icomoon|phosphor/i;
  const ICON_CLASS = /(^|[\s_-])(icon|icons|fa|fas|far|fal|fab|fad|bi|glyphicon|material-icons|material-symbols-\w+|mdi|ti|ri|ion|codicon|dashicons|octicon|las|lar|lab)([\s_-]|$)/i;
  const TOOLTIP_ATTRS = ['data-tooltip', 'data-tip', 'data-tooltip-content', 'data-tooltip-id',
    'data-tippy-content', 'data-original-title', 'data-bs-original-title', 'data-bs-title', 'data-title',
    'data-hint', 'data-balloon', 'data-microtip-position', 'mattooltip', 'uk-tooltip', 'data-uk-tooltip',
    'data-pr-tooltip', 'ptooltip'];
  const TOOLTIP_CLASS = /(^|\s)(tooltipped|has-tooltip|tooltip-trigger|js-tooltip|mat-mdc-tooltip-trigger|mat-tooltip-trigger|v-popper--has-tooltip|hint--[\w-]+)(\s|$)/i;
  const hash = (str) => {  // FNV-1a, identifies identical glyphs
    let h = 0x811c9dc5;
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    return (h >>> 0).toString(16).padStart(8, '0');
  };
  const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  const lbox = (r) => ({ x: r.left * s, y: r.top * s, width: r.width * s, height: r.height * s, in_viewport: inViewport(r) });
  const cls = (el) => el.getAttribute('class') || '';
  const clean = (t, n) => (t || '').replace(/[-]/g, '').replace(/\s+/g, ' ').trim().slice(0, n);
  const iconSize = (r) => r.width >= 6 && r.height >= 6 && r.width <= 64 && r.height <= 64;
  const visibleBorder = (cs) => ['Top', 'Right', 'Bottom', 'Left'].map((side) => {
    const w = parseFloat(cs['border' + side + 'Width']) || 0;
    const style = cs['border' + side + 'Style'];
    const c = parseColor(cs['border' + side + 'Color']);
    return w > 0 && style !== 'none' && style !== 'hidden' && c && c[3] > 0 ? { width: w, style, color: c } : null;
  });
  // Text hidden with clip, clip-path, or a 1 px box is read by screen readers but not seen.
  const clipped = (el, stop) => {
    for (let n = el; n && n !== stop; n = n.parentElement) {
      const cs = getComputedStyle(n);
      if (cs.clip && cs.clip !== 'auto' && /absolute|fixed/.test(cs.position)) return true;
      if (cs.clipPath && /inset\(\s*(50|100)%/.test(cs.clipPath)) return true;
      if (cs.overflow !== 'visible') {
        const r = n.getBoundingClientRect();
        if (r.width <= 1 || r.height <= 1) return true;
      }
    }
    return false;
  };

  // Icons: small inline SVGs and images, icon-font glyphs, and CSS mask or background icons
  const icons = [];
  const iconEls = [];
  const iconSet = new Set();
  const iconName = (el) => {
    const by = el.getAttribute('aria-labelledby');
    if (by) {
      const t = by.split(/\s+/).map((id) => (document.getElementById(id) || {}).textContent || '').join(' ');
      if (t.trim()) return clean(t, 80);
    }
    const title = el.tagName.toLowerCase() === 'svg' ? el.querySelector(':scope > title') : null;
    return clean(el.getAttribute('aria-label') || el.getAttribute('alt') || el.getAttribute('title') ||
      (title ? title.textContent : ''), 80);
  };
  const svgPaints = (svg) => {
    const found = new Map();
    for (const n of [...svg.querySelectorAll('path, circle, ellipse, rect, line, polyline, polygon, use, text')].slice(0, 80)) {
      const cs = getComputedStyle(n);
      if (cs.display === 'none' || cs.visibility === 'hidden') continue;
      for (const prop of ['fill', 'stroke']) {
        const v = cs[prop];
        if (!v || v === 'none' || v.startsWith('url(')) continue;
        if (prop === 'stroke' && !(parseFloat(cs.strokeWidth) > 0)) continue;
        const c = parseColor(v);
        if (c && c[3] > 0) found.set(c.join(','), c);
      }
    }
    return [...found.values()].slice(0, 4);
  };
  const addIcon = (el, kind, key, r, paints) => {
    iconSet.add(el);
    iconEls.push(el);
    icons.push({
      kind,
      key: key ? kind + ':' + hash(key) : null,
      paints: paints.filter(Boolean),
      background: background(kind === 'mask' ? (el.parentElement || el) : el).rgb,
      decorative: el.closest('[aria-hidden="true"]') !== null ||
        /^(presentation|none)$/.test(el.getAttribute('role') || '') ||
        (el.tagName === 'IMG' && el.getAttribute('alt') === ''),
      name: iconName(el),
      target: null,
      css_width: r.width,
      css_height: r.height,
      ...box(el, r),
    });
  };
  for (const svg of document.querySelectorAll('svg')) {
    if (svg.parentElement && svg.parentElement.closest('svg')) continue;
    const r = svg.getBoundingClientRect();
    if (!iconSize(r) || !visible(getComputedStyle(svg), r)) continue;
    let sig = (svg.getAttribute('viewBox') || '') + '|';
    for (const n of svg.querySelectorAll('use, path, circle, ellipse, rect, line, polyline, polygon')) {
      sig += n.tagName === 'use'
        ? 'use:' + (n.getAttribute('href') || n.getAttribute('xlink:href') || '') + ';'
        : n.tagName + ':' + ['d', 'cx', 'cy', 'r', 'rx', 'ry', 'x', 'y', 'width', 'height', 'x1', 'y1', 'x2', 'y2', 'points']
          .map((a) => n.getAttribute(a) || '').join(',') + ';';
      if (sig.length > 50000) break;
    }
    addIcon(svg, 'svg', sig.length > 1 ? sig : null, r, svgPaints(svg));
  }
  for (const img of document.querySelectorAll('img, input[type="image"]')) {
    const r = img.getBoundingClientRect();
    if (!iconSize(r) || !visible(getComputedStyle(img), r)) continue;
    addIcon(img, 'img', img.currentSrc || img.src || null, r, []);
  }
  for (const el of document.querySelectorAll('i, span, em, b, a, button, div, li, label')) {
    if (el.childElementCount > 0 || iconSet.has(el) || el.closest('svg')) continue;
    const r = el.getBoundingClientRect();
    if (!iconSize(r)) continue;
    const text = (el.textContent || '').trim();
    if (text.length > 40) continue;
    const cs = getComputedStyle(el);
    if (!visible(cs, r)) continue;
    const iconClass = ICON_CLASS.test(cls(el));
    let kind = null, key = null, paints = [];
    // Ligature icon fonts are the first family; text font stacks often end in symbol fonts
    if (text && (PUA.test(text) || (ICON_FONT.test(cs.fontFamily.split(',')[0]) && /^[a-z0-9_]+$/.test(text)))) {
      kind = 'font';
      key = cs.fontFamily.split(',')[0] + '|' + cs.fontWeight + '|' + text;
      paints = [parseColor(cs.color)];
    } else if (!text) {
      for (const pseudo of ['::before', '::after']) {
        const ps = getComputedStyle(el, pseudo);
        const content = ps.content || '';
        if (PUA.test(content) || (iconClass && /^["'].{1,2}["']$/u.test(content))) {
          kind = 'font';
          key = ps.fontFamily.split(',')[0] + '|' + ps.fontWeight + '|' + content;
          paints = [parseColor(ps.color)];
          break;
        }
      }
      const mask = cs.webkitMaskImage || cs.maskImage;
      if (!kind && mask && mask !== 'none') {
        kind = 'mask';
        key = mask + (cs.webkitMaskPosition || '');
        paints = [parseColor(cs.backgroundColor)];
      } else if (!kind && iconClass && cs.backgroundImage.startsWith('url(')) {
        kind = 'background';
        key = cs.backgroundImage + cs.backgroundPosition;
      }
    }
    if (kind) addIcon(el, kind, key, r, paints);
  }
  const visibleText = (el) => {
    let out = '';
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    while (tw.nextNode() && out.length < 200) {
      const node = tw.currentNode;
      if (!node.nodeValue.trim()) continue;
      const p = node.parentElement;
      if (!p || p.closest('svg')) continue;
      let inIcon = false;
      for (let a = p; a && a !== el.parentElement; a = a.parentElement) if (iconSet.has(a)) { inIcon = true; break; }
      if (inIcon) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      const r = range.getBoundingClientRect();
      if (r.width < 2 || r.height < 2 || getComputedStyle(p).visibility === 'hidden') continue;
      if (clipped(p, el.parentElement)) continue;
      out += ' ' + node.nodeValue;
    }
    return clean(out, 200);
  };
  // Accessible name, approximated after the W3C Accessible Name and Description Computation
  const accName = (el) => {
    const by = el.getAttribute('aria-labelledby');
    if (by) {
      const t = by.split(/\s+/).map((id) => (document.getElementById(id) || {}).textContent || '').join(' ');
      if (t.trim()) return clean(t, 80);
    }
    if ((el.getAttribute('aria-label') || '').trim()) return clean(el.getAttribute('aria-label'), 80);
    if (el.tagName === 'INPUT' || el.tagName === 'SELECT' || el.tagName === 'TEXTAREA') {
      if (el.labels && el.labels.length) return clean([...el.labels].map((l) => l.textContent).join(' '), 80);
      if (/^(button|submit|reset)$/.test(el.type)) return clean(el.value, 80);
      if (el.type === 'image') return clean(el.getAttribute('alt') || el.getAttribute('title'), 80);
      return clean(el.getAttribute('title') || el.getAttribute('placeholder'), 80);
    }
    const parts = [];
    const tw = document.createTreeWalker(el, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let n = tw.currentNode; n && parts.join(' ').length < 120; n = tw.nextNode()) {
      if (n.nodeType === 3) {
        const p = n.parentElement;
        if (p && !p.closest('[aria-hidden="true"]') && p.closest('svg') === null &&
            getComputedStyle(p).display !== 'none') parts.push(n.nodeValue);
      } else if (n !== el && !n.closest('[aria-hidden="true"]')) {
        if (n.tagName === 'IMG' || n.getAttribute('role') === 'img') parts.push(n.getAttribute('aria-label') || n.getAttribute('alt') || '');
        else if (n.tagName.toLowerCase() === 'svg') parts.push(iconName(n));
      }
    }
    const t = clean(parts.join(' '), 80);
    return t || clean(el.getAttribute('title'), 80);
  };
  const staticTooltip = (el) => {
    const desc = (el.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
    if (desc.some((id) => (document.getElementById(id) || { getAttribute: () => null }).getAttribute('role') === 'tooltip')) {
      return 'aria-tooltip';
    }
    const nodes = [el, ...[...el.querySelectorAll('*')].slice(0, 40)];
    if (el.parentElement) nodes.push(el.parentElement);
    for (const n of nodes) {
      if (n.tagName.toLowerCase() === 'title' && n.closest('svg') && n.textContent.trim()) return 'svg-title';
      if ((n.getAttribute('title') || '').trim()) return 'title';
      if (TOOLTIP_ATTRS.some((a) => n.hasAttribute(a))) return 'library';
      if (/tooltip/i.test(n.getAttribute('data-toggle') || n.getAttribute('data-bs-toggle') || '')) return 'library';
      if (TOOLTIP_CLASS.test(cls(n))) return 'library';
    }
    return null;
  };

  // Landmarks, list-like groups, and states of the interactive targets
  const LANDMARK_ROLES = /^(banner|navigation|main|contentinfo|complementary|search)$/;
  const landmarks = [];
  const landmarkIds = new Map();
  for (const el of document.querySelectorAll('header, nav, main, footer, aside, [role="banner"], [role="navigation"], [role="main"], [role="contentinfo"], [role="complementary"], [role="search"]')) {
    const tag = el.tagName.toLowerCase();
    let role = el.getAttribute('role');
    if (!role) {
      const sectioned = el.parentElement && el.parentElement.closest('article, aside, main, nav, section');
      role = { header: sectioned ? null : 'banner', footer: sectioned ? null : 'contentinfo', nav: 'navigation',
        main: 'main', aside: 'complementary' }[tag] || null;
    }
    if (!role || !LANDMARK_ROLES.test(role)) continue;
    const r = el.getBoundingClientRect();
    if (!visible(getComputedStyle(el), r)) continue;
    landmarkIds.set(el, landmarks.length);
    landmarks.push({ role, tag, label: clean(el.getAttribute('aria-label'), 60), ...lbox(r) });
  }
  const landmarkOf = (el) => {
    for (let n = el.parentElement; n; n = n.parentElement) if (landmarkIds.has(n)) return landmarkIds.get(n);
    return null;
  };
  const GROUP_SEL = 'ul, ol, menu, nav, table, [role="menu"], [role="menubar"], [role="tablist"], ' +
    '[role="listbox"], [role="toolbar"], [role="radiogroup"], [role="group"], [role="navigation"], [role="tree"], [role="grid"]';
  const groupIds = new Map();
  const groupOf = (el) => {
    const g = (el.parentElement && el.parentElement.closest(GROUP_SEL)) || el.parentElement;
    if (!g) return null;
    if (!groupIds.has(g)) groupIds.set(g, groupIds.size);
    return groupIds.get(g);
  };
  const STATE_CLASS = /(^|[\s_-])(active|selected|current|checked)([\s_-]|$)/i;
  const stateOf = (el) => {
    const current = el.getAttribute('aria-current');
    if (current && current !== 'false') return 'current';
    if (el.getAttribute('aria-selected') === 'true') return 'selected';
    if (el.getAttribute('aria-pressed') === 'true') return 'pressed';
    if (el.getAttribute('aria-checked') === 'true' && el.tagName !== 'INPUT') return 'checked';
    const item = el.parentElement && el.parentElement.tagName === 'LI' ? cls(el.parentElement) : '';
    return STATE_CLASS.test(cls(el) + ' ' + item) ? 'class' : null;
  };
  const targetIndex = new Map(targetEls.map((el, i) => [el, i]));
  targets.forEach((t) => { t.icon = null; });
  icons.forEach((icon, k) => {
    const owner = iconEls[k].closest(selector);
    if (owner && targetIndex.has(owner)) {
      icon.target = targetIndex.get(owner);
      if (targets[icon.target].icon === null) targets[icon.target].icon = k;
    }
  });
  targetEls.forEach((el, i) => {
    const t = targets[i];
    t.href = el.tagName === 'A' ? el.href : null;
    t.text = el.tagName === 'INPUT' && /^(button|submit|reset)$/.test(el.type) ? clean(el.value, 80) : visibleText(el).slice(0, 80);
    t.name = accName(el);
    if (t.icon === null && !t.text) {  // icon drawn with CSS on the control itself
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      const pseudo = ['::before', '::after'].map((p) => getComputedStyle(el, p)).find((ps) => PUA.test(ps.content || ''));
      const mask = cs.webkitMaskImage || cs.maskImage;
      let kind = null, key = null, paints = [];
      if (pseudo) { kind = 'font'; key = pseudo.fontFamily + '|' + pseudo.content; paints = [parseColor(pseudo.color)]; }
      else if (mask && mask !== 'none') { kind = 'mask'; key = mask; paints = [parseColor(cs.backgroundColor)]; }
      else if (cs.backgroundImage.startsWith('url(')) { kind = 'background'; key = cs.backgroundImage + cs.backgroundPosition; }
      if (kind && r.width <= 96 && r.height <= 96) {
        addIcon(el, kind, key, r, paints);
        t.icon = icons.length - 1;
        icons[t.icon].target = i;
      }
    }
    t.icon_only = t.icon !== null && !t.text;
    t.tooltip = t.icon !== null ? staticTooltip(el) : null;
    t.tooltip_probed = false;
    t.group = groupOf(el);
    t.state = stateOf(el);
    t.landmark = landmarkOf(el);
    if (t.icon_only && !t.tooltip) el.setAttribute('data-uim-probe', String(i));
  });

  // Buttons (including links styled as buttons) and single-line form fields
  const buttons = [];
  for (const el of document.querySelectorAll('button, input[type="button"], input[type="submit"], input[type="reset"], [role="button"], a[href]')) {
    if (el.parentElement && el.parentElement.closest('button, [role="button"]')) continue;
    if (el.tagName === 'BUTTON' && (el.getAttribute('role') || 'button') !== 'button') continue;  // tabs, menu items
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (!visible(cs, r) || el.closest('[aria-hidden="true"]') || r.width < 8 || r.height < 8) continue;
    const kind = el.tagName === 'A' && !el.getAttribute('role') ? 'link' : el.tagName === 'INPUT' ? 'input' : 'button';
    if (kind === 'link') {
      const bg = parseColor(cs.backgroundColor);
      const filled = bg && bg[3] > 0.5 && dist(bg, background(el.parentElement || el).rgb) > 10;
      const outlined = visibleBorder(cs).every(Boolean);
      const padded = (parseFloat(cs.paddingLeft) || 0) + (parseFloat(cs.paddingRight) || 0) >= 12;
      if (/^inline$/.test(cs.display) || !(filled || outlined) || !padded || r.height > 96 || r.width > 480) continue;
    }
    const radius = cs.borderTopLeftRadius.endsWith('%')
      ? parseFloat(cs.borderTopLeftRadius) / 100 * Math.min(r.width, r.height)
      : parseFloat(cs.borderTopLeftRadius) || 0;
    const t = targetIndex.has(el) ? targets[targetIndex.get(el)] : null;
    const text = el.tagName === 'INPUT' ? clean(el.value, 60) : (t ? t.text : visibleText(el)).slice(0, 60);
    buttons.push({
      kind, text, icon_only: !text, target: t ? targetIndex.get(el) : null,
      css_width: r.width, css_height: r.height,
      font_size: parseFloat(cs.fontSize), font_weight: parseInt(cs.fontWeight, 10) || 400,
      radius: Math.min(radius, r.height / 2),
      padding: ['Top', 'Right', 'Bottom', 'Left'].map((side) => parseFloat(cs['padding' + side]) || 0),
      background: parseColor(cs.backgroundColor), border: visibleBorder(cs).some(Boolean),
      text_transform: cs.textTransform, disabled: !!el.disabled || el.getAttribute('aria-disabled') === 'true',
      ...box(el, r),
    });
  }
  const fields = [];
  const FIELD_TYPES = /^(text|email|password|search|tel|url|number|date|datetime-local|month|week|time)$/;
  for (const el of document.querySelectorAll('input, select')) {
    if (el.tagName === 'INPUT' && !FIELD_TYPES.test(el.type)) continue;
    if (el.tagName === 'SELECT' && (el.multiple || el.size > 1)) continue;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (!visible(cs, r) || r.width < 8 || r.height < 8) continue;
    fields.push({ tag: el.tagName.toLowerCase(), type: el.type, css_width: r.width, css_height: r.height,
      font_size: parseFloat(cs.fontSize), ...box(el, r) });
  }

  // Links in running text and their styles relative to the surrounding text (WCAG 2.2 SC 1.4.1)
  const textLinks = [];
  for (const a of document.querySelectorAll('a[href]')) {
    if (textLinks.length >= 400) break;
    const cs = getComputedStyle(a);
    const r = a.getBoundingClientRect();
    if (cs.display !== 'inline' || !visible(cs, r) || clean(a.innerText, 10).length < 2) continue;
    const block = textBlockOf(a, cs);
    if (!block) continue;
    // Like axe-core link-in-text-block, compare with the nearest block ancestor.
    const bs = getComputedStyle(block);
    const decorated = (x) => x.textDecorationLine && x.textDecorationLine !== 'none';
    let line = decorated(cs);  // decorations of inline ancestors are drawn on the link too
    for (let p = a.parentElement; p && p !== block && !line; p = p.parentElement) line = decorated(getComputedStyle(p));
    const firstFont = (x) => x.fontFamily.split(/[,;]/)[0].trim().toLowerCase();
    const borders = visibleBorder(cs);
    const outlineColor = parseColor(cs.outlineColor);
    textLinks.push({
      color: parseColor(cs.color), parent_color: parseColor(bs.color),
      background: background(a).rgb, parent_background: background(block).rgb,
      decoration: line !== decorated(bs) || (line && decorated(bs) && (cs.textDecorationLine !== bs.textDecorationLine
        || cs.textDecorationStyle !== bs.textDecorationStyle)),
      border_bottom: !!borders[2], border_top: !!borders[0],
      box_shadow: cs.boxShadow !== 'none',
      background_image: cs.backgroundImage !== 'none',
      font_weight: (parseInt(cs.fontWeight, 10) || 400) - (parseInt(bs.fontWeight, 10) || 400),
      font_style: cs.fontStyle !== bs.fontStyle,
      font_family: firstFont(cs) !== firstFont(bs),
      font_size: Math.abs(parseFloat(cs.fontSize) - parseFloat(bs.fontSize)),
      text_transform: cs.textTransform !== bs.textTransform,
      outline: parseFloat(cs.outlineWidth) > 0 && cs.outlineStyle !== 'none' && !!outlineColor && outlineColor[3] > 0,
      text: clean(a.innerText, 60),
      ...box(a, r),
    });
  }

  // Targets in a selected, current, pressed, or checked state and peers of the same group
  const pseudoStyle = (el, p) => {
    const ps = getComputedStyle(el, p);
    if (!ps.content || ps.content === 'none' || ps.content === 'normal' || ps.display === 'none') return null;
    return { content: ps.content.slice(0, 40), width: parseFloat(ps.width) || 0, height: parseFloat(ps.height) || 0,
      background: parseColor(ps.backgroundColor), border: visibleBorder(ps), color: parseColor(ps.color),
      opacity: parseFloat(ps.opacity) };
  };
  const styleOf = (el) => {
    const cs = getComputedStyle(el);
    return {
      color: parseColor(cs.color), background: background(el).rgb, own_background: parseColor(cs.backgroundColor),
      border: visibleBorder(cs),
      outline: parseFloat(cs.outlineWidth) > 0 && cs.outlineStyle !== 'none'
        ? { width: parseFloat(cs.outlineWidth), color: parseColor(cs.outlineColor) } : null,
      decoration: cs.textDecorationLine, decoration_color: parseColor(cs.textDecorationColor),
      font_weight: parseInt(cs.fontWeight, 10) || 400, font_style: cs.fontStyle, font_size: parseFloat(cs.fontSize),
      text_transform: cs.textTransform, box_shadow: cs.boxShadow, background_image: cs.backgroundImage !== 'none',
      opacity: parseFloat(cs.opacity), transform: cs.transform,
      before: pseudoStyle(el, '::before'), after: pseudoStyle(el, '::after'),
      icons: el.querySelectorAll('svg, img, i').length,
    };
  };
  const itemOf = (el) => (el.parentElement && el.parentElement.tagName === 'LI' ? el.parentElement : null);
  const states = [];
  const members = new Map();
  targets.forEach((t, i) => {
    if (t.group === null) return;
    if (!members.has(t.group)) members.set(t.group, []);
    members.get(t.group).push(i);
  });
  for (const ids of members.values()) {
    if (states.length >= 100) break;
    for (const i of ids) {
      if (!targets[i].state) continue;
      const el = targetEls[i];
      const peers = ids.filter((j) => !targets[j].state && targetEls[j].tagName === el.tagName &&
        targets[j].role === targets[i].role).slice(0, 3);
      if (!peers.length) continue;
      const entry = (j) => {
        const item = itemOf(targetEls[j]);
        return { target: j, style: styleOf(targetEls[j]), item: item ? styleOf(item) : null };
      };
      states.push({ ...entry(i), state: targets[i].state, peers: peers.map(entry) });
    }
  }

  // Layout boxes: text blocks, media, controls, and decorated containers
  const boxes = [];
  for (const el of (document.body || document.documentElement).getElementsByTagName('*')) {
    if (boxes.length >= 3000) break;
    if (el.ownerSVGElement || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|BR|WBR|OPTION)$/.test(el.tagName)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) continue;
    const cs = getComputedStyle(el);
    if (!visible(cs, r) || /^inline$|^contents$/.test(cs.display)) continue;
    const tag = el.tagName.toLowerCase();
    let kind = null;
    if (/^(img|svg|video|canvas|iframe|picture|object|embed)$/.test(tag)) kind = 'media';
    else if (/^(button|input|select|textarea)$/.test(tag)) kind = 'control';
    else if (blockChars.has(el)) kind = 'text';
    else if (r.width >= 32 && r.height >= 24) {
      const bg = parseColor(cs.backgroundColor);
      if ((bg && bg[3] > 0.1 && el.parentElement && dist(bg, background(el.parentElement).rgb) > 6) ||
          visibleBorder(cs).filter(Boolean).length >= 2 || cs.boxShadow !== 'none' || cs.backgroundImage !== 'none') {
        kind = 'container';
      }
    }
    if (kind) boxes.push({ kind, tag, chars: blockChars.get(el) || 0, ...lbox(r) });
  }

  // Short labels for terminology checks
  const labels = [];
  for (const el of document.querySelectorAll('h1, h2, h3, h4, h5, h6, th, label, legend, dt, caption, figcaption, summary, [role="heading"], [role="columnheader"]')) {
    if (labels.length >= 600) break;
    const r = el.getBoundingClientRect();
    if (!visible(getComputedStyle(el), r)) continue;
    const text = visibleText(el);
    if (!text || text.length > 100) continue;
    labels.push({ tag: el.tagName.toLowerCase(), text, group: groupOf(el), landmark: landmarkOf(el), ...lbox(r) });
  }
  const abbreviations = [...document.querySelectorAll('abbr[title], acronym[title]')].slice(0, 200)
    .map((el) => ({ text: clean(el.textContent, 40), title: clean(el.getAttribute('title'), 120) }));

  // ---- Optional: inputs of the domain standards checks (uim.standards), section version 1 ----
  // Elements are listed parents first, with their attributes, so that CSS selectors can be
  // matched after the capture.
  const standardsSnapshot = () => {
    const elements = [];
    const index = new Map();
    const ref = (el) => {
      if (!el || el.nodeType !== 1) return -1;
      if (index.has(el)) return index.get(el);
      const parent = ref(el.parentElement);
      const attrs = {};
      for (const a of [...el.attributes].slice(0, 30)) {
        if (a.name !== 'style') attrs[a.name] = a.value.slice(0, a.name === 'class' ? 2000 : 300);
      }
      let nth = 1;
      for (let sib = el.previousElementSibling; sib; sib = sib.previousElementSibling) {
        if (sib.tagName === el.tagName) nth++;
      }
      index.set(el, elements.length);
      elements.push({ tag: el.tagName.toLowerCase(), attrs, parent, nth });
      return elements.length - 1;
    };
    // Cap height and average character width from the metrics of the computed font. Fonts are
    // measured at 100px and scaled, because Chromium rounds bounding box metrics to whole pixels.
    const mctx = new OffscreenCanvas(1, 1).getContext('2d');
    const setFont = (cs) => {
      mctx.font = '1px serif';
      mctx.font = `${cs.fontStyle} ${cs.fontWeight} 100px ${cs.fontFamily}`;
      return !mctx.font.startsWith('1px');
    };
    const capCache = new Map();
    const capHeight = (cs) => {
      const key = `${cs.fontStyle}|${cs.fontWeight}|${cs.fontFamily}`;
      if (!capCache.has(key)) {
        capCache.set(key, setFont(cs) ? mctx.measureText('H').actualBoundingBoxAscent / 100 || null : null);
      }
      const ratio = capCache.get(key);
      return ratio === null ? null : ratio * parseFloat(cs.fontSize);
    };
    const charWidth = (cs, text) => {
      const sample = text.slice(0, 400);
      if (!sample.length || !setFont(cs)) return null;
      return (mctx.measureText(sample).width / sample.length / 100) * parseFloat(cs.fontSize);
    };
    // Text that moves on its own: a marquee, or an endlessly repeating animation of position
    const MOVING = /^(transform|translate|left|right|top|bottom|inset|margin|marginLeft|marginRight|marginTop|marginBottom|textIndent|offsetDistance)$/;
    const movingCache = new Map();
    const movingOf = (node) => {
      if (movingCache.has(node)) return movingCache.get(node);
      let how = null;
      if (node.tagName === 'MARQUEE') how = 'marquee';
      else if (node.getAnimations) {
        for (const anim of node.getAnimations()) {
          const effect = anim.effect;
          if (!effect || effect.getTiming().iterations !== Infinity) continue;
          if (effect.getKeyframes().some((k) => Object.keys(k).some((p) => MOVING.test(p)))) {
            how = anim.animationName || 'animation';
            break;
          }
        }
      }
      movingCache.set(node, how);
      return how;
    };
    const moving = (el) => {
      for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
        const how = movingOf(n);
        if (how) return how;
      }
      return null;
    };

    const runs = [];
    let runChars = 0;
    const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
    while (walker.nextNode() && runs.length < 5000 && runChars < opts.maxText) {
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
      const cap = capHeight(cs);
      runs.push({
        el: ref(el),
        text: content.slice(0, 500),
        font_size: parseFloat(cs.fontSize) * s,
        cap_height: cap === null ? null : cap * s,
        font_style: cs.fontStyle,
        text_transform: cs.textTransform,
        color: parseColor(cs.color),
        background: bg.rgb,
        background_image: bg.image,
        moving: moving(el),
        ...lbox(r),
      });
      runChars += content.length;
    }

    // Prose blocks: lines are clusters of line-box tops; width is the content width
    const blocks = [];
    const proseSel = 'p, li, blockquote, dd, figcaption';
    for (const el of document.querySelectorAll(proseSel)) {
      if (blocks.length >= 1000) break;
      if (el.parentElement && el.parentElement.closest(proseSel)) continue;
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      if (!visible(cs, r)) continue;
      const text = (el.innerText || '').replace(/\s+/g, ' ').trim();
      if (!text) continue;
      const tops = [];
      const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      while (tw.nextNode()) {
        const rg = document.createRange();
        rg.selectNodeContents(tw.currentNode);
        for (const cr of rg.getClientRects()) if (cr.width > 0 && cr.height > 0) tops.push(cr.top);
      }
      tops.sort((a, b) => a - b);
      const gap = parseFloat(cs.fontSize) * 0.6;
      let lines = 0;
      tops.forEach((t, i) => { if (i === 0 || t - tops[i - 1] > gap) lines++; });
      const cw = charWidth(cs, text);
      blocks.push({
        el: ref(el),
        text: text.slice(0, 200),
        chars: text.length,
        lines,
        width: (el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)) * s,
        char_width: cw === null ? null : cw * s,
        ...lbox(r),
      });
    }

    // Media and elements with role img; the name approximates the accessible name
    const nameOf = (el) => {
      const ids = (el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean);
      const labelled = ids.map((id) => (document.getElementById(id) || {}).textContent || '').join(' ').trim();
      const alt = el.tagName === 'IMG' ? el.getAttribute('alt') : null;
      const svgTitle = el.tagName.toLowerCase() === 'svg' ? (el.querySelector(':scope > title') || {}).textContent : null;
      return clean(labelled || (el.getAttribute('aria-label') || '').trim() || alt || svgTitle || el.getAttribute('title') || '', 200);
    };
    const media = [];
    for (const el of document.querySelectorAll('img, video, canvas, iframe, embed, object, svg, [role="img"]')) {
      if (media.length >= 1000) break;
      if (el.ownerSVGElement) continue;
      const r = el.getBoundingClientRect();
      if (!visible(getComputedStyle(el), r)) continue;
      media.push({
        el: ref(el),
        tag: el.tagName.toLowerCase(),
        role: el.getAttribute('role'),
        alt: el.hasAttribute('alt') ? el.getAttribute('alt') : null,
        name: nameOf(el),
        hidden: el.closest('[aria-hidden="true"]') !== null,
        ...lbox(r),
      });
    }

    const inputs = [];
    for (const el of document.querySelectorAll('input, textarea, [contenteditable]')) {
      if (inputs.length >= 500) break;
      let type = el.tagName === 'INPUT' ? (el.getAttribute('type') || 'text').toLowerCase()
        : el.tagName === 'TEXTAREA' ? 'textarea' : 'contenteditable';
      if (type === 'contenteditable' && !el.isContentEditable) continue;
      const r = el.getBoundingClientRect();
      if (!visible(getComputedStyle(el), r)) continue;
      inputs.push({
        el: ref(el),
        type,
        disabled: !!el.disabled || el.getAttribute('aria-disabled') === 'true' || !!el.readOnly,
        ...lbox(r),
      });
    }
    ref(document.documentElement);
    return { version: 1, elements, runs, blocks, media, inputs };
  };

  const meta = document.querySelector('meta[name="viewport"]');
  const root = document.documentElement;
  const snapshot = {
    snapshot_version: 2,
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
    icons,
    buttons,
    fields,
    text_links: textLinks,
    states,
    boxes,
    landmarks,
    labels,
    abbreviations,
  };
  if (opts.standards) {
    try {
      snapshot.standards = standardsSnapshot();
    } catch (err) {
      snapshot.standards = { version: 1, error: String(err).slice(0, 300) };
    }
  }
  return snapshot;
}
"""

# Hover probes find tooltips that scripts render only on hover or focus. START records
# the state before the hover; CHECK runs after it and names how a tooltip appeared.
PROBE_START_JS = r"""
(index) => {
  const el = document.querySelector(`[data-uim-probe="${index}"]`);
  if (!el) return false;
  const shown = (n) => {
    if (!n || !n.isConnected) return false;
    const r = n.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    return n.checkVisibility ? n.checkVisibility({ checkOpacity: true, opacityProperty: true,
      checkVisibilityCSS: true, visibilityProperty: true }) : true;
  };
  const pseudoShown = (n, p) => {
    const cs = getComputedStyle(n, p);
    const c = (cs.content || '').replace(/^["']|["']$/g, '').trim();
    return cs.content !== 'none' && cs.content !== 'normal' && c.length >= 2 && cs.display !== 'none' &&
      cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.1;
  };
  const watch = [el, ...[...el.querySelectorAll('*')].slice(0, 30)];
  if (el.parentElement) watch.push(el.parentElement, ...[...el.parentElement.children].slice(0, 30));
  const described = (el.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
  const state = {
    el, shown, pseudoShown,
    tooltips: new Set([...document.querySelectorAll('[role="tooltip"]')].filter(shown)),
    described: new Set(described.filter((id) => shown(document.getElementById(id)))),
    watch: watch.map((n) => [n, shown(n), pseudoShown(n, '::before'), pseudoShown(n, '::after')]),
    changed: new Set(),
  };
  state.observer = new MutationObserver((records) => {
    for (const rec of records) {
      if (rec.type === 'childList') rec.addedNodes.forEach((n) => { if (n.nodeType === 1) state.changed.add(n); });
      else if (rec.target.nodeType === 1) state.changed.add(rec.target);
    }
  });
  state.observer.observe(document.body, { childList: true, subtree: true, attributes: true,
    attributeFilter: ['class', 'style', 'hidden', 'aria-hidden', 'data-state', 'open'] });
  window.__uimProbe = state;
  return true;
}
"""

PROBE_CHECK_JS = r"""
() => {
  const st = window.__uimProbe;
  if (!st) return null;
  const { el, shown, pseudoShown } = st;
  const er = el.getBoundingClientRect();
  const near = (n) => {
    const r = n.getBoundingClientRect();
    const dx = Math.max(er.left - r.right, r.left - er.right, 0);
    const dy = Math.max(er.top - r.bottom, r.top - er.bottom, 0);
    return Math.hypot(dx, dy) <= 160;
  };
  const texty = (n) => { const t = (n.innerText || n.textContent || '').trim(); return t.length >= 1 && t.length <= 200; };
  const small = (n) => { const r = n.getBoundingClientRect(); return r.width <= 600 && r.height <= 300; };
  for (const n of document.querySelectorAll('[role="tooltip"]')) {
    if (!st.tooltips.has(n) && shown(n) && texty(n)) return 'role';
  }
  for (const id of (el.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean)) {
    const d = document.getElementById(id);
    if (!st.described.has(id) && shown(d) && texty(d)) return 'describedby';
  }
  for (const n of st.changed) {
    if (!n.isConnected || n.contains(el)) continue;
    for (const c of [n, ...[...n.querySelectorAll('*')].slice(0, 20)]) {
      if (shown(c) && texty(c) && small(c) && near(c) && !c.contains(el)) return 'dom';
    }
  }
  for (const [n, wasShown, before, after] of st.watch) {
    if (n !== el && !wasShown && shown(n) && texty(n) && small(n)) return 'css';
    if (!before && pseudoShown(n, '::before')) return 'css';
    if (!after && pseudoShown(n, '::after')) return 'css';
  }
  return null;
}
"""

PROBE_STOP_JS = """
() => {
  const st = window.__uimProbe;
  if (st) st.observer.disconnect();
  window.__uimProbe = null;
}
"""

TOOLTIP_PROBES: int = 10  # icon-only controls hovered per page
TOOLTIP_PROBE_BUDGET_S: float = 12.0  # total time for all probes of one page


@dataclass
class Capture:
    """
    Result of capturing one web page.

    ``image`` has the viewport size of ``gui_type``. If the browser returned a
    screenshot of another size, ``image_correction`` holds that size as
    ``browser_width`` and ``browser_height``, and the DOM snapshot holds the
    same record (see :func:`_fit_to_viewport`). Otherwise it is None.
    """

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
    image_correction: dict[str, int] | None = None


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


def _fit_to_viewport(
    png: bytes, width: int, height: int, tolerance: float = 1
) -> tuple[str, dict[str, int] | None]:
    """
    Fit a screenshot of the first viewport to exactly ``width`` x ``height`` pixels.

    Playwright divides the viewport size by the page scale and rounds the
    result down to whole CSS pixels. Chromium then renders this area at the
    page scale. If a mobile page is zoomed (page scale other than 1), the
    screenshot can therefore lack up to one scaled CSS pixel at the right
    and bottom edges. A page of 402 CSS pixels width, for example, has the
    page scale 390 / 402 and gives 390 x 843 instead of 390 x 844 pixels.
    Missing rows and columns repeat the last row or column, and extra rows
    and columns are cropped.

    Returns the PNG image encoded in Base64. The second value is None if the
    screenshot already had the viewport size. Otherwise it records the size
    that the browser returned as ``browser_width`` and ``browser_height``.

    Raises:
        CaptureError: a dimension differs by more than ``tolerance`` pixels
    """
    with Image.open(io.BytesIO(png)) as img:
        if img.size == (width, height):
            return base64.b64encode(png).decode("ascii"), None
        browser_width, browser_height = img.size
        if max(abs(browser_width - width), abs(browser_height - height)) > tolerance:
            raise CaptureError(
                f"The screenshot has {browser_width} x {browser_height} pixels "
                f"instead of the viewport size {width} x {height} pixels"
            )
        pixels = np.asarray(img if img.mode in ("RGB", "RGBA") else img.convert("RGBA"))
    pixels = pixels[:height, :width]
    padding = ((0, height - pixels.shape[0]), (0, width - pixels.shape[1]), (0, 0))
    fitted = Image.fromarray(np.pad(pixels, padding, mode="edge"))
    correction = {"browser_width": browser_width, "browser_height": browser_height}
    return image_utils.to_png_image_base64(fitted), correction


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
    tooltip_probes: int = TOOLTIP_PROBES,
    block_resources: Collection[str] = (),
    collect_standards: bool = False,
) -> Capture:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    context = browser.new_context(**_context_options(browser, gui_type))
    try:
        if not allow_private or block_resources:

            def guard(route: Any) -> None:
                request = route.request
                host = urllib.parse.urlparse(request.url).hostname or ""
                private = (
                    not allow_private
                    and request.url.startswith(("http:", "https:"))
                    and not _host_is_public(host)
                )
                if private or request.resource_type in block_resources:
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
        width, height = VIEWPORTS[gui_type]
        shot = page.screenshot(type="png", animations="disabled", caret="hide")
        # A zoomed page can lack up to one scaled CSS pixel per edge (see _fit_to_viewport).
        tolerance = page.evaluate("Math.max(1, Math.ceil(window.visualViewport?.scale)) || 1")
        image, correction = _fit_to_viewport(shot, width, height, tolerance)
        full = (
            page.screenshot(type="png", full_page=True, animations="disabled", caret="hide")
            if full_page
            else None
        )
        dom = (
            page.evaluate(
                DOM_SNAPSHOT_JS,
                {
                    "maxText": max_text,
                    "width": width,
                    "height": height,
                    "standards": collect_standards,
                },
            )
            if collect_dom
            else None
        )
        if dom is not None:
            _probe_tooltips(page, dom, tooltip_probes)
            if correction is not None:
                dom["image_correction"] = correction
        return Capture(
            url=url,
            final_url=page.url,
            gui_type=gui_type,
            image=image,
            dom=dom,
            captured_at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            user_agent=page.evaluate("navigator.userAgent"),
            status=None if response is None else response.status,
            title=page.title(),
            full_page_image=None if full is None else base64.b64encode(full).decode("ascii"),
            image_correction=correction,
        )
    finally:
        context.close()


def _probe_tooltips(page: Any, dom: dict[str, Any], limit: int) -> None:
    """
    Hover icon-only controls that have no static tooltip and record tooltips that appear.

    Sets ``tooltip`` to ``"hover-<how>"`` and ``tooltip_probed`` to True on the
    probed targets of the snapshot. Controls in the first viewport go first.
    The page is hovered after the screenshot and the snapshot, so the probes
    change neither.
    """
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    targets = dom.get("targets", [])
    candidates = [i for i, t in enumerate(targets) if t.get("icon_only") and not t.get("tooltip")]
    candidates.sort(
        key=lambda i: (not targets[i].get("in_viewport"), bool(targets[i].get("obscured")), i)
    )
    deadline = time.monotonic() + TOOLTIP_PROBE_BUDGET_S
    probed = 0
    for i in candidates[: max(limit, 0)]:
        if time.monotonic() > deadline:
            break
        try:
            if not page.evaluate(PROBE_START_JS, i):
                continue
            page.locator(f'[data-uim-probe="{i}"]').first.hover(timeout=1_500)
        except PlaywrightError:  # covered, detached, or not hoverable
            page.evaluate(PROBE_STOP_JS)
            continue
        try:
            how = page.wait_for_function(PROBE_CHECK_JS, timeout=700, polling=100).json_value()
            targets[i]["tooltip"] = f"hover-{how}"
        except PlaywrightTimeoutError:
            pass  # no tooltip appeared
        targets[i]["tooltip_probed"] = True
        probed += 1
        page.evaluate(PROBE_STOP_JS)
        page.mouse.move(0, 0)
    dom["tooltip_probes"] = {"limit": limit, "candidates": len(candidates), "probed": probed}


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
    tooltip_probes: int = TOOLTIP_PROBES,
    block_resources: Collection[str] = (),
    collect_standards: bool = False,
) -> Iterator[Capture | CaptureError]:
    """
    Capture several pages with one browser instance.

    ``tooltip_probes`` is the number of icon-only controls without a static
    tooltip that are hovered per page to detect tooltips rendered by scripts
    (0 disables hovering).

    ``block_resources`` lists Playwright resource types whose requests are
    aborted, for example ``("image", "media")`` to capture pages without
    photographs and videos.

    ``collect_standards`` adds the section ``standards`` to the DOM snapshot: the
    text runs, prose blocks, media, and text fields that the domain standards
    checks read (see :mod:`uim.standards`). It implies ``collect_dom``.

    Yields a :class:`Capture` per URL, or the :class:`CaptureError` raised for it.
    """
    try:
        from playwright.sync_api import Error as PlaywrightError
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
                        collect_dom or collect_standards,
                        timeout_ms,
                        settle_ms,
                        allow_private,
                        max_text,
                        tooltip_probes,
                        block_resources,
                        collect_standards,
                    )
                except (CaptureError, ValidationError) as err:
                    yield CaptureError(str(err))
                except PlaywrightError as err:  # a page script broke the snapshot, or a crash
                    yield CaptureError(f"Could not capture {url}: {err.message.splitlines()[0]}")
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


def _fetch_robots(url: str, timeout: float) -> tuple[int | None, str]:
    """Status code and body of ``url`` (redirects followed); the code is None on network errors."""
    request = urllib.request.Request(url, headers={"User-Agent": "uim-capture"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read(512 * 1024).decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, ""
    except (OSError, ValueError):  # URLError, timeouts, connection resets
        return None, ""


def robots_status(url: str, user_agent: str = "*", timeout: float = 15) -> str:
    """
    Check the robots.txt of the host of ``url`` as in RFC 9309.

    Fetches ``<scheme>://<host>/robots.txt`` and returns:

    - ``"allowed"``: the file is missing (4xx response) or permits ``user_agent``
    - ``"disallowed"``: the file forbids ``user_agent`` to fetch ``url``
    - ``"unreachable"``: a 5xx response, a network error, or a timeout.
      RFC 9309 section 2.3.1.4 requires crawlers to assume a complete
      disallow in this case, so callers should skip the URL.

    Protego matches the rules as RFC 9309 specifies: the longest matching
    path wins, and paths may contain ``*`` and ``$``.
    """
    try:
        from protego import Protego
    except ImportError as err:
        from uim.registry import missing_dependency

        raise missing_dependency(err, "robots.txt checks") from err
    parts = urllib.parse.urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    status, body = _fetch_robots(robots_url, timeout)
    if status is None or status >= 500:
        return "unreachable"
    if 400 <= status < 500:
        return "allowed"
    return "allowed" if Protego.parse(body).can_fetch(url, user_agent) else "disallowed"


def url_slug(url: str) -> str:
    """File-name stem for a URL: host without www, path, and query, e.g. gov.uk_browse_benefits."""
    text = re.sub(r"^https?://(www\.)?", "", url).strip("/")
    return re.sub(r"[^A-Za-z0-9.-]+", "_", text) or "page"
