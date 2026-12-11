"""
Building blocks shared by the rules: text patterns, visual angle, and color classes.
"""

import colorsys
import math
import re
from collections.abc import Callable
from typing import Any

import numpy as np
from pydantic import Field

from uim.common.wcag import contrast_ratio, relative_luminance
from uim.standards.document import Document, TextRun
from uim.standards.model import Check, NotApplicable, ScopedParams, Viewing, Violation

MM_PER_INCH = 25.4
# Cap height as a share of the font size, used when the capture could not measure it.
# Arial, Helvetica, and Roboto have cap heights of 0.70 to 0.72 em.
CAP_HEIGHT_RATIO = 0.7
_ALNUM = re.compile(r"[^\W_]")


# -- Text patterns -----------------------------------------------------------


def alternation(tokens: list[str]) -> str:
    """Regex alternation of literal tokens, longest first."""
    return "|".join(re.escape(t) for t in sorted(set(tokens), key=len, reverse=True))


def text_check(
    pattern: Callable[[Any], re.Pattern[str]],
    detail: Callable[[re.Match[str]], str],
    rendered: bool = False,
    per_run: bool = False,
) -> Check:
    """
    Rule check that reports every match of a regex in the text runs in scope.

    ``rendered`` matches the text after CSS ``text-transform``. ``per_run``
    reports one violation per text run instead of one per match.
    """

    def check(doc: Document, params: ScopedParams, viewing: Viewing) -> tuple[list[Violation], int]:
        doc.require_section()
        rx = pattern(params)
        runs = doc.scoped(doc.runs, params)
        found = []
        for run in runs:
            text = run.rendered if rendered else run.text
            matches = list(rx.finditer(text))
            if per_run and matches:
                chars = " ".join(dict.fromkeys(m.group(0) for m in matches))
                found.append(
                    doc.violation(run, f"{detail(matches[0])}: {chars}", matches[0].span())
                )
                continue
            found.extend(doc.violation(run, detail(m), m.span()) for m in matches)
        return found, len(runs)

    return check


# -- Visual angle ------------------------------------------------------------


def visual_angle_arcmin(size_px: float, distance_mm: float, ppi: float) -> float:
    """Visual angle in minutes of arc of a size in pixels: 2 atan(h / 2d)."""
    size_mm = size_px * MM_PER_INCH / ppi
    return math.degrees(2 * math.atan(size_mm / (2 * distance_mm))) * 60


def size_px_for(arcmin: float, distance_mm: float, ppi: float) -> float:
    """Size in pixels that subtends ``arcmin`` minutes of arc."""
    return 2 * distance_mm * math.tan(math.radians(arcmin / 60) / 2) * ppi / MM_PER_INCH


class SizeParams(ScopedParams):
    min_arcmin: float = Field(16.0, gt=0, description="Minimum cap height in minutes of arc.")
    distance_mm: float | None = Field(
        None, gt=0, description="Viewing distance in mm (default: the global viewing conditions)."
    )
    pixel_density_ppi: float | None = Field(
        None,
        gt=0,
        description="Screenshot pixels per inch on the display (default: the global viewing "
        "conditions).",
    )


def cap_height(run: TextRun) -> float:
    return run.cap_height if run.cap_height else run.font_size * CAP_HEIGHT_RATIO


def character_height_check(
    doc: Document, params: SizeParams, viewing: Viewing
) -> tuple[list[Violation], int]:
    doc.require_section()
    distance = params.distance_mm or viewing.distance_mm
    ppi = params.pixel_density_ppi or viewing.pixel_density_ppi
    runs = [r for r in doc.scoped(doc.runs, params) if _ALNUM.search(r.text)]
    found = []
    for run in runs:
        height = cap_height(run)
        angle = visual_angle_arcmin(height, distance, ppi)
        if angle < params.min_arcmin:
            found.append(
                doc.violation(
                    run,
                    f"cap height {height:.1f} px subtends {angle:.1f} arcmin at {distance:g} mm and "
                    f"{ppi:g} ppi; minimum {params.min_arcmin:g} arcmin "
                    f"({size_px_for(params.min_arcmin, distance, ppi):.1f} px)",
                )
            )
    return found, len(runs)


# -- Colors ------------------------------------------------------------------

DEFAULT_HUES: dict[str, tuple[float, float]] = {
    "red": (345.0, 15.0),
    "amber": (15.0, 45.0),
    "yellow": (45.0, 70.0),
    "green": (70.0, 170.0),
    "cyan": (170.0, 200.0),
    "blue": (200.0, 260.0),
    "magenta": (260.0, 345.0),
}


class ColorParams(ScopedParams):
    hues: dict[str, tuple[float, float]] = Field(
        default_factory=lambda: dict(DEFAULT_HUES),
        description="Hue ranges in degrees [start, end) of the color names; ranges may wrap at 360.",
    )
    min_saturation: float = Field(
        0.4, ge=0, le=1, description="HSV saturation below which a color has no hue name."
    )
    min_value: float = Field(
        0.35, ge=0, le=1, description="HSV value below which a color has no hue name."
    )


def text_rgb(run: TextRun) -> np.ndarray | None:
    """Text color of a run composited over its background."""
    if run.color is None:
        return None
    color = np.asarray(run.color, dtype=float)
    alpha = float(color[3]) if color.size > 3 else 1.0
    return color[:3] * alpha + np.asarray(run.background[:3], dtype=float) * (1 - alpha)


def color_name(rgb: np.ndarray | tuple[float, ...] | None, params: ColorParams) -> str | None:
    """Hue name of an sRGB color (channels 0 to 255), or None for grays and dark colors."""
    if rgb is None:
        return None
    r, g, b = (float(c) / 255 for c in rgb[:3])
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < params.min_saturation or v < params.min_value:
        return None
    deg = h * 360
    for name, (lo, hi) in params.hues.items():
        if (lo <= deg < hi) if lo <= hi else (deg >= lo or deg < hi):
            return name
    return None


def run_colors(run: TextRun, params: ColorParams) -> set[str]:
    """Hue names of the text color and of the background color of a run."""
    names = {color_name(text_rgb(run), params), color_name(run.background, params)}
    return {n for n in names if n is not None}


def luminance(rgb: np.ndarray | tuple[float, ...]) -> float:
    return float(relative_luminance(np.asarray(rgb[:3], dtype=float)))


def contrast(run: TextRun) -> float | None:
    fg = text_rgb(run)
    if fg is None:
        return None
    return float(contrast_ratio(fg, np.asarray(run.background[:3], dtype=float)))


def alert_color_check(required: dict[str, set[str]], forbidden: dict[str, set[str]]) -> Check:
    """
    Rule check of alert colors. Each key names a parameter with a CSS selector of
    alert indications. Text inside an alert must show one of its ``required``
    colors and none of its ``forbidden`` colors, as text or background color.
    """

    def check(doc: Document, params: ColorParams, viewing: Viewing) -> tuple[list[Violation], int]:
        doc.require_section()
        levels = [k for k in (*required, *forbidden) if getattr(params, k, None)]
        if not levels:
            names = ", ".join(f"'{k}'" for k in (*required, *forbidden))
            raise NotApplicable(f"set at least one alert selector parameter: {names}")
        runs = doc.scoped(doc.runs, params)
        found, checked = [], 0
        for level in dict.fromkeys(levels):
            inside = doc.within(getattr(params, level))
            for run in runs:
                if not (0 <= run.element < len(inside) and inside[run.element]):
                    continue
                checked += 1
                names = run_colors(run, params)
                shown = ", ".join(sorted(names)) or "no hue"
                if level in required and not names & required[level]:
                    wanted = " or ".join(sorted(required[level]))
                    found.append(doc.violation(run, f"{level} indication in {shown}, not {wanted}"))
                elif names & forbidden.get(level, set()):
                    bad = ", ".join(sorted(names & forbidden[level]))
                    found.append(doc.violation(run, f"{level} indication in {bad}"))
        return found, checked

    return check


class CaseParams(ScopedParams):
    min_words: int = Field(3, ge=1, description="Minimum number of words of a text run to check.")


def mixed_case_check(
    doc: Document, params: CaseParams, viewing: Viewing
) -> tuple[list[Violation], int]:
    """Text runs of at least ``min_words`` words that are displayed in uppercase only."""
    doc.require_section()
    runs = doc.scoped(doc.runs, params)
    found = []
    for run in runs:
        text = run.rendered
        words = re.findall(r"[^\W\d_]{2,}", text)
        if len(words) >= params.min_words and not any(c.islower() for c in text):
            found.append(doc.violation(run, f"{len(words)} words in uppercase only"))
    return found, len(runs)
