import math

import pytest

from spacefood.geometry import by_name, dome, flat_portion, stepped_ring, two_tier


def test_cylinder_volume_matches_the_analytic_one():
    shape = flat_portion(radius_mm=50.0, height_mm=20.0)
    analytic = math.pi * 50.0 ** 2 * 20.0 / 1000.0
    assert shape.volume_ml() == pytest.approx(analytic, rel=1e-3)


def test_dome_volume_matches_two_thirds_of_its_bounding_cylinder():
    shape = dome(radius_mm=50.0, height_mm=40.0)
    analytic = 2.0 / 3.0 * math.pi * 50.0 ** 2 * 40.0 / 1000.0
    assert shape.volume_ml() == pytest.approx(analytic, rel=5e-3)


def test_two_tier_volume_is_the_sum_of_its_two_cylinders():
    shape = two_tier(base_mm=50.0, top_mm=30.0, height_mm=20.0)
    analytic = math.pi * (50.0 ** 2 * 10.0 + 30.0 ** 2 * 10.0) / 1000.0
    assert shape.volume_ml() == pytest.approx(analytic, rel=1e-3)


def test_ring_is_narrower_than_the_slab_of_the_same_footprint():
    assert stepped_ring().volume_ml() < flat_portion().volume_ml()


def test_radius_at_is_monotonic_down_a_dome():
    shape = dome()
    radii = [shape.radius_at(z) for z in range(0, 40)]
    assert all(a >= b - 1e-9 for a, b in zip(radii, radii[1:]))


def test_lookup_by_name_and_unknown_name():
    assert by_name("dome").name == "dome"
    with pytest.raises(KeyError):
        by_name("not a shape")
