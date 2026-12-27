import pytest

from spacefood.geometry import dome, flat_portion, two_tier
from spacefood.toolpath import Process, layer_stats, slice_shape


@pytest.mark.parametrize("shape", [flat_portion(), dome(), two_tier()])
@pytest.mark.parametrize("infill", ["concentric", "raster"])
def test_the_path_fills_the_sliced_solid(shape, infill):
    """Paste volume against the volume of the layers the path was built for."""
    stats = layer_stats(shape, Process(infill=infill))
    assert abs(stats["path_error_pct"]) < 1.0


def test_a_wider_nozzle_needs_a_shorter_path():
    narrow = layer_stats(flat_portion(), Process(nozzle_mm=0.8))
    wide = layer_stats(flat_portion(), Process(nozzle_mm=2.0))
    assert wide["extruded_m"] < narrow["extruded_m"]


def test_layer_count_follows_layer_height():
    assert layer_stats(flat_portion(height_mm=20.0), Process(layer_mm=0.8))["layers"] == 25
    assert layer_stats(flat_portion(height_mm=20.0), Process(layer_mm=1.0))["layers"] == 20


def test_print_time_is_the_sum_of_its_parts():
    stats = layer_stats(flat_portion(), Process())
    assert stats["print_s"] == pytest.approx(stats["extruding_s"] + stats["travel_s"] + stats["change_s"])


def test_raster_pays_for_its_travel_moves():
    concentric = layer_stats(flat_portion(), Process(infill="concentric"))
    raster = layer_stats(flat_portion(), Process(infill="raster"))
    assert raster["travel_m"] > concentric["travel_m"]
    assert raster["print_min"] > concentric["print_min"]


def test_slice_returns_one_entry_per_layer():
    layers = slice_shape(dome(), Process(layer_mm=1.0))
    assert len(layers) == 40
    assert layers[-1]["z_mm"] == pytest.approx(40.0)


@pytest.mark.parametrize("kwargs", [{"nozzle_mm": 0}, {"layer_mm": 0}, {"feed_mm_s": 0}, {"infill": "spiral"}])
def test_impossible_process_settings_are_refused(kwargs):
    with pytest.raises(ValueError):
        Process(**kwargs)
