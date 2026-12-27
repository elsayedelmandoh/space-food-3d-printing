# Power of 3D

A design and simulation tool for 3D-printed food on long missions, built on the
Global Sustainability Space Challenge application in `Power of 3D.pdf`: meals
printed from rehydrated fruit and vegetable powder, personalised for each crew
member.

The application argued the idea. This repository measures it. It slices meal
shapes, walks the path a nozzle would follow, works out what pressure the paste
needs, what the portion delivers nutritionally, and what a crew's day costs in
printer time, powder and launch mass.

**Nothing here was printed.** Every number is a prediction from the models and
assumptions in [`docs/model.md`](docs/model.md), and the README says which is
which.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Results](#results)
- [Setup](#setup)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [Author](#author)

## Overview

Printing a meal is a throughput problem disguised as a food problem. A portion
that fits on a plate carries a fraction of the energy a crew member needs, so the
portion has to grow, and the printer has to lay down far more paste than it looks
like on paper.

The tool answers four questions in one run:

1. **Geometry.** How much paste does a shape need, and how long does one nozzle
   take to lay it down? Four shapes, two infill patterns, and the path is checked
   against the volume of the solid it fills.
2. **Rheology.** What pressure does that paste need at the nozzle to flow at the
   chosen feed rate, and does it fit inside what the extruder can push?
3. **Nutrition.** What does a portion deliver, and how big does a portion have to
   be to be a meal?
4. **Logistics.** For a crew, how many printers, how many kilos of powder, and how
   much mass the powder saves against shipping the same meal wet.

## Key Features

- **Slicing and toolpath from the geometry up.** Concentric and raster infill,
  layer by layer, with the paste volume compared against the shape's own volume on
  every run.
- **A paste model with a real limit.** Power-law flow through a round nozzle gives
  the pressure at the nozzle; consistency rises with the cube of the solids ratio,
  so a thicker paste is cheaper to print and harder to push.
- **Nutrition from the powder, not from the plate.** A seven-ingredient dry mix,
  macros per portion, and the portion size a meal target actually needs.
- **A crew plan.** Printer hours a day, printers needed at a stated duty cycle,
  powder and water a day, and launch mass against wet paste.
- **An 80-setting design sweep** over solids fraction, nozzle diameter and feed
  rate, with the settings the extruder cannot push marked as such.
- **Self-checks in the report and in the tests**, so a change to the model that
  breaks the geometry shows up immediately.
- **Standard library only** for the model; `matplotlib` only draws the figures.

## Results

At the baseline (1.2 mm bead, 0.8 mm layers, 30 mm/s, 25% dry solids, six crew):

| Measure | Result |
| --- | --- |
| Path against solid, worst of 8 shape and infill combinations | **0.063%** |
| Flat portion: paste, path, time | 157.2 mL, 163.7 m, 92 min |
| Pressure at the nozzle, 1.2 mm at 30 mm/s | 57 kPa, 2.6x inside the 150 kPa ceiling |
| Dry mix | 369 kcal, 22 g protein, 10.4 g fibre per 100 g |
| One portion as drawn | 42.6 g powder, 157 kcal, **6% of a crew day** |
| A meal that hits 833 kcal | 226 g powder, 834 mL paste, 230 mm plate, **484 min** |
| Six crew, three meals a day | 145 printer hours a day, **8 printers at 91% duty** |
| Powder a day, and launch mass against wet paste | 4.07 kg, 4.92 kg instead of 16.28 kg, **70% less** |
| Best setting under the pressure ceiling | 40% solids, 2.0 mm nozzle, 80 mm/s: **65 min a meal, one printer**, 7.4x faster |

Three things follow, and two of them are uncomfortable for the proposal:

- **The toolpath is sound.** Eight shape and infill combinations fill their solid
  to within 0.07%, so the paste and time numbers rest on geometry that checks out.
- **One portion is not a meal.** The plate-sized portion carries 157 kcal, a sixth
  of what one crew member needs in a day. Reaching a meal means an 834 mL portion
  and eight hours of printing at the baseline.
- **The binding constraint is throughput, not the recipe.** Thicker paste, a wider
  nozzle and a faster feed cut the meal to 65 minutes, but the pressure needed
  rises fourfold for the thicker paste, and half the design space sits over the
  extruder's ceiling.

![One layer's path and the dome as layers, next to the sliced section](docs/images/toolpath.png)

![Print time against feed rate, and the pressure each nozzle needs](docs/images/design-space.png)

![Printers needed for a crew, and what a day of printed food weighs](docs/images/crew.png)

![The dry mix by mass, and what one portion delivers against a meal](docs/images/nutrition.png)

The full tables are in [`docs/results.md`](docs/results.md); the models and their
assumptions are in [`docs/model.md`](docs/model.md).

## Setup

Python 3.9 or newer. The model uses the standard library only.

```bash
git clone https://github.com/elsayedelmandoh/space-food-3d-printing.git
cd space-food-3d-printing

python -m spacefood.cli                 # measure the meal, write data/report.json
python -m spacefood.cli --crew 4 --solids 0.35 --nozzle 1.6 --feed 60
```

Running the CLI from a clone needs `src/` on the path:

```bash
PYTHONPATH=src python -m spacefood.cli
```

Figures and tests:

```bash
uv run --with matplotlib python scripts/make_figures.py   # docs/images/*.png
uv run --with pytest pytest                               # 54 tests
```

## Project Structure

```
src/spacefood/
  geometry.py     meal shapes as radius profiles, and their volumes
  toolpath.py     slicing, concentric and raster infill, print time
  material.py     powder and water, paste density, nozzle pressure
  nutrition.py    ingredient table, recipe, portion and meal targets
  schedule.py     printer time and printers for a crew, design sweep
  report.py       every measurement in one JSON report, with checks
  cli.py          the command line
scripts/
  make_figures.py draws docs/images from the report
tests/            54 tests over the model
docs/
  model.md        the five models and every assumption they rest on
  results.md      the measured tables
  images/         figures, drawn from data/report.json
data/report.json  the report the figures and tables come from
Power of 3D.pdf   the original challenge application
```

## Contributing

Issues and pull requests are welcome. If you change a model, run the tests and
`python -m spacefood.cli` before opening a PR: the report's self-checks and the
test suite are there to catch a change that quietly breaks the geometry.

## Author

Elsayed Elmandoh - NLP/LLM Engineer - [elsayedelmandoh.github.io](https://elsayedelmandoh.github.io/)
