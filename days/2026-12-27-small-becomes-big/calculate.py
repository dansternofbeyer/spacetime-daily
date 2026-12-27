# /// script
# requires-python = ">=3.10"
# dependencies = ["astropy==7.2.0", "numpy", "scipy"]
# ///
"""
calculate.py — where small numbers become big. Follows one ratio, "compactness" = r_s / R (Schwarzschild radius of
everything inside a sphere, divided by the sphere's radius), from the Sun to the whole observable universe, and splits it:

    r_s/R  =  (speed of the sphere's edge / c)²  +  room,      room = 1 - (dR/dl)²

R is the radius you get from the sphere's area, l the ruler distance outward. "Room" is what makes a ruler longer than R:
dl/dR - 1 is about room/2. The identity is the definition of the Misner-Sharp mass (Faraoni 2015, arXiv:1506.06358, eq. 2.16-2.17).

Usage:  uv run days/2026-12-27-small-becomes-big/calculate.py     (writes numbers.json next to itself)

It also reworks run 1's "25 to 70 times too small" with a new method (function rework_run_1).
Lengths in Mpc, speeds in km/s, masses in suns, unless a name says otherwise.
"""

import json
import math
from pathlib import Path

import numpy as np
from astropy import constants, units
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
REFERENCE = json.loads((HERE.parents[1] / "physics" / "reference-values.json").read_text())
REFERENCE = REFERENCE.get("values", REFERENCE)
C = 299792.458
G = constants.G.to_value(units.Mpc * units.km**2 / units.s**2 / units.M_sun)
SUN_RS_M = REFERENCE["sun.schwarzschild_radius_m"]["value"]
SUN_RADIUS_M = constants.R_sun.value
PARSEC_M = constants.pc.value

# Published inputs, each checked in the paper.
H0, OMEGA_M = 67.4, 0.315                       # Planck 2018 VI, arXiv:1807.06209
OMEGA_B_H2, SPECTRAL_INDEX, SIGMA_8 = 0.02237, 0.9649, 0.8111       # same
PRIMORDIAL_AMPLITUDE = math.exp(3.044) * 1e-10  # same, at k = 0.05 per Mpc
OMEGA_K, OMEGA_K_ERROR = 0.0007, 0.0019         # same, eq. 47b
H0_LOCAL = 73.50                                # H0DN 2026, arXiv:2510.23823
COMA_MASS, COMA_R200, COMA_SCALE = 1.04e15, 2.07, 0.73              # Pedratti et al. 2026, arXiv:2603.16706
MILKY_WAY_SPEED = (0.01522, 217.07)             # last radius used on day 2; Eilers et al. 2019, arXiv:1810.09466
# Milky Way model MWa, Patel et al. 2017, arXiv:1609.04823: total mass, halo edge, concentration, disc + bulge
MW_MASS, MW_EDGE, MW_CONCENTRATION, MW_DISC_AND_BULGE = 1.0e12, 0.261, 9.86, 7.5e10

LITTLE_H = H0 / 100
OMEGA_L = 1 - OMEGA_M                           # radiation left out: under 0.01% today
HUBBLE_RADIUS = C / H0


def compactness(mass, radius):
    return 2 * G * mass / (radius * C**2)


# ---------- Things that stand still: the Sun, the Milky Way, the Coma cluster ----------

def nfw_share(x):
    return math.log(1 + x) - x / (1 + x)


def milky_way_mass(r):
    """Dark halo plus disc and bulge, the last two treated as if gathered at the middle."""
    halo = MW_MASS - MW_DISC_AND_BULGE
    return MW_DISC_AND_BULGE + halo * nfw_share(r / MW_EDGE * MW_CONCENTRATION) / nfw_share(MW_CONCENTRATION)


def coma_mass(r):
    return COMA_MASS * nfw_share(r / COMA_SCALE) / nfw_share(COMA_R200 / COMA_SCALE)


def extra_volume_fraction(mass_of, radius):
    """Extra volume / flat volume of a still, weak-gravity ball: each shell 4 pi r² dr gains the fraction r_s(r)/2r."""
    extra = quad(lambda r: 4 * math.pi * r**2 * compactness(mass_of(r), r) / 2, radius * 1e-6, radius, limit=200)[0]
    return extra / (4 / 3 * math.pi * radius**3)


def sun_extra_volume_m3(inner, outer):
    return math.pi * SUN_RS_M * (outer**2 - inner**2)


def exact_star_extra_volume(outer):
    """No weak-gravity shortcut, in units of r_s, from 100 r_s to `outer`."""
    return quad(lambda r: 4 * math.pi * r**2 * (1 / math.sqrt(1 - 1 / r) - 1), 100, outer, limit=500)[0]


# ---------- Lumps in the expanding universe ----------

def growth_suppression():
    """g = (growth of lumps until now) / (growth if there were no dark energy)."""
    expansion = lambda a: math.sqrt(OMEGA_M / a**3 + OMEGA_L)
    return 2.5 * OMEGA_M * quad(lambda a: (a * expansion(a))**-3, 0, 1)[0]


def transfer(k):
    """Eisenstein & Hu 1998 (astro-ph/9709112), eqs. 26 and 28-31, no wiggles. k per Mpc."""
    matter, baryon_share = OMEGA_M * LITTLE_H**2, OMEGA_B_H2 / (OMEGA_M * LITTLE_H**2)
    sound = 44.5 * np.log(9.83 / matter) / np.sqrt(1 + 10 * OMEGA_B_H2**0.75)
    alpha = 1 - 0.328 * np.log(431 * matter) * baryon_share + 0.38 * np.log(22.3 * matter) * baryon_share**2
    gamma = OMEGA_M * LITTLE_H * (alpha + (1 - alpha) / (1 + (0.43 * k * sound)**4))
    q = k / LITTLE_H * (2.7255 / 2.7)**2 / gamma
    top = np.log(2 * math.e + 1.8 * q)
    return top / (top + (14.2 + 731 / (1 + 62.5 * q)) * q**2)


WAVE = np.logspace(-6, 2, 40001)                # per Mpc
LOG_STEP = math.log(WAVE[1] / WAVE[0])


def ball_window(x):
    return np.where(x < 1e-2, 1 - x**2 / 10, 3 * (np.sin(x) - x * np.cos(x)) / np.maximum(x, 1e-9)**3)


SHAPE = WAVE**(3 + SPECTRAL_INDEX) * transfer(WAVE)**2
DENSITY_POWER = SHAPE * SIGMA_8**2 / np.sum(SHAPE * ball_window(WAVE * 8 / LITTLE_H)**2 * LOG_STEP)
POTENTIAL_POWER = DENSITY_POWER * (1.5 * OMEGA_M / (WAVE * HUBBLE_RADIUS)**2)**2      # (Phi/c²)², Poisson's equation today


def sigma(radius):
    """Typical (one standard deviation) overdensity of a random ball."""
    return math.sqrt(np.sum(DENSITY_POWER * ball_window(WAVE * radius)**2) * LOG_STEP)


def sigma_8_from_cmb():
    """A second route to sigma_8: from the CMB's primordial amplitude, without using SIGMA_8."""
    primordial = PRIMORDIAL_AMPLITUDE * (WAVE / 0.05)**(SPECTRAL_INDEX - 1)
    density = (0.4 * growth_suppression() / OMEGA_M * (WAVE * HUBBLE_RADIUS)**2 * transfer(WAVE))**2 * primordial
    return math.sqrt(np.sum(density * ball_window(WAVE * 8 / LITTLE_H)**2) * LOG_STEP)


def energy_from_early_lump(linear_overdensity):
    """K: how tightly bound a ball is. Standard growing lump; checked against exact balls below."""
    return 5 / 3 * OMEGA_M / growth_suppression() * linear_overdensity


def stretch_today(K):
    """
    Exact round ball: x = its radius / what it would have been without the extra mass.
    (dx/dt)² = H0² (Omega_m/x + Omega_L x² - K). Its age must equal the age of the universe. Written with y = x^1.5.
    """
    def age(x, k):
        return quad(lambda y: 2 / 3 / math.sqrt(OMEGA_M + OMEGA_L * y**2 - k * y**(2 / 3)), 0, x**1.5, epsabs=1e-13, epsrel=1e-13)[0]
    target = age(1.0, 0.0)
    high = 1.0 if K >= 0 else 3.0
    low = 0.3 if K > 0 else 1.0
    if K > 0:                                   # don't look past the point where the ball would stop
        speed = lambda x: OMEGA_M / x + OMEGA_L * x**2 - K
        grid = np.linspace(0.3, 1, 7001)
        stopped = [x for x in grid if speed(x) <= 0]
        if stopped:
            high = brentq(speed, 0.3, stopped[0]) * (1 - 1e-9)
    return brentq(lambda x: age(x, K) - target, low, high, xtol=1e-13)


def split_ball(linear_overdensity, starting_radius):
    K = energy_from_early_lump(linear_overdensity)
    x = stretch_today(K)
    radius = x * starting_radius
    scale = (radius / HUBBLE_RADIUS)**2
    total, room = (OMEGA_M / x**3 + OMEGA_L) * scale, K / x**2 * scale
    return {"radius_mpc": radius, "overdensity": x**-3 - 1, "compactness": total, "room": room, "motion": total - room,
            "room_share": room / total}


def ball_followed_step_by_step(K):
    """Second method: integrate the ball's radius forward in time from its very early days (acceleration law, not energy law)."""
    start = 1e-3
    end = quad(lambda y: 2 / 3 / math.sqrt(OMEGA_M + OMEGA_L * y**2), start**1.5, 1, epsrel=1e-12)[0]
    # A bound ball starts a little slower, and a little smaller at the same age: first-order growing lump
    small = K * start / OMEGA_M / 5
    x0 = start * (1 - small)
    speed = math.sqrt(OMEGA_M / x0 + OMEGA_L * x0**2 - K)
    run = solve_ivp(lambda t, s: [s[1], -OMEGA_M / (2 * s[0]**2) + OMEGA_L * s[0]], (0, end), [x0, speed], rtol=1e-10, atol=1e-13)
    x, v = run.y[0, -1], run.y[1, -1]
    return x, 1 - v**2 / (OMEGA_M / x + OMEGA_L * x**2)      # radius, and share not explained by motion


# ---------- Rework of run 1 ----------

def rework_run_1():
    """How big a shared redshift error would fake the Hubble gap, and how big can gravity's be? New method and script."""
    gap = math.log(H0_LOCAL / H0)
    distance = lambda z: (1 + z) * quad(lambda s: 1 / math.sqrt(OMEGA_M * (1 + s)**3 + OMEGA_L), 0, z)[0]
    redshifts = np.linspace(0.0233, 0.15, 60)
    true = np.array([distance(z) for z in redshifts])
    fake_gap = lambda shift, weight: np.average([math.log(distance((1 + z) * (1 + shift) - 1) / d) for z, d in zip(redshifts, true)], weights=weight)
    even, volume = np.ones(60), redshifts**2
    edge = np.eye(60)[0]
    need = {name: brentq(lambda s: fake_gap(s, w) - gap, 0, 0.05) for name, w in (("even", even), ("volume", volume), ("near_edge", edge))}
    # Run 1 cut its sample on the *measured* redshift, as a real catalog does. Same method, that convention:
    measured = lambda shift, weight: np.average([math.log(d / distance((1 + z) / (1 + shift) - 1)) for z, d in zip(redshifts, true)], weights=weight)
    need_measured = {name: brentq(lambda s: measured(s, w) - gap, 0, 0.02) for name, w in (("even", even), ("volume", volume), ("near_edge", edge))}
    # Our potential compared with the average potential where the supernovae are, from linear theory
    far = true / (1 + redshifts) * HUBBLE_RADIUS
    average_wave = np.mean([np.sinc(WAVE * r / math.pi) for r in far], axis=0)
    ours = math.sqrt(np.sum(POTENTIAL_POWER * (1 - average_wave)**2) * LOG_STEP)
    milky_way = abs(REFERENCE["galaxies.potential_at_A_over_c2"]["value"])
    motion_and_sun = 0.8e-6                    # run 1's ledger; too small to matter here
    lined_up = 2 * ours + 10 / C + milky_way + motion_and_sun      # 10 km/s: typical cluster, Wojtak et al. 2011
    # Harshest case: every supernova at the very centre of a Coma-sized cluster
    concentration = COMA_R200 / COMA_SCALE
    coma_centre = G * COMA_MASS / COMA_R200 / C**2 * concentration / nfw_share(concentration)
    harsh = 2 * ours + coma_centre + milky_way + motion_and_sun
    return {"need": need, "need_cut_on_measured_redshift": need_measured, "our_surroundings_two_sigma": 2 * ours, "lined_up": lined_up,
            "times_too_small": [need_measured["near_edge"] / lined_up, need_measured["even"] / lined_up],
            "times_too_small_cut_on_true_redshift": [need["near_edge"] / lined_up, need["even"] / lined_up], "coma_centre_depth": coma_centre,
            "times_too_small_all_in_coma_centre": [need_measured["near_edge"] / harsh, need_measured["even"] / harsh]}


def main():
    parsec_out = PARSEC_M
    sun_extra = sun_extra_volume_m3(SUN_RADIUS_M, parsec_out)
    sun_volume = 4 / 3 * math.pi * SUN_RADIUS_M**3
    parsec_ball = 4 / 3 * math.pi * parsec_out**3
    mw_fraction, coma_fraction = extra_volume_fraction(milky_way_mass, MW_EDGE), extra_volume_fraction(coma_mass, COMA_R200)

    balls = {"over": [], "under": []}
    for start in np.logspace(math.log10(8 / LITTLE_H), math.log10(HUBBLE_RADIUS), 40):
        typical = sigma(start)
        balls["over"].append(split_ball(typical, start))
        balls["under"].append(split_ball(-typical, start))
    at = lambda radius: {"linear_sigma": sigma(radius), **split_ball(sigma(radius), radius)}

    # Checks
    small_K = energy_from_early_lump(0.001)
    checks = {
        "linear_lump_formula": {"asked": 0.001, "exact_ball": stretch_today(small_K)**-3 - 1},
        "step_by_step": {}, "sigma_8_from_cmb": sigma_8_from_cmb(), "sigma_8_published": SIGMA_8,
        "sigma_8_back": sigma(8 / LITTLE_H),
        "star_volume_exact_over_formula": exact_star_extra_volume(1e6) / (math.pi * (1e12 - 1e4)),
        "reference_compactness_at_solar_surface_from_redshift": 2 * REFERENCE["sun.surface_redshift"]["value"],
        "milky_way_model_over_rotation": compactness(milky_way_mass(MILKY_WAY_SPEED[0]), MILKY_WAY_SPEED[0]) / (2 * (MILKY_WAY_SPEED[1] / C)**2),
    }
    for overdensity in (0.8, 0.1, -0.5):
        K = energy_from_early_lump(overdensity)
        x, share = ball_followed_step_by_step(K)
        formula = split_ball(overdensity, 1.0)
        checks["step_by_step"][str(overdensity)] = {"share_followed": share, "share_formula": formula["room_share"], "size_ratio": x / stretch_today(K)}
    # The universe added up directly: average density times volume, not H0
    critical = 3 * H0**2 / (8 * math.pi * G)
    ball = 4 / 3 * math.pi * HUBBLE_RADIUS**3
    observable = REFERENCE["cosmology.particle_horizon_comoving_gly"]["value"] / REFERENCE["cosmology.hubble_distance_gly"]["value"]

    peak = max(balls["over"], key=lambda b: b["room"])
    numbers = {
        "sun": {"surface": SUN_RS_M / SUN_RADIUS_M, "at_1_pc": SUN_RS_M / parsec_out, "extra_volume_m3": sun_extra,
                "extra_volume_in_suns": sun_extra / sun_volume, "extra_volume_fraction": sun_extra / parsec_ball,
                "share_beyond_half_radius": 1 - sun_extra_volume_m3(SUN_RADIUS_M, parsec_out / 2) / sun_extra},
        "milky_way": {"at_15_kpc_from_rotation": 2 * (MILKY_WAY_SPEED[1] / C)**2, "at_halo_edge": compactness(MW_MASS, MW_EDGE),
                      "extra_volume_fraction": mw_fraction, "extra_volume_pc3": mw_fraction * 4 / 3 * math.pi * (MW_EDGE * 1e6)**3},
        "coma": {"at_r200": compactness(COMA_MASS, COMA_R200), "extra_volume_fraction": coma_fraction,
                 "extra_volume_pc3": coma_fraction * 4 / 3 * math.pi * (COMA_R200 * 1e6)**3},
        "universe": {"hubble_radius_mpc": HUBBLE_RADIUS, "hubble_radius_gly": HUBBLE_RADIUS * units.Mpc.to(units.lyr) / 1e9,
                     "all_energy_at_hubble_radius": compactness(critical * ball, HUBBLE_RADIUS), "matter_only": compactness(OMEGA_M * critical * ball, HUBBLE_RADIUS),
                     "at_observable_edge": observable**2,
                     "volume_ratio_if_held_still": quad(lambda s: 3 * math.sin(s)**2, 0, math.pi / 2)[0],
                     "ruler_ratio_if_held_still": math.pi / 2,
                     # 1 - (dR/dl)² = -Omega_K at the Hubble radius; two standard deviations either way
                     "extra_ruler_per_step_measured_range": [-(OMEGA_K + 2 * OMEGA_K_ERROR) / 2, -(OMEGA_K - 2 * OMEGA_K_ERROR) / 2]},
        "lumps": {"11.9_mpc": at(8 / LITTLE_H), "100_mpc": at(100.0), "1000_mpc": at(1000.0), "hubble": at(HUBBLE_RADIUS), "largest_room": peak,
                  "growth_suppression": growth_suppression()},
        # Distance range of the supernovae that set the local expansion rate (redshift 0.0233 to 0.15), for the figure
        "supernova_range_mpc": [HUBBLE_RADIUS * quad(lambda s: 1 / math.sqrt(OMEGA_M * (1 + s)**3 + OMEGA_L), 0, z)[0] for z in (0.0233, 0.15)],
        "curves": {
            "sun": [[r / PARSEC_M / 1e6, SUN_RS_M / r] for r in np.logspace(math.log10(SUN_RADIUS_M), math.log10(PARSEC_M), 20)],
            "milky_way": [[r, compactness(milky_way_mass(r), r)] for r in np.logspace(math.log10(0.01), math.log10(MW_EDGE), 25)],
            "coma": [[r, compactness(coma_mass(r), r)] for r in np.logspace(-1, math.log10(COMA_R200), 25)],
            "over": [[b["radius_mpc"], b["compactness"], b["room"], b["motion"]] for b in balls["over"]],
            "under": [[b["radius_mpc"], b["compactness"], b["room"], b["motion"]] for b in balls["under"]]},
        "rework_run_1": rework_run_1(),
        "checks": checks,
    }
    (HERE / "numbers.json").write_text(json.dumps(numbers, indent=1))
    print(json.dumps({k: v for k, v in numbers.items() if k != "curves"}, indent=1))


if __name__ == "__main__":
    main()
