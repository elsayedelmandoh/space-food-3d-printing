import pytest

from spacefood.material import Paste, launch_mass_g, mass_balance


def test_powder_and_water_add_up_to_the_paste():
    paste = Paste.of_mass(164.7, 0.25)
    balance = mass_balance(paste, 164.7)
    assert balance["balance_error_g"] == pytest.approx(0.0, abs=1e-9)
    assert balance["powder_g"] == pytest.approx(41.175)


def test_density_sits_between_water_and_powder():
    for solids in (0.2, 0.25, 0.35, 0.45):
        density = Paste(solids_fraction=solids).density_g_ml
        assert 1.0 < density < 1.45


def test_more_solids_means_a_denser_paste():
    assert Paste(solids_fraction=0.4).density_g_ml > Paste(solids_fraction=0.2).density_g_ml


def test_pressure_rises_with_flow_rate():
    paste = Paste(solids_fraction=0.25)
    assert paste.pressure_drop_kpa(40.0, 1.2) > paste.pressure_drop_kpa(10.0, 1.2) > 0


def test_pressure_falls_as_the_nozzle_opens():
    paste = Paste(solids_fraction=0.25)
    assert paste.pressure_drop_kpa(30.0, 2.0) < paste.pressure_drop_kpa(30.0, 1.2)


def test_a_thicker_paste_needs_more_pressure():
    thin = Paste(solids_fraction=0.25)
    thick = Paste(solids_fraction=0.40)
    assert thick.pressure_drop_kpa(30.0, 1.2) > 2.0 * thin.pressure_drop_kpa(30.0, 1.2)


def test_the_paste_shear_thins():
    paste = Paste(solids_fraction=0.25)
    assert paste.apparent_viscosity_pa_s(10.0, 1.2) > paste.apparent_viscosity_pa_s(60.0, 1.2)


def test_launch_mass_is_the_powder_plus_the_water_the_loop_cannot_recover():
    launch = launch_mass_g(1000.0, 0.25, water_recovery=0.93)
    assert launch["powder_g"] == pytest.approx(250.0)
    assert launch["water_makeup_g"] == pytest.approx(750.0 * 0.07)
    assert launch["launch_g"] == pytest.approx(302.5)
    assert 0 < launch["launch_share_of_paste_pct"] < 100


@pytest.mark.parametrize("solids", [0.01, 0.7])
def test_implausible_solids_fractions_are_refused(solids):
    with pytest.raises(ValueError):
        Paste(solids_fraction=solids)
