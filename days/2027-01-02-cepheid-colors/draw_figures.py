"""
draw_figures.py — draws day 9's two figures into report.html, from numbers.json.

Usage:  python3 days/2027-01-02-cepheid-colors/draw_figures.py      (after calculate.py)
"""

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
INK, MUTED, BLUE, ORANGE, GRID = "#161b2b", "#5a6378", "#2454b8", "#c2571a", "#dde2ee"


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


def draw_spectra():
    """Brightness against wavelength: the real star, and the star that the published corrections would need."""
    figure = NUMBERS["figure"]
    left, right, top, bottom = 62, 690, 14, 226
    shortest, longest, brightest, faintest = .5, 3.8, -2.2, 3.6   # micrometres; magnitudes compared with 1.5 um
    px = lambda w: left + (right - left) * math.log(w / shortest) / math.log(longest / shortest)
    py = lambda m: top + (bottom - top) * (m - brightest) / (faintest - brightest)
    parts = []
    for m in range(-2, 4):
        parts += [line(left, py(m), right, py(m), MUTED if m == 0 else GRID), text(left - 7, py(m) + 4, f"{'+' if m > 0 else '−' if m < 0 else ''}{abs(m)}", 10.5, MUTED, "end")]
    for w in (.5, .8, 1, 1.5, 2, 2.8, 3.6):
        parts += [line(px(w), bottom, px(w), bottom + 4, MUTED), text(px(w), bottom + 17, f"{w:g}", 10.5, MUTED, "middle")]
    parts += [text(right, bottom + 31, "wavelength, µm (stretched scale)", 10.5, MUTED, "end"),
              f'<text x="14" y="{(top + bottom) / 2:.0f}" font-size="10.5" fill="{MUTED}" text-anchor="middle" transform="rotate(-90 14 {(top + bottom) / 2:.0f})">magnitudes: bright (up), faint (down)</text>']
    waves = figure["wavelength_um"]
    at = lambda name, w: -2.5 * min(zip(waves, figure[name]), key=lambda pair: abs(pair[0] - w))[1]
    parts.append(curve([(px(w), py(-2.5 * v)) for w, v in zip(waves, figure["published"]) if w <= 2.8], ORANGE, "7 4"))
    parts.append(curve([(px(w), py(-2.5 * v)) for w, v in zip(waves, figure["real"])], BLUE))
    parts += [dot(px(w), py(-2.5 * v), BLUE, True, 4.5) for w, v in figure["points"].values() if w < longest]
    real, needed = at("real", 2.77), at("published", 2.77)
    x = px(2.77)
    parts += [line(x, py(needed) + 4, x, py(real) - 4, INK, 1.6), text(x + 8, (py(needed) + py(real)) / 2 - 6, f"{real - needed:.1f} magnitudes", 12, INK, weight="bold"),
              text(x + 8, (py(needed) + py(real)) / 2 + 9, "apart", 12, INK, weight="bold"),
              text(px(1.5), py(0) - 42, "what the published corrections need", 12, ORANGE, "start", "bold"), text(px(1.42), py(0) + 62, "real 10-day Cepheids", 12, BLUE, "end", "bold")]
    return picture(260, "Measured brightness of Cepheids against wavelength, and the spectrum the published corrections need", parts)


def draw_corrections():
    """K/z in each filter: published, measured from real Cepheids, and published after undoing day 8's guessed slip."""
    galaxies = [NUMBERS["real_cepheids_K_over_z"][g] for g in ("LMC", "Milky Way", "SMC")]
    published, decoded = NUMBERS["published_K_over_z"], NUMBERS["published_decoded_with_day_8_guess"]
    left, right, top, bottom = 196, 690, 4, 176
    py = lambda k: top + (bottom - top) * (1.5 - k) / 4.9
    parts = [f'<rect x="{left}" y="{top}" width="{right - left}" height="{py(0) - top:.1f}" fill="#f6f7fb"/>']
    for k in (-3, -2, -1, 0, 1):
        parts += [line(left, py(k), right, py(k), MUTED if k == 0 else GRID), text(left - 7, py(k) + 4, f"{'+' if k > 0 else '−' if k < 0 else ''}{abs(k)}", 10.5, MUTED, "end")]
    parts += [text(left + 6, top + 12, "redshift makes the star look fainter", 10.5, MUTED), text(left + 6, bottom - 5, "… look brighter", 10.5, MUTED)]
    parts += [dot(12, 20, BLUE), text(25, 24, "real Cepheids", 11.5, BLUE, weight="bold"), text(25, 38, "(bar: three galaxies)", 10.5, MUTED),
              dot(12, 58, ORANGE, True), text(25, 62, "published table", 11.5, ORANGE, weight="bold"),
              f'<path d="M12 78 l6 6 l-6 6 l-6 -6 z" fill="{ORANGE}"/>', text(25, 88, "published, with our", 11.5, ORANGE), text(25, 102, "guessed slip undone", 11.5, ORANGE)]
    parts += [text(6, 134 + 14 * i, words, 10.5, MUTED) for i, words in enumerate(("Magnitudes per unit", "of redshift, no dust"))]
    filters = [("F555W", "0.53"), ("F814W", "0.80"), ("F115W", "1.15"), ("J", "1.24"), ("F150W", "1.50"), ("F160W", "1.54"), ("F200W", "1.99"), ("K", "2.16"), ("F277W", "2.77")]
    for index, (name, label) in enumerate(filters):
        x = left + 30 + index * 54
        values = [g[name] for g in galaxies]
        parts += [line(x - 8, py(max(values)), x - 8, py(min(values)), BLUE, 5), dot(x - 8, py(values[0]), BLUE, radius=4.5), dot(x + 6, py(published[name]), ORANGE, True, 4.5),
                  f'<path d="M{x + 6:.1f} {py(decoded[name]) - 6:.1f} l6 6 l-6 6 l-6 -6 z" fill="{ORANGE}"/>', text(x, bottom + 15, label, 11, INK, "middle")]
    parts.append(text(right, bottom + 29, "filter, µm", 10.5, MUTED, "end"))
    return picture(208, "Color corrections in nine filters: real Cepheids, the published table, and the table with a guessed slip undone", parts)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, drawing in ((1, draw_spectra()), (2, draw_corrections())):
        page, found = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + drawing + m[2], page, flags=re.S)
        if found != 1:
            raise SystemExit(f"Figure {number}: markers not found")
    report.write_text(page)


if __name__ == "__main__":
    main()
