# /// script
# requires-python = ">=3.10"
# ///
"""
draw_figures.py — draws the report's three figures from numbers.json and puts them between the <!-- FIGURE n --> markers
in report.html. No result is typed in here.

Usage:  uv run days/2026-12-30-redshift-errors/draw_figures.py     (after calculate.py)
"""

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
INK, MUTED, GRID, BLUE, ORANGE = "#161b2b", "#5a6378", "#ccd3e2", "#2454b8", "#b8402a"


def text(x, y, words, size=12, colour=INK, anchor="start", weight="normal"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{colour}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(x1, y1, x2, y2, colour=GRID, width=1.0, dash="none"):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}"/>'


def box(x1, x2, y, height, colour):
    return f'<rect x="{min(x1, x2):.1f}" y="{y:.1f}" width="{abs(x2 - x1):.1f}" height="{height}" fill="{colour}"/>'


def dot(x, y, colour):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{colour}" stroke="white" stroke-width="1.5"/>'


def picture(width, height, label, parts):
    return f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}">' + "".join(parts) + "</svg>"


def draw_shifts():
    """Every gravitational shift on one logarithmic scale, against the shift the Hubble gap needs."""
    redshift, void = NUMBERS["redshift"], NUMBERS["voids"]["claimed"]
    changes = redshift["h0_change"]
    left, right, low, high = 250, 590, 1e-6, 1e-2
    place = lambda value: left + (right - left) * math.log(value / low) / math.log(high / low)
    rows = [("Centre of a claimed 300 Mpc void*", void["gravity"], void["h0_change_gravity"], "up to +"),
            ("Our surroundings (95% of places)", 4e-5, changes["our_surroundings_95_percent"], "±"),
            ("Supernovae, if all sat deep in clusters", 3.3e-5, changes["supernovae_deep_in_clusters"], "up to +"),
            ("Wells changing while light crosses", 6.5e-6, changes["changing_wells_on_the_way"], "±"),
            ("Our own well and motion", 2.1e-6, abs(changes["our_well_and_motion"]), "−")]
    parts, bottom = [], 40 + 27 * len(rows)
    for power, label in ((-6, "1 in a million"), (-5, "10"), (-4, "100"), (-3, "1,000"), (-2, "10,000")):
        parts += [line(place(10.0**power), 30, place(10.0**power), bottom), text(place(10.0**power), bottom + 14, label, 10.5, MUTED, "middle")]
    need = place(redshift["need_real_shift"])
    parts += [line(need, 24, need, bottom, ORANGE, 2.5), text(need, 16, "needed for the Hubble gap", 12, ORANGE, "middle", "bold")]
    for index, (name, size, change, sign) in enumerate(rows):
        y = 52 + 27 * index
        shown = f"{sign}{change:.2f}" if change >= 0.01 else f"{sign}{change:.3f}"
        parts += [text(left - 10, y + 4, name, 12, INK, "end"), line(left, y, place(size), y, BLUE, 3), dot(place(size), y, BLUE),
                  text(690, y + 4, shown, 12, BLUE, "end", "bold")]
    parts += [text(690, 36, "H0 moves by", 11, MUTED, "end"), text((left + right) / 2, bottom + 30, "Shift of redshift, in millionths (each step is 10 times more)", 11, MUTED, "middle")]
    return picture(700, bottom + 36, "Gravitational redshift shifts against the shift needed", parts)


def draw_splits():
    """The same redshift, built two ways. The axis starts far from zero, because gravity's part is small."""
    case = NUMBERS["splits"]["matter_only"]
    left, right, low, high = 190, 660, 0.100, 0.113
    place = lambda value: left + (right - left) * (value - low) / (high - low)
    parts = []
    for tick in range(100, 114, 2):
        parts += [line(place(tick / 1000), 22, place(tick / 1000), 124), text(place(tick / 1000), 138, f"{tick / 1000:.3f}", 10.5, MUTED, "middle")]
    for index, (key, name, detail) in enumerate((("us", "We are the centre", "light falls to us: blueshift"), ("galaxy", "The galaxy is the centre", "light climbs out: redshift"))):
        y, split = 32 + 48 * index, case[key]
        parts += [text(left - 10, y + 12, name, 12, INK, "end", "bold"), text(left - 10, y + 27, detail, 10.5, MUTED, "end"),
                  box(left, place(split["motion"]), y, 14, BLUE), text(left + 8, y + 11, f"motion {split['motion']:.4f}", 11, "white", weight="bold"),
                  box(place(split["motion"]), place(split["total"]), y + 17, 14, ORANGE)]
        end = min(place(split["motion"]), place(split["total"])) if split["gravity"] > 0 else max(place(split["motion"]), place(split["total"]))
        parts.append(text(end - 6 if split["gravity"] > 0 else end + 6, y + 28, f"gravity {'+' if split['gravity'] > 0 else '−'}{abs(split['gravity']):.4f}", 11, ORANGE,
                          "end" if split["gravity"] > 0 else "start", "bold"))
    exact = place(case["exact"])
    parts += [line(exact, 18, exact, 124, INK, 2, "5 3"), text(exact, 12, f"what the expansion gives: {case['exact']:.4f}", 11.5, INK, "middle", "bold"),
              text((left + right) / 2, 153, "Redshift of one galaxy (the axis starts at 0.100, not at zero)", 11, MUTED, "middle")]
    return picture(700, 158, "One redshift split into motion and gravity in two ways", parts)


def draw_range():
    """If one shared shift made the gap, adding farther supernovae would lower H0. Published: it doesn't."""
    test = NUMBERS["range_test"]
    left, right, low, high = 250, 640, -3.5, 1.5
    place = lambda value: left + (right - left) * (value - low) / (high - low)
    parts = [box(place(test["published_band_by_eye"][0]), place(test["published_band_by_eye"][1]), 48, 20, "#dfe6f6")]
    for tick in range(-3, 2):
        parts += [line(place(tick), 10, place(tick), 76, INK if tick == 0 else GRID), text(place(tick), 90, f"{'+' if tick > 0 else '−' if tick < 0 else ''}{abs(tick)}", 10.5, MUTED, "middle")]
    seen, error = test["h0_change_published_by_eye"], test["published_error_by_eye"]
    parts += [text(left - 10, 30, "If one shared shift made the gap", 12, INK, "end"), line(place(0), 26, place(test["h0_change_predicted"]), 26, ORANGE, 3), dot(place(test["h0_change_predicted"]), 26, ORANGE),
              text(place(test["h0_change_predicted"]) + 10, 19, f"−{abs(test['h0_change_predicted']):.1f}", 12, ORANGE, "start", "bold"),
              text(left - 10, 62, "Real supernovae (published)", 12, INK, "end"), line(place(seen - error), 58, place(seen + error), 58, BLUE, 2.5), dot(place(seen), 58, BLUE),
              text(place(test["published_band_by_eye"][1]) + 8, 62, f"+{seen:.1f}", 12, BLUE, "start", "bold"),
              text((left + right) / 2, 105, "Change of H0, in km/s/Mpc, when supernovae from z = 0.15 to 0.59 are added", 11, MUTED, "middle")]
    return picture(700, 110, "Predicted and published change of H0 when farther supernovae are added", parts)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, drawing in ((1, draw_shifts()), (2, draw_splits()), (3, draw_range())):
        page, found = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + drawing + m[2], page, flags=re.S)
        if found != 1:
            raise SystemExit(f"Figure {number}: markers not found")
    report.write_text(page)


if __name__ == "__main__":
    main()
