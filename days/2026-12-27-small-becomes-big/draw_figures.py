"""
draw_figures.py — draws the report's two figures from numbers.json, and puts them between the
<!-- FIGURE n --> markers in report.html. No result is typed in here.

Usage:  python3 days/2026-12-27-small-becomes-big/draw_figures.py     (after calculate.py)
"""

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
CURVES = NUMBERS["curves"]
INK, MUTED, GRID, BLUE, ORANGE, GREEN = "#161b2b", "#5a6378", "#ccd3e2", "#2454b8", "#b8402a", "#1f7a4d"
SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
OBSERVABLE = (NUMBERS["universe"]["hubble_radius_mpc"] * math.sqrt(NUMBERS["universe"]["at_observable_edge"]), NUMBERS["universe"]["at_observable_edge"])


def text(x, y, words, size=12, colour=INK, anchor="start", weight="normal"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{colour}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(x1, y1, x2, y2, colour=GRID, width=1.0, dash=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}"/>'


def curve(points, x, y, colour, width=3, dash=""):
    path = " ".join(f"{x(a):.1f},{y(b):.1f}" for a, b in points)
    return f'<polyline points="{path}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round"/>'


def dot(x, y, colour):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{colour}"/>'


def picture(width, height, label, parts):
    return f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}">' + "".join(parts) + "</svg>"


def log_axis(low, high, start, end):
    return lambda value: start + (math.log10(value) - low) / (high - low) * (end - start)


def power(exponent):
    return "1" if exponent == 0 else "10" + str(exponent).translate(SUPERSCRIPT)


def draw_journey():
    """Compactness from the Sun's surface to the edge of the observable universe. x in parsecs."""
    left, right, top, bottom = 46, 692, 12, 268
    x, y = log_axis(-8, 10.4, left, right), log_axis(-14.6, 1.6, bottom, top)
    pc = lambda points: [(a * 1e6, b) for a, b in points]
    parts = []
    for exponent in range(-14, 1, 2):
        parts += [line(left, y(10.0**exponent), right, y(10.0**exponent), INK if exponent == 0 else GRID, 1.4 if exponent == 0 else 1, "5 4" if exponent == 0 else ""),
                  text(left - 5, y(10.0**exponent) + 4, power(exponent), 10.5, MUTED, "end")]
    for exponent, name in ((-6, "a millionth"), (-3, "a thousandth"), (0, "1 parsec"), (3, "a thousand"), (6, "a million"), (9, "a billion")):
        parts += [line(x(10.0**exponent), bottom, x(10.0**exponent), bottom + 4, MUTED), text(x(10.0**exponent), bottom + 16, name, 10.5, MUTED, "middle")]
    parts.append(text((left + right) / 2, bottom + 31, "Radius of the sphere, in parsecs (log scale)", 11, MUTED, "middle"))
    total = [(a, b) for a, b, _, _ in CURVES["over"]]
    room = [(a, c) for a, _, c, _ in CURVES["over"]]
    parts += [curve(pc(CURVES["sun"]), x, y, GREEN), curve(pc(CURVES["milky_way"]), x, y, GREEN), curve(pc(CURVES["coma"]), x, y, GREEN),
              curve(pc(room), x, y, GREEN), curve(pc(total + [OBSERVABLE]), x, y, ORANGE)]
    sun_x, sun_y = CURVES["sun"][0]
    parts += [dot(x(sun_x * 1e6), y(sun_y), GREEN), dot(x(1), y(CURVES["sun"][-1][1]), GREEN)]
    parts += [text(x(sun_x * 1e6) + 9, y(sun_y) - 4, "Sun’s surface", 12, GREEN, weight="bold"),
              text(x(1) + 9, y(CURVES["sun"][-1][1]) + 1, "Sun alone, 1 parsec out:", 12, GREEN, weight="bold"),
              text(x(1) + 9, y(CURVES["sun"][-1][1]) + 14, "one part in 10 million million", 11, MUTED),
              text(x(2e4), y(3.2e-8), "Milky Way", 12, GREEN, "middle", "bold"),
              text(x(6e5), y(3e-4), "Coma cluster", 12, GREEN, "end", "bold"),
              text(x(2.2e9), y(3e-6), "extra room", 12, GREEN, "middle", "bold"), text(x(2.2e9), y(2.6e-7), "stays small", 11, MUTED, "middle"),
              text(x(9e7), y(2.2e-2), "expansion", 12, ORANGE, "end", "bold")]
    hubble = (NUMBERS["universe"]["hubble_radius_mpc"], NUMBERS["universe"]["all_energy_at_hubble_radius"])
    parts += [dot(x(hubble[0] * 1e6), y(hubble[1]), ORANGE), dot(x(OBSERVABLE[0] * 1e6), y(OBSERVABLE[1]), ORANGE),
              text(x(hubble[0] * 1e6) - 10, y(hubble[1]) - 6, "Hubble radius: exactly 1", 12, ORANGE, "end", "bold"),
              text(left + 6, y(1) - 5, "Schwarzschild radius = radius", 10.5, INK)]
    return picture(700, 304, "Schwarzschild radius divided by radius, from the Sun to the observable universe", parts)


def draw_split():
    """The right-hand end, enlarged: what the compactness of a typical dense region is made of."""
    left, right, top, bottom = 40, 338, 10, 176
    x, y = log_axis(0.85, 4.25, left, right), log_axis(-6, 1.2, bottom, top)
    parts = []
    for exponent in range(-6, 1, 2):
        parts += [line(left, y(10.0**exponent), right, y(10.0**exponent)), text(left - 5, y(10.0**exponent) + 4, power(exponent), 10.5, MUTED, "end")]
    for value, name in ((10, "10"), (100, "100"), (1000, "1,000"), (10000, "10,000")):
        parts += [line(x(value), bottom, x(value), bottom + 4, MUTED), text(x(value), bottom + 15, name, 10.5, MUTED, "middle")]
    band = f'{x(NUMBERS["supernova_range_mpc"][0]):.1f}', x(NUMBERS["supernova_range_mpc"][1]) - x(NUMBERS["supernova_range_mpc"][0])
    parts += [f'<rect x="{band[0]}" y="{top}" width="{band[1]:.1f}" height="{bottom - top}" fill="#f1f4fb"/>']
    parts += [curve([(a, d) for a, _, _, d in CURVES["over"]] + [OBSERVABLE], x, y, ORANGE), curve([(a, c) for a, _, c, _ in CURVES["over"]], x, y, GREEN),
              text(x(150), y(1.1e-1), "motion", 12, ORANGE, "end", "bold"), text(x(150), y(1.1e-1) + 13, "(speed of the edge ÷ c)²", 10.5, ORANGE, "end"),
              text(x(5000), y(4.2e-6), "room", 12, GREEN, "end", "bold"),
              text(float(band[0]) + band[1] / 2, bottom - 6, "nearby supernovae", 10, MUTED, "middle"),
              text((left + right) / 2, bottom + 30, "Radius, millions of parsecs (log scale)", 11, MUTED, "middle")]
    return picture(345, 210, "Motion and room for a typical dense region, by size", parts)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, figure in enumerate((draw_journey(), draw_split()), start=1):
        page, count = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + figure + m[2], page, flags=re.S)
        if count != 1:
            raise SystemExit(f"FIGURE {number} markers not found once in report.html")
    report.write_text(page)


if __name__ == "__main__":
    main()
