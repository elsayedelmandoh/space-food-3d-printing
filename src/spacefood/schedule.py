"""What a crew needs per day: printer time, powder, water and launch mass.

A meal that carries a crew member's share of the day's energy is much larger
than one geometric portion, so this module sizes the portion to the energy
target, prints that portion through the same toolpath model, and multiplies out
to a day for the whole crew.

The portion is grown as a flat slab at a fixed height: the radius follows from
the volume, which is how a cook would spread a bigger portion on the same plate.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List

from .geometry import flat_portion
from .material import Paste, launch_mass_g
from .nutrition import CREW_ENERGY_KCAL_DAY, MEALS_PER_DAY, Recipe, meal_requirement
from .toolpath import Process, layer_stats


@dataclass(frozen=True)
class Printer:
    """One paste printer, with the time it is actually available each day."""

    process: Process = Process()
    usable_hours_per_day: float = 20.0  # 4 h left for cleaning, reloading and sanitation
    available_pressure_kpa: float = 150.0  # what a compressed-air paste extruder can push

    @property
    def volumetric_ml_min(self) -> float:
        """Paste the nozzle lays down per minute while extruding."""
        return self.process.flow_mm3_s * 60.0 / 1000.0


def portion_for_volume(volume_ml: float, process: Process, height_mm: float = 20.0):
    """A flat slab of this volume, and the stats for printing it."""
    radius_mm = math.sqrt(volume_ml * 1000.0 / (math.pi * height_mm))
    shape = flat_portion(radius_mm=radius_mm, height_mm=height_mm)
    stats = layer_stats(shape, process)
    stats["plate_diameter_mm"] = radius_mm * 2.0
    return stats


def daily_plan(
    crew: int,
    recipe: Recipe,
    paste: Paste,
    printer: Printer,
    meals_per_day: int = MEALS_PER_DAY,
    kcal_per_crew_day: float = CREW_ENERGY_KCAL_DAY,
    water_recovery: float = 0.93,
) -> Dict[str, float]:
    """Printers, hours, powder and water for one day of printed meals."""
    if crew < 1 or meals_per_day < 1:
        raise ValueError("crew and meals per day must be at least 1")
    meal = meal_requirement(recipe, paste.solids_fraction, kcal_per_crew_day / meals_per_day)
    meal_volume_ml = meal["paste_g"] / paste.density_g_ml
    stats = portion_for_volume(meal_volume_ml, printer.process)
    meals_day = crew * meals_per_day
    print_min_day = stats["print_min"] * meals_day
    printers = max(1, math.ceil(print_min_day / (printer.usable_hours_per_day * 60.0)))
    powder_day = meal["powder_g"] * meals_day
    paste_day = meal["paste_g"] * meals_day
    launch = launch_mass_g(paste_day, paste.solids_fraction, water_recovery)
    return {
        "crew": crew,
        "meals_per_day": meals_per_day,
        "kcal_per_meal": meal["kcal_target"],
        "meal_volume_ml": meal_volume_ml,
        "meal_plate_diameter_mm": stats["plate_diameter_mm"],
        "meal_print_min": stats["print_min"],
        "print_hours_per_day": print_min_day / 60.0,
        "printers_needed": printers,
        "printer_duty_cycle_pct": print_min_day / (printers * printer.usable_hours_per_day * 60.0) * 100.0,
        "powder_kg_day": powder_day / 1000.0,
        "paste_kg_day": paste_day / 1000.0,
        "water_kg_day": launch["water_in_paste_g"] / 1000.0,
        "launch_mass_kg_day": launch["launch_g"] / 1000.0,
        "wet_mass_kg_day": paste_day / 1000.0,
        "launch_saving_pct": (1.0 - launch["launch_g"] / paste_day) * 100.0,
        "pressure_margin": printer.available_pressure_kpa
        / paste.pressure_drop_kpa(printer.process.flow_mm3_s, printer.process.nozzle_mm),
    }


def design_sweep(
    crew: int,
    recipe: Recipe,
    printer: Printer,
    solids_fractions=(0.25, 0.30, 0.35, 0.40),
    nozzles_mm=(0.8, 1.2, 1.6, 2.0),
    feeds_mm_s=(20.0, 30.0, 40.0, 60.0, 80.0),
) -> List[Dict[str, float]]:
    """How the day's plan moves with solids fraction, nozzle and feed rate.

    This is the design question the model exists to answer: which knob buys back
    the most printer time without asking the paste to do something it cannot.
    """
    rows: List[Dict[str, float]] = []
    for solids in solids_fractions:
        paste = Paste(solids_fraction=solids)
        for nozzle in nozzles_mm:
            for feed in feeds_mm_s:
                process = Process(
                    nozzle_mm=nozzle,
                    layer_mm=printer.process.layer_mm,
                    feed_mm_s=feed,
                    travel_mm_s=max(feed * 2.0, 60.0),
                    layer_change_s=printer.process.layer_change_s,
                    infill=printer.process.infill,
                )
                plan = daily_plan(crew, recipe, paste, Printer(process=process, usable_hours_per_day=printer.usable_hours_per_day))
                rows.append(
                    {
                        "solids_fraction": solids,
                        "nozzle_mm": nozzle,
                        "feed_mm_s": feed,
                        "meal_volume_ml": plan["meal_volume_ml"],
                        "meal_print_min": plan["meal_print_min"],
                        "printers_needed": plan["printers_needed"],
                        "print_hours_per_day": plan["print_hours_per_day"],
                        "pressure_kpa": paste.pressure_drop_kpa(process.flow_mm3_s, nozzle),
                        "extrudable": paste.pressure_drop_kpa(process.flow_mm3_s, nozzle)
                        <= printer.available_pressure_kpa,
                    }
                )
    return rows
