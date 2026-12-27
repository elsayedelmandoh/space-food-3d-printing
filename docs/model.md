# The model

Every number in this repository comes from the five models below. Nothing was
printed, and nothing here controls a printer: the tool predicts what a printed
meal would cost in paste, time, pressure, energy and launch mass.

The report in `data/report.json` is written by `python -m spacefood.cli`; the
figures in `docs/images/` are drawn from it by `scripts/make_figures.py`.

## 1. Geometry

A meal is a solid of revolution described by a radius profile `r(z)`, listed from
the plate up. Four shapes ship with the tool:

| Shape | Profile | Volume |
| --- | --- | --- |
| flat portion | cylinder, 100 mm across, 20 mm high | 157.1 mL |
| dome | half ellipsoid, 100 mm across, 40 mm high | 209.3 mL |
| two tier | 100 mm base, 60 mm top, 20 mm high | 106.8 mL |
| ring | 100 mm across, 16 mm high, 36 mm well | 125.7 mL |

Volume is integrated from the same profile the slicer walks, by midpoint
quadrature at 4000 steps. That shared source is what makes the check in section 3
meaningful: the path is compared against the solid it was built for.

## 2. Slicing and toolpath

The shape is cut into layers of `layer_mm`, and each layer is filled by one of two
patterns:

- **Concentric.** Rings half a bead in from the wall, stepping inward by one bead,
  with whatever is left in the middle filled as a disc of length `area / bead`.
  For a solid fill this converges on the layer's area divided by the bead width,
  which is why a solid fill reproduces the volume so closely.
- **Raster.** Parallel chords across the disc, one bead apart, with a travel move
  between them. It extrudes about the same length as concentric but pays for the
  travel: on the flat portion, 149 minutes against 92.

Print time is the extruded length at the feed rate, plus travel at the rapid rate,
plus a fixed layer change per layer:

```
t = L_extruded / feed + L_travel / travel + layers * layer_change
```

Acceleration, retraction and the pauses a real paste printer needs are not
modelled, so every time here is a floor, not a schedule.

## 3. Paste and pressure

A meal is a dry powder mix rehydrated to a paste. Powder and water follow from the
solids fraction, and paste density from the rule of mixtures
(`1/rho = s/rho_powder + (1-s)/rho_water`, powder at 1.45 g/mL).

Flow is modelled as a power-law fluid through a round nozzle:

```
dp = (2 * L * K / R) * ((3n + 1) / n * Q / (pi * R^3)) ** n
```

`K` is the consistency index at a reference 25% solids and `n` the flow index. A
thicker paste is stiffer, so `K` rises with the cube of the solids ratio:
`K(s) = K_ref * (s / 0.25) ** 3`. That exponent is an assumption, not a
measurement, and it is the one number in the model most worth replacing with
bench data.

| Assumption | Value |
| --- | --- |
| nozzle length | 10 mm |
| consistency `K` at 25% solids | 250 Pa.s^n |
| flow index `n` | 0.35 |
| extruder ceiling | 150 kPa |

## 4. Nutrition

`src/spacefood/nutrition.py` holds typical published values per 100 g of dry
powder for seven plant ingredients, and one vegetable-forward recipe built from
them. They are reference figures for building a menu, not measurements of this
mix: a real menu would use supplier data and a dietitian's sign-off.

Energy is 4 kcal per gram of protein and carbohydrate, 9 per gram of fat. The
table's own energy column and the macro sum agree within 3.3% (fibre is counted
inside carbohydrate), and the report states that gap rather than hiding it.

A meal target of 833 kcal is one third of a 2500 kcal crew day, a stated planning
figure rather than a measured requirement.

## 5. Logistics

The portion that carries a meal's energy is grown as a flat slab at a fixed 20 mm
height, so its radius follows from its volume. Printing that portion through the
same toolpath model gives the printer time per meal; multiplied by crew and meals
per day it gives printer hours a day, and printers needed at 20 usable hours each
(4 hours left for cleaning, reloading and sanitation).

Launch mass counts only what has to fly: the powder, plus the share of the paste
water the station's recycling loop cannot recover (93% assumed).

## What the model does not claim

- **Nothing was printed.** These are predictions from the assumptions above.
- **Shape retention is not modelled.** A stiffer paste at high speed may slump
  after it lands; the tool checks pressure, not whether the bead holds its form.
- **Nutrition is a recipe calculation**, not a diet plan: it says what a portion
  carries, not that the portion is a balanced diet.
- **One nozzle, one material.** Multi-material printing, which the application
  proposes, is not modelled.
- **Print time is a floor**: no acceleration, retraction or operator pauses.
