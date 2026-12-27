import math

import pytest

from spacefood.material import Paste
from spacefood.nutrition import DEFAULT_RECIPE_OBJ
from spacefood.schedule import Printer, daily_plan, design_sweep, portion_for_volume
from spacefood.toolpath import Process


def plan(crew=6, solids=0.25, **process):
    return daily_plan(crew, DEFAULT_RECIPE_OBJ, Paste(solids_fraction=solids), Printer(process=Process(**process)))


def test_printers_cover_the_day_rounded_up():
    result = plan()
    assert result["printers_needed"] == math.ceil(result["print_hours_per_day"] / 20.0)


def test_more_crew_needs_at_least_as_many_printers():
    assert plan(crew=12)["printers_needed"] >= plan(crew=6)["printers_needed"]


def test_a_thicker_paste_needs_less_printer_time():
    assert plan(solids=0.40)["print_hours_per_day"] < plan(solids=0.25)["print_hours_per_day"]


def test_a_wider_faster_nozzle_needs_less_printer_time():
    assert plan(nozzle_mm=2.0, feed_mm_s=80.0)["print_hours_per_day"] < plan(nozzle_mm=1.2, feed_mm_s=30.0)["print_hours_per_day"]


def test_powder_and_water_add_up_to_the_paste_a_day():
    result = plan()
    assert result["powder_kg_day"] + result["water_kg_day"] == pytest.approx(result["paste_kg_day"], rel=1e-6)


def test_shipping_powder_is_lighter_than_shipping_the_paste():
    result = plan()
    assert result["launch_mass_kg_day"] < result["wet_mass_kg_day"]
    assert 60.0 < result["launch_saving_pct"] < 80.0


def test_portion_for_volume_keeps_the_volume():
    assert portion_for_volume(834.0, Process())["solid_ml"] == pytest.approx(834.0, rel=0.02)


def test_a_bigger_portion_takes_longer():
    assert portion_for_volume(800.0, Process())["print_min"] > portion_for_volume(200.0, Process())["print_min"]


def test_the_sweep_covers_every_combination_and_finds_extrudable_settings():
    rows = design_sweep(6, DEFAULT_RECIPE_OBJ, Printer())
    assert len(rows) == 4 * 4 * 5
    assert any(row["extrudable"] for row in rows)
    assert all(row["pressure_kpa"] > 0 for row in rows)


def test_a_crew_of_zero_is_refused():
    with pytest.raises(ValueError):
        plan(crew=0)
