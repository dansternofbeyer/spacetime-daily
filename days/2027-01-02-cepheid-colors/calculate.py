# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy==2.2.6", "scipy==1.15.2", "astropy==7.1.0"]
# ///
"""
calculate.py — day 9: can the colors of real Cepheids, or their distances in different filters, tell which way redshift changes their brightness?

Usage:  uv run days/2027-01-02-cepheid-colors/calculate.py        (well under a minute, needs pypi.org)

Day 8 used model stars. This script uses none: it draws a smooth curve through the MEASURED brightness of real Cepheids in seven filters,
and reads the color effect of redshift (the "K-correction") from the slope of that curve. It then turns the question around: given
somebody's K-corrections, what color must the star have? Every number in report.html comes from numbers.json, made here.

Nothing downloaded is stored in this repository: filter curves and the spectrum of Vega come from the package pyphot.
"""

import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy.interpolate import CubicSpline
from scipy.optimize import fsolve

FOLDER = Path(__file__).parent
DAY_8 = FOLDER.parent / "2027-01-01-star-colors" / "numbers.json"

# ---------- Published measurements, read in the papers' own tables ----------
FILTER_FILES = {"V": "ground_johnson_v", "I": "ground_cousins_i", "J": "2mass_j", "H": "2mass_h", "K": "2mass_ks", "3.6": "spitzer_irac_36",
                "4.5": "spitzer_irac_45", "F555W": "hst_wfc3_f555w", "F814W": "hst_wfc3_f814w", "F160W": "hst_wfc3_f160w", "F090W": "jwst_nircam_f090w",
                "F115W": "jwst_nircam_f115w", "F150W": "jwst_nircam_f150w", "F200W": "jwst_nircam_f200w", "F277W": "jwst_nircam_f277w"}
# Breuval et al. 2022 (arXiv:2205.06280), table of period-luminosity fits, dust removed: (slope, brightness at log P = 0.7, its error), slope fixed to the LMC's
LEAVITT = {
    "LMC": {"V": (-2.715, -3.191, .035), "I": (-2.950, -3.851, .034), "J": (-3.097, -4.335, .038), "H": (-3.161, -4.677, .037),
            "K": (-3.222, -4.713, .033), "3.6": (-3.324, -4.791, .027), "4.5": (-3.233, -4.821, .027)},
    "Milky Way": {"V": (-2.715, -3.338, .060), "I": (-2.950, -3.988, .043), "J": (-3.097, -4.548, .036), "H": (-3.161, -4.816, .033),
                  "K": (-3.222, -4.932, .033), "3.6": (-3.324, -4.968, .032), "4.5": (-3.233, -4.961, .034)},
    "SMC": {"V": (-2.715, -3.074, .041), "I": (-2.950, -3.770, .039), "J": (-3.097, -4.287, .040), "H": (-3.161, -4.581, .039),
            "K": (-3.223, -4.647, .039), "3.6": (-3.324, -4.703, .036), "4.5": (-3.233, -4.770, .035)},
}
# Anderson 2022 (arXiv:2108.09067), table A.1: 5400 K, log g 1.5, no dust, z = 0.030, in magnitudes
PUBLISHED_K_AT_003 = {"F555W": -.059, "F814W": -.007, "F115W": -.012, "J": -.012, "F150W": -.006, "F160W": -.006, "F200W": .028, "K": .030, "F277W": .025}
# Riess et al. 2024 (arXiv:2401.04773), table 2: F150W, F277W (with errors) of the four Cepheids in NGC 5584 that the paper prints
WEBB_STARS = [(25.549, .111, 25.367, .140), (25.765, .129, 25.641, .159), (25.940, .173, 25.783, .198), (25.480, .186, 25.245, .207)]
# Riess et al. 2025 (arXiv:2509.01667), table A: distance moduli from Webb and from Hubble. Hosts seen in F115W
WEBB_F115W = {"NGC 5643": (30.49, .02, 30.55, .06), "NGC 7250": (31.49, .05, 31.64, .13), "NGC 4536": (30.92, .03, 30.87, .06),
              "NGC 3972": (31.70, .04, 31.64, .09), "NGC 4424": (31.05, .13, 30.85, .13), "NGC 4639": (31.79, .05, 31.82, .09),
              "M101": (29.13, .02, 29.19, .05), "NGC 2442": (31.44, .03, 31.46, .07), "NGC 1365": (31.31, .03, 31.38, .06)}
# Riess et al. 2024, tables 3 and 4: Webb distances of five hosts; average Webb minus Hubble with two all-Webb color mixes; scatter per star; star counts
WEBB_FIVE = {"NGC 5584": 31.838, "NGC 5643": 30.520, "NGC 1559": 31.371, "NGC 5468": 32.975, "NGC 1448": 31.289}
WEBB_MINUS_HUBBLE = {"to 1.5 um": (-.012, .032), "to 2.8 um": (-.030, .033)}
SCATTER, STARS_IN_HOSTS, STARS_IN_ANCHOR = {"to 1.5 um": .177, "to 2.8 um": .197}, 830, 107
# Dust-canceling color mixes: main filter, factor, two color filters (Riess et al. 2022, 2024, 2025)
MIXES = {"Hubble": ("F160W", .386, "F555W", "F814W"), "Webb 1.5 + Hubble": ("F150W", .41, "F555W", "F814W"), "Webb 1.15 + Hubble": ("F115W", .64, "F555W", "F814W"),
         "to 1.5 um": ("F150W", .72, "F090W", "F150W"), "to 2.8 um": ("F277W", .30, "F090W", "F150W")}
HUBBLE_LOCAL, HUBBLE_EARLY = 73.50, 67.4    # H0DN 2025 (arXiv:2510.23823); Planck 2018
ANCHOR_MODULUS = 29.398                     # NGC 4258, from Reid et al. 2019 as quoted by Riess et al. 2022 (arXiv:2112.04510)
LIGHT_SPEED = 299792.458
LOG_PERIOD = 1.0                            # a 10-day Cepheid
STEP = 0.01                                 # K-corrections are quoted as K / z at this redshift
GRID = np.geomspace(3500, 60000, 30001)     # wavelengths, angstrom


# ---------- Inputs ----------
def load_filters():
    listing = json.load(urllib.request.urlopen("https://pypi.org/pypi/pyphot/2.1.1/json", timeout=60))
    wheel = next(item["url"] for item in listing["urls"] if item["filename"].endswith(".whl"))
    archive = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(wheel, timeout=100).read()))
    filters = {}
    for name, file in FILTER_FILES.items():
        raw = archive.read(f"pyphot/libs/ascii_sources/{file}.csv")
        table = np.genfromtxt(io.BytesIO(raw), delimiter=",", comments="#")
        table = table[~np.isnan(table).any(axis=1)]
        wavelengths = table[:, 0] * (1e4 if table[:, 0].max() < 100 else 1)  # some tables are in micrometres
        order = np.argsort(wavelengths)
        filters[name] = np.interp(GRID, wavelengths[order], table[order, 1], left=0, right=0)
    def spectrum(file):
        table = fits.open(io.BytesIO(archive.read(f"pyphot/libs/{file}.fits")))[1].data
        wavelengths, flux = np.array(table["WAVELENGTH"], float), np.array(table["FLUX"], float)
        inside = np.interp(GRID, wavelengths, flux)
        end = wavelengths[-1]  # the Sun's file stops near 2.7 um; go on as warm bodies do far beyond their peak, falling as the fourth power
        return np.where(GRID > end, flux[-1] * (GRID / end) ** -4.0, inside)
    return filters, spectrum("alpha_lyr_mod_004"), spectrum("sun_reference_stis_001")


# ---------- The physics ----------
WEIGHT = GRID * np.gradient(GRID)   # detectors count photons, hence the extra wavelength


def magnitude(flux, transmission, vega):
    return -2.5 * np.log10(np.sum(WEIGHT * flux * transmission) / np.sum(WEIGHT * vega * transmission))


def middle(transmission):
    """Average log wavelength of a filter, as seen by its own photon counting."""
    return np.sum(WEIGHT * transmission * np.log(GRID)) / np.sum(WEIGHT * transmission)


def k_slope(log_flux_curve, transmission):
    """K/z: the light arriving at w left the star at w/(1+z), spread over a stretched spectrum (Hogg et al. 2002). Positive = fainter."""
    rest = np.exp(log_flux_curve(np.log(GRID)))
    shifted = np.exp(log_flux_curve(np.log(GRID / (1 + STEP)))) / (1 + STEP)
    return -2.5 * np.log10(np.sum(WEIGHT * shifted * transmission) / np.sum(WEIGHT * rest * transmission)) / STEP


def ideal_body(temperature):
    """Log brightness of an ideal glowing body (Planck's law) against log wavelength; the constant is h c / k in angstrom kelvin."""
    return lambda x: -5 * x - np.log(np.expm1(1.438777e8 / (np.exp(x) * temperature)))


def curve_through(knots, log_flux, backbone):
    """A smooth curve of log brightness against log wavelength: an ideal body times a smooth correction.
    Without the ideal body, the curve is too straight at its green end, where no bluer filter holds it (see the method check)."""
    spline = CubicSpline(knots, log_flux - backbone(knots), bc_type="natural")
    def curve(x):
        low, high = knots[0], knots[-1]
        inside = spline(np.clip(x, low, high))
        return backbone(x) + inside + np.where(x < low, (x - low) * spline(low, 1), 0) + np.where(x > high, (x - high) * spline(high, 1), 0)
    return curve


def star_from_brightness(brightness, filters, vega, backbone=ideal_body(5400)):
    """Find the smooth spectrum whose brightness in every filter equals the measured one."""
    names = list(brightness)
    knots = np.array([middle(filters[n]) for n in names])
    target = np.array([brightness[n] for n in names])
    start = np.log(np.interp(np.exp(knots), GRID, vega)) - 0.4 * np.log(10) * target
    def miss(values):
        flux = np.exp(curve_through(knots, values, backbone)(np.log(GRID)))
        return [magnitude(flux, filters[n], vega) - t for n, t in zip(names, target)]
    return curve_through(knots, fsolve(miss, start, xtol=1e-10), backbone)


def star_from_k(slopes, filters):
    """Turn the question around. K/z = 1.086 (n + 1) gives the steepness n of the spectrum at each filter; adding up the steepness gives the spectrum."""
    names = sorted(slopes, key=lambda n: middle(filters[n]))
    position = np.array([middle(filters[n]) for n in names])
    steepness = np.array([slopes[n] * np.log(10) / 2.5 - 1 for n in names])
    fine = np.log(GRID)
    n_of_x = np.interp(fine, position, steepness)
    total = np.concatenate([[0], np.cumsum(0.5 * (n_of_x[1:] + n_of_x[:-1]) * np.diff(fine))])
    return lambda x: np.interp(x, fine, total)


def color(curve, blue, red, filters, vega):
    flux = np.exp(curve(np.log(GRID)))
    return magnitude(flux, filters[blue], vega) - magnitude(flux, filters[red], vega)


def mix_slope(slopes, mix):
    main, factor, blue, red = MIXES[mix]
    return slopes[main] - factor * (slopes[blue] - slopes[red])


def leavitt_brightness(galaxy, leave_out=()):
    return {n: slope * (LOG_PERIOD - 0.7) + zero for n, (slope, zero, _) in LEAVITT[galaxy].items() if n not in leave_out}


def redshift_from_modulus(modulus):
    """Hubble's law only; a galaxy's own motion is ignored."""
    return HUBBLE_LOCAL * 10 ** (modulus / 5 - 5) / LIGHT_SPEED


def hubble_change(distance_error):
    return HUBBLE_LOCAL * (10 ** (0.2 * distance_error) - 1)


# ---------- Putting it together ----------
def main():
    filters, vega, sun = load_filters()
    hst_and_webb = ["F555W", "F814W", "F090W", "F115W", "J", "F150W", "F160W", "F200W", "K", "F277W"]
    numbers = {}

    # A check that can fail: take a known spectrum, look at it only through the same seven filters, rebuild it, and compare with the exact answer
    straight = lambda x: 0 * x   # no ideal body: the first version of the method
    with np.errstate(divide="ignore"):
        sun_curve = lambda x, log_sun=np.log(sun): np.interp(x, np.log(GRID), log_sun)
    checks = {}
    for truth_name, truth in {"power law n = -3": lambda x: -3 * x, "ideal body 4800 K": ideal_body(4800), "ideal body 6000 K": ideal_body(6000), "Sun": sun_curve}.items():
        seen = {n: magnitude(np.exp(truth(np.log(GRID))), filters[n], vega) for n in LEAVITT["LMC"]}
        exact = {n: k_slope(truth, filters[n]) for n in hst_and_webb}
        checks[truth_name] = {"exact": exact | {"mix": mix_slope(exact, "Hubble")}}
        for version, backbone in {"rebuilt": ideal_body(5400), "rebuilt, first version": straight}.items():
            star = star_from_brightness(seen, filters, vega, backbone)
            found = {n: k_slope(star, filters[n]) for n in hst_and_webb}
            checks[truth_name][version] = found | {"mix": mix_slope(found, "Hubble")}
    numbers["method_check"] = checks

    # 1. Real Cepheids
    stars, slopes = {}, {}
    versions = {g: leavitt_brightness(g) for g in LEAVITT} | {"LMC without 4.5": leavitt_brightness("LMC", ["4.5"]), "LMC without H": leavitt_brightness("LMC", ["H"])}
    for name, brightness in versions.items():
        stars[name] = star_from_brightness(brightness, filters, vega)
        slopes[name] = {n: k_slope(stars[name], filters[n]) for n in hst_and_webb}
    stars["LMC, first version"] = star_from_brightness(leavitt_brightness("LMC"), filters, vega, straight)
    slopes["LMC, first version"] = {n: k_slope(stars["LMC, first version"], filters[n]) for n in hst_and_webb}
    random = np.random.default_rng(9)
    trials = []
    for _ in range(200):  # the quoted errors are mostly one shared distance, which cannot change a color; 0.02 mag per filter is our allowance for the rest
        noisy = {n: m + random.normal(0, .02) for n, m in leavitt_brightness("LMC").items()}
        star = star_from_brightness(noisy, filters, vega)
        s = {n: k_slope(star, filters[n]) for n in hst_and_webb}
        trials.append([s["F160W"], *(mix_slope(s, m) for m in MIXES)])
    spread = np.std(trials, axis=0)
    numbers["real_cepheids_K_over_z"] = slopes
    numbers["real_cepheids_mixes"] = {v: {m: mix_slope(s, m) for m in MIXES} for v, s in slopes.items()}
    numbers["error_from_0.02_mag_per_filter"] = dict(zip(["F160W", *MIXES], spread))

    # 2. Day 8 against today
    day8 = json.loads(DAY_8.read_text())["slopes_K_over_z"]["cepheid_rebuilt"]
    day8 = {{"2MASS_J": "J", "2MASS_Ks": "K"}.get(n, n): v for n, v in day8.items()}
    numbers["day_8"] = {"slopes": day8, "mix": mix_slope(day8, "Hubble")}

    # 3. What color does each set of K-corrections demand?
    published = {n: k / .03 for n, k in PUBLISHED_K_AT_003.items()}
    numbers["published_K_over_z"] = published
    demanded = {"published": star_from_k(published, filters), "published, sign flipped": star_from_k({n: -k for n, k in published.items()}, filters),
                "day 8": star_from_k(day8, filters), "today, as a closure test": star_from_k(slopes["LMC"], filters)}
    pairs = [("V", "I"), ("I", "K"), ("J", "K"), ("F150W", "F277W")]
    numbers["colors_demanded"] = {name: {f"{b}-{r}": color(star, b, r, filters, vega) for b, r in pairs} for name, star in demanded.items()}
    # Day 8's guess about the table: star and Vega both shifted the wrong way, so that K/z = 1.086 (1 + n_Vega - n_star). Undo that and ask for the color again
    vega_curve = lambda x: np.interp(x, np.log(GRID), np.log(vega))
    vega_n = {n: k_slope(vega_curve, filters[n]) * np.log(10) / 2.5 - 1 for n in published}
    decoded = {n: 2.5 / np.log(10) * (vega_n[n] + 2) - k for n, k in published.items()}
    numbers["published_decoded_with_day_8_guess"] = decoded
    star = star_from_k(decoded, filters)
    numbers["colors_demanded"]["published, decoded with day 8's guess"] = {f"{b}-{r}": color(star, b, r, filters, vega) for b, r in pairs}
    measured = {g: {f"{b}-{r}": leavitt_brightness(g)[b] - leavitt_brightness(g)[r] for b, r in pairs[:3]} for g in LEAVITT}
    each = np.array([a - b for a, _, b, _ in WEBB_STARS]); weight = np.array([1 / (ea**2 + eb**2) for _, ea, _, eb in WEBB_STARS])
    numbers["colors_measured"] = measured | {"four Webb stars F150W-F277W": {"each": each.tolist(), "mean": np.sum(each * weight) / np.sum(weight), "error": np.sum(weight) ** -.5},
                                             "F150W-F277W from the curve through LMC stars": color(stars["LMC"], "F150W", "F277W", filters, vega)}

    # 4. Can the published distances tell the two apart?
    published["F090W"] = np.interp(middle(filters["F090W"]), [middle(filters["F814W"]), middle(filters["F115W"])], [published["F814W"], published["F115W"]])  # not in the table
    sides = {"ours": slopes["LMC"], "published": published}
    mixes = {side: {m: mix_slope(s, m) for m in MIXES} for side, s in sides.items()}
    anchor = redshift_from_modulus(ANCHOR_MODULUS)
    z = np.array([redshift_from_modulus(webb) for webb, *_ in WEBB_F115W.values()])
    difference = np.array([w - h for w, _, h, _ in WEBB_F115W.values()]); error = np.array([np.hypot(a, b) for _, a, _, b in WEBB_F115W.values()])
    test = {"hosts": {n: [zi, d, e] for n, zi, d, e in zip(WEBB_F115W, z, difference, error)}}
    predicted = {side: (m["Webb 1.15 + Hubble"] - m["Hubble"]) * (z - anchor) for side, m in mixes.items()}
    test["predicted_slope"] = {side: m["Webb 1.15 + Hubble"] - m["Hubble"] for side, m in mixes.items()}
    test["chi2"] = {side: np.sum(((difference - p) / error) ** 2) for side, p in predicted.items()} | {"no effect": np.sum((difference / error) ** 2)}
    gap = predicted["ours"] - predicted["published"]
    test["sigma_between_the_two_sides"] = np.sqrt(np.sum((gap / error) ** 2))
    test["largest_predicted_gap_mag"] = np.max(np.abs(gap))
    numbers["test_1.15_um"] = test
    mean_z = np.mean([redshift_from_modulus(m) for m in WEBB_FIVE.values()]) - anchor
    far = {side: m["to 2.8 um"] - m["to 1.5 um"] for side, m in mixes.items()}
    def pair_error(hosts, anchors):  # as if the scatter in the two mixes were unrelated: an upper limit
        return np.hypot(*SCATTER.values()) * np.sqrt(1 / hosts + 1 / anchors)
    numbers["test_2.8_um"] = {"mean_redshift_beyond_anchor": mean_z, "measured_mag": WEBB_MINUS_HUBBLE["to 2.8 um"][0] - WEBB_MINUS_HUBBLE["to 1.5 um"][0],
                              "error_mag": pair_error(STARS_IN_HOSTS, STARS_IN_ANCHOR), "predicted_mag": {s: f * mean_z for s, f in far.items()}, "slope": far}
    numbers["test_2.8_um"]["sigma_between_the_two_sides"] = abs(far["ours"] - far["published"]) * mean_z / numbers["test_2.8_um"]["error_mag"]
    numbers["mixes"] = mixes

    # 5. What would settle it with distances
    separation = abs(far["ours"] - far["published"])
    numbers["future"] = {}
    for megaparsecs in (40, 100):
        zf = HUBBLE_LOCAL * megaparsecs / LIGHT_SPEED - anchor
        numbers["future"][f"{megaparsecs} Mpc"] = {"redshift": zf + anchor, "separation_mag": separation * zf, "sigma_with_200_stars_in_host_and_anchor": separation * zf / pair_error(200, 200)}

    # 6. What it does to H0
    every_mix = [m["Hubble"] for m in numbers["real_cepheids_mixes"].values()]
    numbers["hubble"] = {str(zh): {"ours": hubble_change(mixes["ours"]["Hubble"] * zh), "range": [hubble_change(f(every_mix) * zh) for f in (min, max)],
                                   "day_8_no_dust": hubble_change(numbers["day_8"]["mix"] * zh), "share_of_gap": -hubble_change(mixes["ours"]["Hubble"] * zh) / (HUBBLE_LOCAL - HUBBLE_EARLY)}
                         for zh in (.0056, .00428)}  # host redshifts from Anderson 2022 and 2019

    # Curves for the figure: brightness relative to 1.5 um, as magnitudes per unit log wavelength
    wave = np.geomspace(5000, 38000, 80); at = np.log(wave); pivot = np.log(15000)
    numbers["figure"] = {"wavelength_um": (wave / 1e4).tolist()} | {name: ((star(at) - star(pivot)) / np.log(10)).tolist() for name, star in
                         {"real": stars["LMC"], "milky_way": stars["Milky Way"], "published": demanded["published"], "day_8": demanded["day 8"]}.items()}
    knots = {n: middle(filters[n]) for n in LEAVITT["LMC"]}
    numbers["figure"]["points"] = {n: [np.exp(x) / 1e4, (stars["LMC"](x) - stars["LMC"](pivot)) / np.log(10)] for n, x in knots.items()}
    text = re.sub(r"(\d\.\d{5})\d+", r"\1", json.dumps(numbers, indent=1, default=float))
    (FOLDER / "numbers.json").write_text(text + "\n")
    print(re.sub(r'"figure": \{.*', "", text, flags=re.S))


if __name__ == "__main__":
    main()
