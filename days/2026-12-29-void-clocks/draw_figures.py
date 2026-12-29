# /// script
# requires-python = ">=3.10"
# ///
"""
draw_figures.py — draws the report's two figures from numbers.json and puts them between the <!-- FIGURE n --> markers
in report.html. No result is typed in here.

Usage:  uv run days/2026-12-29-void-clocks/draw_figures.py     (after calculate.py)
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


def curve(points, colour, width=3):
    return f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in points)}" fill="none" stroke="{colour}" stroke-width="{width}"/>'


def dot(x, y, colour):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{colour}" stroke="white" stroke-width="1.5"/>'


def picture(width, height, label, parts):
    return f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}">' + "".join(parts) + "</svg>"


def draw_rates():
    """Expansion rate against clock reading: one gap, read two ways."""
    left, right, top, bottom = 48, 690, 14, 252
    x = lambda age: left + (age - 9) / 12 * (right - left)
    y = lambda rate: bottom - (rate - 55) / 50 * (bottom - top)
    void = NUMBERS["voids"]["deep_30"]
    age, gap = void["outside_age_billion_years"], void["lead_same_expansion_billion_years"]
    outside_rate = float(NUMBERS["today_rate"])
    void_rate = outside_rate * void["expansion_rate_at_same_age"]
    points = [p for p in NUMBERS["expansion_curves"] if p[0] >= 9]
    parts = []
    for rate in (60, 70, 80, 90, 100):
        parts += [line(left, y(rate), right, y(rate)), text(left - 6, y(rate) + 4, rate, 11, MUTED, "end")]
    for tick in range(10, 21, 2):
        parts += [line(x(tick), bottom, x(tick), bottom + 4, MUTED), text(x(tick), bottom + 17, tick, 11, MUTED, "middle")]
    parts += [curve([(x(a), y(v)) for a, _, v in points if y(v) >= top], BLUE), curve([(x(a), y(o)) for a, o, _ in points], INK),
              line(x(age), y(outside_rate) - 6, x(age), y(void_rate) + 6, BLUE, 2.5, "5 3"),
              line(x(age) + 6, y(outside_rate), x(age + gap) - 6, y(outside_rate), ORANGE, 2.5, "5 3"),
              dot(x(age), y(outside_rate), INK), dot(x(age), y(void_rate), BLUE), dot(x(age + gap), y(outside_rate), ORANGE),
              text(x(age) + 2, y(void_rate) - 52, "Standard: compare at the same clock reading.", 12.5, BLUE, weight="bold"),
              text(x(age) + 2, y(void_rate) - 37, f"The void expands {100 * (void['expansion_rate_at_same_age'] - 1):.0f}% faster.", 12.5, BLUE),
              text(right, y(outside_rate) - 64, "Timescape’s rule: compare at the same expansion rate.", 12.5, ORANGE, "end", "bold"),
              text(right, y(outside_rate) - 49, f"The void clock shows {gap:.1f} billion years more.", 12.5, ORANGE, "end"),
              line(x(age + gap), y(outside_rate) - 42, x(age + gap), y(outside_rate) - 8, ORANGE, 1),
              text(x(9.6), y(103), "centre of a deep void", 12.5, BLUE, weight="bold"), text(x(9.15), y(71.5), "the smooth universe", 12.5, INK, weight="bold"),
              text(x(age), y(outside_rate) + 20, "today", 12, INK, "middle", "bold"),
              text((left + right) / 2, bottom + 34, "What the local clock shows (billion years since the start)", 12, MUTED, "middle"),
              text(right, top + 4, "Expansion rate, km/s/Mpc", 11.5, MUTED, "end")]
    return picture(700, 290, "Expansion rate against clock reading, for a void and for the smooth universe", parts)


def draw_nows():
    """The void clock's lead under each meaning of now, on a log scale."""
    void, compare = NUMBERS["voids"]["deep_30"], NUMBERS["comparison"]
    rows = [("Same time since the start, for free-falling clocks", None, "exactly 0", BLUE),
            ("Same CMB temperature", void["lead_same_cmb_temperature_years"], f"{round(void['lead_same_cmb_temperature_years'], -3):,.0f} years", BLUE),
            ("Same time on the gravity map (day 4)", void["lead_map_time_years"], f"{round(void['lead_map_time_years'], -3):,.0f} years", BLUE),
            ("Same expansion rate, in the same void", void["lead_same_expansion_billion_years"] * 1e9, f"{void['lead_same_expansion_billion_years']:.1f} billion", ORANGE),
            ("Timescape, average clock", compare["timescape_average_gap"] * 1e9, f"{compare['timescape_average_gap']:.1f} billion", ORANGE),
            ("Timescape, void centre", compare["timescape_centre_gap"] * 1e9, f"{compare['timescape_centre_gap']:.1f} billion", ORANGE)]
    left, right, top, step = 300, 610, 8, 25
    x = lambda years: left + (math.log10(years) - 3) / 7 * (right - left)
    bottom = top + step * len(rows)
    parts = []
    for power, name in ((3, "1,000"), (5, "100,000"), (7, "10 million"), (9, "1 billion")):
        parts += [line(x(10**power), top, x(10**power), bottom), text(x(10**power), bottom + 14, name, 10.5, MUTED, "middle")]
    for index, (name, years, words, colour) in enumerate(rows):
        y = top + step * (index + 0.5)
        end = x(years) if years else left
        parts.append(text(left - 10, y + 4, name, 12, INK, "end"))
        if years:
            parts += [line(left, y, end, y, colour, 3), dot(end, y, colour)]
        parts.append(text(end + 9, y + 4, words, 12, colour, weight="bold"))
    parts.append(text((left + right) / 2, bottom + 29, "How far the void clock is ahead, in years (each step is 100 times more)", 11, MUTED, "middle"))
    return picture(700, bottom + 34, "The void clock's lead for six meanings of now", parts)


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, drawing in ((1, draw_rates()), (2, draw_nows())):
        page, found = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda m: m[1] + drawing + m[2], page, flags=re.S)
        if found != 1:
            raise SystemExit(f"Figure {number}: markers not found")
    report.write_text(page)


if __name__ == "__main__":
    main()
