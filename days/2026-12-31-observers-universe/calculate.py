# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy==2.2.6", "scipy==1.15.3", "astropy==7.0.1"]
# ///
"""
calculate.py — the observer's universe. Two universes that give the same distances and redshifts to an observer in the middle:
the standard one (even, with dark energy) and an uneven one (matter only, emptier around us). What tells them apart?

Usage:  uv run days/2026-12-31-observers-universe/calculate.py     (writes numbers.json next to itself; under a minute)

1. The standard universe drawn along the light we receive: how big was each shell when its light left?
2. Find the uneven universe, in two ways: adjust a curve until all distances fit, and solve step by step outward from the centre.
3. What gives it away: galaxies away from the centre see a lopsided CMB, and redshifts drift the other way.
4. Test the machinery where the answer is known exactly: an even, open universe.

uneven_universe.py holds the solution of Einstein's equations, its units and its symbols.
"""

import json
import math
from pathlib import Path

import numpy as np
from astropy import units
from astropy.cosmology import FlatLambdaCDM
from scipy.integrate import cumulative_simpson, solve_ivp
from scipy.interpolate import CubicSpline, make_interp_spline
from scipy.optimize import brentq, least_squares

from uneven_universe import Universe, shell_numbers

HERE = Path(__file__).resolve().parent
C = 299792.458                              # km/s
H0, OMEGA_M = 67.4, 0.315                   # Planck 2018 VI, arXiv:1807.06209 (as on days 1 to 6)
HUBBLE_TIME = 977.792 / H0                  # billion years; also the Hubble length in billion light-years
CM_PER_S_PER_DECADE = C * 1e5 * 10 / (HUBBLE_TIME * 1e9)      # turns a drift in units of H0 into cm/s in ten years
CLUSTER_SPEED, CLUSTER_ERROR, CLUSTER_REDSHIFT = 72, 60, 0.18  # km/s; Planck intermediate XIII, arXiv:1303.5090
OUR_CMB_SPEED = 369.82                      # km/s; Planck 2018 I, arXiv:1807.06205
EARLY = 1e-5                                # "early": this fraction of today's age, when all shells still look alike

# ---------- 1. The standard universe ----------

_log_z = np.linspace(0, math.log(1300), 6001)
_expansion = lambda z: np.sqrt(OMEGA_M * (1 + z) ** 3 + 1 - OMEGA_M)
_comoving = CubicSpline(_log_z, cumulative_simpson(np.exp(_log_z) / _expansion(np.expm1(_log_z)), x=_log_z, initial=0))
standard_size = lambda z: _comoving(np.log1p(z)) / (1 + z)                                     # shell radius when light left, in c/H0
standard_size_slope = lambda z: 1 / (_expansion(z) * (1 + z)) - standard_size(z) / (1 + z)


def shells_we_see():
    """Radius (when the light left), distance now, light-travel time and density of the shells of the standard universe, with radiation."""
    model = FlatLambdaCDM(H0=H0, Om0=OMEGA_M, Tcmb0=2.7255, Neff=3.046)
    gly = lambda length: length.to_value(units.lyr) / 1e9
    row = lambda z: {"z": float(z), "radius_then_gly": gly(model.angular_diameter_distance(z)), "distance_now_gly": gly(model.comoving_distance(z)),
                     "years_ago_billion": float(model.lookback_time(z).value), "density_times_today": float((1 + z) ** 3)}
    grid = np.expm1(np.linspace(math.log(1.002), math.log(1090.9), 400))
    curve = [row(z) for z in grid]
    widest = max(curve, key=lambda shell: shell["radius_then_gly"])
    cmb = row(1089.9)
    return {"curve": [[s["z"], s["years_ago_billion"], s["radius_then_gly"], s["distance_now_gly"]] for s in curve], "widest": widest, "cmb": cmb,
            "widest_over_cmb": widest["radius_then_gly"] / cmb["radius_then_gly"], "age_billion_years": float(model.age(0).value),
            "examples": [row(z) for z in (0.1, 0.5, 1, 2, 3, 10)]}


# ---------- 2. Finding the uneven universe ----------

KNOTS = np.linspace(0, 1, 14) ** 1.6 * 3.0          # labels r at which the curvature is adjusted; closer together near the centre


def many_rays(curvatures, curve, slope, last_w, steps=400):
    """Follow light from today's centre outward (back in time) in many trial universes at once. Fixed steps in w = t^(1/3)."""
    w_values = np.linspace(1, last_w, steps + 1)
    step = w_values[1] - w_values[0]

    def change(w, r):
        t = w**3
        k, k_slope = np.sum(curve(r) * curvatures, axis=1), np.sum(slope(r) * curvatures, axis=1)
        s, s_t, s_k, s_tk = shell_numbers(t, k)
        room, stretch = np.sqrt(1 + k * r * r), s + r * k_slope * s_k
        return -room / stretch * 3 * w * w, -(s_t + r * k_slope * s_tk) / stretch * 3 * w * w, r * s

    r, log_z, sizes, logs = np.zeros(len(curvatures)), np.zeros(len(curvatures)), [], []
    for w in w_values:
        a = change(w, r)
        sizes.append(a[2]); logs.append(log_z)
        b = change(w + step / 2, r + step / 2 * a[0])
        c = change(w + step / 2, r + step / 2 * b[0])
        d = change(w + step, r + step * c[0])
        r = r + step / 6 * (a[0] + 2 * b[0] + 2 * c[0] + d[0])
        log_z = log_z + step / 6 * (a[1] + 2 * b[1] + 2 * c[1] + d[1])
    return np.array(logs), np.array(sizes)


def fit_all_distances(highest_z=1000):
    """Way 1: adjust k at the knots until the size-redshift relation is the standard one, from z = 0.01 to highest_z."""
    curve = make_interp_spline(KNOTS, np.eye(len(KNOTS)), k=3)
    slope = curve.derivative()
    grid = np.linspace(math.log(1.01), math.log(1 + highest_z), 120)
    target = standard_size(np.expm1(grid))
    last_w = 0.9 * math.sqrt(0.8 / (1 + highest_z))

    def misses(trials):
        logs, sizes = many_rays(trials, curve, slope, last_w)
        found = []
        for i, trial in enumerate(trials):
            s, s_t, _, _ = shell_numbers(1.0, trial[0])
            found.append(CubicSpline(logs[:, i], sizes[:, i])(grid) * s_t / s / target - 1)
        return np.array(found)

    def slopes(point):
        nudge = 1e-5 * np.eye(len(point))
        both = misses(np.r_[point + nudge, point - nudge])
        return ((both[:len(point)] - both[len(point):]) / 2e-5).T

    start = 2.2 * np.exp(-KNOTS / 0.35)
    fit = least_squares(lambda point: misses(point[None])[0], start, jac=slopes, x_scale="jac", max_nfev=30)
    return fit.x, float(np.max(np.abs(fit.fun)))


def universe_from(values):
    curve = make_interp_spline(KNOTS, values, k=3)
    slope, end = curve.derivative(), KNOTS[-1]
    return Universe(lambda r: (curve(np.minimum(r, end)), np.where(r < end, slope(np.minimum(r, end)), 0.0)))


def solve_outward(k_centre, highest_z):
    """Way 2: at each step the wanted distance fixes the slope of k. Needs only the value of k at the centre."""
    s, s_t, _, _ = shell_numbers(1.0, k_centre)
    rate, first = s_t / s, 1e-3

    def first_step(k_slope):
        straight = Universe(lambda r: (k_centre + k_slope * r, k_slope))
        def change(r, state):
            _, _, stretch, stretch_rate, room = straight.geometry(state[0], r)
            return [-stretch / room, stretch_rate / room]
        end = solve_ivp(change, (0, first), [1.0, 0.0], rtol=1e-12, atol=1e-14).y[:, -1]
        return end, straight.geometry(end[0], first)[0] - standard_size(math.expm1(end[1])) / rate
    start_slope = brentq(lambda x: first_step(x)[1], -60, 60)
    begin = first_step(start_slope)[0]

    def change(r, state):
        t, log_z, k = state
        s, s_t, s_k, s_tk = shell_numbers(t, k)
        room = math.sqrt(max(1 + k * r * r, 1e-9))
        wanted = float(standard_size_slope(math.expm1(log_z))) / rate * math.exp(log_z)
        left = room - r * s_t
        k_slope = (wanted * s_t - s * left) / (r * (s_k * left - wanted * s_tk))
        return [-(s + r * k_slope * s_k) / room, (s_t + r * k_slope * s_tk) / room, k_slope]
    # Stop at the wanted redshift, or as soon as k runs away (its slope is steepest, about -11, at the centre of the smooth solution)
    stops = [lambda r, y: y[1] - math.log1p(highest_z), lambda r, y: abs(change(r, y)[2]) - 15]
    for stop in stops:
        stop.terminal = True
    return solve_ivp(change, (first, 2), [begin[0], begin[1], k_centre + start_slope * first], rtol=1e-8, atol=1e-10, events=stops), start_slope, change


def solve_from_centre():
    """Too much curvature at the centre bends the solution up, too little bends it down: halve the gap between the two."""
    low, high = 2.0, 2.5
    while high - low > 1e-7:
        middle = (low + high) / 2
        path, slope, change = solve_outward(middle, 1.57)
        if path.t_events[0].size:           # got to z = 1.57, just short of the widest shell, without running away: good enough
            break
        if change(path.t[-1], path.y[:, -1])[2] > 0:
            high = middle
        else:
            low = middle
    return middle, slope, path


# ---------- 3. What gives it away ----------

def lopsided_speed(universe, r, t, early=EARLY):
    """Speed (km/s) that a galaxy at shell r, time t would infer from its CMB: compare light from beyond with light that crossed the centre."""
    beyond = universe.ray(t, r, +1, early)[1]
    across = universe.ray(t, r, -1, early)[1]
    return math.tanh((across - beyond) / 2) * C


def redshift_drift(universe, redshifts):
    """dz per unit of today's age, for galaxies now seen at these redshifts: compare the light received slightly later and earlier."""
    nudge = 1e-3
    keep = lambda now: now * np.linspace(1, 0.2, 700) ** 3
    r_now, log_now = universe.ray(1.0, 0.0, +1, keep(1.0)[-1], keep(1.0))
    shells = np.interp(np.log1p(redshifts), log_now, r_now)
    log_at = []
    for now in (1 + nudge, 1 - nudge):
        r, log_z = universe.ray(now, 0.0, +1, keep(now)[-1], keep(now))
        log_at.append(CubicSpline(r, log_z)(shells))
    return (np.exp(log_at[0]) - np.exp(log_at[1])) / (2 * nudge)


def look_at(universe):
    """Everything we want to know about the uneven universe."""
    k_centre = float(universe.curvature(0.0)[0])
    s, s_t, _, _ = shell_numbers(1.0, k_centre)
    rate = float(s_t / s)                                       # expansion rate at the centre, in units of 1/age
    gly = rate * HUBBLE_TIME                                    # one light-age in billion light-years, if that rate is 67.4 km/s/Mpc
    labels = np.linspace(0, 2.9, 291)
    now = [(float(universe.geometry(1.0, r)[0]) * gly, float(universe.density(1.0, r))) for r in labels]
    far = 1.0                                                   # density of a k = 0 universe of the same age
    half = next(i for i, point in enumerate(now) if point[1] > (now[0][1] + far) / 2)
    times = np.linspace(1, 0.03, 900) ** 3
    r_seen, log_seen = universe.ray(1.0, 0.0, +1, times[-1], times)
    redshifts = np.array([0.05, 0.1, CLUSTER_REDSHIFT, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 3.0, 4.0])
    half_z = list(redshifts).index(0.5)
    r_at, t_at = np.interp(np.log1p(redshifts), log_seen, r_seen), np.interp(np.log1p(redshifts), log_seen, times)
    speeds = [lopsided_speed(universe, r, t) for r, t in zip(r_at, t_at)]
    near = 0.002
    speed_near = lopsided_speed(universe, near, 1.0)
    offset = near * float(s) * gly * 1e9 * OUR_CMB_SPEED / speed_near       # light-years
    drift_z = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.65, 0.8, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0])
    drift = redshift_drift(universe, drift_z) / rate                         # in units of H0
    to_speed = lambda dz: dz / (1 + drift_z) * CM_PER_S_PER_DECADE
    stretch_all = [float(universe.geometry(t, r)[2]) for t in (0.01, 0.1, 0.5, 1.0) for r in labels]
    cluster = speeds[2]
    return {
        "age_billion_years": gly, "matter_share_at_centre": float(4 / 9 / (s**3 * rate**2)), "k_centre": k_centre,
        "expansion_far_away_km_s_mpc": 2 / 3 / rate * H0,
        "density_now": [list(point) for point in now], "density_centre_over_far": now[0][1], "half_way_out_gly": now[half][0], "density_at_edge_over_far": now[-1][1],
        "shells_never_cross": min(stretch_all) > 0,
        "speeds": [[float(z), v] for z, v in zip(redshifts, speeds)], "speed_check_earlier_start": lopsided_speed(universe, r_at[half_z], t_at[half_z], EARLY / 10),
        "cluster_test": {"predicted": cluster, "measured": CLUSTER_SPEED, "error": CLUSTER_ERROR, "errors_away": (cluster - CLUSTER_SPEED) / CLUSTER_ERROR},
        "furthest_from_centre_light_years": offset, "furthest_over_half_way": offset / (now[half][0] * 1e9), "chance_by_volume": (offset / (now[half][0] * 1e9)) ** 3,
        "drift": [[float(z), a, b] for z, a, b in zip(drift_z, to_speed(drift), to_speed((1 + drift_z) - _expansion(drift_z)))],
    }


# ---------- 4. Known answers ----------

def known_answers():
    """An even, open universe is the special case k = constant, where textbooks give exact formulas."""
    k = 1.5
    even = Universe(lambda r: (k, 0.0))
    s, s_t, _, _ = shell_numbers(1.0, k)
    rate, matter = s_t / s, 4 / 9 / (s * s_t**2)
    times = np.linspace(1, 0.3, 200) ** 3
    r, log_z = even.ray(1.0, 0.0, +1, times[-1], times)
    z = np.expm1(log_z[1:])
    size = r[1:] * shell_numbers(times[1:], k)[0]
    root = np.sqrt(1 + matter * z)
    mattig = 2 / (rate * matter**2 * (1 + z) ** 2) * (matter * z + (matter - 2) * (root - 1))
    some_z = np.array([0.5, 1.0, 2.0])
    exact_drift = (1 + some_z) * rate - rate * np.sqrt(matter * (1 + some_z) ** 3 + (1 - matter) * (1 + some_z) ** 2)
    return {"distance_worst_miss": float(np.max(np.abs(size / mattig - 1)[5:])), "drift_worst_miss": float(np.max(np.abs(redshift_drift(even, some_z) / exact_drift - 1))),
            "lopsided_speed_km_s": lopsided_speed(even, 0.4, 0.5)}


def small_version(values, redshift=CLUSTER_REDSHIFT):
    """Weaken the uneven universe until its clusters pass the Planck limit (two errors above the measured speed). How much of dark energy's
    effect on distances does it still copy, compared with an even matter-only universe?"""
    limit = CLUSTER_SPEED + 2 * CLUSTER_ERROR

    def look(share):
        universe = universe_from(share * np.asarray(values))
        times = np.linspace(1, 0.5, 400) ** 3
        r, log_z = universe.ray(1.0, 0.0, +1, times[-1], times)
        at = lambda z: (float(np.interp(math.log1p(z), log_z, r)), float(np.interp(math.log1p(z), log_z, times)))
        s, s_t, _, _ = shell_numbers(1.0, float(universe.curvature(0.0)[0]))
        far_shell, far_time = at(0.5)
        return lopsided_speed(universe, *at(redshift)), float(universe.geometry(far_time, far_shell)[0] * s_t / s)
    share = brentq(lambda x: look(x)[0] - limit, 1e-3, 0.3, xtol=1e-5)
    even = 2 * (1 - 1.5**-0.5) / 1.5
    return {"curvature_share": share, "speed": look(share)[0], "share_of_dark_energy_effect_z_0.5": (look(share)[1] - even) / (float(standard_size(0.5)) - even)}


def matter_only_misses():
    """How wrong is a plain matter-only even universe? Distances at z = 0.5 and 1, as a fraction of the standard ones."""
    return {str(z): float(2 * (1 - (1 + z) ** -0.5) / (1 + z) / standard_size(z) - 1) for z in (0.5, 1.0)}


def main():
    values, worst = fit_all_distances()
    universe = universe_from(values)
    k_centre, start_slope, path = solve_from_centre()
    # Compare the two ways shell by shell, out to z = 1.2 (beyond, the second way becomes unstable near the widest shell)
    trusted = path.y[1] < math.log(2.2)
    two_ways = [abs(float(universe.curvature(r)[0]) - k) / k_centre for r, k in zip(path.t[trusted], path.y[2][trusted])]
    numbers = {
        "standard": shells_we_see(),
        "uneven": look_at(universe),
        "fit": {"worst_distance_miss": worst, "k_at_knots": values.tolist(), "knots": KNOTS.tolist()},
        "second_way": {"k_centre": k_centre, "slope_at_centre": start_slope, "worst_difference_over_k_centre": max(two_ways)},
        "small_version": small_version(values),
        "known_answers": known_answers(),
        "matter_only_misses": matter_only_misses(),
    }
    (HERE / "numbers.json").write_text(json.dumps(numbers, indent=1))
    shown = json.loads(json.dumps(numbers))
    shown["standard"].pop("curve"); shown["uneven"].pop("density_now"); shown.pop("fit")
    print(json.dumps(shown, indent=1), worst)


if __name__ == "__main__":
    main()
