# /// script
# requires-python = ">=3.10"
# dependencies = ["camb==2.0.5", "numpy==2.2.6", "scipy==1.15.3"]
# ///
"""
calculate.py — the gravity map, from the CMB to today. How do the gravitational potential ("gravity's height map") and the
density of matter change between the CMB (redshift 1089) and now?

Usage:  uv run days/2026-12-28-gravity-map/calculate.py     (writes numbers.json and maps.npz next to itself; about a minute)

Main method: CAMB solves the standard linear equations for every wavelength. Checks: a textbook formula plus a growth
integral, published measurements of the fading rate, and a second way to add up the shift on light.

Sign convention: potential phi in units of c², negative = well, positive = hill, zero = the average of the universe.
Lengths are comoving (measured on today's scale), in Mpc, unless a name says otherwise.
"""

import json
import math
from pathlib import Path

import camb
import numpy as np
from scipy.integrate import quad, solve_ivp, trapezoid
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import brentq
from scipy.special import spherical_jn

HERE = Path(__file__).resolve().parent
C = 299792.458                                  # km/s
G = 4.30091727e-9                               # Mpc (km/s)² per solar mass

# Planck 2018 VI, arXiv:1807.06209 (the same inputs as days 1 to 3)
H0, OMEGA_M = 67.4, 0.315
OMEGA_B_H2, OMEGA_C_H2, SPECTRAL_INDEX, LOG_AMPLITUDE, OPTICAL_DEPTH = 0.02237, 0.1200, 0.9649, 3.044, 0.0544
Z_CMB = 1089.92                                 # same paper, last scattering
OMEGA_L = 1 - OMEGA_M
HUBBLE = H0 / C                                 # per Mpc
OMEGA_R = 4.17e-5 / (H0 / 100)**2               # light and neutrinos: Hu & Dodelson 2002, astro-ph/0110414, sec. 2.1

# Coma cluster: Pedratti et al. 2026, arXiv:2603.16706 (used on day 3): mass, radius, scale radius
COMA_MASS, COMA_R200, COMA_SCALE = 1.04e15, 2.07, 0.73

# Measured fading rate DR: Dong et al. 2025, arXiv:2411.12594, Table 1 (baseline column): z, value, error up, error down
MEASURED_FADING = [(0.31, 0.047, 0.066, 0.057), (0.51, 0.114, 0.072, 0.063), (0.70, 0.068, 0.087, 0.060),
                   (0.91, 0.105, 0.087, 0.084), (1.09, 0.165, 0.099, 0.103), (1.28, 0.086, 0.081, 0.081)]


# ---------- Main method: CAMB ----------

def run_camb():
    settings = camb.set_params(H0=H0, ombh2=OMEGA_B_H2, omch2=OMEGA_C_H2, mnu=0.06, tau=OPTICAL_DEPTH,
                               ns=SPECTRAL_INDEX, As=math.exp(LOG_AMPLITUDE) * 1e-10)
    return camb.get_background(settings)


K = np.logspace(-4.3, 0.3, 420)                 # wavenumbers, per Mpc
LOG_K = np.log(K)
PRIMORDIAL = math.exp(LOG_AMPLITUDE) * 1e-10 * (K / 0.05)**(SPECTRAL_INDEX - 1)


def evolve(universe, redshifts):
    """phi and matter density for each k and redshift, per unit of primordial ripple. CAMB's Weyl is k² (Phi+Psi)/2."""
    times = np.array([universe.conformal_time(z) for z in redshifts])
    order = np.argsort(times)
    raw = universe.get_time_evolution(K, times[order], ["Weyl", "delta_tot"])
    out = np.empty_like(raw)
    out[:, order] = raw
    phi, density = out[:, :, 0] / K[:, None]**2, out[:, :, 1]
    # Fix the sign so that extra density sits in a well (phi negative): compare the two today, on a mid-size wave
    middle, today = len(K) // 2, int(np.argmin(redshifts))
    if phi[middle, today] * density[middle, today] > 0:
        phi = -phi
    return phi, density


def typical(transfer, radius):
    """One standard deviation, smoothed with a soft (Gaussian) filter of this radius."""
    return math.sqrt(trapezoid(PRIMORDIAL * transfer**2 * np.exp(-(K * radius)**2), LOG_K))


# ---------- Checks on the fading: formula for the early part, growth integral for the late part ----------

def early_fade(a):
    """Largest waves, matter + radiation only: phi(a) / phi(start) Standard textbook solution; own_solver checks it. Falls from 1 to 9/10."""
    y = a * OMEGA_M / OMEGA_R
    return (16 * math.sqrt(1 + y) + 9 * y**3 + 2 * y**2 - 8 * y - 16) / (10 * y**3)


def late_fade(a):
    """phi(a) / phi(matter era), matter + dark energy: growth of density divided by a. No CAMB."""
    expansion = lambda s: math.sqrt(OMEGA_M / s**3 + OMEGA_L)
    return 2.5 * OMEGA_M * expansion(a) / a * quad(lambda s: (s * expansion(s))**-3, 0, a)[0]


def own_solver(wavelength):
    """
    Second method for the middle sizes: the basic equations solved here, without CAMB (Ma & Bertschinger 1995,
    astro-ph/9506072, conformal Newtonian gauge). Simplification: light and atoms move as one fluid until z = 1090, then part at once.
    Returns the share of the depth kept from the CMB to z = 30, and to now (the last stretch from late_fade).
    """
    k, h2, top = 2 * math.pi / wavelength, (H0 / 100)**2, 24
    photons = 2.473e-5 / h2                          # share of today's energy, for T = 2.7255 K
    neutrinos = 0.2271 * 3.044 * photons
    atoms = OMEGA_B_H2 / h2
    dark = OMEGA_M - atoms
    rate = lambda a: HUBBLE * math.sqrt(OMEGA_M / a + photons / a**2 + neutrinos / a**2 + OMEGA_L * a * a)     # (da/dtime)/a
    # state: depth Phi, dark (d, t), atoms (d, t), then light and neutrinos as ladders F_0, F_1, F_2, ...
    def depths(a, state, joined):
        light, ghost = state[5:5 + top], state[5 + top:]
        stress = 0.0 if joined else photons * light[2] / 2
        phi = state[0]
        return phi, phi - 6 * HUBBLE**2 / k**2 / a**2 * (stress + neutrinos * ghost[2] / 2)
    def step(log_a, state, joined):
        a = math.exp(log_a)
        light, ghost, speed = state[5:5 + top], state[5 + top:], rate(a)
        phi, psi = depths(a, state, joined)
        lumps = (dark * state[1] + atoms * state[3]) / a + (photons * light[0] + neutrinos * ghost[0]) / a**2
        dphi = -speed * psi - (k**2 * phi + 1.5 * HUBBLE**2 * lumps) / (3 * speed)
        new = np.zeros_like(state)
        new[0] = dphi
        new[1], new[2] = -state[2] + 3 * dphi, -speed * state[2] + k**2 * psi
        for ladder, out in ((light, new[5:5 + top]), (ghost, new[5 + top:])):
            ells = np.arange(1, top - 1)
            out[0] = -k * ladder[1] + 4 * dphi
            out[1:-1] = k / (2 * ells + 1) * (ells * ladder[:-2] - (ells + 1) * ladder[2:])
            out[1] += 4 * k / 3 * psi
            out[-1] = k * ladder[-2] - top * rate(a) * ladder[-1]           # soft end of the ladder
        if joined:                                                          # one fluid: light feels the atoms' weight
            weight = 0.75 * atoms * a / photons
            flow = 0.75 * k * light[1]
            dflow = (-weight * speed * flow + k**2 * light[0] / 4) / (1 + weight) + k**2 * psi
            new[5 + 1] = 4 * dflow / (3 * k)
            new[5 + 2:5 + top] = 0
            new[3], new[4] = -flow + 3 * dphi, dflow
        else:
            new[3], new[4] = -state[4] + 3 * dphi, -speed * state[4] + k**2 * psi
        return new / speed
    a0 = 1e-7
    tau, share = a0 / (HUBBLE * math.sqrt(photons + neutrinos)), neutrinos / (photons + neutrinos)
    start = np.zeros(5 + 2 * top)
    start[0] = 1 + 0.4 * share
    start[1] = start[3] = -1.5
    start[2] = start[4] = k**2 * tau / 2
    for first in (5, 5 + top):
        start[first], start[first + 1] = -2, 4 / (3 * k) * k**2 * tau / 2
    start[5 + top + 2] = 2 * (k * tau)**2 / 15
    a_cmb = 1 / (1 + Z_CMB)
    first = solve_ivp(step, (math.log(a0), math.log(a_cmb)), start, args=(True,), method="LSODA", rtol=1e-7, atol=1e-9).y[:, -1]
    second = solve_ivp(step, (math.log(a_cmb), math.log(1 / 31)), first, args=(False,), method="LSODA", rtol=1e-7, atol=1e-9).y[:, -1]
    then, later = sum(depths(a_cmb, first, True)), sum(depths(1 / 31, second, False))
    return {"to_z30": later / then, "to_now": later / then * late_fade(1.0) / late_fade(1 / 31)}


# ---------- A cluster, and a void ----------

def coma_then_and_now():
    """The dent a Coma-sized cluster grew from, taken as a round lump that collapsed at redshift zc, against today's well."""
    average = 3 * H0**2 * OMEGA_M / (8 * math.pi * G)
    start_radius = (3 * COMA_MASS / (4 * math.pi * average))**(1 / 3)
    concentration = COMA_R200 / COMA_SCALE
    share = math.log(1 + concentration) - concentration / (1 + concentration)
    today = G * COMA_MASS / COMA_R200 / C**2 * concentration / share        # centre of an NFW well
    edge = G * COMA_MASS / COMA_R200 / C**2                                 # what the mass inside does at the edge
    def dent(zc):
        a = 1 / (1 + zc)
        per_a = 1.686 / (a * late_fade(a))      # a round lump collapses when its linear overdensity reaches 1.686
        return 0.75 * OMEGA_M * (HUBBLE * start_radius)**2 * per_a, per_a / (1 + Z_CMB)
    (now, density_now), (early, _) = dent(0), dent(1)
    density_today = COMA_MASS / (4 / 3 * math.pi * COMA_R200**3) / average - 1
    return {"start_radius_mpc": start_radius, "dent_centre": now, "well_centre_today": today, "well_edge_today_at_least": edge,
            "deepened": today / now, "deepened_if_collapsed_at_z1": today / early,
            "density_contrast_cmb": density_now, "density_contrast_today": density_today, "density_grew": density_today / density_now}


def shell_stretch(k_energy):
    """Radius of a round shell today / its radius without the void (day 3's exact ball, for underdense balls: k < 0)."""
    if abs(k_energy) < 1e-3:                    # nearly average: first-order growing lump (rounding spoils the exact way)
        return 1 - 0.2 * k_energy * late_fade(1.0) / OMEGA_M
    age = lambda x, k: quad(lambda y: 2 / 3 / math.sqrt(OMEGA_M + OMEGA_L * y**2 - k * y**(2 / 3)), 0, x**1.5, epsrel=1e-11)[0]
    return brentq(lambda x: age(x, k_energy) - age(1.0, 0.0), 1.0, 10.0, xtol=1e-11)


def void_then_and_now(radius_today, contrast):
    """A round void with sharp edges. Its hill's height at the centre: 1/2 Om H0² * integral of (missing mass share) r dr."""
    k_inside = brentq(lambda k: shell_stretch(k)**-3 - 1 - contrast, -8, -2e-3)
    start = radius_today / shell_stretch(k_inside)
    shells = start * np.logspace(0, 3, 150)     # outside the edge the missing mass is shared over ever bigger balls
    radii = np.array([q * shell_stretch(k_inside * (start / q)**3) for q in shells])
    if np.any(np.diff(radii) <= 0):
        raise ValueError("shells cross: this simple void model doesn't hold")
    missing = 1 - (radii / shells)**-3
    outside = trapezoid(missing * radii**2, np.log(radii))
    today = 0.5 * OMEGA_M * HUBBLE**2 * (-contrast * radius_today**2 / 2 + outside)
    matter_era = 0.75 * 0.6 * -k_inside * (HUBBLE * start)**2               # linear lump: delta/a = (3/5) K / Omega_m
    return {"radius_today_mpc": radius_today, "contrast_today": contrast, "hill_matter_era": matter_era, "hill_today": today,
            "kept_since_matter_era": today / matter_era}


# ---------- Light crossing the changing map ----------

def shift_on_light(universe):
    """
    Integrated Sachs-Wolfe shift, 2 * integral of (d phi / d time), typical size along one line of sight, from z = 10 to now.
    Way 1: add up the sky pattern multipole by multipole. Way 2: correlate each stretch of the path with every other, directly.
    """
    z_grid = np.concatenate([np.linspace(0, 2, 90), np.linspace(2.1, 10, 40)])
    phi, _ = evolve(universe, z_grid)
    distance = np.array([universe.comoving_radial_distance(z) for z in z_grid])
    change = np.gradient(phi, distance, axis=1)                             # per Mpc of path
    def path_total(steps):
        weights = np.gradient(distance[:steps])
        weights[[0, -1]] = np.abs(np.diff(distance[:steps]))[[0, -1]] / 2
        source = 2 * change[:, :steps] * weights
        gaps = np.abs(distance[:steps, None] - distance[None, :steps])
        total = sum(PRIMORDIAL[i] * source[i] @ np.sinc(K[i] * gaps / math.pi) @ source[i] * w for i, w in enumerate(np.gradient(LOG_K)))
        return math.sqrt(total), source
    direct, source = path_total(len(z_grid))
    by_multipole = []
    for ell in range(0, 61):
        amplitude = np.sum(source * spherical_jn(ell, K[:, None] * distance[None, :]), axis=1)
        by_multipole.append((2 * ell + 1) * trapezoid(PRIMORDIAL * amplitude**2, LOG_K))
    nearby = path_total(int(np.searchsorted(z_grid, 0.15)) + 1)[0]
    return {"typical_direct": direct, "typical_by_multipoles_0_to_60": math.sqrt(sum(by_multipole)),
            "seen_as_pattern_multipoles_2_up": math.sqrt(sum(by_multipole[2:])),
            "in_microkelvin": math.sqrt(sum(by_multipole[2:])) * 2.7255e6, "nearby_supernovae_to_z0.15": nearby}


# ---------- The picture: one slice, three dates, the same patch of universe ----------

BOX, CELLS, SMOOTHING, MAP_REDSHIFTS = 1600.0, 192, 15.0, (Z_CMB, 1.0, 0.0)


def draw_maps(phi, density):
    """Random ripples with the standard spectrum. The same ripples are used at every date, so the maps can be compared."""
    white = np.fft.rfftn(np.random.default_rng(20261228).standard_normal((CELLS,) * 3))
    k_axis, k_last = 2 * math.pi * np.fft.fftfreq(CELLS, BOX / CELLS), 2 * math.pi * np.fft.rfftfreq(CELLS, BOX / CELLS)
    k_all = np.sqrt(k_axis[:, None, None]**2 + k_axis[None, :, None]**2 + k_last[None, None, :]**2)
    k_all[0, 0, 0] = K[0]
    power = np.interp(np.log(k_all), LOG_K, PRIMORDIAL) * 2 * math.pi**2 / k_all**3
    ripples = white * np.sqrt(power / (BOX / CELLS)**3) * np.exp(-(k_all * SMOOTHING)**2 / 2)
    ripples[0, 0, 0] = 0
    maps, stats = {}, {}
    volumes = {}
    for index, name in enumerate(("cmb", "z1", "today")):
        for kind, transfer in (("phi", phi), ("density", density)):
            volume = np.fft.irfftn(ripples * np.interp(np.log(k_all), LOG_K, transfer[:, index]), s=(CELLS,) * 3, axes=(0, 1, 2))
            maps[f"{kind}_{name}"] = volume[:, :, 0].astype(np.float32)
            stats[f"{kind}_{name}_typical"] = float(volume.std())
            volumes[kind, name] = volume.ravel()
    phi_then, phi_now, rho_now = volumes["phi", "cmb"], volumes["phi", "today"], volumes["density", "today"]
    strong = np.abs(phi_then) > phi_then.std()
    stats["map_likeness_phi_then_now"] = float(np.corrcoef(phi_then, phi_now)[0, 1])
    stats["share_changing_sign"] = float(np.mean(phi_then * phi_now < 0))
    stats["share_changing_sign_where_strong"] = float(np.mean((phi_then * phi_now < 0)[strong]))
    # "Do voids rise above the baseline?": among the emptiest tenth of places, how many stand higher than average?
    empty = rho_now < np.quantile(rho_now, 0.1)
    dense = rho_now > np.quantile(rho_now, 0.9)
    stats["emptiest_tenth_above_average"] = float(np.mean(phi_now[empty] > 0))
    stats["densest_tenth_below_average"] = float(np.mean(phi_now[dense] < 0))
    return maps, stats


def emptiest_above_average(phi_now, density_now, longest_wave):
    """The map's 'emptiest tenth' share again, from the spectrum alone (no random map): two linked bell curves."""
    use = K > 2 * math.pi / longest_wave
    add = lambda f: trapezoid(np.where(use, PRIMORDIAL * f * np.exp(-(K * SMOOTHING)**2), 0), LOG_K)
    link = -add(phi_now * density_now) / math.sqrt(add(phi_now**2) * add(density_now**2))
    cut = brentq(lambda x: 0.5 * math.erfc(x / math.sqrt(2)) - 0.1, 0, 3)
    emptiness = np.linspace(cut, 8, 4000)
    share = 0.5 * (1 + np.array([math.erf(link * e / math.sqrt(2 * (1 - link**2))) for e in emptiness]))
    return trapezoid(share * np.exp(-emptiness**2 / 2), emptiness) / math.sqrt(2 * math.pi) / 0.1


def main():
    universe = run_camb()
    history = np.concatenate([[Z_CMB, 1.0, 0.0], np.logspace(math.log10(1100), -1.7, 70), [99.0, 30.0]])
    phi, density = evolve(universe, history)
    today, cmb, z30 = 2, 0, len(history) - 1

    kept = {}
    for wavelength in (30, 60, 100, 150, 200, 300, 500, 1000, 2000, 5000):
        at = lambda column: float(np.interp(math.log(2 * math.pi / wavelength), LOG_K, column))
        kept[wavelength] = {"kept_since_cmb": at(phi[:, today]) / at(phi[:, cmb]), "kept_since_z30": at(phi[:, today]) / at(phi[:, z30]),
                            "density_grew": at(density[:, today]) / at(density[:, cmb])}

    a_cmb = 1 / (1 + Z_CMB)
    formula = late_fade(1.0) * 0.9 / early_fade(a_cmb)

    # Fading rate against measurements: DR = -(d ln phi / d ln a) * (a H/c) / W, W = (1 - chi/chi_cmb)/chi
    chi_cmb = universe.comoving_radial_distance(1100)
    fading, chi_square = [], 0
    for z, value, up, down in MEASURED_FADING:
        a, step = 1 / (1 + z), 0.01
        near, _ = evolve(universe, [z + step, z - step, 0.0])
        column = int(np.argmin(np.abs(K - 0.03)))
        slope = math.log(abs(near[column, 1] / near[column, 0])) / math.log((1 + z + step) / (1 + z - step))
        chi = universe.comoving_radial_distance(z)
        predicted = -slope * a * universe.hubble_parameter(z) / C * chi / (1 - chi / chi_cmb)
        own_slope = (math.log(late_fade(a * 1.005)) - math.log(late_fade(a / 1.005))) / (2 * math.log(1.005))
        sigmas = (value - predicted) / (up if predicted > value else down)
        chi_square += sigmas**2
        fading.append({"z": z, "measured": value, "up": up, "down": down, "predicted": predicted, "sigmas_apart": sigmas,
                       "slope": slope, "slope_without_camb": own_slope, "no_dark_energy_sigmas": value / down})

    maps, map_stats = draw_maps(phi[:, :3], density[:, :3])
    np.savez_compressed(HERE / "maps.npz", **{name: (m / np.abs(m).max() * 32000).astype(np.int16) for name, m in maps.items()},
                        **{name + "_max": np.abs(m).max() for name, m in maps.items()})

    curve = history[3:73]
    at_300 = lambda table: np.array([np.interp(math.log(2 * math.pi / 300), LOG_K, table[:, i]) for i in range(len(history))])
    phi_300, density_300 = at_300(phi), at_300(density)
    light = shift_on_light(universe)
    # Day 1's need: a shared redshift error of 0.0019 (harshest) to 0.0053 would fake the Hubble gap
    ledger = json.loads((HERE.parent / "2026-12-27-small-becomes-big" / "numbers.json").read_text())
    needs = ledger["rework_run_1"]["need_cut_on_measured_redshift"]
    light["times_too_small_for_hubble_gap"] = [needs[n] / light["nearby_supernovae_to_z0.15"] for n in ("near_edge", "even")]
    numbers = {
        "clock_minutes_per_year": {"typical_now": map_stats["phi_today_typical"] * 365.25 * 24 * 60},
        "age_billion_years": {name: float(universe.physical_time(z)) for name, z in (("cmb", Z_CMB), ("z30", 30), ("z1", 1), ("today", 0))},
        "sun_surface_depth": ledger["sun"]["surface"] / 2,
        "map_kept_since_cmb": map_stats["phi_today_typical"] / map_stats["phi_cmb_typical"],
        "map_density_grew": map_stats["density_today_typical"] / map_stats["density_cmb_typical"],
        "kept": kept,
        "typical": {f"{r}_mpc": {name: {"phi": typical(phi[:, i], r), "density": typical(density[:, i], r)}
                                 for name, i in (("cmb", cmb), ("z30", z30), ("z1", 1), ("today", today))} for r in (15, 50)},
        "coma": coma_then_and_now(),
        "voids": [void_then_and_now(30.0, -0.8), void_then_and_now(30.0, -0.3), void_then_and_now(30.0, -0.01)],
        "light": light,
        "maps": map_stats,
        "fading": fading,
        "fading_chi_square_of_6": chi_square,
        "fading_chi_square_if_no_fading": sum((f["measured"] / f["down"])**2 for f in fading),
        "curve_300_mpc": [[z, phi_300[i + 3] / phi_300[cmb], density_300[i + 3] / density_300[cmb]] for i, z in enumerate(curve)],
        "checks": {"own_solver": {w: own_solver(w) for w in (100, 200, 300, 500, 1000, 5000)},
                   "emptiest_above_average_same_box": emptiest_above_average(phi[:, today], density[:, today], BOX),
                   "emptiest_above_average_waves_to_28000_mpc": emptiest_above_average(phi[:, today], density[:, today], 28000.0),
                   "void_shell_linear_over_exact": (1 - 0.2 * -2e-3 * late_fade(1.0) / OMEGA_M - 1) / (shell_stretch(-2e-3) - 1),
                   "kept_5000_mpc_camb": kept[5000]["kept_since_cmb"], "kept_largest_waves_formula": formula,
                   "late_fade_today": late_fade(1.0), "late_fade_from_camb_z30": kept[300]["kept_since_z30"],
                   "late_fade_z30_formula": late_fade(1.0) / late_fade(1 / 31), "early_fade_at_cmb": early_fade(a_cmb),
                   "poisson_today_300_mpc": float(phi_300[today] / density_300[today] / (-1.5 * OMEGA_M * (HUBBLE * 300 / (2 * math.pi))**2))},
    }
    (HERE / "numbers.json").write_text(json.dumps(numbers, indent=1))
    print(json.dumps({k: v for k, v in numbers.items() if k != "curve_300_mpc"}, indent=1))


if __name__ == "__main__":
    main()
