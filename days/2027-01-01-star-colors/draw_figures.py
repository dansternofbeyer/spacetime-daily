"""
draw_figures.py — draws day 8's two figures into report.html, from numbers.json.

Usage:  python3 days/2027-01-01-star-colors/draw_figures.py      (after calculate.py)
"""

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
INK, MUTED, BLUE, ORANGE, GRID = "#161b2b", "#5a6378", "#2454b8", "#c2571a", "#dde2ee"
TEMPERATURE = 5421        # a Cepheid with a period of 10 days
EXAGGERATED_REDSHIFT = 0.25  # real host galaxies: 0.0056


def text(x, y, words, size=11, color=INK, anchor="start", weight="normal"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(x1, y1, x2, y2, color, width=1.0, dash=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>'


def curve(points, color, dash=""):
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.4"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>'


def dot(x, y, color, hollow=False, radius=5.5):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{"white" if hollow else color}" stroke="{color}" stroke-width="2.2"/>'


def picture(height, label, parts):
    return f'<svg viewBox="0 0 700 {height}" role="img" aria-label="{label}" font-family="Helvetica, Arial, Liberation Sans, sans-serif">{"".join(parts)}</svg>'


def glow(micrometres):
    """Light of an ideal glowing body per unit wavelength (Planck's law), not normalised."""
    return micrometres**-5 / math.expm1(14387.77 / (micrometres * TEMPERATURE))


def draw_spectrum():
    left, right, top, bottom = 20, 680, 30, 205
    first, last = 0.35, 1.9
    peak = max(glow(0.3 + i / 1000) for i in range(1000))
    px = lambda w: left + (right - left) * (w - first) / (last - first)
    py = lambda f: bottom - (bottom - top) * f / peak / 1.05
    waves = [first + (last - first) * i / 300 for i in range(301)]
    stretch = 1 + EXAGGERATED_REDSHIFT
    shifted = lambda w: glow(w / stretch) / stretch
    parts = []
    # (name, from, to, centre): approximate edges of the Hubble telescope's filters
    for name, start, end, color in (("green filter (F555W)", .46, .61, "#e6f2e3"), ("deep-red (F814W)", .71, .92, "#fbe9e4"), ("infrared (F160W)", 1.40, 1.68, "#f0eaf6")):
        parts += [f'<rect x="{px(start):.1f}" y="{top - 8}" width="{px(end) - px(start):.1f}" height="{bottom - top + 8}" fill="{color}"/>',
                  text((px(start) + px(end)) / 2, top - 14, name, 11, MUTED, "middle")]
    parts += [line(left, bottom, right, bottom, MUTED), curve([(px(w), py(glow(w))) for w in waves], BLUE), curve([(px(w), py(shifted(w))) for w in waves], ORANGE)]
    for w in (0.5, 1.0, 1.5):
        parts.append(text(px(w), bottom + 15, f"{w:g}", 10.5, MUTED, "middle"))
    parts.append(text(right, bottom + 15, "wavelength, µm", 10.5, MUTED, "end"))
    for w, words, side in ((.535, "fainter here", 1), (1.54, "brighter here", -1)):
        start, end = py(glow(w)), py(shifted(w))
        parts += [line(px(w), start, px(w), end, INK, 1.6), dot(px(w), start, BLUE, radius=3.5), dot(px(w), end, ORANGE, radius=3.5),
                  text(px(w) + (8 if side == 1 else 0), end + 30 if side == 1 else end - 11, words, 12, INK, "middle", "bold")]
    parts += [text(px(.965), py(glow(.965)) - 42, "redshifted star", 12, ORANGE, "start", "bold"), text(px(1.0), py(glow(1.0)) + 34, "the same star at rest", 12, BLUE, "end", "bold")]
    return picture(224, "A star's spectrum at rest and redshifted, seen through three filters", parts)


def draw_comparison():
    left, right, top, bottom = 196, 690, 4, 196
    low, high = -3.4, 3.4
    py = lambda v: bottom - (bottom - top) * (v - low) / (high - low)
    ours, published = NUMBERS["slopes_K_over_z"], NUMBERS["published_slopes_K_over_z"]["cepheid"]
    mix = NUMBERS["color_mix_K_over_z"]
    parts = [f'<rect x="{left}" y="{py(high):.1f}" width="{right - left}" height="{py(0) - py(high):.1f}" fill="#f6f7fb"/>']
    for value in (-3, -2, -1, 0, 1, 2, 3):
        parts += [line(left, py(value), right, py(value), MUTED if value == 0 else GRID), text(left - 7, py(value) + 4, f"{value:+d}".replace("-", "−") if value else "0", 10.5, MUTED, "end")]
    parts += [text(left + 6, top + 12, "redshift makes the star look fainter", 10.5, MUTED), text(left + 6, bottom - 6, "… look brighter", 10.5, MUTED),
              dot(12, 40, BLUE), text(25, 44, "ours, model Cepheid", 11.5, BLUE, weight="bold"),
              f'<rect x="7.5" y="58" width="9" height="9" fill="{BLUE}" opacity="0.45"/>', text(25, 66, "the Sun’s spectrum", 11.5, MUTED),
              f'<path d="M12 79 l5 9 h-10 z" fill="{BLUE}" opacity="0.45"/>', text(25, 88, "ideal glowing body", 11.5, MUTED),
              dot(12, 106, ORANGE, True), text(25, 110, "published table", 11.5, ORANGE, weight="bold"),
              text(6, 140, "Magnitudes per unit", 10.5, MUTED), text(6, 154, "of redshift. Times", 10.5, MUTED), text(6, 168, "0.0056 for a typical", 10.5, MUTED), text(6, 182, "host galaxy.", 10.5, MUTED)]
    columns = [("F555W", "green"), ("F814W", "deep red"), ("2MASS_J", "1.2 µm"), ("F160W", "1.5 µm"), ("2MASS_Ks", "2.2 µm"), ("mix", "the color mix")]
    for index, (name, label) in enumerate(columns):
        x = left + 62 + index * 78 + (18 if name == "mix" else 0)
        if name == "mix":
            values = mix["rebuilt"], mix["sun"], mix["blackbody"], mix["published"]
            parts.append(line(x - 48, top, x - 48, bottom, MUTED, 1, "3 3"))
        else:
            values = ours["cepheid_rebuilt"][name], ours["sun"][name], ours["blackbody_5421"][name], published[name]
        model, sun, ideal, table = values
        parts += [f'<rect x="{x - 24:.1f}" y="{py(sun) - 4.5:.1f}" width="9" height="9" fill="{BLUE}" opacity="0.45"/>',
                  f'<path d="M{x - 34:.1f} {py(ideal) - 5:.1f} l5 9 h-10 z" fill="{BLUE}" opacity="0.45"/>',
                  dot(x, py(model), BLUE), dot(x + 17, py(table), ORANGE, True), text(x - 6, bottom + 16, label, 11.5, INK, "middle", "bold" if name == "mix" else "normal")]
    return picture(216, "K-correction in each filter, ours against the published table", parts)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, drawing in ((1, draw_spectrum()), (2, draw_comparison())):
        page, found = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + drawing + m[2], page, flags=re.S)
        if found != 1:
            raise SystemExit(f"Figure {number}: markers not found")
    report.write_text(page)


if __name__ == "__main__":
    main()
