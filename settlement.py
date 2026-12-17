"""Consolidation settlement estimator for buildings on filled pond / low land.

Educational tool. Primary consolidation of a saturated clay layer under the
extra stress from earth fill (and optionally a building load), using the
classical Terzaghi 1-D consolidation theory:

* Normally consolidated clay:
      s_c = H / (1 + e0) * Cc * log10((sigma'_v0 + d_sigma) / sigma'_v0)
* Overconsolidated clay (recompression up to sigma'_p, virgin beyond):
      s_c = H / (1 + e0) * [ Cr * log10(sigma'_p / sigma'_v0)
                              + Cc * log10((sigma'_v0 + d_sigma) / sigma'_p) ]
* Degree of consolidation from time factor Tv = cv * t / H_dr^2, using the
  standard approximations
      Tv = (pi/4) * U^2                     (U <= 60%)
      Tv = 1.781 - 0.933 * log10(100 - U%)  (U > 60%)
  inverted numerically here by bisection on the exact series solution.

Units: metres, kPa (= kN/m^2), kN/m^3, cv in m^2/year, time in years.
This is a learning aid, NOT a design tool. Real projects need a geotechnical
investigation (boreholes, oedometer tests) and a qualified engineer.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class ClayLayer:
    thickness_m: float          # H, clay layer thickness
    e0: float                   # initial void ratio
    Cc: float                   # compression index
    Cr: float = 0.0             # recompression index (0 => normally consolidated)
    sigma_v0_kpa: float = 50.0  # initial vertical effective stress at mid-layer
    sigma_p_kpa: float | None = None  # preconsolidation pressure (None => NC)
    cv_m2_per_year: float = 1.0       # coefficient of consolidation
    double_drainage: bool = True      # drainage at top and bottom of layer

    def validate(self) -> None:
        if self.thickness_m <= 0:
            raise ValueError("thickness_m must be > 0")
        if self.e0 <= 0:
            raise ValueError("e0 must be > 0")
        if self.Cc <= 0:
            raise ValueError("Cc must be > 0")
        if self.Cr < 0 or self.Cr > self.Cc:
            raise ValueError("Cr must be between 0 and Cc")
        if self.sigma_v0_kpa <= 0:
            raise ValueError("sigma_v0_kpa must be > 0")
        if self.sigma_p_kpa is not None and self.sigma_p_kpa < self.sigma_v0_kpa:
            raise ValueError("sigma_p_kpa cannot be below sigma_v0_kpa")
        if self.cv_m2_per_year <= 0:
            raise ValueError("cv_m2_per_year must be > 0")

    @property
    def drainage_path_m(self) -> float:
        return self.thickness_m / 2 if self.double_drainage else self.thickness_m


def fill_stress_kpa(fill_height_m: float, fill_unit_weight_kn_m3: float = 18.0) -> float:
    """Extra vertical stress from a wide earth fill: d_sigma = gamma * h."""
    if fill_height_m < 0 or fill_unit_weight_kn_m3 <= 0:
        raise ValueError("fill height must be >= 0 and unit weight > 0")
    return fill_height_m * fill_unit_weight_kn_m3


def primary_consolidation_settlement_m(layer: ClayLayer, delta_sigma_kpa: float) -> float:
    """Ultimate primary consolidation settlement s_c (metres)."""
    layer.validate()
    if delta_sigma_kpa < 0:
        raise ValueError("delta_sigma_kpa must be >= 0")
    if delta_sigma_kpa == 0:
        return 0.0
    s0 = layer.sigma_v0_kpa
    sf = s0 + delta_sigma_kpa
    factor = layer.thickness_m / (1.0 + layer.e0)
    sp = layer.sigma_p_kpa
    if sp is None or sp <= s0:  # normally consolidated
        return factor * layer.Cc * math.log10(sf / s0)
    if sf <= sp:  # stays in recompression range
        return factor * layer.Cr * math.log10(sf / s0)
    return factor * (
        layer.Cr * math.log10(sp / s0) + layer.Cc * math.log10(sf / sp)
    )


def degree_of_consolidation(time_factor: float) -> float:
    """Average degree of consolidation U (0..1) from Tv, exact series."""
    if time_factor < 0:
        raise ValueError("time_factor must be >= 0")
    if time_factor == 0:
        return 0.0
    total = 0.0
    for m in range(200):
        M = math.pi / 2 * (2 * m + 1)
        term = (2.0 / M**2) * math.exp(-M**2 * time_factor)
        total += term
        if term < 1e-12:
            break
    return max(0.0, min(1.0, 1.0 - total))


def time_factor_for_degree(u: float) -> float:
    """Tv needed to reach degree of consolidation u (0 < u < 1), bisection."""
    if not 0 < u < 1:
        raise ValueError("u must be between 0 and 1 (exclusive)")
    lo, hi = 0.0, 5.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if degree_of_consolidation(mid) < u:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def time_to_degree_years(layer: ClayLayer, u: float) -> float:
    """Years for the layer to reach degree of consolidation u."""
    layer.validate()
    tv = time_factor_for_degree(u)
    return tv * layer.drainage_path_m**2 / layer.cv_m2_per_year


def settlement_at_time_m(layer: ClayLayer, delta_sigma_kpa: float, t_years: float) -> float:
    """Consolidation settlement completed after t years (metres)."""
    if t_years < 0:
        raise ValueError("t_years must be >= 0")
    ultimate = primary_consolidation_settlement_m(layer, delta_sigma_kpa)
    tv = layer.cv_m2_per_year * t_years / layer.drainage_path_m**2
    return ultimate * degree_of_consolidation(tv)


def surcharge_height_for_target_m(
    layer: ClayLayer,
    service_delta_sigma_kpa: float,
    target_residual_m: float,
    preload_years: float,
    fill_unit_weight_kn_m3: float = 18.0,
) -> float:
    """Extra preload fill height (m) so residual settlement <= target.

    Simplified preload idea: apply service stress + surcharge for
    `preload_years`; the settlement achieved in that time under the larger
    stress must leave at most `target_residual_m` of the service-load
    ultimate settlement still to come. Solved by bisection on surcharge
    stress. Returns 0 if waiting alone (no surcharge) already suffices.
    """
    if target_residual_m < 0 or preload_years <= 0:
        raise ValueError("target must be >= 0 and preload_years > 0")
    ultimate_service = primary_consolidation_settlement_m(layer, service_delta_sigma_kpa)
    needed_done = ultimate_service - target_residual_m
    if needed_done <= 0:
        return 0.0
    tv = layer.cv_m2_per_year * preload_years / layer.drainage_path_m**2
    u = degree_of_consolidation(tv)
    if u <= 0:
        raise ValueError("preload time too short for any consolidation")

    def done(surcharge_kpa: float) -> float:
        return u * primary_consolidation_settlement_m(
            layer, service_delta_sigma_kpa + surcharge_kpa
        )

    if done(0.0) >= needed_done:
        return 0.0
    lo, hi = 0.0, 1.0
    while done(hi) < needed_done:
        hi *= 2
        if hi > 10000:
            raise ValueError("target residual not reachable with reasonable surcharge")
    for _ in range(80):
        mid = (lo + hi) / 2
        if done(mid) < needed_done:
            lo = mid
        else:
            hi = mid
    return hi / fill_unit_weight_kn_m3
