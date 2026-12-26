"""
draw_figures.py — draws the report's three figures from numbers.json, and puts them between the
<!-- FIGURE n --> markers in report.html. No result is typed in here.

Usage:  python3 days/2026-12-26-galaxy-width/draw_figures.py     (after calculate.py)
"""

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
INK, MUTED, GRID, BLUE, ORANGE, GREEN, GREY = "#161b2b", "#5a6378", "#ccd3e2", "#2454b8", "#b8402a", "#1f7a4d", "#8b94a8"
SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def text(x, y, words, size=12, colour=INK, anchor="start", weight="normal"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{colour}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(x1, y1, x2, y2, colour=GRID, width=1.0, dash=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}"/>'


def picture(width, height, label, parts):
    return f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}">' + "".join(parts) + "</svg>"


def draw_three_widths():
    """Above: why the telescope sees the galaxy too wide. Below: the three widths, extra parts drawn 100,000 times too big."""
    middle, galaxy_x, telescope_x, half = 80, 118, 640, 50
    seen = half + 24
    parts = [f'<ellipse cx="{galaxy_x}" cy="{middle}" rx="13" ry="{half}" fill="#dfe7f8" stroke="{BLUE}" stroke-width="1.5"/>',
             f'<circle cx="{galaxy_x}" cy="{middle}" r="10" fill="{BLUE}"/>']
    for side in (-1, 1):
        # The bent path leaves the edge, and arrives along the straight line that points back to the "seen" edge.
        meet = 0.42
        control = (galaxy_x + meet * (telescope_x - galaxy_x), middle + side * seen * (1 - meet))
        parts.append(line(galaxy_x, middle + side * seen, telescope_x, middle, MUTED, 1.2, "5 4"))
        parts.append(f'<path d="M{galaxy_x} {middle + side * half} Q{control[0]:.1f} {control[1]:.1f} {telescope_x} {middle}" fill="none" stroke="{ORANGE}" stroke-width="2.2"/>')
        parts.append(line(galaxy_x - 9, middle + side * seen, galaxy_x + 9, middle + side * seen, MUTED, 2))
    parts += [f'<rect x="{telescope_x - 3}" y="{middle - 9}" width="30" height="18" rx="3" fill="{INK}"/>',
              text(telescope_x + 12, middle + 26, "telescope", 11.5, MUTED, "middle"),
              text(88, middle + 4, "galaxy, edge-on", 11.5, BLUE, "end"),
              text(300, 26, "dashed: where the edge seems to be", 11.5, MUTED),
              text(300, middle + 4, "orange: the light’s real path, bent by the galaxy", 11.5, ORANGE, "start")]
    left, full, top = 150, 420, 176
    enlarge = 1e5 * full / NUMBERS["width_pc"]           # pixels per parsec of extra width
    ruler_low, ruler_high = NUMBERS["ruler_extra_pc"]["model"], NUMBERS["ruler_extra_pc"]["measured"]
    seen_low, seen_high = NUMBERS["telescope_extra_pc"], NUMBERS["telescope_extra_pc_from_escape_speed"]
    rows = [("Outline", "distance around ÷ π", 0, 0, BLUE, ""),
            ("Ruler", "straight through", ruler_low, ruler_high, GREEN, f"+{ruler_low:.3f} to {ruler_high:.3f} pc"),
            ("Telescope", "angle × distance", seen_low, seen_high, ORANGE, f"+{seen_low:.3f} to {seen_high:.3f} pc")]
    for index, (name, meaning, low, high, colour, note) in enumerate(rows):
        y = top + 34 * index
        parts += [text(0, y + 6, name, 13, colour, weight="bold"), text(0, y + 19, meaning, 10.5, MUTED),
                  f'<rect x="{left}" y="{y}" width="{full}" height="16" fill="#c9d6f2"/>']
        if high:
            parts += [f'<rect x="{left + full}" y="{y}" width="{low * enlarge:.1f}" height="16" fill="{colour}"/>',
                      f'<rect x="{left + full + low * enlarge:.1f}" y="{y}" width="{(high - low) * enlarge:.1f}" height="16" fill="{colour}" opacity="0.4"/>',
                      text(left + full - 6, y + 12.5, note, 11.5, INK, "end", "bold")]
        else:
            parts.append(text(left + full / 2, y + 12.5, "30,000 parsecs", 11.5, INK, "middle"))
    parts.append(line(left + full, top - 6, left + full, top + 90, INK, 1.2, "3 3"))
    return picture(700, 270, "Bent light makes a galaxy look wider; three widths compared", parts)


def draw_crossing():
    """Extra length gained while walking from edge to edge."""
    left, right, top, bottom = 48, 328, 12, 158
    highest = 0.016
    x = lambda kpc: left + (kpc + 15) / 30 * (right - left)
    y = lambda parsec: bottom - parsec / highest * (bottom - top)
    parts = []
    for tick in (0, 0.005, 0.010, 0.015):
        parts += [line(left, y(tick), right, y(tick)), text(left - 5, y(tick) + 4, f"{tick:.3f}" if tick else "0", 10.5, MUTED, "end")]
    for tick in (-15, 0, 15):
        parts.append(text(x(tick), bottom + 15, {-15: "edge", 0: "centre", 15: "edge"}[tick], 10.5, MUTED, "middle"))
    for name, colour, width, dash in (("ordinary_only", GREY, 2, "5 4"), ("model", BLUE, 1.6, ""), ("measured", GREEN, 3, "")):
        half = NUMBERS["crossing"][name]
        total = half[-1][1]
        walk = [(-r, total - gained) for r, gained in reversed(half)] + [(r, total + gained) for r, gained in half[1:]]
        parts.append(f'<polyline points="{" ".join(f"{x(a):.1f},{y(b):.1f}" for a, b in walk)}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}"/>')
    parts += [line(56, 32, 76, 32, GREEN, 3), text(81, 36, "from measured rotation", 11, GREEN, weight="bold"),
              line(56, 47, 76, 47, BLUE, 1.6), text(81, 51, "from a mass model", 11, BLUE),
              line(56, 62, 76, 62, GREY, 2, "5 4"), text(81, 66, "same, no dark matter", 11, MUTED),
              text((left + right) / 2, bottom + 31, "Position on the walk across (30,000 parsecs)", 11, MUTED, "middle")]
    return picture(345, 194, "Extra ruler length gained along a walk across the galaxy, in parsecs", parts)


def draw_errors():
    """What changes the measured width, at the redshift of the nearest expansion supernovae. Log scale."""
    near = NUMBERS["redshift_route"]["z=0.0233"]
    rows = [("Extra ruler length inside", NUMBERS["ruler_extra_fraction"]["measured"], GREEN),
            ("Galaxy bends its own light", NUMBERS["telescope_extra_fraction"], ORANGE),
            ("Galaxy’s own well reddens its light", near["own_well"], ORANGE),
            ("The same, deep in a galaxy cluster", near["in_a_cluster"], ORANGE),
            ("Redshift read at a spinning edge, 300 km/s", near["spin_300_km_s"], GREY)]
    left, right, low = 262, 690, -7
    x = lambda value: left + (math.log10(value) - low) / -low * (right - left)
    bottom = 14 + 20 * len(rows)
    parts = []
    for exponent in range(low, 1):
        name = {0: "100%", -1: "10%", -2: "1%"}.get(exponent, "10" + str(exponent).translate(SUPERSCRIPT))
        parts += [line(x(10.0**exponent), 8, x(10.0**exponent), bottom), text(x(10.0**exponent), bottom + 14, name, 11, MUTED, "end" if exponent == 0 else "middle")]
    need = x(NUMBERS["needed_for_hubble_gap"])
    parts += [line(need, 4, need, bottom, INK, 2.5), text(need + 5, 20, "size of the", 10.5, INK), text(need + 5, 32, "Hubble gap", 10.5, INK)]
    for index, (label, value, colour) in enumerate(rows):
        y = 22 + 20 * index
        parts += [text(0, y + 4, label, 12), line(left, y, x(value), y, colour, 1.5), f'<circle cx="{x(value):.1f}" cy="{y}" r="5.5" fill="{colour}"/>']
    parts.append(text(right, bottom + 30, "Error in the galaxy’s width, as a fraction. Log scale: each line is 10 times the last", 11, MUTED, "end"))
    return picture(700, bottom + 36, "Fractional errors in a galaxy's width, log scale", parts)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, figure in enumerate((draw_three_widths(), draw_crossing(), draw_errors()), start=1):
        page, count = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + figure + m[2], page, flags=re.S)
        if count != 1:
            raise SystemExit(f"FIGURE {number} markers not found once in report.html")
    report.write_text(page)


if __name__ == "__main__":
    main()
