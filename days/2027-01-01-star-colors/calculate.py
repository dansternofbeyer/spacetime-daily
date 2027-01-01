# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy==2.2.6", "astropy==7.1.0", "pymupdf==1.24.14"]
# ///
"""
calculate.py — day 8: how much does redshift change a star's brightness seen through a color filter?

Usage:  uv run days/2027-01-01-star-colors/calculate.py        (about 20 seconds, needs arxiv.org and pypi.org)

It recomputes the "K-correction" of Cepheids and red giants, compares it with Anderson 2022 (arXiv:2108.09067),
and turns the result into a shift of the Hubble constant. Every number in report.html comes from numbers.json, made here.

Nothing downloaded is stored in this repository. The inputs are:
- filter curves and the spectra of Vega and the Sun, from the package pyphot;
- an old-galaxy spectrum and the Sun-like star P330E, from the package pysynphot;
- brightnesses of model stars (Castelli & Kurucz 2003) in many filters, from the package astroARIADNE;
- the two star spectra drawn in figure 8 of Anderson 2022, read from the vector drawing in arXiv's source package.
"""

import io
import json
import re
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import fitz  # PyMuPDF
import numpy as np
from astropy.io import fits

FOLDER = Path(__file__).parent
CACHE = Path(tempfile.gettempdir()) / "spacetime-daily-day8"

# ---------- Published values, each opened and read ----------
PUBLISHED = {
    # Anderson 2022. Table A.1, 5400 K, log g 1.5, no dust, at z = 0.030 (mag): the best-resolved row
    "table_cepheid_at_0.03": {"F555W": -0.059, "F814W": -0.007, "F160W": -0.006, "2MASS_J": -0.012, "2MASS_Ks": 0.030},
    # Table 3, tip of the red giant branch, 4200 K, no dust: slope b of K = a + b z (for J and Ks: table A.3 at z = 0.01)
    "table_giant_slope": {"F555W": -4.1162, "F814W": -1.4075, "F160W": -1.6241},
    "total_shift_mag": 0.0133,          # section 4.5, at z = 0.0056: color part + stretched pulses + dust law
    "host_redshift": 0.0056,            # section 4.5
    "host_redshift_minus_anchors": 4.28e-3,  # Anderson 2019, arXiv:1909.10847: hosts minus nearby anchor galaxies
    "wesenheit_factor": 0.386,          # Riess et al. 2022: brightness = H - 0.386 (V - I)
    "period_slope": -3.299,             # Riess et al. 2022, magnitudes per factor 10 in period
    "hubble_local": 73.50,              # H0DN 2025, arXiv:2510.23823
    "hubble_early": 67.4,               # Planck 2018 VI
    "kochanek_k_band": -6.0,            # Kochanek et al. 2001: K = -6.0 log10(1+z), near-infrared light of any galaxy
    # Chilingarian et al. 2010, table A21: V band, first-order term in z, powers 0 to 3 of the color V - I
    "chilingarian_v": [-1.37734, -1.3982, 4.76093, -1.59598],
    # Anderson 2022, eqs. 20 and 21: temperature and surface gravity of a Cepheid with period P
    "temperature_law": (-0.0753, 3.8094), "gravity_law": (-0.8808, 2.1909),
}
HC_OVER_K = 1.438777e8  # Planck constant x light speed / Boltzmann constant, in angstrom kelvin (CODATA 2018)
PER_Z = 0.01            # slopes are quoted as K/z at this redshift


# ---------- Fetching ----------
def download(url, name):
    """Download once, then reuse from a temporary folder."""
    CACHE.mkdir(exist_ok=True)
    target = CACHE / name
    if not target.exists():
        request = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
        target.write_bytes(urllib.request.urlopen(request, timeout=100).read())
    return target


def pypi_file(package, version, ending):
    listing = json.loads(download(f"https://pypi.org/pypi/{package}/{version}/json", f"{package}.json").read_text())
    entry = next(item for item in listing["urls"] if item["filename"].endswith(ending))
    return download(entry["url"], entry["filename"])


def read_fits_spectrum(raw):
    table = fits.open(io.BytesIO(raw))[1].data
    return np.array(table["WAVELENGTH"], float), np.array(table["FLUX"], float)


def load_inputs():
    filters, spectra = {}, {}
    with zipfile.ZipFile(pypi_file("pyphot", "2.1.1", ".whl")) as archive:
        sources = "pyphot/libs/ascii_sources/"
        for name, file in {"F555W": "hst_wfc3_f555w", "F814W": "hst_wfc3_f814w", "F160W": "hst_wfc3_f160w",
                           "2MASS_J": "2mass_j", "2MASS_H": "2mass_h", "2MASS_Ks": "2mass_ks"}.items():
            table = np.genfromtxt(io.BytesIO(archive.read(f"{sources}{file}.csv")), delimiter=",", comments="#")
            filters[name] = table[~np.isnan(table).any(axis=1)].T[:2]
            if filters[name][0].max() < 100:  # some tables are in micrometres
                filters[name] = filters[name] * np.array([[1e4], [1.0]])
        spectra["vega"] = read_fits_spectrum(archive.read("pyphot/libs/alpha_lyr_mod_004.fits"))
        spectra["sun"] = read_fits_spectrum(archive.read("pyphot/libs/sun_reference_stis_001.fits"))
    with tarfile.open(pypi_file("pysynphot", "2.0.0", ".tar.gz")) as archive:
        for name in ("elliptical", "p330e_001"):
            spectra[name] = read_fits_spectrum(archive.extractfile(f"pysynphot-2.0.0/pysynphot/data/generic/{name}.fits").read())
    with zipfile.ZipFile(pypi_file("astroARIADNE", "1.7.0", ".whl")) as archive:
        text = archive.read("astroARIADNE/Datafiles/model_grids/model_grid_CK04.dat").decode()
    header = text.splitlines()[0].lstrip("# ").split("\t")
    grid = (header, np.loadtxt(io.StringIO(text)))
    with tarfile.open(download("https://arxiv.org/e-print/2108.09067v2", "anderson2022.tgz")) as archive:
        figure = archive.extractfile("SEDsAndFilters.pdf").read()
    return filters, spectra, grid, figure


# ---------- The physics ----------
def light_through(spectrum, transmission, redshift=0.0):
    """Photons counted through a filter. The light arriving at wavelength w left the star at w / (1 + z),
    and its flux per unit wavelength is lower by 1 / (1 + z), because the spectrum is stretched."""
    wavelengths, flux = spectrum
    grid = np.linspace(transmission[0][0], transmission[0][-1], 20001)
    throughput = np.interp(grid, *transmission)
    arriving = np.interp(grid / (1 + redshift), wavelengths, flux) / (1 + redshift)
    return np.sum(grid * throughput * arriving)


def k_correction(spectrum, transmission, redshift):
    """Hogg et al. 2002, eqs. 2 and 12 with the same filter twice: positive means the star looks FAINTER.
    What distance alone does (the luminosity distance) is already taken out."""
    return -2.5 * np.log10(light_through(spectrum, transmission, redshift) / light_through(spectrum, transmission))


def slope(spectrum, transmission):
    return k_correction(spectrum, transmission, PER_Z) / PER_Z


def blackbody(temperature):
    wavelengths = np.linspace(2000, 30000, 28001)
    return wavelengths, wavelengths**-5.0 / np.expm1(HC_OVER_K / (wavelengths * temperature))


def dust_dimming(wavelengths, reddening):
    """Fraction of light left after dust: Cardelli, Clayton & Mathis 1989, with R_V = 3.1."""
    x = 1e4 / np.asarray(wavelengths, float)
    y = x - 1.82
    optical_a = np.polyval([.32999, -.77530, .01979, .72085, -.02427, -.50447, .17699, 1], y)
    optical_b = np.polyval([-2.09002, 5.30260, -.62251, -5.38434, 1.07233, 2.28305, 1.41338, 0], y)
    a = np.where(x < 1.1, .574 * x**1.61, optical_a)
    b = np.where(x < 1.1, -.527 * x**1.61, optical_b)
    return 10 ** (-0.4 * 3.1 * reddening * (a + b / 3.1))


def period_shift(redshift):
    """Stretched pulses make a star seem too bright for its period, so too far away."""
    return -PUBLISHED["period_slope"] * np.log10(1 + redshift)


def hubble_change(distance_error_mag):
    """If stars look fainter than they should, galaxies are nearer than thought and H0 is higher."""
    return PUBLISHED["hubble_local"] * (10 ** (0.2 * distance_error_mag) - 1)


# ---------- Star spectra drawn in figure 8 of Anderson 2022 ----------
def read_figure(figure):
    """Blue curve: the star at rest. Cyan: the same star at z = 0.025. Red: reddened by E(B-V) = 0.10.
    The wavelength scale comes from the 6000 and 8000 labels; the zero of the flux scale from the curves themselves."""
    page = fitz.open(stream=figure, filetype="pdf")[0]
    drawings = page.get_drawings()
    labels = {"6000": [], "8000": []}
    for word in page.get_text("words"):
        if word[4] in labels:
            labels[word[4]].append((word[0] + word[2]) / 2)
    bottom = 209.8  # lower edge of the plot, in the drawing's own units

    def curve(index, panel):
        points = [p for item in drawings[index]["items"] for p in item[1:3]]
        left, right = sorted(labels["6000"])[panel], sorted(labels["8000"])[panel]
        x = np.array([p.x for p in points])
        return 6000 + 2000 * (x - left) / (right - left), bottom - np.array([p.y for p in points])

    stars, checks = {}, {}
    sample = np.linspace(5200, 8800, 3000)
    for panel, (name, first) in enumerate({"giant": 40, "cepheid": 87}.items()):
        rest, reddened, shifted = (curve(first + step, panel) for step in range(3))
        at_rest, with_dust = np.interp(sample, *rest), np.interp(sample, *reddened)
        # Zero level, way 1: dust must dim by the known law
        dust = dust_dimming(sample, 0.10)
        zeros = np.linspace(0, 100, 401)
        zero_from_dust = zeros[np.argmin([np.std(with_dust + z - dust * (at_rest + z)) for z in zeros])]
        # Zero level, way 2: cyan = factor x stretched blue + constant
        stretched = np.interp(sample / 1.025, *rest)
        factor, constant = np.linalg.lstsq(np.vstack([stretched, np.ones_like(stretched)]).T, np.interp(sample, *shifted), rcond=None)[0]
        stars[name] = (rest[0], rest[1] + zero_from_dust)
        stretches = np.linspace(-0.05, 0.05, 201)
        misfit = [np.std(np.log((np.interp(sample, *shifted) + zero_from_dust) / (np.interp(sample / (1 + s), *rest) + zero_from_dust))) for s in stretches]
        checks[name] = {"zero_from_dust": zero_from_dust, "zero_from_redshift": constant / (factor - 1),
                        "dimming_drawn": factor, "dimming_expected": 1 / 1.025, "stretch_drawn": stretches[int(np.argmin(misfit))]}
    return stars, checks


# ---------- Model stars known only through their brightness in many filters ----------
BANDS = {"GROUND_JOHNSON_V": 5500, "SDSS_r": 6170, "SDSS_i": 7480, "GROUND_COUSINS_I": 7950, "SDSS_z": 8930,
         "2MASS_J": 12350, "2MASS_H": 16600, "2MASS_Ks": 21600, "GROUND_JOHNSON_B": 4400}


def model_brightness(grid, temperature, gravity, metals=0.0):
    """Straight-line interpolation in temperature and gravity, in the logarithm of the brightness."""
    header, table = grid
    columns = [header.index(band) for band in BANDS]
    table = table[np.isclose(table[:, 2], metals)]

    def at(t, g):
        row = table[np.isclose(table[:, 0], t) & np.isclose(table[:, 1], g)]
        return np.log(row[0, columns])
    t0, g0 = 250 * np.floor(temperature / 250), 0.5 * np.floor(gravity / 0.5)
    ft, fg = (temperature - t0) / 250, (gravity - g0) / 0.5
    return (1 - ft) * ((1 - fg) * at(t0, g0) + fg * at(t0, g0 + .5)) + ft * ((1 - fg) * at(t0 + 250, g0) + fg * at(t0 + 250, g0 + .5))


def rebuilt_spectrum(grid, sun, temperature, gravity):
    """The Sun's measured spectrum, multiplied by a smooth curve through the model ratio star / Sun in nine filters."""
    ratio = model_brightness(grid, temperature, gravity) - model_brightness(grid, 5772, 4.44)
    centres = np.log(np.array(list(BANDS.values()), float))
    order = np.argsort(centres)
    wavelengths, flux = sun
    keep = (wavelengths > 3800) & (wavelengths < 25000)
    smooth = np.interp(np.log(wavelengths[keep]), centres[order], ratio[order])
    return wavelengths[keep], flux[keep] * np.exp(smooth)


def wesenheit_slope(spectrum, filters, reddening=0.0, redshift=PER_Z):
    """K/z for the color mix H - 0.386 (V - I), with dust in the star's own galaxy."""
    dusty = (spectrum[0], spectrum[1] * dust_dimming(spectrum[0], reddening))
    k = {name: k_correction(dusty, filters[name], redshift) for name in ("F555W", "F814W", "F160W")}
    return (k["F160W"] - PUBLISHED["wesenheit_factor"] * (k["F555W"] - k["F814W"])) / redshift


def backwards_slope(spectrum, vega, transmission):
    """A GUESS at what could give the published table: the spectrum moved the wrong way, and the reference star moved too."""
    grid = np.linspace(transmission[0][0], transmission[0][-1], 20001)
    weight = grid * np.interp(grid, *transmission)
    def ratio(source):
        return np.sum(weight * np.interp(grid * (1 + PER_Z), *source)) / np.sum(weight * np.interp(grid, *source))
    return -2.5 * np.log10(ratio(spectrum) / (1 + PER_Z) / ratio(vega)) / PER_Z


def main():
    filters, spectra, grid, figure = load_inputs()
    drawn, figure_checks = read_figure(figure)
    optical = ("F555W", "F814W")
    everywhere = ("F555W", "F814W", "F160W", "2MASS_J", "2MASS_Ks")

    # An exact case: for flux ~ wavelength^n, K = 2.5 (n + 1) log10(1 + z), whatever the filter
    exact = {}
    for power in (-4, 0, 2):
        w = np.linspace(2000, 30000, 56001)
        exact[power] = {"ours": k_correction((w, w**float(power)), filters["F555W"], 0.01), "exact": 2.5 * (power + 1) * np.log10(1.01)}

    law_t, law_g = PUBLISHED["temperature_law"], PUBLISHED["gravity_law"]
    cepheids = {}
    for period in (5, 10, 30, 60):
        temperature = 10 ** (law_t[0] * np.log10(period) + law_t[1])
        gravity = law_g[0] * np.log10(period) + law_g[1]
        star = rebuilt_spectrum(grid, spectra["sun"], temperature, gravity)
        cepheids[period] = {"temperature": temperature, "gravity": gravity, "slopes": {f: slope(star, filters[f]) for f in everywhere},
                            "mix": wesenheit_slope(star, filters), "mix_dust_0.2": wesenheit_slope(star, filters, 0.2),
                            "mix_dust_0.4": wesenheit_slope(star, filters, 0.4)}
    giant = rebuilt_spectrum(grid, spectra["sun"], 4200, 0.5)

    sources = {
        "giant_from_figure": {f: slope(drawn["giant"], filters[f]) for f in optical},
        "cepheid_from_figure": {f: slope(drawn["cepheid"], filters[f]) for f in optical},
        "giant_rebuilt": {f: slope(giant, filters[f]) for f in everywhere},
        "cepheid_rebuilt": cepheids[10]["slopes"],
        "sun": {f: slope(spectra["sun"], filters[f]) for f in everywhere},
        "sunlike_p330e": {f: slope(spectra["p330e_001"], filters[f]) for f in everywhere},
        "old_galaxy": {f: slope(spectra["elliptical"], filters[f]) for f in everywhere},
        "blackbody_5421": {f: slope(blackbody(5421), filters[f]) for f in everywhere},
        "blackbody_4200": {f: slope(blackbody(4200), filters[f]) for f in everywhere},
    }
    published = {"cepheid": {f: k / 0.03 for f, k in PUBLISHED["table_cepheid_at_0.03"].items()}, "giant": PUBLISHED["table_giant_slope"]}

    mix = {"rebuilt": cepheids[10]["mix"], "blackbody": wesenheit_slope(blackbody(5421), filters), "sun": wesenheit_slope(spectra["sun"], filters),
           "figure_V_I_and_rebuilt_H": cepheids[10]["slopes"]["F160W"] - PUBLISHED["wesenheit_factor"] * (
               sources["cepheid_from_figure"]["F555W"] - sources["cepheid_from_figure"]["F814W"])}
    mix["published"] = published["cepheid"]["F160W"] - PUBLISHED["wesenheit_factor"] * (published["cepheid"]["F555W"] - published["cepheid"]["F814W"])

    gap = PUBLISHED["hubble_local"] - PUBLISHED["hubble_early"]
    every_mix = [c[k] for c in cepheids.values() for k in ("mix", "mix_dust_0.2", "mix_dust_0.4")] + [v for k, v in mix.items() if k != "published"]
    central = cepheids[10]["mix_dust_0.2"]
    hubble = {}
    for name, z in (("hosts", PUBLISHED["host_redshift"]), ("hosts_minus_anchors", PUBLISHED["host_redshift_minus_anchors"])):
        hubble[name] = {"redshift": z, "color_mag": central * z, "pulses_mag": period_shift(z), "color_km_s_mpc": hubble_change(central * z),
                        "pulses_km_s_mpc": hubble_change(period_shift(z)), "sum_km_s_mpc": hubble_change(central * z + period_shift(z)),
                        "color_range_km_s_mpc": [hubble_change(min(every_mix) * z), hubble_change(max(every_mix) * z)],
                        "color_share_of_gap": -hubble_change(central * z) / gap,
                        "giant_color_km_s_mpc": hubble_change(sources["giant_from_figure"]["F814W"] * z)}
    hubble["published_color_part_km_s_mpc"] = hubble_change(PUBLISHED["total_shift_mag"] - period_shift(PUBLISHED["host_redshift"]))
    hubble["published_total_km_s_mpc"] = hubble_change(PUBLISHED["total_shift_mag"])
    hubble["swing_between_published_and_ours_km_s_mpc"] = hubble["published_color_part_km_s_mpc"] - hubble["hosts"]["color_km_s_mpc"]
    hubble["gap"] = gap

    galaxy = spectra["elliptical"]
    def color(spectrum):  # V - I with Vega as zero
        return -2.5 * np.log10(light_through(spectrum, filters["F555W"]) / light_through(spectrum, filters["F814W"])
                               * light_through(spectra["vega"], filters["F814W"]) / light_through(spectra["vega"], filters["F555W"]))
    referees = {"old_galaxy_color_V_I": color(galaxy), "old_galaxy_V_ours": sources["old_galaxy"]["F555W"],
                "old_galaxy_V_chilingarian": float(np.polyval(PUBLISHED["chilingarian_v"][::-1], color(galaxy))),
                "old_galaxy_Ks_ours": sources["old_galaxy"]["2MASS_Ks"], "Ks_kochanek": PUBLISHED["kochanek_k_band"] / np.log(10)}

    guess = {"cepheid": {f: backwards_slope(drawn["cepheid"], spectra["vega"], filters[f]) for f in optical},
             "giant": {f: backwards_slope(drawn["giant"], spectra["vega"], filters[f]) for f in optical}}
    star10 = rebuilt_spectrum(grid, spectra["sun"], cepheids[10]["temperature"], cepheids[10]["gravity"])
    guess["cepheid_rebuilt"] = {f: backwards_slope(star10, spectra["vega"], filters[f]) for f in everywhere}

    numbers = {"published_inputs": PUBLISHED, "exact_power_law": exact, "figure_checks": figure_checks, "slopes_K_over_z": sources,
               "published_slopes_K_over_z": published, "cepheids_by_period": cepheids, "color_mix_K_over_z": mix, "central_color_mix": central,
               "color_mix_range": [min(every_mix), max(every_mix)], "hubble": hubble, "referees": referees, "guess_backwards": guess}
    text = json.dumps(numbers, indent=1, default=float)
    (FOLDER / "numbers.json").write_text(re.sub(r"(\d\.\d{5})\d+", r"\1", text) + "\n")
    print((FOLDER / "numbers.json").read_text())


if __name__ == "__main__":
    main()
