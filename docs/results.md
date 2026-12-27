# Results

Produced by `python -m spacefood.cli` at the default settings: 1.2 mm bead,
0.8 mm layers, 30 mm/s while extruding, 25% dry solids, six crew. The full report,
including the 80-setting design sweep, is in `data/report.json`.

## The toolpath fills the solid it was given

| Shape | Infill | Layers | Solid | Paste | Path error | Print time |
| --- | --- | --- | --- | --- | --- | --- |
| flat portion | concentric | 25 | 157.1 mL | 157.2 mL | +0.05% | 91.8 min |
| flat portion | raster | 25 | 157.1 mL | 157.1 mL | -0.01% | 148.7 min |
| dome | concentric | 50 | 209.3 mL | 206.3 mL | +0.06% | 121.0 min |
| dome | raster | 50 | 209.3 mL | 206.0 mL | -0.06% | 195.3 min |
| two tier | concentric | 25 | 106.8 mL | 104.9 mL | +0.05% | 61.5 min |
| two tier | raster | 25 | 106.8 mL | 104.8 mL | +0.02% | 99.4 min |
| ring | concentric | 20 | 125.7 mL | 125.7 mL | +0.05% | 73.4 min |
| ring | raster | 20 | 125.7 mL | 125.6 mL | -0.01% | 118.9 min |

Worst case across all eight: **0.063%** of the volume being filled. The raster
pattern costs time, not accuracy: the same 157 mL takes 149 minutes instead of 92.

## Pressure is what limits the design

| Nozzle | Flow | Wall shear rate | Apparent viscosity | Pressure | Margin to 150 kPa |
| --- | --- | --- | --- | --- | --- |
| 0.8 mm | 19.2 mm³/s | 382 1/s | 5.2 Pa.s | 114 kPa | 1.3x |
| 1.2 mm | 28.8 mm³/s | 170 1/s | 8.9 Pa.s | 57 kPa | 2.6x |
| 1.6 mm | 38.4 mm³/s | 96 1/s | 12.9 Pa.s | 35 kPa | 4.3x |
| 2.0 mm | 48.0 mm³/s | 61 1/s | 17.3 Pa.s | 24 kPa | 6.2x |

At 40% solids the same nozzles need 4.1x the pressure: 469 kPa through 0.8 mm,
235 kPa through 1.2 mm, 144 kPa through 1.6 mm, 99 kPa through 2.0 mm. Of the 80
settings in the sweep, **52 stay under the ceiling**.

## One portion is not a meal

| | Powder | Paste | Energy |
| --- | --- | --- | --- |
| one flat portion as drawn | 42.6 g | 157 mL | 157 kcal |
| a meal that hits 833 kcal | 226.1 g | 834 mL | 833 kcal |

The dry mix carries **369 kcal, 22 g protein and 10.4 g fibre per 100 g**, so a
geometric portion delivers 6% of a crew day. A real meal needs a plate 230 mm
across and **484 minutes** of printing at the baseline settings.

## What a day costs

For six crew eating three printed meals each:

| | Per day |
| --- | --- |
| print time | 145.1 h |
| printers at 20 usable hours | 8, at 91% duty cycle |
| powder | 4.07 kg |
| paste | 16.28 kg |
| water in the paste | 12.21 kg |
| launched instead of wet paste | 4.92 kg, **70% less** |

## The design space

Print time falls steeply with a thicker paste, a wider nozzle and a faster feed,
until the extruder's pressure ceiling stops it. The best setting that stays under
the ceiling is 40% solids through a 2.0 mm nozzle at 80 mm/s: **65 minutes a meal,
one printer for six crew at 19.6 hours a day, 7.4x faster than the baseline**.
That is an upper bound, because shape retention after printing is not modelled.

![One meal's print time against feed rate, and the pressure each nozzle needs](images/design-space.png)

## Self-checks

The report carries its own checks, and the tests assert them:

- worst path-against-solid error: 0.063%
- powder and water against paste mass: 0.0 g
- macro energy against the ingredient table: 3.3%
- 54 tests, all passing (`uv run --with pytest pytest`)
