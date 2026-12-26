# /// script
# requires-python = ">=3.10"
# dependencies = ["astropy==7.2.0", "numpy", "scipy"]
# ///
"""
calculate.py — how wide is a galaxy, really? Compares three widths of the same galaxy:
  outline    the distance around its edge divided by pi (what flat geometry would call the width),
  ruler      rulers laid end to end through the middle,
  telescope  the angle it covers in the sky times its distance.

Usage:  uv run days/2026-12-26-galaxy-width/calculate.py     (writes numbers.json next to itself)

Physics: weak-field metric ds² = -(1 + 2Φ/c²) c²dt² + (1 - 2Φ/c²)(dx² + dy² + dz²), a galaxy standing still,
no other mass near, and "infinity" where its pull ends. Lengths in kiloparsecs, speeds in km/s, unless a name says otherwise.
Published inputs are in PUBLISHED and ROTATION_CURVE, each checked in the paper.
"""

import json
import math
from pathlib import Path

import numpy as np
from astropy import constants, units
from astropy.cosmology import FlatLambdaCDM
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq, minimize_scalar

HERE = Path(__file__).resolve().parent
REFERENCE = json.loads((HERE.parents[1] / "physics" / "reference-values.json").read_text())
C = 299792.458                                                        # km/s
G = constants.G.to_value(units.kpc * units.km**2 / units.s**2 / units.M_sun)
EDGE = 15.0                                                           # our choice of edge radius: 30,000 parsecs across

PUBLISHED = {
    "hubble_local": 73.50, "hubble_early": 67.4, "omega_matter": 0.315,  # H0DN 2026; Planck 2018 VI
    "escape_speed_at_sun_km_s": 528.0,                                # Deason et al. 2019, arXiv:1901.02016
    "cluster_shift": 10.0 / C,                                        # typical depth, Wojtak et al. 2011, arXiv:1109.6571
    "galaxy_spin": 300.0 / C,                                         # redshift read at a spinning galaxy's edge, Davis et al. 2019, arXiv:1907.12639
}
SUN_RADIUS = 8.29                                                     # as in the reference values
# Milky Way model "MWa" of Patel et al. 2017 (arXiv:1609.04823, Table 2), masses in suns, lengths in kpc.
HALO_AND_ALL, CONCENTRATION, HALO_EDGE, DISC_MASS, DISC_LENGTH, DISC_HEIGHT, BULGE_MASS, BULGE_LENGTH = (
    1.0e12, 9.86, 261.0, 6.5e10, 3.5, 0.53, 1.0e10, 0.7)
HALO_MASS = HALO_AND_ALL - DISC_MASS - BULGE_MASS
HALO_LENGTH = HALO_EDGE / CONCENTRATION
# Measured Milky Way rotation: radius (kpc), speed (km/s). Eilers et al. 2019 (arXiv:1810.09466), Table 1, out to 15.22 kpc.
ROTATION_CURVE = np.array([
    (5.27, 226.83), (5.74, 230.80), (6.23, 231.20), (6.73, 229.88), (7.22, 229.61), (7.82, 229.91), (8.19, 228.86), (8.78, 226.50),
    (9.27, 226.20), (9.76, 225.94), (10.26, 225.68), (10.75, 224.73), (11.25, 224.02), (11.75, 223.86), (12.25, 222.23), (12.74, 220.77),
    (13.23, 220.92), (13.74, 217.47), (14.24, 217.31), (14.74, 217.60), (15.22, 217.07)])
COSMOLOGY = FlatLambdaCDM(H0=PUBLISHED["hubble_early"], Om0=PUBLISHED["omega_matter"])


def reference(key):
    return REFERENCE.get("values", REFERENCE)[key]["value"]


# ---------- The Milky Way model ----------

def halo_potential(r):
    """NFW halo cut off at its edge, in (km/s)²."""
    shape = math.log1p(CONCENTRATION) - CONCENTRATION / (1 + CONCENTRATION)
    if r >= HALO_EDGE:
        return -G * HALO_MASS / r
    at_edge = math.log1p(CONCENTRATION) / HALO_EDGE
    return -G * HALO_MASS / HALO_EDGE - G * HALO_MASS / shape * (math.log1p(r / HALO_LENGTH) / r - at_edge)


def ordinary_potential(radius, height):
    """Disc (Miyamoto-Nagai) and bulge (Hernquist)."""
    disc = -G * DISC_MASS / math.sqrt(radius**2 + (DISC_LENGTH + math.sqrt(height**2 + DISC_HEIGHT**2)) ** 2)
    return disc - G * BULGE_MASS / (math.hypot(radius, height) + BULGE_LENGTH)


def potential(radius, height=0.0, with_halo=True):
    return ordinary_potential(radius, height) + (halo_potential(math.hypot(radius, height)) if with_halo else 0.0)


def outward_slope(radius, height=0.0, with_halo=True):
    step = 1e-4 * radius
    return (potential(radius + step, height, with_halo) - potential(radius - step, height, with_halo)) / (2 * step)


def model_speed_squared(radius, with_halo=True):
    return radius * outward_slope(radius, 0.0, with_halo)


def measured_speed_squared(radius):
    """The measured curve. It starts at 5.27 kpc, so the model fills in the middle."""
    if radius < ROTATION_CURVE[0, 0]:
        return model_speed_squared(radius)
    return float(np.interp(radius, *ROTATION_CURVE.T)) ** 2


# ---------- The three widths, as fractions of the outline width ----------

def ruler_extra(speed_squared, edge=EDGE):
    """Ruler width minus outline width = 2 ∫ v²/c² dr: at each step the ruler gains the local (v/c)²."""
    radii = np.linspace(1e-6, edge, 6001)       # an even grid copes with the corners of the measured curve
    return np.trapezoid([speed_squared(r) for r in radii], radii) / edge / C**2


def telescope_extra(edge=EDGE, depth=potential, slope=outward_slope):
    """Face-on disc. Light from the edge bends toward the axis, so its straightened path misses the centre by more than the edge.

    Offset of the straightened path = (2/c²) ∫ z ∂Φ/∂R dz (straight-path approximation); then change from map
    coordinates to outline radius, which is larger by -Φ(edge)/c². For a round galaxy the total is exactly |Φ(edge)|/c².
    """
    offset = quad(lambda t: math.exp(2 * t) * slope(edge, math.exp(t)), -12, 14, limit=400)[0] * 2 / C**2 / edge
    return offset + depth(edge) / C**2


def width_change_from_redshift(shift, redshift):
    """Fractional error of the width if the galaxy's redshift carries an extra non-expansion part (1+z multiplies)."""
    seen = (1 + redshift) * (1 + shift) - 1
    return float(COSMOLOGY.angular_diameter_distance(seen) / COSMOLOGY.angular_diameter_distance(redshift)) - 1


# ---------- Second ways ----------

def check_ruler_directly():
    """No rotation speeds: ruler from the potential itself, 2∫(1-Φ/c²)dr, minus outline 2R(1-Φ(R)/c²)."""
    return quad(lambda r: potential(EDGE) - potential(r), 1e-9, EDGE, limit=300)[0] / EDGE / C**2


def check_telescope_by_following_light(strength=1e-4, edge=15.0, halo_edge=260.0, distance=1e5):
    """Follow a real light path from the edge of a round galaxy to a far observer, and compare the angle with the formula.

    The gravity (v/c)² = strength is about 200 times too strong, so the effect stands clear of rounding errors.
    """
    def phi_and_slope(r):
        if r >= halo_edge:
            return -strength * halo_edge / r, strength * halo_edge / r**2
        return -strength * (1 + math.log(halo_edge / r)), strength / r

    def step(_, state):       # ray equation d/ds(n dx/ds) = grad n, with light speed set by n = 1 - 2Φ
        x, z, px, pz = state
        r = math.hypot(x, z)
        phi, slope = phi_and_slope(r)
        n = 1 - 2 * phi
        return [px / n, pz / n, -2 * slope * x / r, -2 * slope * z / r]

    def arrive(tilt):
        n = 1 - 2 * phi_and_slope(edge)[0]
        hit = lambda s, state: state[1] - distance
        hit.terminal = True
        path = solve_ivp(step, (0, 3 * distance), [edge, 0, n * math.sin(tilt), n * math.cos(tilt)], events=hit, rtol=1e-12, atol=1e-12)
        return path.y[:, -1]

    tilt = brentq(lambda t: arrive(t)[0], -0.01, 0.01, xtol=1e-16)
    _, _, px, pz = arrive(tilt)
    phi_edge = phi_and_slope(edge)[0]
    seen_radius = math.tan(math.atan2(-px, pz)) * distance
    outline_radius = edge * (1 - phi_edge)
    return {"followed": seen_radius / outline_radius - 1, "formula": -phi_edge}


def check_with_escape_speed():
    """Depth at the edge without a mass model: escape speed at the Sun, then climb out using the measured rotation."""
    radii = np.linspace(SUN_RADIUS, EDGE, 6001)
    climb = np.trapezoid([measured_speed_squared(r) / r for r in radii], radii)
    return (PUBLISHED["escape_speed_at_sun_km_s"] ** 2 / 2 - climb) / C**2


def check_telescope_on_a_round_halo():
    """For the round halo alone, the disc method must give exactly the depth of the well at the edge."""
    def slope(radius, height):
        step = 1e-4 * radius
        return (halo_potential(math.hypot(radius + step, height)) - halo_potential(math.hypot(radius - step, height))) / (2 * step)
    return [telescope_extra(EDGE, halo_potential, slope), -halo_potential(EDGE) / C**2]


def check_against_reference():
    """Rebuild a stored value: extra ruler length from 10 to 300 kpc with the mass averaged over spheres.

    In the plane a flat disc pulls more than its sphere-average, so a few percent more is expected here.
    """
    ours = quad(model_speed_squared, 10, 300, limit=300, points=[HALO_EDGE])[0] / C**2 * 1000
    return {"ours_pc": ours, "stored_pc": reference("galaxies.mw_extra_ruler_10_to_300kpc_pc")}


def crossing_curve(speed_squared):
    """Extra ruler length (parsecs) gained so far when walking out from the centre."""
    radii = np.linspace(0, EDGE, 31)
    return [[float(r), 0.0 if r == 0 else 1000 * r * ruler_extra(speed_squared, r)] for r in radii]


def main():
    width_pc = 2 * EDGE * 1000
    parsec_in_au = (1 * units.pc).to_value(units.au)
    ruler = {"measured": ruler_extra(measured_speed_squared), "model": ruler_extra(model_speed_squared),
             "model_ordinary_matter_only": ruler_extra(lambda r: model_speed_squared(r, False))}
    telescope = telescope_extra()
    own_well = -potential(SUN_RADIUS) / C**2
    far = minimize_scalar(lambda z: -COSMOLOGY.angular_diameter_distance(z).value, bounds=(0.5, 3), method="bounded").x
    size_needed = PUBLISHED["hubble_local"] / PUBLISHED["hubble_early"] - 1
    results = {
        "width_pc": width_pc,
        "ruler_extra_fraction": ruler,
        "ruler_extra_pc": {k: v * width_pc for k, v in ruler.items()},
        "ruler_extra_au": ruler["measured"] * width_pc * parsec_in_au,
        "ruler_extra_light_days": ruler["measured"] * width_pc * (1 * units.pc).to_value(units.lightyear) * 365.25,
        "telescope_extra_fraction": telescope, "telescope_extra_pc": telescope * width_pc,
        "telescope_over_ruler": {"model": telescope / ruler["model"], "measured": check_with_escape_speed() / ruler["measured"]},
        "telescope_extra_pc_from_escape_speed": check_with_escape_speed() * width_pc,
        "dark_matter_share_of_ruler_extra": 1 - ruler["model_ordinary_matter_only"] / ruler["model"],
        "potential_at_edge": -potential(EDGE) / C**2,
        "redshift_route": {f"z={z}": {"own_well": width_change_from_redshift(own_well, z), "in_a_cluster": width_change_from_redshift(PUBLISHED["cluster_shift"], z),
                                      "spin_300_km_s": width_change_from_redshift(PUBLISHED["galaxy_spin"], z)}
                           for z in (0.01, 0.0233, 0.1, 0.5, 1.0, 2.0)},
        "own_well": own_well,
        "needed_for_hubble_gap": size_needed,
        "share_of_need": {"ruler": ruler["measured"] / size_needed, "telescope": telescope / size_needed},
        "farthest_looking_redshift": float(far), "stretch_factor_at_z1": 2.0,
        "angle_arcsec_30kpc": {f"z={z}": float(((2 * EDGE * units.kpc) / COSMOLOGY.angular_diameter_distance(z).to(units.kpc)).to_value(units.dimensionless_unscaled) * 206264.806)
                               for z in (0.1, 1.0, 1.6, 3.0)},
        "extra_for_flat_rotation": {f"{v} km/s": (v / C) ** 2 for v in (50, 200, 300)},
        "crossing": {"measured": crossing_curve(measured_speed_squared), "ordinary_only": crossing_curve(lambda r: model_speed_squared(r, False)),
                     "model": crossing_curve(model_speed_squared)},
        "checks": {"ruler_from_potential": check_ruler_directly(), "light_path": check_telescope_by_following_light(),
                   "round_halo": check_telescope_on_a_round_halo(),
                   "edge_depth_from_escape_speed": check_with_escape_speed(), "reference_10_to_300_kpc": check_against_reference(),
                   "model_speed_at_sun": [math.sqrt(model_speed_squared(SUN_RADIUS)), reference("galaxies.mw_circular_speed_8p29_km_s")],
                   },
    }
    (HERE / "numbers.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps({k: v for k, v in results.items() if k != "crossing"}, indent=1))


if __name__ == "__main__":
    main()
