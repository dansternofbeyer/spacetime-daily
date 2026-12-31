"""
uneven_universe.py — an exact solution of Einstein's equations that is the same in every direction, but not at every distance.
(Lemaître 1933, Tolman 1934, Bondi 1947: "LTB".) Used by calculate.py. Matter only: no dark energy, no radiation.

Every shell of matter, at label r, has size R(t, r) = r * s(t, k), where s follows its own Friedmann equation:
    (ds/dt)² = (4/9)/s + k(r)          k > 0: expands faster than the critical speed, so it is emptier today
All shells start together at t = 0. Units: today's age is 1 and c = 1, so lengths are in light-(ages of the universe).

With k = 0, s = t^(2/3). In general s = t^(2/3) * S(y) with y = k t^(2/3): one curve S does for every shell and every time.
"""

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import make_interp_spline


def _growth_curve():
    """S(y) from the exact cycloid solution, as a smooth spline. Complex numbers cover k < 0 (closed) and k > 0 (open) in one formula."""
    squared = np.linspace(-20, 60, 6001)                       # eta²: negative for closed shells
    squared = squared[np.abs(squared) > 1e-9]
    small = np.abs(squared) < 0.5
    eta = np.sqrt(squared.astype(complex))
    # (sinh eta - eta)/eta³ and (cosh eta - 1)/eta², with series near eta = 0 where the plain formulas lose digits
    series = lambda first: sum(squared**n / first(n) for n in range(9))
    factorial = lambda n: float(np.prod(np.arange(1, n + 1)))
    a = np.where(small, series(lambda n: factorial(2 * n + 3)), ((np.sinh(eta) - eta) / eta**3).real)
    b = np.where(small, series(lambda n: factorial(2 * n + 2)), ((np.cosh(eta) - 1) / eta**2).real)
    y = squared * (2 / 9 * a) ** (2 / 3)
    return make_interp_spline(y, 2 / 9 * b / (2 / 9 * a) ** (2 / 3), k=5)


S0 = _growth_curve()
S1, S2 = S0.derivative(1), S0.derivative(2)


def shell_numbers(t, k):
    """s and its slopes: with time, with k, and with both."""
    y = k * t ** (2 / 3)
    s, first, second = S0(y), S1(y), S2(y)
    return (t ** (2 / 3) * s, 2 / 3 * t ** (-1 / 3) * (s + y * first), t ** (4 / 3) * first,
            4 / 3 * t ** (1 / 3) * first + 2 / 3 * k * t * second)


class Universe:
    """`curvature(r)` returns k and dk/dr for r >= 0. The observer sits at r = 0."""

    def __init__(self, curvature):
        self.curvature = curvature

    def geometry(self, t, r):
        """R, dR/dt, dR/dr, d²R/dtdr and the room factor sqrt(1 + k r²). A negative r is the far side of the centre."""
        distance = abs(r)
        k, slope = self.curvature(distance)
        s, s_t, s_k, s_tk = shell_numbers(t, k)
        return distance * s, distance * s_t, s + distance * slope * s_k, s_t + distance * slope * s_tk, np.sqrt(1 + k * r * r)

    def density(self, t, r):
        """Matter density divided by that of a k = 0 universe of the same age (6 pi G rho t² = 1 there)."""
        size, _, stretch, _, _ = self.geometry(t, r)
        s = shell_numbers(t, self.curvature(abs(r))[0])[0]
        return t * t / (s * s * stretch)

    def ray(self, start_time, start_r, direction, stop_time, keep=None):
        """Follow light backwards in time. direction +1: r grows as we look back. Returns (r, ln(1+z)) at stop_time, or at times `keep`.

        w = t^(1/3) is used instead of t, because light covers equal steps of w early on.
        """
        def change(w, state):
            t = w**3
            _, _, stretch, stretch_rate, room = self.geometry(t, state[0])
            return [-direction * room / stretch * 3 * w * w, -stretch_rate / stretch * 3 * w * w]
        path = solve_ivp(change, (start_time ** (1 / 3), stop_time ** (1 / 3)), [start_r, 0.0], method="DOP853", rtol=1e-10, atol=1e-12,
                         t_eval=None if keep is None else np.clip(np.asarray(keep) ** (1 / 3), stop_time ** (1 / 3), start_time ** (1 / 3)))
        return path.y[:, -1] if keep is None else path.y
