"""Command-line demo: a filled-pond plot in Dhaka.

Example (typical soft alluvial clay, illustrative values only):
    python3 cli.py --fill 3 --clay 6 --e0 1.1 --cc 0.35 --sigma-v0 45 --cv 1.2
"""
import argparse

from settlement import (
    ClayLayer,
    fill_stress_kpa,
    primary_consolidation_settlement_m,
    settlement_at_time_m,
    surcharge_height_for_target_m,
    time_to_degree_years,
)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fill", type=float, default=3.0, help="fill height (m)")
    p.add_argument("--gamma", type=float, default=18.0, help="fill unit weight (kN/m3)")
    p.add_argument("--clay", type=float, default=6.0, help="clay thickness (m)")
    p.add_argument("--e0", type=float, default=1.1, help="initial void ratio")
    p.add_argument("--cc", type=float, default=0.35, help="compression index")
    p.add_argument("--cr", type=float, default=0.0, help="recompression index")
    p.add_argument("--sigma-v0", type=float, default=45.0, help="initial eff. stress (kPa)")
    p.add_argument("--sigma-p", type=float, default=None, help="preconsolidation pressure (kPa)")
    p.add_argument("--cv", type=float, default=1.2, help="cv (m2/year)")
    p.add_argument("--building", type=float, default=0.0, help="extra building stress (kPa)")
    p.add_argument("--single-drainage", action="store_true")
    args = p.parse_args()

    layer = ClayLayer(
        thickness_m=args.clay, e0=args.e0, Cc=args.cc, Cr=args.cr,
        sigma_v0_kpa=args.sigma_v0, sigma_p_kpa=args.sigma_p,
        cv_m2_per_year=args.cv, double_drainage=not args.single_drainage,
    )
    ds = fill_stress_kpa(args.fill, args.gamma) + args.building
    ult = primary_consolidation_settlement_m(layer, ds)
    print(f"Extra stress from fill+building : {ds:.1f} kPa")
    print(f"Ultimate primary settlement     : {ult*1000:.0f} mm")
    for years in (0.5, 1, 2, 5):
        s = settlement_at_time_m(layer, ds, years)
        print(f"  after {years:>4} year(s)          : {s*1000:6.0f} mm "
              f"({100*s/ult if ult else 0:.0f}% done)")
    print(f"Time to 50% / 90% consolidation : "
          f"{time_to_degree_years(layer, 0.5):.2f} / "
          f"{time_to_degree_years(layer, 0.9):.2f} years")
    extra = surcharge_height_for_target_m(layer, ds, 0.025, preload_years=1.0,
                                          fill_unit_weight_kn_m3=args.gamma)
    print(f"Extra preload fill for <=25 mm residual after 1 year: {extra:.2f} m")
    print("\nEducational estimate only - not for design. "
          "Get a geotechnical investigation.")


if __name__ == "__main__":
    main()
