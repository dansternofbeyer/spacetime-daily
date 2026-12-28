# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy==2.2.6", "pillow==11.3.0"]
# ///
"""
draw_figures.py — draws the report's three figures from numbers.json and maps.npz, and puts them between the
<!-- FIGURE n --> markers in report.html. No result is typed in here.

Usage:  uv run days/2026-12-28-gravity-map/draw_figures.py     (after calculate.py)
"""

import base64
import io
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
AGES = {name: float(f"{age:.2g}") if name == "cmb" else age for name, age in NUMBERS["age_billion_years"].items()}
MAPS = np.load(HERE / "maps.npz")
INK, MUTED, GRID, BLUE, ORANGE = "#161b2b", "#5a6378", "#ccd3e2", "#2454b8", "#b8402a"
PHI_LIMIT, DENSITY_LIMIT = 8e-5, 1.0            # the same colours mean the same numbers at all three dates


def text(x, y, words, size=12, colour=INK, anchor="start", weight="normal"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{colour}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(x1, y1, x2, y2, colour=GRID, width=1.0, dash="none"):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}"/>'


def curve(points, colour, width=3, dash="none"):
    path = " ".join(f"{a:.1f},{b:.1f}" for a, b in points)
    return f'<polyline points="{path}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round"/>'


def picture(width, height, label, parts):
    return f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}">' + "".join(parts) + "</svg>"


def colours(values):
    """-1 = blue (deep, or dense), 0 = white, +1 = orange (high, or empty)."""
    values = np.clip(values, -1, 1)[..., None]
    blue, orange = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) for c in (BLUE, ORANGE))
    return np.where(values < 0, 255 + (blue - 255) * -values, 255 + (orange - 255) * values).astype(np.uint8)


def tile(name, limit, flip):
    values = MAPS[name].astype(float) / 32000 * float(MAPS[name + "_max"]) / limit
    data = io.BytesIO()
    Image.fromarray(colours(-values if flip else values)).save(data, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(data.getvalue()).decode()


def draw_maps():
    size, gap, left, top = 172, 8, 101, 22
    parts = []
    for column, (name, title) in enumerate((("cmb", f"At the CMB ({AGES['cmb'] * 1e9:,.0f} years)"), ("z1", f"{AGES['z1']:.1f} billion years"), ("today", f"Today ({AGES['today']:.1f} billion years)"))):
        x = left + column * (size + gap)
        parts.append(text(x + size / 2, 14, title, 12, INK, "middle", "bold"))
        for row, (kind, limit, flip) in enumerate((("density", DENSITY_LIMIT, True), ("phi", PHI_LIMIT, False))):
            y = top + row * (size + gap)
            parts += [f'<image x="{x}" y="{y}" width="{size}" height="{size}" href="{tile(f"{kind}_{name}", limit, flip)}"/>',
                      f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="none" stroke="{GRID}"/>']
    for row, (first, second) in enumerate((("Matter", "density"), ("Gravity’s", "height"))):
        y = top + row * (size + gap) + size / 2
        parts += [text(left - 8, y - 4, first, 12.5, INK, "end", "bold"), text(left - 8, y + 11, second, 12.5, INK, "end", "bold")]
    # Colour key
    x, y = left, top + 2 * size + gap + 14
    parts.append(f'<defs><linearGradient id="key"><stop offset="0" stop-color="{BLUE}"/><stop offset="0.5" stop-color="white"/><stop offset="1" stop-color="{ORANGE}"/></linearGradient></defs>')
    parts += [f'<rect x="{x + 200}" y="{y - 8}" width="190" height="10" fill="url(#key)" stroke="{GRID}"/>',
              text(x + 194, y + 1, "dense, or a well", 11.5, BLUE, "end", "bold"), text(x + 396, y + 1, "empty, or a hill", 11.5, ORANGE, "start", "bold")]
    return picture(664, y + 6, "The same slice of universe at three dates: density grows, the potential map hardly changes", parts)


def draw_history():
    left, right, top, bottom = 48, 330, 10, 172
    x = lambda z: left + (math.log10(1101) - math.log10(1 + z)) / math.log10(1101) * (right - left)
    y = lambda v: bottom - (math.log10(v) + 0.7) / 4 * (bottom - top)
    parts = []
    for value, name in ((1, "×1"), (10, "×10"), (100, "×100"), (1000, "×1,000")):
        parts += [line(left, y(value), right, y(value)), text(left - 5, y(value) + 4, name, 10.5, MUTED, "end")]
    for z, name in ((1089, "CMB"), (99, "100"), (9, "10"), (0, "today")):
        parts += [line(x(z), bottom, x(z), bottom + 4, MUTED), text(x(z), bottom + 15, name, 10.5, MUTED, "start" if z == 1089 else "end" if z == 0 else "middle")]
    data = [p for p in NUMBERS["curve_300_mpc"] if p[0] < 1090]
    data = [[1089.9, 1, 1]] + data
    parts += [curve([(x(z), y(d)) for z, _, d in data], BLUE), curve([(x(z), y(p)) for z, p, _ in data], ORANGE),
              text(x(12), y(180), "density contrast", 12, BLUE, "end", "bold"), text(x(12), y(1.55), "gravity’s height", 12, ORANGE, "middle", "bold"),
              text((left + right) / 2, bottom + 30, "How many times smaller the universe was", 11, MUTED, "middle")]
    return picture(345, 206, "Since the CMB, density contrast grew hundreds of times while the potential faded", parts)


def draw_fading():
    left, right, top, bottom = 40, 335, 10, 172
    x = lambda z: left + (z - 0.1) / 1.4 * (right - left)
    y = lambda v: bottom - (v + 0.03) / 0.33 * (bottom - top)
    parts = []
    for value in (0, 0.1, 0.2):
        parts += [line(left, y(value), right, y(value), INK if value == 0 else GRID, 1.2 if value == 0 else 1), text(left - 5, y(value) + 4, f"{value:g}", 10.5, MUTED, "end")]
    for z in (0.3, 0.6, 0.9, 1.2):
        parts += [line(x(z), bottom, x(z), bottom + 4, MUTED), text(x(z), bottom + 15, f"{z:g}", 10.5, MUTED, "middle")]
    parts.append(curve([(x(f["z"]), y(f["predicted"])) for f in NUMBERS["fading"]], ORANGE))
    for f in NUMBERS["fading"]:
        parts += [line(x(f["z"]), y(f["measured"] - f["down"]), x(f["z"]), y(f["measured"] + f["up"]), INK, 1.5),
                  f'<circle cx="{x(f["z"]):.1f}" cy="{y(f["measured"]):.1f}" r="4.5" fill="{INK}"/>']
    parts += [text(x(0.13), y(0.262), "● measured [4]", 11.5, INK, weight="bold"), text(x(0.13), y(0.235), "— our calculation", 11.5, ORANGE, weight="bold"),
              text(x(1.48), y(0) + 12, "no fading: no dark energy", 10.5, MUTED, "end"),
              text((left + right) / 2, bottom + 30, "Redshift (further back in time →)", 11, MUTED, "middle")]
    return picture(345, 206, "Fading rate of the potential: measured points with error bars against our calculation", parts)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, drawing in ((1, draw_maps()), (2, draw_history()), (3, draw_fading())):
        page, found = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + drawing + m[2], page, flags=re.S)
        if found != 1:
            raise SystemExit(f"Figure {number}: markers not found")
    report.write_text(page)


if __name__ == "__main__":
    main()
