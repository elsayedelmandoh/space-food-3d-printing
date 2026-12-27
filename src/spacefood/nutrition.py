"""What a portion delivers, and what it takes to make a meal out of one.

The ingredient table holds typical published values for dried plant ingredients,
per 100 g of dry powder. They are reference figures for building a recipe, not
laboratory measurements of this mix; a real menu would be built from supplier
data and checked by a dietitian.

Everything downstream of the table is arithmetic: the recipe gives a dry mass
split, the powder mass comes from the portion geometry, and the portion's energy
and macronutrients follow from the split.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Mapping

# per 100 g of dry powder: energy kcal, protein g, fat g, carbohydrate g, fibre g
INGREDIENTS: Dict[str, Dict[str, float]] = {
    "sweet potato flour": {"kcal": 357, "protein": 4.0, "fat": 1.0, "carb": 85.0, "fibre": 9.0},
    "spinach powder": {"kcal": 245, "protein": 29.0, "fat": 5.0, "carb": 36.0, "fibre": 24.0},
    "red lentil flour": {"kcal": 350, "protein": 25.0, "fat": 1.5, "carb": 60.0, "fibre": 11.0},
    "oat flour": {"kcal": 389, "protein": 13.0, "fat": 7.0, "carb": 66.0, "fibre": 10.0},
    "soy protein isolate": {"kcal": 370, "protein": 88.0, "fat": 3.0, "carb": 3.0, "fibre": 2.0},
    "banana powder": {"kcal": 346, "protein": 4.0, "fat": 1.0, "carb": 88.0, "fibre": 8.0},
    "olive oil": {"kcal": 884, "protein": 0.0, "fat": 100.0, "carb": 0.0, "fibre": 0.0},
}

# A vegetable-forward recipe: starchy base, legume protein, greens, a little fat.
DEFAULT_RECIPE: Dict[str, float] = {
    "sweet potato flour": 0.34,
    "red lentil flour": 0.26,
    "oat flour": 0.14,
    "spinach powder": 0.12,
    "soy protein isolate": 0.10,
    "olive oil": 0.04,
}

CREW_ENERGY_KCAL_DAY = 2500.0  # a stated planning figure for one crew member
MEALS_PER_DAY = 3


@dataclass(frozen=True)
class Recipe:
    """A dry powder mix, by mass fraction."""

    parts: Mapping[str, float]

    def __post_init__(self) -> None:
        total = sum(self.parts.values())
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"recipe fractions must sum to 1, got {total:.4f}")
        for name in self.parts:
            if name not in INGREDIENTS:
                raise KeyError(f"unknown ingredient: {name!r}")

    def per_100g(self) -> Dict[str, float]:
        """Energy and macronutrients in 100 g of this dry mix."""
        out = {"kcal": 0.0, "protein": 0.0, "fat": 0.0, "carb": 0.0, "fibre": 0.0}
        for name, fraction in self.parts.items():
            row = INGREDIENTS[name]
            for key in out:
                out[key] += row[key] * fraction
        return out

    def energy_density_kcal_per_g_dry(self) -> float:
        return self.per_100g()["kcal"] / 100.0


def portion_nutrition(recipe: Recipe, powder_g: float) -> Dict[str, float]:
    """Energy and macros for a mass of dry mix."""
    per_100 = recipe.per_100g()
    scale = powder_g / 100.0
    return {
        "powder_g": powder_g,
        "kcal": per_100["kcal"] * scale,
        "protein_g": per_100["protein"] * scale,
        "fat_g": per_100["fat"] * scale,
        "carb_g": per_100["carb"] * scale,
        "fibre_g": per_100["fibre"] * scale,
    }


def energy_from_macros(per_100: Mapping[str, float]) -> float:
    """kcal from protein, fat and carbohydrate at 4, 9 and 4 kcal per gram."""
    return per_100["protein"] * 4.0 + per_100["fat"] * 9.0 + per_100["carb"] * 4.0


def meal_requirement(
    recipe: Recipe,
    solids_fraction: float,
    kcal_per_meal: float = CREW_ENERGY_KCAL_DAY / MEALS_PER_DAY,
) -> Dict[str, float]:
    """Powder, paste and volume needed for a meal that hits an energy target.

    This is the number that decides whether a printed menu is practical: one
    geometric portion carries far less energy than a meal, so the portion has to
    grow, and with it the print time.
    """
    per_g = recipe.energy_density_kcal_per_g_dry()
    powder_g = kcal_per_meal / per_g
    paste_g = powder_g / solids_fraction
    return {
        "kcal_target": kcal_per_meal,
        "dry_kcal_per_g": per_g,
        "powder_g": powder_g,
        "paste_g": paste_g,
        "water_g": paste_g - powder_g,
        "solids_fraction": solids_fraction,
    }


def macro_share(portion: Mapping[str, float]) -> Dict[str, float]:
    """Share of energy from protein, fat and carbohydrate, in percent."""
    protein = portion["protein_g"] * 4.0
    fat = portion["fat_g"] * 9.0
    carb = portion["carb_g"] * 4.0
    total = protein + fat + carb
    if total <= 0:
        return {"protein_pct": 0.0, "fat_pct": 0.0, "carb_pct": 0.0}
    return {
        "protein_pct": protein / total * 100.0,
        "fat_pct": fat / total * 100.0,
        "carb_pct": carb / total * 100.0,
    }


DEFAULT_RECIPE_OBJ = Recipe(DEFAULT_RECIPE)
