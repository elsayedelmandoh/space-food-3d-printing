"""Measure a printed meal and write the report.

    python -m spacefood.cli
    python -m spacefood.cli --crew 4 --solids 0.35 --nozzle 1.6 --feed 60
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .nutrition import DEFAULT_RECIPE_OBJ
from .report import build_report
from .toolpath import Process


def _print_report(report) -> None:
    a = report["assumptions"]
    print("assumptions")
    print(f"  bead width            {a['process']['nozzle_mm']} mm")
    print(f"  layer height          {a['process']['layer_mm']} mm")
    print(f"  travel while extruding {a['process']['feed_mm_s']} mm/s")
    print(f"  layer change          {a['process']['layer_change_s']} s")
    print(f"  dry solids in paste   {a['paste']['solids_fraction'] * 100:.0f}%")
    print(f"  paste density         {a['paste']['density_g_ml']} g/mL")
    print()

    print("geometry: does the toolpath fill the solid it is given?")
    print(f"  {'shape':<14}{'infill':<12}{'layers':>7}{'solid mL':>10}{'paste mL':>10}{'err %':>8}{'min':>7}")
    for row in report["geometry"]:
        print(
            f"  {row['shape']:<14}{row['infill']:<12}{row['layers']:>7}{row['solid_ml']:>10.1f}"
            f"{row['paste_ml']:>10.1f}{row['path_error_pct']:>8.2f}{row['print_min']:>7.1f}"
        )
    print()

    print("rheology: pressure the extruder has to supply at the nozzle")
    print(f"  {'nozzle mm':>10}{'flow mm3/s':>12}{'shear 1/s':>11}{'visc Pa.s':>11}{'kPa':>8}{'margin':>8}")
    for row in report["rheology"]:
        print(
            f"  {row['nozzle_mm']:>10.1f}{row['flow_mm3_s']:>12.1f}{row['shear_rate_1_s']:>11.1f}"
            f"{row['apparent_viscosity_pa_s']:>11.2f}{row['pressure_kpa']:>8.1f}{row['pressure_margin']:>8.1f}"
        )
    print()

    n = report["nutrition"]
    print("nutrition")
    print(f"  dry mix               {n['per_100g_dry']['kcal']:.0f} kcal, "
          f"{n['per_100g_dry']['protein']:.1f} g protein, {n['per_100g_dry']['fibre']:.1f} g fibre per 100 g")
    p = n["portion"]
    print(f"  one flat portion      {p['powder_g']:.1f} g powder -> {p['kcal']:.0f} kcal "
          f"({n['portion_share_of_daily_kcal_pct']:.0f}% of a crew day)")
    m = n["meal"]
    print(f"  a real meal           {m['kcal_target']:.0f} kcal needs {m['powder_g']:.0f} g powder, "
          f"{m['paste_g']:.0f} g paste, {n['meal_volume_ml']:.0f} mL")
    print(f"  printing that meal    {n['meal_print_min']:.0f} min on a plate "
          f"{n['meal_plate_diameter_mm']:.0f} mm across")
    print()

    d = report["logistics"]["daily"]
    print(f"logistics for {int(d['crew'])} crew, {int(d['meals_per_day'])} meals a day")
    print(f"  print time            {d['print_hours_per_day']:.1f} h a day")
    print(f"  printers needed       {int(d['printers_needed'])} at {d['printer_duty_cycle_pct']:.0f}% duty cycle")
    print(f"  powder                {d['powder_kg_day']:.2f} kg a day")
    print(f"  paste                 {d['paste_kg_day']:.2f} kg a day")
    print(f"  water in the paste    {d['water_kg_day']:.2f} kg a day")
    print(f"  launched instead      {d['launch_mass_kg_day']:.2f} kg a day "
          f"({d['launch_saving_pct']:.0f}% less than shipping the paste wet)")
    print()

    c = report["checks"]
    print("checks")
    print(f"  worst path-vs-solid error   {c['path_vs_staircase_pct']:.3f}%")
    print(f"  mass balance error          {c['mass_balance_error_g']} g")
    print(f"  macro-vs-table energy error {c['macro_kcal_error_pct']:.1f}%")
    print(f"  design sweep                {c['sweep_rows']} settings, {c['sweep_extrudable_rows']} within pressure")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Simulate 3D-printed meals: toolpath, paste, nutrition, crew logistics.")
    ap.add_argument("--crew", type=int, default=6)
    ap.add_argument("--solids", type=float, default=0.25, help="dry solids fraction of the paste")
    ap.add_argument("--nozzle", type=float, default=1.2, help="bead width in mm")
    ap.add_argument("--layer", type=float, default=0.8, help="layer height in mm")
    ap.add_argument("--feed", type=float, default=30.0, help="travel speed while extruding, mm/s")
    ap.add_argument("--out", default="data/report.json")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    process = Process(nozzle_mm=args.nozzle, layer_mm=args.layer, feed_mm_s=args.feed)
    report = build_report(crew=args.crew, solids_fraction=args.solids, process=process, recipe=DEFAULT_RECIPE_OBJ)
    if not args.quiet:
        _print_report(report)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    if not args.quiet:
        print()
        print(f"written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
