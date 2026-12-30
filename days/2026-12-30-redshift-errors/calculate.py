# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy"]
# ///
"""
calculate.py — how large a redshift error would move the Hubble constant, what gravity can supply, and whether the dense
early universe adds a gravitational redshift of its own.

Usage:  uv run days/2026-12-30-redshift-errors/calculate.py     (writes numbers.json; redshift-counts.json comes from read_redshifts.py)

Units inside: H0 = 1 and c = 1, so times are in 1/H0 and lengths in c/H0. A "+" shift makes redshifts larger, and the measured H0 too high.
"""

import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
C = 299792.458                                      # km/s
H0_EARLY, OMEGA_M = 67.4, 0.315                     # Planck 2018 VI, arXiv:1807.06209
H0_LOCAL = 73.50                                    # H0DN Collaboration, arXiv:2510.23823
HUBBLE_LENGTH, HUBBLE_TIME = C / H0_EARLY, 977.792 / H0_EARLY   # Mpc, billion years
Z_CMB = 1090                                        # Planck 2018 VI, rounded
SUPERNOVA_SCATTER = 0.135                           # magnitudes, Riess et al. 2022, arXiv:2112.04510
MOTION_SCATTER = 250.0                              # km/s, uncertainty of each galaxy's own motion, Carr et al. 2022

# Shifts of redshift. The first three and the last are results of earlier days (LEDGER.md); sources are listed there.
SHIFTS = {
    "our_well_and_motion": -2.1e-6,                 # day 1
    "changing_wells_on_the_way": 6.5e-6,            # day 4, upper estimate, random sign
    "supernovae_deep_in_clusters": 3.3e-5,          # day 1, only if all of them were there
    "our_surroundings_95_percent": 4e-5,            # Wojtak et al. 2015, arXiv:1504.00718, random sign
}
# Table in Carr et al. 2022: change of H0 (km/s/Mpc) when all redshifts are shifted by this much, and the supernovae refitted
CARR_TEST = {"shift": 4e-5, "up": 0.06, "down": -0.05}
KEENAN_RADIUS_MPC = 300 * 70 / H0_EARLY             # Keenan, Barger & Cowie 2013, arXiv:1304.2884: 300 Mpc for H0 = 70
VOID_DEPTHS = {"claimed": -0.30, "needed": -0.44}   # Moretti et al. 2026, arXiv:2607.20257
BANIK_TEST = {"measured": -0.001, "error": 0.007, "void_model": 0.0084}  # Banik et al. 2026, arXiv:2606.02712


def expansion(z, matter=OMEGA_M):
    return math.sqrt(matter * (1 + z) ** 3 + 1 - matter)


# ---------- 1. How a redshift error moves H0 ----------

DECELERATION = 1.5 * OMEGA_M - 1                    # q0 of a flat universe


def recession(z):
    """Distance now, in Hubble lengths: the standard series to third order (Riess et al. 2022 use it with q0 = -0.55, j0 = 1)."""
    q = DECELERATION
    return z / (1 + z) * (1 + 0.5 * (1 - q) * z - (1 - q - 3 * q * q + 1) * z * z / 6)


def supernova_sample():
    """Redshift bins' middles and counts, from the figure."""
    data = json.loads((HERE / "redshift-counts.json").read_text())
    edges = np.array(data["bin_edges"])
    return np.sqrt(edges[1:] * edges[:-1]), np.array(data["counts"], float), data


def fit_weights(z, counts):
    """Nearby supernovae count less, because their own motion blurs their redshift."""
    blur = 5 / math.log(10) * MOTION_SCATTER / (C * z)
    return counts / (SUPERNOVA_SCATTER**2 + blur**2)


def hubble_factor(shift, z, weights, real):
    """Measured H0 over true H0 when measured redshifts are z + shift.

    Brightness fixes the distance. A `real` shift (gravity, motion) also dims the light, so one factor (1+z) cancels
    (Davis et al. 2019, eq. 12). A plain measuring error doesn't dim anything.
    """
    true = z - shift
    ratio = recession(z) / recession(true)
    if not real:
        ratio = ratio * (1 + z) / (1 + true)
    return math.exp(np.average(np.log(ratio), weights=weights))


def shift_for(factor, z, weights, real):
    return brentq(lambda s: hubble_factor(s, z, weights, real) - factor, -0.01, 0.018)


def redshift_needs():
    z, counts, data = supernova_sample()
    gap = H0_LOCAL / H0_EARLY
    weights = fit_weights(z, counts)
    size = CARR_TEST["shift"]
    change = lambda shift, real: H0_LOCAL * (1 - 1 / hubble_factor(shift, z, weights, real))
    rng = np.random.default_rng(6)                  # second way: fake supernovae, true H0 = 67.4, shifted, then fitted
    need = shift_for(gap, z, weights, True)
    fake = rng.choice(z, 400_000, p=counts / counts.sum())
    noise = rng.normal(0, np.sqrt(SUPERNOVA_SCATTER**2 + (5 / math.log(10) * MOTION_SCATTER / (C * fake)) ** 2))
    distance = np.array([true_distance(v) for v in np.unique(fake - need)])[np.unique(fake - need, return_inverse=True)[1]]
    magnitude = 5 * np.log10(distance / H0_EARLY * (1 + fake)) + noise
    fitted = 10 ** (np.average(5 * np.log10(recession(fake) * (1 + fake)) - magnitude, weights=fit_weights(fake, 1.0)) / 5)
    return {"sample": {key: data[key] for key in ("points_in_figure", "points_in_range", "mean_redshift", "median_redshift")},
            "need_real_shift": need, "need_measuring_error": shift_for(gap, z, weights, False),
            "need_real_shift_unweighted": shift_for(gap, z, counts, True),
            "need_at_nearest": shift_for(gap, np.array([0.0233]), [1], True), "need_at_farthest": shift_for(gap, np.array([0.15]), [1], True),
            "need_if_mean_redshift_0.055": need_with_mean(0.055, z, counts, gap),
            "h0_nearest_and_farthest_if_shared": [H0_EARLY * hubble_factor(need, np.array([edge]), [1], True) for edge in (0.0233, 0.15)],
            "need_for_1_km_s_mpc": shift_for(H0_LOCAL / (H0_LOCAL - 1), z, weights, True),
            "h0_change": {name: change(shift, True) for name, shift in SHIFTS.items()},
            "share_of_need": {name: abs(shift) / need for name, shift in SHIFTS.items()},
            "times_too_small_lined_up": need / (4e-5 + 3.3e-5 + 2.1e-6),
            "checks": {"carr_shift_ours": change(size, False), "carr_shift_published": [CARR_TEST["up"], -CARR_TEST["down"]],
                       "fake_supernovae_true_67.4_fitted": fitted}}


def need_with_mean(mean, z, counts, gap):
    """The published sample of 277 averages 0.055 (Riess et al. 2022), a little nearer than the figure's points: tilt the counts to match."""
    tilt = brentq(lambda k: np.average(z, weights=counts * np.exp(-k * z)) - mean, -20, 60)
    return shift_for(gap, z, fit_weights(z, counts * np.exp(-tilt * z)), True)


def range_test(need):
    """Fit H0 out to z = 0.15, then out to 0.59, as in figure 13 (H0 against z_max) of Carr et al. 2022. One shared shift matters less far away, so H0 would fall."""
    z, counts, data = supernova_sample()
    edges = np.array(data["far_bin_edges"])
    all_z = np.concatenate([z, np.sqrt(edges[1:] * edges[:-1])])
    all_counts = np.concatenate([counts, data["far_counts"]])
    grid = np.linspace(0, 0.7, 1401)
    table = np.array([true_distance(v) for v in grid])
    def change(shift):
        logs = np.log(np.interp(all_z, grid, table) / np.interp(all_z - shift, grid, table))
        weights = fit_weights(all_z, all_counts)
        near = math.exp(np.average(logs[:z.size], weights=weights[:z.size]))
        return H0_LOCAL * (math.exp(np.average(logs, weights=weights)) / near - 1)
    # Published change, read by eye from the plot: +0.4 (error 0.12); its grey band for matter shares of 0.35 to 0.25 runs from -0.06 to +0.98.
    lowest = -0.06 - 2 * 0.12
    return {"h0_change_predicted": change(need), "h0_change_published_by_eye": 0.41, "published_error_by_eye": 0.12, "published_band_by_eye": [-0.06, 0.98],
            "largest_shift_allowed": brentq(lambda s: change(s) - lowest, 1e-6, 0.01)}


def true_distance(z):
    return quad(lambda x: 1 / expansion(x), 0, z)[0]


# ---------- 2. A large local void: outflow against gravity ----------

def void_expansion(depth):
    """Extra expansion rate inside an even void today, with the same age as outside (its own small Friedmann universe)."""
    def age(size, k):
        return quad(lambda x: 2 * x * x / math.sqrt(OMEGA_M + k * x * x + (1 - OMEGA_M) * x**6), 0, math.sqrt(size))[0]
    size = (1 + depth) ** (-1 / 3)
    k = brentq(lambda k: age(size, k) - age(1, 0), 0, 10)
    return math.sqrt(OMEGA_M / size**3 + k / size**2 + 1 - OMEGA_M) - 1


def void_gravity(depth, radius_mpc):
    """Height of the centre above far away, for an even void with nothing piled up at its edge: an upper estimate."""
    return -0.75 * OMEGA_M * depth * (radius_mpc / HUBBLE_LENGTH) ** 2


def voids():
    far_supernova = true_distance(0.15) * HUBBLE_LENGTH
    result = {"radius_claimed_mpc": KEENAN_RADIUS_MPC, "distance_z0.15_mpc": far_supernova}
    for name, depth in VOID_DEPTHS.items():
        extra = void_expansion(depth)
        result[name] = {"depth": depth, "extra_expansion": extra, "outflow_at_edge": extra * KEENAN_RADIUS_MPC / HUBBLE_LENGTH,
                        "gravity": void_gravity(depth, KEENAN_RADIUS_MPC), "gravity_if_out_to_z0.15": void_gravity(depth, far_supernova)}
    result["depth_needed_ours"] = brentq(lambda d: void_expansion(d) - (73.17 / 67.4 - 1), -0.9, -0.1)  # their two values of H0
    result["depth_needed_published"] = -0.442
    return result


# ---------- 3. One redshift, split two ways ----------

def two_splits(distance, matter):
    """Light from a galaxy at `distance` (now, in Hubble lengths), to second order in distance.

    Einstein's equations near any centre look like Newton's: matter moves outward and sits in a potential q (H r/c)² / 2, zero at the centre.
    `us`: we are the centre, at rest. The galaxy moves, and the light falls down to us. `galaxy`: the other way round, and the light climbs up.
    """
    q = 1.5 * matter - 1
    def doppler(speed):
        return math.sqrt((1 + speed) / (1 - speed)) - 1
    def gravity(place):
        return 0.5 * q * place**2
    speed_then = distance + q * distance**2         # speed of the galaxy when the light left: farther back in time, H was larger and r smaller
    exact = brentq(lambda z: quad(lambda x: 1 / expansion(x, matter), 0, z)[0] - distance, 0, 5)
    ours, theirs = (doppler(speed_then), -gravity(distance)), (doppler(distance), gravity(distance))
    total = lambda pair: (1 + pair[0]) * (1 + pair[1]) - 1
    return {"exact": exact, "us": {"motion": ours[0], "gravity": ours[1], "total": total(ours)},
            "galaxy": {"motion": theirs[0], "gravity": theirs[1], "total": total(theirs)}}


def split_report():
    result = {name: two_splits(0.1, matter) for name, matter in (("matter_only", 1.0), ("today", OMEGA_M))}
    # The leftover must shrink 8 times each time the distance is halved (third order). A wrong second-order term would shrink only 4 times.
    def leftover(distance, matter, centre):
        case = two_splits(distance, matter)
        return case[centre]["total"] - case["exact"]
    result["leftover_shrinks_by"] = {f"{centre}_{matter}": leftover(0.02, matter, centre) / leftover(0.01, matter, centre)
                                     for centre in ("us", "galaxy") for matter in (1.0, OMEGA_M)}
    return result


# ---------- 4. The dense early universe ----------

def early_universe():
    radiation = 9.2e-5                              # photons and light neutrinos, from T = 2.7255 K; only matters for the ages
    def age(z):
        rate = lambda a: math.sqrt(OMEGA_M / a**3 + radiation / a**4 + 1 - OMEGA_M - radiation)
        return quad(lambda a: 1 / (a * rate(a)), 0, 1 / (1 + z), epsrel=1e-10)[0] * HUBBLE_TIME
    potential = 3.6e-5                              # typical depth of the map at the CMB, day 4
    return {"density_then_over_now": (1 + Z_CMB) ** 3, "age_at_cmb_years": age(Z_CMB) * 1e9, "age_z10_billion_years": age(10),
            "stretch_from_cmb_to_z10": (1 + Z_CMB) / 11, "stretch_since": 11,
            "clump_shift": potential / 3, "clump_shift_microkelvin": potential / 3 * 2.7255e6,
            "uniform_extra_shift_allowed": BANIK_TEST}


# ---------- 5. Trying to break day 5: a void made of falling shells, in Newton's gravity ----------

def newton_void(centre_depth=-0.8, radius_mpc=30.0, shells=900):
    """The clock lead at the centre, in years. Shells start as a faint ripple at z = 1000 and only feel the mass inside them.

    The ripple has day 5's shape. Everything else is worked out differently: forces instead of an exact solution, and adding up in Newton's potential.
    """
    label = np.linspace(0, 1, shells + 1)[1:]                      # starting distance over the edge's
    full = math.sqrt(1 + 0.15**2) - 0.15
    shape = (1 - (np.sqrt(label**2 + 0.15**2) - 0.15) / full) ** 3
    a_start = 1e-3
    t_start = 2 / 3 / math.sqrt(OMEGA_M) * a_start**1.5            # dark energy doesn't matter yet
    today = quad(lambda a: 1 / (a * math.sqrt(OMEGA_M / a**3 + 1 - OMEGA_M)), 0, 1)[0]
    mass = 0.5 * OMEGA_M * label**3                                # G × mass inside, the same at all times

    def evolve(strength):
        contrast = -strength * shape * a_start                     # average contrast inside each shell, growing mode
        size = a_start * label * (1 - contrast / 3)
        speed = math.sqrt(OMEGA_M / a_start**3) * size * (1 - contrast / 3)
        force = lambda t, y: np.concatenate([y[shells:], -mass / y[:shells] ** 2 + (1 - OMEGA_M) * y[:shells]])
        return solve_ivp(force, (t_start, today), np.concatenate([size, speed]), method="DOP853", rtol=1e-10, atol=1e-14, dense_output=True)

    def depth_today(strength):
        inner = evolve(strength).y[0, -1]
        return (label[0] / inner) ** 3 - 1 - centre_depth
    solution = evolve(brentq(depth_today, 0.5, 20, xtol=1e-8))

    def height(t):
        size = solution.sol(t)[:shells]
        background = scale_factor(t)
        missing = mass - 0.5 * OMEGA_M * (size / background) ** 3  # G × (mass inside minus the average)
        return -np.trapezoid(missing / size**2, size) - missing[0] / size[0] / 2

    def scale_factor(t):
        return (OMEGA_M / (1 - OMEGA_M)) ** (1 / 3) * math.sinh(1.5 * math.sqrt(1 - OMEGA_M) * t) ** (2 / 3)
    final = solution.y[:shells, -1]
    density = np.diff(label**3) / np.diff(final**3) - 1            # contrast between neighbouring shells
    crossing = np.argmax(density > 0)
    scale = radius_mpc / HUBBLE_LENGTH / (0.5 * (final[crossing] + final[crossing + 1]))
    lead = quad(height, t_start, today, limit=200, epsrel=1e-6)[0] * scale**2 * HUBBLE_TIME * 1e9
    return {"lead_years": lead, "height_today": float(height(today) * scale**2), "day5_lead_years": 52963, "day5_height": 2.845e-6}


def main():
    results = {"redshift": redshift_needs(), "voids": voids(), "splits": split_report(), "early": early_universe(), "break_day5": newton_void()}
    results["break_day5"]["convergence_450_shells"] = newton_void(shells=450)["lead_years"]
    need = results["redshift"]["need_real_shift"]
    results["range_test"] = range_test(need)
    z, counts, _ = supernova_sample()
    void_shift = results["voids"]["claimed"]["gravity"]
    results["voids"]["claimed"]["h0_change_gravity"] = H0_LOCAL * (1 - 1 / hubble_factor(void_shift, z, fit_weights(z, counts), True))
    results["voids"]["claimed"]["gravity_share_of_need"] = results["voids"]["claimed"]["gravity"] / need
    results["voids"]["needed"]["gravity_share_of_need"] = results["voids"]["needed"]["gravity"] / need
    (HERE / "numbers.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
