# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy==2.2.6", "scipy==1.15.3"]
# ///
"""
calculate.py — void clocks. How far does a clock in an empty void run ahead of other clocks, and what does "now" mean?

Usage:  uv run days/2026-12-29-void-clocks/calculate.py     (writes numbers.json next to itself; a few seconds)

Main tool: an exact solution of Einstein's equations for a round void in dust and dark energy (Lemaître-Tolman-Bondi, "LTB").
Every shell of matter, at label r, has size R = r * s(t, k), where s follows its own Friedmann equation:
    (ds/dt)² = matter/s + k(r) + dark_energy * s²
k(r) is positive inside the void (it expands faster) and zero outside, where the universe is the ordinary smooth one.
All shells start together at t = 0, and t is the time shown by every freely falling clock.

Units inside: H0 = 1 and c = 1, so times are in 1/H0 and lengths in c/H0.
"""

import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
DAYS = HERE.parent
C = 299792.458                                  # km/s
H0, OMEGA_M = 67.4, 0.315                       # Planck 2018 VI, arXiv:1807.06209 (as on days 1 to 4)
HUBBLE_LENGTH = C / H0                          # Mpc
HUBBLE_TIME = 977.792 / H0                      # billion years
T_CMB = 2.725                                   # kelvin, the value used in the timescape papers
NODES, WEIGHTS = np.polynomial.legendre.leggauss(60)


class Void:
    """A round void in a smooth universe. `matter` is Omega_m outside; `depth` is the density contrast at the centre today."""

    def __init__(self, matter, depth, edge_label):
        self.matter, self.dark, self.edge = matter, 1 - matter, edge_label
        self.now = self.time(1.0, 0.0)
        # The centre's size today follows from its density: density goes as 1/s³
        centre_size = (1 / (1 + depth)) ** (1 / 3)
        self.k_centre = brentq(lambda k: self.time(centre_size, k) - self.now, 0, 50) if depth else 0.0

    def time(self, s, k):
        """Age at which a shell with curvature number k reaches size s (s = x² keeps the integral smooth at the start)."""
        x = 0.5 * math.sqrt(s) * (NODES + 1)
        return 0.5 * math.sqrt(s) * float(np.sum(WEIGHTS * 2 * x**2 / np.sqrt(self.matter + k * x**2 + self.dark * x**6)))

    def size(self, t, k):
        """s at age t, and how s changes with k at fixed t."""
        s = self.matter ** (1 / 3) * (1.5 * t) ** (2 / 3)
        for _ in range(60):
            step = (self.time(s, k) - t) * self.speed(s, k)
            s = max(s - step, s / 3)
            if abs(step) < 1e-14 * s:
                break
        x = 0.5 * math.sqrt(s) * (NODES + 1)
        time_by_k = -0.5 * math.sqrt(s) * float(np.sum(WEIGHTS * x**4 / (self.matter + k * x**2 + self.dark * x**6) ** 1.5))
        return s, -time_by_k * self.speed(s, k)

    def speed(self, s, k):
        return math.sqrt(self.matter / s + k + self.dark * s * s)

    def curvature(self, r):
        """k(r) and its slope: smooth, largest at the centre, zero from the edge outward. It falls gently, so that shells don't collide."""
        if r >= self.edge:
            return 0.0, 0.0
        x, rounding = r / self.edge, 0.15                     # rounding keeps the centre smooth instead of pointed
        full = math.sqrt(1 + rounding**2) - rounding
        q = (math.sqrt(x * x + rounding**2) - rounding) / full
        return self.k_centre * (1 - q) ** 3, -3 * self.k_centre * (1 - q) ** 2 * x / math.sqrt(x * x + rounding**2) / full / self.edge

    def shell(self, t, r):
        """R/r, dR/dr, d²R/dtdr and the room factor sqrt(1 + k r²)."""
        k, slope = self.curvature(r)
        s, s_by_k = self.size(t, k)
        v = self.speed(s, k)
        v_by_k = (1 + (-self.matter / s**2 + 2 * self.dark * s) * s_by_k) / (2 * v)
        return s, s + r * slope * s_by_k, v + r * slope * v_by_k, math.sqrt(1 + k * r * r)

    def cmb_warmth(self, age):
        """ln(CMB temperature seen by the clock at the centre / seen by a clock far outside, today), when the centre's clock shows `age`.

        A light ray is followed backwards from the centre to the edge. Outside, the usual rule (temperature goes as 1/size) holds.
        """
        def ray(r, state):
            _, stretch, stretch_rate, room = self.shell(state[0], r)
            return [-stretch / room, stretch_rate / room]
        end = solve_ivp(ray, (0, self.edge), [age, 0.0], method="DOP853", rtol=1e-12, atol=1e-14).y[:, -1]
        log_size_when_entering = math.log(self.size(end[0], 0.0)[0])
        return -(log_size_when_entering + end[1])

    def height(self, t):
        """Weak-gravity (Newtonian) height of the centre above the outside, in units of c²: add up the outward pull of the missing mass."""
        outside = self.size(t, 0.0)[0]
        labels = np.linspace(0, self.edge, 241)[1:]
        sizes = np.array([r * self.size(t, self.curvature(r)[0])[0] for r in labels])
        missing = 0.5 * self.matter * ((sizes / outside) ** 3 - labels**3)
        sizes, pull = np.r_[0, sizes], np.r_[0, missing / sizes**2]
        return float(np.trapezoid(pull, sizes))

    def lead_in_map_time(self):
        """How much more time the centre's clock has counted since the start than a clock far outside (weak gravity): add up the height."""
        # t = now * w³ puts more points early, where the void changes fastest
        w = np.linspace(0.02, 1, 60)
        heights = np.array([self.height(self.now * x**3) for x in w])
        return float(np.trapezoid(heights * 3 * self.now * w**2, w) + heights[0] * self.now * w[0] ** 3)

    def profile(self):
        """Density contrast today against size today; also finds shells that would cross (dR/dr <= 0), where the solution stops being valid."""
        points = []
        for r in np.linspace(0, self.edge * 1.15, 231)[1:]:
            s, stretch, _, _ = self.shell(self.now, r)
            points.append((r * s, 1 / (s * s * stretch) - 1, stretch))
        if min(p[2] for p in points) <= 0:
            raise SystemExit("Shells cross: choose a gentler void")
        return points

    def radius(self):
        """Size today of the empty part: where the density first passes the average."""
        points = self.profile()
        for a, b in zip(points, points[1:]):
            if a[1] < 0 <= b[1]:
                return a[0] + (b[0] - a[0]) * -a[1] / (b[1] - a[1])


def void_of_radius(matter, depth, radius_mpc):
    """The labels scale with the size, so one trial void gives the right one."""
    trial = Void(matter, depth, 0.01)
    return Void(matter, depth, 0.01 * radius_mpc / HUBBLE_LENGTH / trial.radius())


def compare_nows(void):
    """The centre's age minus the outside age (now), for four meanings of 'now'. In 1/H0."""
    height, lead = void.height(void.now), void.lead_in_map_time()
    warmth = void.cmb_warmth(void.now)
    same_temperature = brentq(lambda d: void.cmb_warmth(void.now + d), -5e-3, 5e-3, xtol=1e-13)
    # The centre is a small smooth universe of its own: its expansion rate falls with age. When does it equal the outside rate today?
    rate = lambda age: (lambda s: void.speed(s, void.k_centre) / s)(void.size(age, void.k_centre)[0])
    same_rate_age = brentq(lambda age: rate(age) - 1, void.now, 20)
    size_now = void.size(void.now, void.k_centre)[0]
    year = HUBBLE_TIME * 1e9
    return {
        "radius_today_mpc": void.radius() * HUBBLE_LENGTH,
        "height_today": height,
        "outside_age_billion_years": void.now * HUBBLE_TIME,
        "lead_map_time_years": lead * year,
        "lead_free_fall_years": 0.0,
        "lead_same_cmb_temperature_years": same_temperature * year,
        "lead_same_expansion_billion_years": (same_rate_age - void.now) * HUBBLE_TIME,
        "age_ratio_same_expansion": same_rate_age / void.now,
        "cmb_there_same_expansion_kelvin": T_CMB * math.exp(void.cmb_warmth(same_rate_age)),
        "expansion_rate_at_same_age": rate(void.now),
        "curvature_share_at_centre": void.k_centre / size_now**2 / rate(void.now) ** 2,
        # The test: exact ray against weak gravity, both as ln(temperature ratio) at equal clock readings
        "warmth_exact": warmth,
        "warmth_weak_gravity": lead - height,
        "miss_as_share_of_height": (warmth - (lead - height)) / height,
    }


def check_same_expansion(void):
    """Attack the surprising number: is the void centre's age at equal expansion rate really billions of years more?

    1. Work it out with none of the code above: the centre as an open universe of its own, by a plain integral over its size.
    2. Ask whether that moment can be "now" at all: could light sent inward from outside today reach the centre long before it?
    """
    size = brentq(lambda s: void.matter / s**3 + void.k_centre / s**2 + void.dark - 1, 1, 10)
    matter, curve = void.matter / size**3, void.k_centre / size**2
    age = quad(lambda a: a / math.sqrt(matter * a + curve * a * a + void.dark * a**4), 0, 1, epsabs=1e-12)[0]

    def inward(r, state):
        _, stretch, _, room = void.shell(state[0], r)
        return [stretch / room]
    ray = solve_ivp(lambda x, st: inward(void.edge - x, st), (0, void.edge), [void.now], rtol=1e-10, atol=1e-12)
    crossing = (ray.y[0, -1] - void.now) * HUBBLE_TIME
    empty = void.radius()
    label = brentq(lambda r: r * void.size(void.now, void.curvature(r)[0])[0] - empty, void.edge * 0.05, void.edge)
    gap = (age - void.now) * HUBBLE_TIME
    return {"age_ratio_plain_integral": age / void.now, "gap_billion_years": gap, "light_edge_to_centre_billion_years": crossing,
            "gap_over_light_time": gap / crossing, "outer_edge_mpc": void.edge * HUBBLE_LENGTH, "average_contrast_inside_radius": (label / empty) ** 3 - 1}


def expansion_curves(void):
    """Expansion rate in km/s/Mpc against clock reading, outside and at the void's centre."""
    ages = np.linspace(8, 21, 53)
    rate = lambda age, k: H0 * (lambda s: void.speed(s, k) / s)(void.size(age / HUBBLE_TIME, k)[0])
    return [[float(a), rate(a, 0.0), rate(a, void.k_centre)] for a in ages]


def timescape(void_share, bare_h0):
    """Rebuild timescape's clocks. Walls grow as t^(2/3) (just enough matter), voids as t (empty); arXiv:0909.0749, eqs. 13, 14 and app. B."""
    now = (2 + void_share) / 3 * 977.792 / bare_h0            # billion years, volume-average clock
    t = now * np.linspace(1e-4, 1, 20001) ** 2
    ratio = void_share / (1 - void_share) * (t / now)         # void volume / wall volume goes as t³ / t²
    share = ratio / (1 + ratio)
    rate_ratio = (2 / 3) / 1.0                                # wall rate / void rate, from the two power laws
    wall_lapse = 1 + (1 - rate_ratio) * share / rate_ratio
    void_lapse = rate_ratio * wall_lapse
    add_up = lambda lapse: float(np.trapezoid(1 / lapse, t) + t[0] / lapse[0])
    # Second way: the paper's closed formula for wall time (eq. B12)
    matter, h = 0.5 * (1 - void_share) * (2 + void_share), bare_h0 / 977.792
    formula = 2 / 3 * now + 4 * matter / (27 * void_share * h) * math.log(1 + 9 * void_share * h * now / (4 * matter))
    return {"lapse_now": float(wall_lapse[-1]), "age_average_clock": now, "age_wall_clock": add_up(wall_lapse), "age_void_centre_clock": add_up(void_lapse),
            "age_wall_clock_formula": formula, "dressed_h0": (4 * void_share**2 + void_share + 4) / (2 * (2 + void_share)) * bare_h0,
            "cmb_seen_by_average_clock_kelvin": T_CMB / float(wall_lapse[-1])}


def fading(z):
    """How deep the gravity map is at redshift z compared with today (growth of clumps times 1 + z)."""
    rate = lambda a: math.sqrt(OMEGA_M / a**3 + 1 - OMEGA_M)
    grown = lambda a: rate(a) / a * quad(lambda x: (x * rate(x)) ** -3, 0, a)[0]
    return grown(1 / (1 + z)) / grown(1.0)


def other_clocks():
    """Clocks elsewhere, from earlier days' depths. Age differences over the whole age of the universe."""
    day1 = json.loads((DAYS / "2026-12-25-size-ledger/numbers.json").read_text())
    day4 = json.loads((DAYS / "2026-12-28-gravity-map/numbers.json").read_text())
    smooth = Void(OMEGA_M, 0, 0.01)
    age = smooth.now * HUBBLE_TIME * 1e9
    landscape = day4["maps"]["phi_today_typical"]
    a_grid = np.linspace(1e-3, 1, 400)
    years = [smooth.time(a, 0) * HUBBLE_TIME * 1e9 for a in a_grid]
    landscape_years = landscape * float(np.trapezoid([fading(1 / a - 1) for a in a_grid], years))
    cluster = day4["coma"]["well_centre_today"]
    return {"age_years": age, "landscape_height": landscape, "landscape_years": landscape_years,
            "cluster_depth": cluster, "cluster_years_at_most": cluster * age,
            "our_depth_and_motion": -day1["observer_total"], "our_years_at_most": -day1["observer_total"] * age,
            "drift_when_cmb_released_years": day4["maps"]["phi_cmb_typical"] * day4["age_billion_years"]["cmb"] * 1e9}


def flattest_space():
    """Curvature of *spacetime* (square root of the Kretschmann number, in H0²/c²) for dust of density (1 + contrast) times average plus dark energy."""
    dark = 1 - OMEGA_M
    size = lambda density: math.sqrt(12 * ((dark - density / 2) ** 2 + (dark + density) ** 2))
    sun_mass_length, astronomical_unit, megaparsec = 1476.625, 1.495978707e11, 3.0856775815e22   # metres
    near_sun = math.sqrt(48) * sun_mass_length / astronomical_unit**3 * (HUBBLE_LENGTH * megaparsec) ** 2
    return {"average": size(OMEGA_M), "void": size(0.2 * OMEGA_M), "completely_empty": size(0.0), "near_sun_at_earth": near_sun}


def main():
    voids = {name: compare_nows(void_of_radius(matter, depth, radius)) for name, matter, depth, radius in (
        ("deep_30", OMEGA_M, -0.8, 30), ("bootes_size_50", OMEGA_M, -0.8, 50), ("deeper_30", OMEGA_M, -0.9, 30), ("shallow_30", OMEGA_M, -0.3, 30),
        ("no_dark_energy_30", 1.0, -0.8, 30), ("no_dark_energy_shallow_30", 1.0, -0.05, 30), ("no_dark_energy_300", 1.0, -0.8, 300))}
    numbers = {
        "today_rate": H0,
        "voids": voids,
        "same_expansion_check": check_same_expansion(void_of_radius(OMEGA_M, -0.8, 30)),
        "expansion_curves": expansion_curves(void_of_radius(OMEGA_M, -0.8, 30)),
        "profile_deep_30": [[p[0] * HUBBLE_LENGTH, p[1]] for p in void_of_radius(OMEGA_M, -0.8, 30).profile()],
        "timescape_2013": timescape(0.695, 50.1),             # Duley, Nazer & Wiltshire 2013, table 1
        "timescape_2007": timescape(0.759, 48.4),             # Wiltshire 2007, gr-qc/0702082, sec. 6.3
        "other_clocks": other_clocks(),
        "flattest": flattest_space(),
    }
    average, centre = numbers["timescape_2013"], numbers["voids"]["deep_30"]
    numbers["comparison"] = {"timescape_average_gap": average["age_average_clock"] - average["age_wall_clock"],
                             "timescape_centre_gap": average["age_void_centre_clock"] - average["age_wall_clock"]}
    numbers["comparison"]["average_gap_over_deep_void_lead"] = numbers["comparison"]["timescape_average_gap"] * 1e9 / centre["lead_map_time_years"]
    numbers["comparison"]["centre_gap_over_deep_void_lead"] = numbers["comparison"]["timescape_centre_gap"] * 1e9 / centre["lead_map_time_years"]
    (HERE / "numbers.json").write_text(json.dumps(numbers, indent=1))
    print(json.dumps({k: numbers[k] for k in ("same_expansion_check", "other_clocks", "comparison", "flattest")}, indent=1))


if __name__ == "__main__":
    main()
