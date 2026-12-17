import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from settlement import (  # noqa: E402
    ClayLayer,
    degree_of_consolidation,
    fill_stress_kpa,
    primary_consolidation_settlement_m,
    settlement_at_time_m,
    surcharge_height_for_target_m,
    time_factor_for_degree,
    time_to_degree_years,
)

NC = ClayLayer(thickness_m=6, e0=1.1, Cc=0.35, sigma_v0_kpa=45, cv_m2_per_year=1.2)


def test_fill_stress():
    assert fill_stress_kpa(3, 18) == 54


def test_nc_settlement_hand_calc():
    # 6/(1+1.1) * 0.35 * log10((45+54)/45) = 2.857*0.35*log10(2.2)
    expected = 6 / 2.1 * 0.35 * math.log10(2.2)
    assert abs(primary_consolidation_settlement_m(NC, 54) - expected) < 1e-9
    assert 0.33 < expected < 0.35  # ~342 mm


def test_zero_load_zero_settlement():
    assert primary_consolidation_settlement_m(NC, 0) == 0


def test_oc_recompression_only():
    oc = ClayLayer(thickness_m=6, e0=1.1, Cc=0.35, Cr=0.05,
                   sigma_v0_kpa=45, sigma_p_kpa=120)
    expected = 6 / 2.1 * 0.05 * math.log10((45 + 54) / 45)
    assert abs(primary_consolidation_settlement_m(oc, 54) - expected) < 1e-9


def test_known_time_factors():
    # Textbook values: Tv = 0.197 at U=50%, Tv = 0.848 at U=90%
    assert abs(time_factor_for_degree(0.5) - 0.197) < 0.002
    assert abs(time_factor_for_degree(0.9) - 0.848) < 0.002
    assert abs(degree_of_consolidation(0.197) - 0.5) < 0.005


def test_time_scales_with_drainage_path_squared():
    single = ClayLayer(thickness_m=6, e0=1.1, Cc=0.35, sigma_v0_kpa=45,
                       cv_m2_per_year=1.2, double_drainage=False)
    assert abs(time_to_degree_years(single, 0.9)
               - 4 * time_to_degree_years(NC, 0.9)) < 1e-6


def test_settlement_grows_with_time_and_approaches_ultimate():
    ult = primary_consolidation_settlement_m(NC, 54)
    s1 = settlement_at_time_m(NC, 54, 1)
    s10 = settlement_at_time_m(NC, 54, 50)
    assert 0 < s1 < ult
    assert abs(s10 - ult) / ult < 0.01


def test_surcharge_reduces_residual():
    extra = surcharge_height_for_target_m(NC, 54, 0.025, preload_years=1.0)
    assert extra > 0
    # With that surcharge for 1 year, residual under service load <= 25 mm
    done = settlement_at_time_m(NC, 54 + extra * 18, 1.0)
    ult = primary_consolidation_settlement_m(NC, 54)
    assert ult - done <= 0.025 + 1e-6
