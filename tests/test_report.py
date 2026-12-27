import json

from spacefood.report import build_report, to_json


def test_the_report_has_every_section():
    report = build_report()
    for key in ("assumptions", "geometry", "rheology", "nutrition", "logistics", "design", "sensitivity", "checks"):
        assert key in report


def test_the_report_is_json_serialisable():
    assert json.loads(to_json(build_report()))["tool"] == "spacefood"


def test_the_self_checks_pass():
    checks = build_report()["checks"]
    assert checks["path_vs_staircase_pct"] < 1.0
    assert checks["mass_balance_error_g"] == 0.0
    assert checks["macro_kcal_error_pct"] < 5.0


def test_the_flat_portion_number_matches_the_model():
    report = build_report()
    flat = next(row for row in report["geometry"] if row["shape"] == "flat portion" and row["infill"] == "concentric")
    assert 150.0 < flat["paste_ml"] < 165.0
    assert 80.0 < flat["print_min"] < 100.0


def test_the_best_setting_beats_the_baseline():
    design = build_report()["design"]
    assert design["best_extrudable"] is not None
    assert design["best_extrudable"]["printers_needed"] <= design["baseline"]["printers_needed"]
    assert design["best_vs_baseline_meal_min"] > 1.0
