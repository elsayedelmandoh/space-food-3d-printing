"""Assemble every measurement into one report, with the checks that test it."""
from __future__ import annotations

import json
from datetime import date
from typing import Dict, List

from . import __version__
from .geometry import DEFAULT_SHAPES, stepped_ring
from .material import Paste, launch_mass_g, mass_balance
from .nutrition import (
    CREW_ENERGY_KCAL_DAY,
    DEFAULT_RECIPE_OBJ,
    INGREDIENTS,
    macro_share,
    meal_requirement,
    portion_nutrition,
    energy_from_macros,
)
from .schedule import Printer, daily_plan, design_sweep, portion_for_volume
from .toolpath import Process, layer_stats


def _r(value, nd=2):
    return round(float(value), nd)


def build_report(
    crew: int = 6,
    solids_fraction: float = 0.25,
    process: Process = None,
    recipe=DEFAULT_RECIPE_OBJ,
) -> Dict[str, object]:
    """Everything the tool measures, as one JSON-serialisable dictionary."""
    process = process or Process()
    paste = Paste(solids_fraction=solids_fraction)
    printer = Printer(process=process)

    shapes: List[Dict[str, float]] = []
    for shape in list(DEFAULT_SHAPES) + [stepped_ring()]:
        for infill in ("concentric", "raster"):
            proc = Process(
                nozzle_mm=process.nozzle_mm,
                layer_mm=process.layer_mm,
                feed_mm_s=process.feed_mm_s,
                travel_mm_s=process.travel_mm_s,
                layer_change_s=process.layer_change_s,
                infill=infill,
            )
            stats = layer_stats(shape, proc)
            shapes.append(
                {
                    "shape": shape.name,
                    "infill": infill,
                    "description": shape.description,
                    "layers": stats["layers"],
                    "solid_ml": _r(stats["solid_ml"], 1),
                    "paste_ml": _r(stats["paste_ml"], 1),
                    "fill_error_pct": _r(stats["fill_error_pct"], 3),
                    "path_error_pct": _r(stats["path_error_pct"], 3),
                    "extruded_m": _r(stats["extruded_m"], 1),
                    "travel_m": _r(stats["travel_m"], 2),
                    "print_min": _r(stats["print_min"], 1),
                }
            )

    # What the paste needs at the nozzle, across the nozzles a printer might carry.
    rheology = []
    for nozzle in (0.8, 1.2, 1.6, 2.0):
        proc = Process(nozzle_mm=nozzle, layer_mm=process.layer_mm, feed_mm_s=process.feed_mm_s)
        rheology.append(
            {
                "nozzle_mm": nozzle,
                "flow_mm3_s": _r(proc.flow_mm3_s, 1),
                "shear_rate_1_s": _r(paste.shear_rate_1_s(proc.flow_mm3_s, nozzle), 1),
                "apparent_viscosity_pa_s": _r(paste.apparent_viscosity_pa_s(proc.flow_mm3_s, nozzle), 2),
                "pressure_kpa": _r(paste.pressure_drop_kpa(proc.flow_mm3_s, nozzle), 1),
                "pressure_margin": _r(printer.available_pressure_kpa / paste.pressure_drop_kpa(proc.flow_mm3_s, nozzle), 1),
            }
        )

    flat = next(s for s in shapes if s["shape"] == "flat portion" and s["infill"] == "concentric")
    paste_g = flat["paste_ml"] * paste.density_g_ml
    balance = mass_balance(paste, paste_g)
    portion = portion_nutrition(recipe, balance["powder_g"])
    per_100 = recipe.per_100g()
    meal = meal_requirement(recipe, solids_fraction)
    meal_stats = portion_for_volume(meal["paste_g"] / paste.density_g_ml, process)
    plan = daily_plan(crew, recipe, paste, printer)
    sweep = design_sweep(crew, recipe, printer)

    nutrition = {
        "meal_volume_ml": _r(meal["paste_g"] / paste.density_g_ml, 1),
        "recipe": dict(recipe.parts),
        "per_100g_dry": {k: _r(v, 1) for k, v in per_100.items()},
        "macro_kcal_check_pct": _r((energy_from_macros(per_100) - per_100["kcal"]) / per_100["kcal"] * 100.0, 1),
        "portion": {k: _r(v, 1) for k, v in portion.items()},
        "portion_macro_share": {k: _r(v, 1) for k, v in macro_share(portion).items()},
        "portion_share_of_daily_kcal_pct": _r(portion["kcal"] / CREW_ENERGY_KCAL_DAY * 100.0, 1),
        "meal": {k: _r(v, 1) for k, v in meal.items()},
        "meal_print_min": _r(meal_stats["print_min"], 1),
        "meal_plate_diameter_mm": _r(meal_stats["plate_diameter_mm"], 1),
        "ingredients": INGREDIENTS,
    }

    launch = launch_mass_g(paste_g, solids_fraction)
    logistics = {
        "daily": {k: _r(v, 2) for k, v in plan.items()},
        "portion_launch": {k: _r(v, 1) for k, v in launch.items()},
        "printer": {
            "nozzle_mm": process.nozzle_mm,
            "layer_mm": process.layer_mm,
            "feed_mm_s": process.feed_mm_s,
            "usable_hours_per_day": printer.usable_hours_per_day,
            "volumetric_ml_min": _r(printer.volumetric_ml_min, 2),
            "available_pressure_kpa": printer.available_pressure_kpa,
        },
    }

    extrudable = [row for row in sweep if row["extrudable"]]
    best = min(extrudable, key=lambda row: (row["printers_needed"], row["meal_print_min"])) if extrudable else None
    baseline = next(
        (row for row in sweep
         if row["solids_fraction"] == solids_fraction
         and row["nozzle_mm"] == process.nozzle_mm
         and row["feed_mm_s"] == process.feed_mm_s),
        None,
    )
    design = {
        "baseline": baseline,
        "best_extrudable": best,
        "best_vs_baseline_meal_min": (
            _r(baseline["meal_print_min"] / best["meal_print_min"], 2) if baseline and best else None
        ),
    }

    checks = {
        "path_vs_staircase_pct": _r(max(abs(s["path_error_pct"]) for s in shapes), 3),
        "mass_balance_error_g": _r(balance["balance_error_g"], 9),
        "macro_kcal_error_pct": _r(abs(energy_from_macros(per_100) - per_100["kcal"]) / per_100["kcal"] * 100.0, 1),
        "sweep_rows": len(sweep),
        "sweep_extrudable_rows": sum(1 for row in sweep if row["extrudable"]),
    }

    return {
        "tool": "spacefood",
        "version": __version__,
        "generated": date.today().isoformat(),
        "what_this_is": (
            "A geometric and nutritional simulation of 3D-printed meals. Nothing here was printed; "
            "every number comes from the models and assumptions named in docs/model.md."
        ),
        "assumptions": {
            "process": {
                "nozzle_mm": process.nozzle_mm,
                "layer_mm": process.layer_mm,
                "feed_mm_s": process.feed_mm_s,
                "travel_mm_s": process.travel_mm_s,
                "layer_change_s": process.layer_change_s,
                "infill": process.infill,
            },
            "paste": {
                "solids_fraction": solids_fraction,
                "consistency_pa_sn": paste.consistency_pa_sn,
                "effective_consistency_pa_sn": _r(paste.effective_consistency_pa_sn, 1),
                "flow_index": paste.flow_index,
                "reference_solids": paste.reference_solids,
                "stiffening_exponent": paste.stiffening_exponent,
                "density_g_ml": _r(paste.density_g_ml, 3),
            },
            "crew": {"size": crew, "kcal_per_day": CREW_ENERGY_KCAL_DAY},
        },
        "geometry": shapes,
        "rheology": rheology,
        "nutrition": nutrition,
        "logistics": logistics,
        "design": design,
        "sensitivity": [{k: (_r(v, 2) if isinstance(v, float) else v) for k, v in row.items()} for row in sweep],
        "checks": checks,
    }


def to_json(report: Dict[str, object], indent: int = 2) -> str:
    return json.dumps(report, indent=indent, ensure_ascii=False)
