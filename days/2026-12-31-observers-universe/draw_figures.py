# /// script
# requires-python = ">=3.10"
# ///
"""
draw_figures.py — draws the report's three figures from numbers.json (and the ledger rows from earlier days) and puts them between the
<!-- FIGURE n --> markers in report.html. No result of today is typed in here.

Usage:  uv run days/2026-12-31-observers-universe/draw_figures.py     (after calculate.py)
"""

import json
import math
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
INK, MUTED, GRID, BLUE, ORANGE, PALE = "#161b2b", "#5a6378", "#ccd3e2", "#2454b8", "#b8402a", "#dfe6f6"


def text(x, y, words, size=12, colour=INK, anchor="start", weight="normal"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{colour}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(x1, y1, x2, y2, colour=GRID, width=1.0, dash="none"):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}"/>'


def dot(x, y, colour, radius=5.0, hollow=False):
    fill, edge = ("white", colour) if hollow else (colour, "white")
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{fill}" stroke="{edge}" stroke-width="1.6"/>'


def curve(points, colour, width=2.2, fill="none", close=False):
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    shape = "polygon" if close else "polyline"
    return f'<{shape} points="{path}" fill="{fill}" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round"/>'


def picture(width, height, label, parts):
    return f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}">' + "".join(parts) + "</svg>"


def draw_shape():
    """Left: the universe as seen, by light-travel time. Right: how big each shell was when its light left."""
    standard = NUMBERS["standard"]
    age, shells = standard["age_billion_years"], standard["curve"]
    cx, cy, full = 145, 138, 104
    parts = [text(cx, 14, "By time: how long the light travelled", 12, INK, "middle", "bold"),
             '<defs><radialGradient id="sky"><stop offset="0" stop-color="#0b1533"/><stop offset="0.75" stop-color="#22346e"/><stop offset="0.96" stop-color="#5a4a8c"/></radialGradient></defs>',
             f'<circle cx="{cx}" cy="{cy}" r="{full}" fill="url(#sky)" stroke="#f0813a" stroke-width="5"/>']
    # Dots stand for galaxies: clumped near us, smoother and fewer farther out. An artist's scatter, not data.
    scatter = random.Random(7)
    for _ in range(26):
        middle, angle = full * (0.12 + 0.55 * scatter.random()), 2 * math.pi * scatter.random()
        for _ in range(7):
            x, y = cx + middle * math.cos(angle) + scatter.gauss(0, 3.4), cy + middle * math.sin(angle) + scatter.gauss(0, 3.4)
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="0.9" fill="#dce6ff"/>')
    for _ in range(90):
        distance, angle = full * (0.68 + 0.2 * scatter.random()), 2 * math.pi * scatter.random()
        parts.append(f'<circle cx="{cx + distance * math.cos(angle):.1f}" cy="{cy + distance * math.sin(angle):.1f}" r="0.6" fill="#aebbe6"/>')
    widest = standard["widest"]
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{full * widest["years_ago_billion"] / age:.1f}" fill="none" stroke="white" stroke-width="1.2" stroke-dasharray="4 3"/>')
    parts += [dot(cx, cy, "#ffd54a", 4), text(cx + 8, cy + 4, "us, now", 11, "white", "start", "bold"),
              text(cx, 262, f"Orange rim: the CMB, {age:.1f} billion years ago", 11, ORANGE, "middle")]
    # Right: the teardrop
    left, right, middle, scale = 330, 672, 138, 15.5
    place = lambda years: left + (right - left) * years / 14
    parts.append(text((left + right) / 2, 14, "By size: how big each shell was when its light left", 12, INK, "middle", "bold"))
    for years in (0, 2, 4, 6, 8, 10, 12, 14):
        parts += [line(place(years), 36, place(years), 236), text(place(years), 249, str(years), 10.5, MUTED, "middle")]
    parts.append(text((left + right) / 2, 264, "Billions of years ago", 11, MUTED, "middle"))
    upper = [(place(s[1]), middle - scale * s[2]) for s in shells]
    lower = [(place(s[1]), middle + scale * s[2]) for s in reversed(shells)]
    parts.append(curve([(place(0), middle)] + upper + lower, BLUE, 2.2, PALE, close=True))
    x = place(widest["years_ago_billion"])
    parts += [line(x, middle - scale * widest["radius_then_gly"], x, middle, INK, 1.4, "4 3"), dot(place(0), middle, "#e0a800", 4.5), text(place(0) + 9, middle + 4, "us", 11.5, INK, "start", "bold"),
              text(x - 7, middle - 42, "widest shell: radius", 11.5, INK, "end"), text(x - 7, middle - 28, f"{widest['radius_then_gly']:.1f} billion light-years", 11.5, INK, "end", "bold"),
              text(x - 7, middle - 14, f"(z = {widest['z']:.1f})", 11.5, INK, "end")]
    cmb = standard["cmb"]
    parts += [dot(place(cmb["years_ago_billion"]), middle, ORANGE, 4.5), text(place(cmb["years_ago_billion"]) - 22, middle + 14, "CMB: radius only", 11.5, ORANGE, "end"),
              text(place(cmb["years_ago_billion"]) - 22, middle + 28, f"{1000 * cmb['radius_then_gly']:.0f} million light-years", 11.5, ORANGE, "end", "bold")]
    return picture(700, 270, "The universe we see, by time and by size", parts)


def panel(x0, title, x_range, y_range, x_ticks, y_ticks, x_label):
    """Axes of one small chart; returns drawing parts and the two placing functions."""
    left, right, top, bottom = x0 + 38, x0 + 218, 34, 152
    px = lambda v: left + (right - left) * (v - x_range[0]) / (x_range[1] - x_range[0])
    py = lambda v: bottom - (bottom - top) * (v - y_range[0]) / (y_range[1] - y_range[0])
    parts = [text(x0 + 4, 14, title, 11.5, INK, "start", "bold")]
    for value, label in y_ticks:
        parts += [line(left, py(value), right, py(value), MUTED if value == 0 else GRID), text(left - 5, py(value) + 4, label, 10.5, MUTED, "end")]
    parts += [text(px(value), bottom + 14, f"{value:g}", 10.5, MUTED, "middle") for value in x_ticks]
    parts.append(text((left + right) / 2, bottom + 29, x_label, 10.5, MUTED, "middle"))
    return parts, px, py


def draw_giveaways():
    uneven = NUMBERS["uneven"]
    parts, px, py = panel(0, "Matter density today", (0, 30), (0, 1.1), (0, 10, 20, 30), ((0, "0"), (0.5, "50%"), (1, "100%")), "Billion light-years from us")
    parts += [line(px(0), py(1), px(30), py(1), BLUE, 2.4), curve([(px(a), py(b)) for a, b in uneven["density_now"] if a <= 30], ORANGE, 2.4),
              text(px(29), py(1) - 6, "even", 11, BLUE, "end", "bold"), text(px(11), py(0.42), "uneven", 11, ORANGE, "start", "bold")]
    more, px, py = panel(234, "Lopsided CMB seen there, in km/s", (0, 2), (0, 20000), (0, 0.5, 1, 1.5, 2), ((0, "0"), (10000, "10,000"), (20000, "20,000")), "Redshift z")
    test = uneven["cluster_test"]
    parts += more + [curve([(px(0), py(0))] + [(px(z), py(v)) for z, v in uneven["speeds"] if z <= 2], ORANGE, 2.4), line(px(0), py(0), px(2), py(0), BLUE, 2.4),
                     dot(px(0.18), py(test["measured"]), INK, 4.5), text(px(0.27), py(0) - 7, f"measured: {test['measured']} ± {test['error']}", 11, INK, "start", "bold")]
    more, px, py = panel(468, "Redshift drift, cm/s in 10 years", (0, 4), (-16, 5), (0, 1, 2, 3, 4), ((0, "0"), (-5, "−5"), (-10, "−10"), (-15, "−15")), "Redshift z")
    start = [(px(0), py(0))]
    parts += more + [curve(start + [(px(z), py(a)) for z, a, _ in uneven["drift"]], ORANGE, 2.4), curve(start + [(px(z), py(b)) for z, _, b in uneven["drift"]], BLUE, 2.4),
                     text(px(1.3), py(2.4), "even", 11, BLUE, "start", "bold"), text(px(1.0), py(-9), "uneven", 11, ORANGE, "start", "bold")]
    return picture(700, 186, "Three ways to tell the uneven universe from the even one", parts)


def draw_ledger():
    """Seven days in one chart: each effect as a share of what its mystery needs, on a logarithmic scale."""
    small = NUMBERS["small_version"]["share_of_dark_energy_effect_z_0.5"]
    # (name, share, kind); shares from LEDGER.md. kind: toward, wrong way or either way, disputed
    groups = [("Hubble gap", [("Outflow of a claimed local void (day 6)", 0.6, "disputed"), ("Its gravity (day 6)", 0.09, "disputed"),
                              ("Stretched star pulses, now corrected (day 1)", 0.03, "wrong"), ("All known gravity shifts, lined up (day 6)", 0.02, "toward")]),
              ("Dark energy", [("A giant void around us, weak enough to pass (day 7)", small, "toward"), ("Lensing dims supernovae (day 1)", 0.0009, "toward"),
                               ("Lumps slowing the expansion (day 1)", 2e-4, "wrong"), ("Void clocks, against timescape’s need (day 5)", 2e-5, "toward")]),
              ("Dark matter", [("Einstein’s corrections to orbits (day 1)", 8e-8, "wrong")])]
    left, right, low = 372, 668, 1e-8
    place = lambda share: left + (right - left) * math.log(share / low) / math.log(1 / low)
    rows, y = [], 12
    for group, effects in groups:
        for index, (name, share, kind) in enumerate(effects):
            colour = {"toward": BLUE, "wrong": MUTED, "disputed": ORANGE}[kind]
            if index == 0:
                rows.append(text(0, y + 4, group, 12, INK, "start", "bold"))
            rows += [text(left - 10, y + 4, name, 11.2, INK, "end"), line(left, y, place(share), y, colour, 2.6), dot(place(share), y, colour, 4.8, kind == "disputed")]
            y += 15.5
        y += 3
    grid = []
    for power, label in ((-8, "1 in 100 million"), (-6, "1 in a million"), (-4, "1 in 10,000"), (-2, "1%"), (0, "enough")):
        x = place(10.0**power)
        grid += [line(x, 3, x, y - 8, ORANGE if power == 0 else GRID, 2 if power == 0 else 1), text(x, y + 6, label, 10.5, ORANGE if power == 0 else MUTED, "middle", "bold" if power == 0 else "normal")]
    return picture(700, y + 10, "Every effect as a share of what is needed", grid + rows)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, drawing in ((1, draw_shape()), (2, draw_giveaways()), (3, draw_ledger())):
        page, found = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + drawing + m[2], page, flags=re.S)
        if found != 1:
            raise SystemExit(f"Figure {number}: markers not found")
    report.write_text(page)


if __name__ == "__main__":
    main()
