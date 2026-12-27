import pytest

from spacefood.nutrition import (
    DEFAULT_RECIPE_OBJ,
    INGREDIENTS,
    Recipe,
    energy_from_macros,
    macro_share,
    meal_requirement,
    portion_nutrition,
)


def test_the_default_recipe_sums_to_one():
    assert sum(DEFAULT_RECIPE_OBJ.parts.values()) == pytest.approx(1.0)


def test_a_recipe_that_does_not_sum_to_one_is_refused():
    with pytest.raises(ValueError):
        Recipe({"oat flour": 0.5, "olive oil": 0.2})


def test_an_unknown_ingredient_is_refused():
    with pytest.raises(KeyError):
        Recipe({"moon dust": 1.0})


def test_macros_agree_with_the_energy_table():
    per_100 = DEFAULT_RECIPE_OBJ.per_100g()
    assert energy_from_macros(per_100) == pytest.approx(per_100["kcal"], rel=0.05)


def test_portion_nutrition_scales_linearly():
    small = portion_nutrition(DEFAULT_RECIPE_OBJ, 50.0)
    large = portion_nutrition(DEFAULT_RECIPE_OBJ, 100.0)
    assert large["kcal"] == pytest.approx(small["kcal"] * 2.0)


def test_macro_shares_add_up_to_a_hundred():
    shares = macro_share(portion_nutrition(DEFAULT_RECIPE_OBJ, 42.6))
    assert sum(shares.values()) == pytest.approx(100.0)


def test_a_thicker_paste_needs_less_paste_for_the_same_meal():
    thin = meal_requirement(DEFAULT_RECIPE_OBJ, 0.25)
    thick = meal_requirement(DEFAULT_RECIPE_OBJ, 0.40)
    assert thick["paste_g"] < thin["paste_g"]
    assert thick["powder_g"] == pytest.approx(thin["powder_g"])


def test_every_ingredient_row_has_the_keys_the_recipe_uses():
    for name, row in INGREDIENTS.items():
        assert set(row) == {"kcal", "protein", "fat", "carb", "fibre"}, name
        assert 0 < row["kcal"] < 1000, name
