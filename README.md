# Pond-Fill Settlement Estimator

**How much will the ground sink — and for how long — if you build on a filled pond or low-lying plot?**

In and around Dhaka, plots are routinely created by filling ponds, ditches and
low land with earth, then building on top. The soft clay underneath does not
compress instantly: it consolidates slowly as pore water drains out, so the
ground (and anything founded on it) can keep settling for years. This small
open-source tool estimates that settlement with classical 1-D consolidation
theory, in plain numbers a student or homeowner can sanity-check.

## What it calculates

- Extra stress from earth fill: `Δσ = γ · h`
- Ultimate primary consolidation settlement of a clay layer
  - Normally consolidated: `s = H/(1+e₀) · Cc · log₁₀((σ′v0+Δσ)/σ′v0)`
  - Overconsolidated: recompression (`Cr`) up to `σ′p`, virgin compression (`Cc`) beyond
- Settlement vs. time using Terzaghi's degree of consolidation `U(Tv)`,
  `Tv = cv·t/Hdr²` (exact series solution, double or single drainage)
- Time to 50% / 90% consolidation
- Extra preload (surcharge) fill height needed so the *residual* settlement
  after a chosen preload period stays below a target

## Example

3 m of fill (γ = 18 kN/m³) over 6 m of soft clay
(e₀ = 1.1, Cc = 0.35, σ′v0 = 45 kPa, cv = 1.2 m²/year, double drainage):

```
$ python3 cli.py --fill 3 --clay 6 --e0 1.1 --cc 0.35 --sigma-v0 45 --cv 1.2
Extra stress from fill+building : 54.0 kPa
Ultimate primary settlement     : 342 mm
  after  0.5 year(s)          :    100 mm (29% done)
  after    1 year(s)          :    141 mm (41% done)
  after    2 year(s)          :    199 mm (58% done)
  after    5 year(s)          :    289 mm (84% done)
Time to 50% / 90% consolidation : 1.48 / 6.36 years
Extra preload fill for <=25 mm residual after 1 year: 9.24 m
```

That last line is the lesson: with slow-draining clay, surcharge alone is
often impractical — which is why real projects use vertical drains (PVD),
stage loading, or deep foundations instead.

A browser version with the same formulas is in `index.html` (no install).

## Use as a library

```python
from settlement import ClayLayer, primary_consolidation_settlement_m, time_to_degree_years

layer = ClayLayer(thickness_m=6, e0=1.1, Cc=0.35, sigma_v0_kpa=45, cv_m2_per_year=1.2)
print(primary_consolidation_settlement_m(layer, 54))  # metres
print(time_to_degree_years(layer, 0.9))               # years to 90%
```

## Tests

```
python3 -m pytest tests        # or run the test functions directly
```

Checks include a hand calculation, textbook time factors
(Tv = 0.197 at U = 50%, Tv = 0.848 at U = 90%), and drainage-path scaling.

## Limitations — read this

- **Educational tool, not for design.** Real settlement assessment needs a
  geotechnical investigation: boreholes, sampling, oedometer tests.
- One homogeneous clay layer, 1-D drainage, wide uniform fill. No secondary
  compression (creep), no immediate/elastic settlement, no lateral movement,
  no staged-construction or partial-drainage effects during filling.
- Input values (Cc, e₀, cv, σ′v0, σ′p) must come from site data; the defaults
  are illustrative for soft alluvial clay only.
- Differential settlement — usually what damages buildings — is not modelled.

## Why this exists

Free, Bangla-context civil engineering tools for students and engineers in
Bangladesh, by a BUET civil engineering student. More tools:
<https://heijahid.github.io/>

## License

MIT
