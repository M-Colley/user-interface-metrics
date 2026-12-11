"""
Digitize the mean color preference ratings of Fig. 1C of Palmer and Schloss (2010).

m10 (Color preference) scores the 32 chromatic colors of the Berkeley Color
Project with the mean ratings of Fig. 1C of

    Palmer, S.E. and Schloss, K.B. (2010). An ecological valence theory of
    human color preference. PNAS, 107(19), 8877-8882.
    https://doi.org/10.1073/pnas.0906172107

The paper publishes these ratings only as a figure. This script reads the
figure (a raster image of 802 x 786 pixels on page 2 of the article PDF, for
example pnas.200906172.pdf from https://pmc.ncbi.nlm.nih.gov/articles/PMC2889342/)
and prints the rating of every color:

    uv run --with pypdf python scripts/digitize_m10_ratings.py pnas.200906172.pdf
    uv run --with pypdf python scripts/digitize_m10_ratings.py pnas.200906172.pdf --check

--check compares the result with src/uim/metrics/m10/palmer_schloss_2010.csv.

Method:
1. The y axis is calibrated by a linear fit of its six ticks (75 to -50).
2. The color of each marker is the mean color of its swatch in Fig. 1A.
3. In each hue column, pixels are assigned to the closest of the four marker
   colors. The vertical center of the bounding box of a marker is its
   position ("glyph") if at least 90 % of an unoccluded glyph is visible and
   the glyph is symmetric (circle, diamond, square).
4. Otherwise, the position comes from the series lines, which connect the
   marker centers of adjacent hues. Line pixels between the columns are
   assigned to the closest series of matching gray level (dark: black, light:
   light gray, saturated and muted: mid gray), a line is fitted per segment,
   and the marker center is the mean of the ends of its left and right
   segments ("lines2") or the end of its only segment ("lines1").
5. Light yellow is hidden behind muted yellow and its lines overlap those of
   the muted colors. Its position is the center of its visible fragment
   ("fragment").

Fig. 1C draws muted blue with the triangle glyph of the light colors. Its
marker color and its series line identify it as muted blue.
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

TABLE = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "uim"
    / "metrics"
    / "m10"
    / "palmer_schloss_2010.csv"
)
HUES, CUTS = "ROYHGCBP", "SLMD"
# Column of each hue, panel A swatch layout, and glyph sizes (pixels) in the figure image
COLUMNS = np.array([101.5, 136.5, 171, 205.5, 240.5, 275.5, 310, 344.5])
SWATCH_ORIGIN = {"S": (82.5, 80), "L": (82, 233.5), "M": (236, 80), "D": (236, 233.5)}
SWATCH_CELL = {
    "R": (0, 0),
    "O": (0, 1),
    "Y": (0, 2),
    "P": (1, 0),
    "H": (1, 2),
    "B": (2, 0),
    "C": (2, 1),
    "G": (2, 2),
}
GLYPH_PIXELS = {"S": 100, "L": 80, "M": 96, "D": 81}
LINE_GRAY = {"D": (0, 80), "L": (118, 175), "S": (80, 118), "M": (80, 118)}


def figure_image(pdf: Path) -> np.ndarray:
    """RGB array of Fig. 1 (the largest image on page 2)."""
    from pypdf import PdfReader

    images = PdfReader(pdf).pages[1].images
    image = max(images, key=lambda i: i.image.size[0] * i.image.size[1]).image
    if image.size != (802, 786):
        raise SystemExit(f"Unexpected figure size {image.size}; expected (802, 786)")
    return np.asarray(image.convert("RGB")).astype(float)


def axis_calibration(panel: np.ndarray) -> tuple[float, float]:
    """Slope and intercept of y = slope * rating + intercept from the axis ticks."""
    dark = panel[60:330, 68:70].mean(axis=(1, 2)) < 200
    labels, n = ndimage.label(dark)
    ticks = [np.flatnonzero(labels == k).mean() + 60 for k in range(1, n + 1)]
    ticks = [t for k, t in enumerate(ticks, 1) if (labels == k).sum() <= 4]
    if len(ticks) != 6:
        raise SystemExit(f"Found {len(ticks)} axis ticks; expected 6")
    slope, intercept = np.polyfit([75, 50, 25, 0, -25, -50], sorted(ticks), 1)
    return float(slope), float(intercept)


def marker_masks(swatches: np.ndarray, panel: np.ndarray) -> tuple[dict, dict]:
    """Vertical bounding-box center and visible pixels of each marker."""
    colors = {}
    for cut, (r0, c0) in SWATCH_ORIGIN.items():
        for hue, (i, j) in SWATCH_CELL.items():
            r, c = int(r0 + 46.5 * i), int(c0 + 46.5 * j)
            colors[cut + hue] = (
                swatches[r - 12 : r + 13, c - 12 : c + 13].reshape(-1, 3).mean(axis=0)
            )
    center, visible = {}, {}
    for hue, x in zip(HUES, COLUMNS, strict=True):
        window = panel[60:330, int(x) - 11 : int(x) + 12]
        names = [cut + hue for cut in CUTS]
        distance = np.linalg.norm(window[:, :, None] - np.array([colors[n] for n in names]), axis=3)
        nearest = distance.argmin(axis=2)
        for k, name in enumerate(names):
            labels, n = ndimage.label((nearest == k) & (distance[:, :, k] < 30))
            if n == 0:
                center[name], visible[name] = np.nan, 0
                continue
            sizes = ndimage.sum(labels > 0, labels, range(1, n + 1))
            rows = np.nonzero(labels == int(np.argmax(sizes)) + 1)[0] + 60
            center[name], visible[name] = (rows.min() + rows.max()) / 2, int(sizes.max())
    return center, visible


def line_runs(panel: np.ndarray, x: int) -> list[tuple[float, float, int]]:
    """Gray runs in pixel column x: (center, darkest gray value, height)."""
    gray = panel[60:316, x].mean(axis=1)
    chroma = np.ptp(panel[60:316, x], axis=1)
    runs, y = [], 0
    while y < len(gray):
        if gray[y] < 190 and chroma[y] < 30:
            y0 = y
            while y < len(gray) and gray[y] < 190 and chroma[y] < 30:
                y += 1
            weight = 255 - gray[y0:y]
            runs.append(
                (
                    60 + y0 + float(np.dot(np.arange(y - y0), weight) / weight.sum()),
                    float(gray[y0:y].min()),
                    y - y0,
                )
            )
        y += 1
    return runs


def series_lines(panel: np.ndarray, start: dict) -> dict[str, list[list[float]]]:
    """Segment-end estimates of every marker center from the series lines."""
    y = {s: np.array([start[s + h] for h in HUES]) for s in CUTS}
    for _ in range(6):
        ends = {s: [[] for _ in HUES] for s in CUTS}
        for i in range(len(HUES) - 1):
            points = {s: [] for s in CUTS}
            for x in range(int(COLUMNS[i]) + 9, int(COLUMNS[i + 1]) - 8):
                t = (x - COLUMNS[i]) / (COLUMNS[i + 1] - COLUMNS[i])
                predicted = {}
                for s in CUTS:
                    a, b = y[s][i], y[s][i + 1]
                    if np.isnan(a) and np.isnan(b):
                        continue
                    a, b = (b, b) if np.isnan(a) else (a, a) if np.isnan(b) else (a, b)
                    predicted[s] = a + t * (b - a)
                for center, gray, height in line_runs(panel, x):
                    if height > 6:
                        continue  # two lines merge
                    candidates = sorted(
                        (abs(center - p), s)
                        for s, p in predicted.items()
                        if LINE_GRAY[s][0] <= gray < LINE_GRAY[s][1]
                    )
                    if not candidates or candidates[0][0] > 6:
                        continue
                    if len(candidates) > 1 and candidates[1][0] - candidates[0][0] < 2.5:
                        continue  # ambiguous
                    points[candidates[0][1]].append((x, center))
            for s in CUTS:
                if len(points[s]) >= 4:
                    px, py = np.array(points[s]).T
                    b1, b0 = np.polyfit(px, py, 1)
                    ends[s][i].append(b0 + b1 * COLUMNS[i])
                    ends[s][i + 1].append(b0 + b1 * COLUMNS[i + 1])
        for s in CUTS:
            new = np.array([np.mean(e) if e else np.nan for e in ends[s]])
            y[s] = np.where(np.isnan(new), y[s], new)
    return ends


def digitize(pdf: Path) -> list[dict]:
    """Rating (scale -100 to +100) and method of every color."""
    image = figure_image(pdf)
    swatches, panel = image[0:393, 0:401], image[393:786, 0:401]
    slope, intercept = axis_calibration(panel)
    center, visible = marker_masks(swatches, panel)
    start = {n: (center[n] if visible[n] >= 5 else np.nan) for n in center}
    ends = series_lines(panel, start)
    glyph = {name: name[0] for name in center} | {"MB": "L"}
    result = []
    for cut in CUTS:
        for i, hue in enumerate(HUES):
            name, segment_ends = cut + hue, ends[cut][i]
            if glyph[name] != "L" and visible[name] >= 0.9 * GLYPH_PIXELS[glyph[name]]:
                method, y = "glyph", center[name]
            elif segment_ends:
                method, y = f"lines{len(segment_ends)}", float(np.mean(segment_ends))
            else:
                method, y = "fragment", center[name]
            result.append(
                {"code": name, "preference": round((y - intercept) / slope, 2), "method": method}
            )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("pdf", type=Path, help="Article PDF of Palmer and Schloss (2010)")
    parser.add_argument("--check", action="store_true", help="Compare with the m10 color table")
    args = parser.parse_args()
    result = digitize(args.pdf)
    writer = csv.DictWriter(
        sys.stdout, fieldnames=["code", "preference", "method"], lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(result)
    if args.check:
        with TABLE.open(newline="", encoding="utf-8") as f:
            table = {row["code"]: row for row in csv.DictReader(f)}
        bad = [
            r["code"]
            for r in result
            if abs(r["preference"] - float(table[r["code"]]["preference"])) > 0.05
            or r["method"] != table[r["code"]]["digitization"]
        ]
        if bad:
            raise SystemExit(f"Differs from {TABLE.name}: {bad}")
        print(f"All 32 ratings match {TABLE.name} within 0.05.", file=sys.stderr)


if __name__ == "__main__":
    main()
