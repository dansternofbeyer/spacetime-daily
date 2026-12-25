"""
draw_figures.py — draws the report's two figures from numbers.json, and puts them between the
<!-- FIGURE n --> markers in report.html. No number is typed in here.

Usage:  python3 days/2026-12-25-size-ledger/draw_figures.py     (after calculate.py)
"""

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUMBERS = json.loads((HERE / "numbers.json").read_text())
EASES, WORSENS, EITHER, DISPUTED = "#1f7a4d", "#b8402a", "#6b7489", "#8a4fb0"
SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def text(x, y, words, size=12, colour="#161b2b", anchor="start", weight="normal"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{colour}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(x1, y1, x2, y2, colour="#ccd3e2", width=1.0, dash=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}"/>'


def power(exponent):
    return {0: "1", 1: "10"}.get(exponent, "10" + str(exponent).translate(SUPERSCRIPT))


def draw_shortfall():
    """Every effect as a fraction of what its mystery needs, on a log scale."""
    need = NUMBERS["fraction_of_need"]
    left, right, low, high = 272, 690, -8, 0
    x = lambda value: left + (math.log10(value) - low) / (high - low) * (right - left)
    groups = [
        ("Expansion-rate disagreement", [
            ("Our gravity well and our motion", need["our_well_and_motion"], WORSENS),
            ("Large-scale gravity around us", need["local_potential"], EITHER),
            ("Supernovae all deep in clusters", need["cluster_wells"], EASES),
            ("Lumpy surroundings (matter flows)", need["local_lumpiness"], EITHER),
            ("Cepheids: stretched periods, colors", need["cepheid_periods_and_colours"], WORSENS)]),
        ("Dark energy", [
            ("Gravity shift on supernova distance", need["potential_on_supernova_brightness"], EITHER),
            ("Lensing: average dimming", need["lensing_mean_dimming"], EASES),
            ("Lumps changing expansion, usual view", need["backreaction"], EITHER),
            ("The same, disputed models", [need["backreaction_disputed_from"], 1], DISPUTED)]),
        ("Dark matter", [
            ("Einstein’s corrections to galaxy orbits", need["corrections_to_galaxy_orbits"], EITHER)])]
    parts, y = [], 20
    bottom = 20 + sum(24 + 20 * len(rows) for _, rows in groups)
    for exponent in range(low, high + 1):
        parts += [line(x(10.0**exponent), 12, x(10.0**exponent), bottom), text(x(10.0**exponent), bottom + 15, power(exponent), 11, "#5a6378", "middle")]
    parts.append(line(right, 8, right, bottom, "#161b2b", 2.5))
    for title, rows in groups:
        y += 12
        parts.append(text(0, y, title, 12.5, "#2454b8", weight="bold"))
        y += 4
        for label, value, colour in rows:
            y += 20
            parts.append(text(10, y - 5, label, 12))
            if isinstance(value, list):
                parts.append(line(x(value[0]), y - 9, x(value[1]), y - 9, colour, 9, "5 3" if colour == DISPUTED else ""))
            else:
                parts += [line(left, y - 9, x(value), y - 9, colour, 1.5), f'<circle cx="{x(value):.1f}" cy="{y - 9}" r="5.5" fill="{colour}"/>']
        y += 8
    parts.append(text(right, bottom + 32, "Size of the effect ÷ size needed. Log scale; the thick line at 1 is “enough”", 11.5, "#5a6378", "end"))
    key_x = 0
    for label, colour, width in [("pushes toward explaining it", EASES, 188), ("pushes the wrong way", WORSENS, 158), ("either way, or random", EITHER, 160), ("disputed", DISPUTED, 60)]:
        parts += [f'<circle cx="{key_x + 6}" cy="{bottom + 50}" r="5" fill="{colour}"/>', text(key_x + 16, bottom + 54, label, 11.5)]
        key_x += width
    return f'<svg viewBox="0 0 700 {bottom + 60}" role="img" aria-label="Each effect as a fraction of the size needed, log scale">' + "".join(parts) + "</svg>"


def draw_adding_up():
    """Same-way pushes grow like N, random ones like the square root of N."""
    adding = NUMBERS["adding_up"]
    left, right, top, bottom = 62, 480, 10, 160
    x = lambda count: left + math.log10(count) / 6 * (right - left)
    y = lambda size: bottom - (math.log10(size) + 5) / 3 * (bottom - top)
    kick, need = 1e-5, NUMBERS["need"]["shared_redshift_shift"]["even_in_redshift"]
    parts = []
    for exponent in range(0, 7):
        parts += [line(x(10**exponent), top, x(10**exponent), bottom), text(x(10**exponent), bottom + 15, power(exponent), 11, "#5a6378", "middle")]
    for exponent in range(-5, -1):
        parts += [line(left, y(10.0**exponent), right, y(10.0**exponent)), text(left - 6, y(10.0**exponent) + 4, power(exponent), 11, "#5a6378", "end")]
    parts += [line(left, y(need), right, y(need), "#161b2b", 2, "6 4"),
              text(right + 8, y(need) + 4, "needed for the Hubble gap", 11.5),
              line(x(1), y(kick), x(1000), y(1e-2), EASES, 3), text(x(80), y(1.6e-3), "all the same way", 11.5, EASES, "end", "bold"),
              line(x(1), y(kick), x(1e6), y(1e-2), EITHER, 3), text(x(2e4), y(1.0e-3) + 14, "random directions", 11.5, EITHER, "start", "bold")]
    for count in (adding["structures_of_100_mpc_to_z0.15"], adding["structures_of_100_mpc_to_cmb"]):
        parts += [f'<circle cx="{x(count):.1f}" cy="{y(kick * count):.1f}" r="5" fill="{EASES}"/>',
                  f'<circle cx="{x(count):.1f}" cy="{y(kick * math.sqrt(count)):.1f}" r="5" fill="{EITHER}"/>']
    parts += [text(right + 8, 80, "Dots: about how many", 11.5), text(right + 8, 95, "structures light crosses", 11.5),
              text(right + 8, 117, f"• {adding['structures_of_100_mpc_to_z0.15']:.0f} from the supernovae", 11.5),
              text(right + 8, 133, f"• {adding['structures_of_100_mpc_to_cmb']:.0f} from the CMB", 11.5),
              text((left + right) / 2, bottom + 31, "Number of pushes of 0.00001 each (log scale)", 11.5, "#5a6378", "middle")]
    return f'<svg viewBox="0 0 700 {bottom + 38}" role="img" aria-label="Sum of many small pushes, same way against random">' + "".join(parts) + "</svg>"


def main():
    report = HERE / "report.html"
    page = report.read_text()
    for number, drawing in ((1, draw_shortfall()), (2, draw_adding_up())):
        page, count = re.subn(rf"(<!-- FIGURE {number} -->).*?(<!-- END {number} -->)", lambda match: match[1] + drawing + match[2], page, flags=re.S)
        if count != 1:
            raise SystemExit(f"Marker for figure {number} not found")
    report.write_text(page)


if __name__ == "__main__":
    main()
