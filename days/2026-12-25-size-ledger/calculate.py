# /// script
# requires-python = ">=3.10"
# dependencies = ["astropy==7.2.0", "numpy", "scipy"]
# ///
"""
calculate.py — the size ledger: how big are the small relativistic effects, which way do they push,
and how big would they need to be to explain a cosmic mystery?

Usage:  uv run days/2026-12-25-size-ledger/calculate.py     (writes numbers.json next to itself)

Sign convention for redshifts: "+" makes measured redshifts larger, "-" makes them smaller.
A shared "+" shift makes the measured Hubble constant too HIGH, which is the direction that could ease the tension.
Published inputs are listed in PUBLISHED with their source. They were read in search summaries, not in the papers themselves.
"""

import json
import math
from pathlib import Path

import numpy as np
from astropy.cosmology import FlatLambdaCDM
from scipy.integrate import quad
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
REFERENCE = json.loads((HERE.parents[1] / "physics" / "reference-values.json").read_text())
SPEED_OF_LIGHT_KM_S = 299792.458

PUBLISHED = {
    "hubble_local": 73.50,                      # km/s/Mpc, H0DN Collaboration, arXiv:2510.23823
    "hubble_early": 67.4,                       # km/s/Mpc, Planck 2018 VI, arXiv:1807.06209
    "omega_matter": 0.315,                      # Planck 2018 VI
    "dark_matter_density_h2": 0.120,            # Planck 2018 VI
    "ordinary_matter_density_h2": 0.0224,       # Planck 2018 VI
    "sun_speed_vs_cmb_km_s": 369.82,            # Planck 2018 I, arXiv:1807.06205
    "escape_speed_at_sun_km_s": 528.0,          # Deason et al. 2019, arXiv:1901.02016
    "local_potential_shift": 1e-5,              # order of magnitude, Wojtak et al. 2015, arXiv:1504.00718
    "cluster_shift_km_s": 10.0,                 # Wojtak et al. 2011, arXiv:1109.6571
    "cepheid_time_dilation_bias": 0.0027,       # Anderson 2019, arXiv:1909.10847
    "cepheid_all_corrections_km_s_mpc": 0.45,   # Anderson 2022, arXiv:2108.09067
    "cepheid_all_corrected_hubble": 73.65,      # Anderson 2022, after the correction
    "local_hubble_scatter": 0.31,               # km/s/Mpc, Wu & Huterer 2017, arXiv:1706.09723
    "lensing_scatter_mag_per_z": 0.055,         # Jönsson et al. 2010, arXiv:1002.1374
    # Relativistic simulation, arXiv:1706.09309: "ten percent" in one slicing, 3 to 5 powers of ten less in the usual one.
    "backreaction_range": (0.1 * 1e-5, 0.1 * 1e-3),
    "supernova_redshift_range": (0.0233, 0.15), # Hubble-flow sample of Riess et al. 2022, arXiv:2112.04510
}

COSMOLOGY = FlatLambdaCDM(H0=PUBLISHED["hubble_early"], Om0=PUBLISHED["omega_matter"])
MATTER_ONLY = FlatLambdaCDM(H0=PUBLISHED["hubble_early"], Om0=1.0)


def reference(key: str) -> float:
    entry = REFERENCE["values"][key] if "values" in REFERENCE else REFERENCE[key]
    return entry["value"]


# ---------- What each mystery needs ----------

def distance_shape(redshift):
    """Luminosity distance at low redshift, without the c/H0 in front (deceleration q0 = -0.55, second order)."""
    return redshift * (1 + 0.5 * (1 + 0.55) * redshift)


def hubble_change_from_shift(shift, redshifts):
    """Fractional change of the measured H0 if every measured redshift is too large by `shift`.

    The supernova's distance is fixed by its brightness, so H0 is proportional to distance_shape(measured z).
    Averaging the logarithm is what a fit of magnitudes does.
    """
    logs = np.log(distance_shape(redshifts + shift) / distance_shape(redshifts))
    return math.exp(logs.mean()) - 1


def redshift_samples():
    """The real sample's redshifts aren't available here, so bracket them: even in z, and even in volume."""
    low, high = PUBLISHED["supernova_redshift_range"]
    steps = (np.arange(200_000) + 0.5) / 200_000
    return {"all_at_lowest_redshift": np.array([low]),  # harshest case: the smallest shift that could ever do it
            "even_in_redshift": low + (high - low) * steps,
            "even_in_volume": (low**3 + (high**3 - low**3) * steps) ** (1 / 3)}


def shift_needed(redshifts):
    """The shared redshift error that would turn a true 67.4 into a measured 73.5."""
    target = PUBLISHED["hubble_local"] / PUBLISHED["hubble_early"] - 1
    # Redshifts measured are the true ones plus the shift, so remove the shift to recover the lower H0.
    return brentq(lambda shift: 1 / (1 + hubble_change_from_shift(-shift, redshifts)) - 1 - target, 1e-6, 0.02)


def dimming_from_dark_energy(redshift):
    """Magnitudes by which supernovae are fainter than in a matter-only universe with the same H0."""
    return float(5 * np.log10(COSMOLOGY.luminosity_distance(redshift) / MATTER_ONLY.luminosity_distance(redshift)))


def dimming_from_shift(shift, redshift):
    """Magnitude error if a redshift is wrong by `shift`."""
    return float(5 * np.log10(COSMOLOGY.luminosity_distance(redshift + shift) / COSMOLOGY.luminosity_distance(redshift)))


# ---------- The effects ----------

def observer_shifts():
    """Always the same way: we sit in wells, and we move, so our clocks run slow and all incoming light looks bluer."""
    beta = PUBLISHED["sun_speed_vs_cmb_km_s"] / SPEED_OF_LIGHT_KM_S
    astronomical_unit_m = 1.495978707e11
    return {"milky_way_well": reference("galaxies.potential_at_A_over_c2"),
            "our_motion_time_dilation": -(1 / math.sqrt(1 - beta**2) - 1),
            "suns_well_at_earth": -reference("sun.schwarzschild_radius_m") / (2 * astronomical_unit_m)}


def cepheid_period_bias(redshift, slope):
    """Fraction by which H0 is too LOW if stretched Cepheid periods are taken at face value.

    A period stretched by (1+z) makes a star seem brighter by |slope| log10(1+z) magnitudes, so too far away.
    """
    return 10 ** (slope * math.log10(1 + redshift) / 5) - 1


def lensing_mean_dimming(redshift):
    """Lensing keeps the average brightness but not the average magnitude: scatter adds a small dimming, always one way."""
    fractional_scatter = PUBLISHED["lensing_scatter_mag_per_z"] * redshift * math.log(10) / 2.5
    return 2.5 / math.log(10) * fractional_scatter**2 / 2


# ---------- Second ways ----------

def check_random_walk(kicks, trials=20_000):
    signs = np.random.default_rng(20261225).choice([-1, 1], size=(trials, kicks))
    return float(np.sqrt(np.mean(signs.sum(axis=1) ** 2.0)))


def check_dimming_by_hand(redshift):
    """The same dimming with our own integral instead of Astropy, no radiation."""
    matter = PUBLISHED["omega_matter"]
    with_dark_energy = quad(lambda z: 1 / math.sqrt(matter * (1 + z) ** 3 + 1 - matter), 0, redshift)[0]
    return 5 * math.log10(with_dark_energy / (2 * (1 - 1 / math.sqrt(1 + redshift))))


def check_shift_by_fitting():
    """Make noisy fake supernovae, add a redshift error, and fit H0, to test the averaging formula."""
    generator = np.random.default_rng(7)
    low, high = PUBLISHED["supernova_redshift_range"]
    redshifts, shift = generator.uniform(low, high, 277_000), 1e-3
    magnitudes = 5 * np.log10(distance_shape(redshifts) / 70) + generator.normal(0, 0.15, redshifts.size)
    fitted = 10 ** (np.mean(5 * np.log10(distance_shape(redshifts + shift)) - magnitudes) / 5)
    return fitted / 70 - 1


def main():
    samples = redshift_samples()
    needed = {name: shift_needed(z) for name, z in samples.items()}
    typical_need = needed["even_in_redshift"]
    observers = observer_shifts()
    observer_total = sum(observers.values())
    cluster = PUBLISHED["cluster_shift_km_s"] / SPEED_OF_LIGHT_KM_S
    everything_lined_up = abs(observer_total) + PUBLISHED["local_potential_shift"] + cluster
    kick = PUBLISHED["local_potential_shift"]
    dark_need = PUBLISHED["dark_matter_density_h2"] / PUBLISHED["ordinary_matter_density_h2"]
    speed_squared = (reference("galaxies.mw_circular_speed_8p29_km_s") / SPEED_OF_LIGHT_KM_S) ** 2
    slope = 3.3
    crossings_cmb = COSMOLOGY.comoving_distance(1090).value / 100
    crossings_nearby = COSMOLOGY.comoving_distance(0.15).value / 100

    results = {
        "need": {
            "hubble_gap_percent_of_early": 100 * (PUBLISHED["hubble_local"] / PUBLISHED["hubble_early"] - 1),
            "shared_redshift_shift": needed,
            "dark_energy_dimming_mag_z0.5": dimming_from_dark_energy(0.5),
            "dark_matter_per_ordinary_matter": dark_need},
        "observer_shifts": observers, "observer_total": observer_total,
        "hubble_percent_from_observer_total": {k: 100 * hubble_change_from_shift(observer_total, z) for k, z in samples.items()},
        "cluster_shift": cluster,
        "everything_lined_up": everything_lined_up,
        "hubble_percent_everything_lined_up": 100 * hubble_change_from_shift(everything_lined_up, samples["even_in_redshift"]),
        "times_too_small": {
            "observer_total_for_hubble": typical_need / abs(observer_total),
            "everything_lined_up_for_hubble": typical_need / everything_lined_up,
            "everything_lined_up_for_hubble_harshest_case": needed["all_at_lowest_redshift"] / everything_lined_up,
            "local_potential_for_dark_energy": dimming_from_dark_energy(0.5) / dimming_from_shift(kick, 0.5),
            "lensing_dimming_for_dark_energy": dimming_from_dark_energy(0.5) / lensing_mean_dimming(0.5),
            "speed_squared_for_dark_matter": dark_need / speed_squared},
        "dark_energy_side": {"dimming_from_1e-5_shift_mag": dimming_from_shift(kick, 0.5),
                             "lensing_mean_dimming_mag": lensing_mean_dimming(0.5),
                             "lensing_scatter_mag": PUBLISHED["lensing_scatter_mag_per_z"] * 0.5},
        "galaxy_speed_squared": speed_squared,
        "extra_ruler_fraction_to_andromeda": reference("galaxies.extra_ruler_length_A_to_B_pc") / (761 - 8.29 - 8) / 1000,
        "cepheid": {
            "bias_percent_at_20_mpc": 100 * cepheid_period_bias(20 * 70 / SPEED_OF_LIGHT_KM_S, slope),
            "bias_percent_at_40_mpc": 100 * cepheid_period_bias(40 * 70 / SPEED_OF_LIGHT_KM_S, slope),
            "mean_redshift_implied_by_published_bias": 5 * PUBLISHED["cepheid_time_dilation_bias"] / slope,
            "all_corrections_percent": 100 * PUBLISHED["cepheid_all_corrections_km_s_mpc"]
                / (PUBLISHED["cepheid_all_corrected_hubble"] - PUBLISHED["cepheid_all_corrections_km_s_mpc"])},
        "local_scatter_percent": 100 * PUBLISHED["local_hubble_scatter"] / PUBLISHED["hubble_early"],
        "adding_up": {"kicks_needed_same_sign": typical_need / kick, "kicks_needed_random": (typical_need / kick) ** 2,
                      "structures_of_100_mpc_to_z0.15": crossings_nearby, "structures_of_100_mpc_to_cmb": crossings_cmb,
                      "to_cmb_same_sign": crossings_cmb * kick, "to_cmb_random": math.sqrt(crossings_cmb) * kick},
        "checks": {
            "milky_way_well_from_escape_speed": -(PUBLISHED["escape_speed_at_sun_km_s"] / SPEED_OF_LIGHT_KM_S) ** 2 / 2,
            "dimming_by_hand_mag": check_dimming_by_hand(0.5),
            "hubble_change_1e-3_formula": hubble_change_from_shift(1e-3, samples["even_in_redshift"]),
            "hubble_change_1e-3_fitted": check_shift_by_fitting(),
            "shift_for_1_km_s_mpc": {k: brentq(lambda s: hubble_change_from_shift(s, z) - 1 / 73.5, 1e-6, 0.02) for k, z in samples.items()},
            "shift_for_1_km_s_mpc_if_z_0.01_to_0.1": brentq(
                lambda s: hubble_change_from_shift(s, np.linspace(0.01, 0.1, 100_001)) - 1 / 70, 1e-6, 0.02),
            "random_walk_139_kicks": [check_random_walk(139), math.sqrt(139)]},
    }
    hubble_gap = PUBLISHED["hubble_local"] - PUBLISHED["hubble_early"]
    dark_energy_share = 1 - PUBLISHED["omega_matter"]
    results["fraction_of_need"] = {  # 1 would be enough to explain the mystery; signs are in LEDGER.md
        "our_well_and_motion": abs(observer_total) / typical_need,
        "local_potential": kick / typical_need,
        "cluster_wells": cluster / typical_need,
        "local_lumpiness": PUBLISHED["local_hubble_scatter"] / hubble_gap,
        "cepheid_periods_and_colours": PUBLISHED["cepheid_all_corrections_km_s_mpc"] / hubble_gap,
        "potential_on_supernova_brightness": dimming_from_shift(kick, 0.5) / dimming_from_dark_energy(0.5),
        "lensing_mean_dimming": lensing_mean_dimming(0.5) / dimming_from_dark_energy(0.5),
        "backreaction": [size / dark_energy_share for size in PUBLISHED["backreaction_range"]],
        "backreaction_disputed_from": 0.1 / dark_energy_share,
        "corrections_to_galaxy_orbits": speed_squared / dark_need}
    # A second way to the backreaction size: energy of motion over rest energy, if matter moves about as fast as we do.
    results["checks"]["backreaction_from_motion_energy"] = (PUBLISHED["sun_speed_vs_cmb_km_s"] / SPEED_OF_LIGHT_KM_S) ** 2
    (HERE / "numbers.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
