"""What the paste is, and what it takes to push it through a nozzle.

A printed meal is a dry powder mix rehydrated into a paste. This module turns a
powder recipe and a dry-solids fraction into the paste's density, its flow
behaviour, and the pressure the extruder has to supply at the nozzle.

The flow model is a power-law fluid through a round nozzle, the standard
engineering treatment for food pastes::

    dp = (2 * L * K / R) * ((3n + 1) / n * Q / (pi * R^3)) ** n

with ``K`` the consistency index, ``n`` the flow index, ``R`` and ``L`` the
nozzle radius and length, and ``Q`` the volumetric flow rate. The numbers for
``K`` and ``n`` are typical values for rehydrated vegetable and legume pastes,
not measurements of this mix; ``docs/model.md`` says so too.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict

WATER_DENSITY = 1.0  # g/mL
POWDER_DENSITY = 1.45  # g/mL, a milled and dried plant powder


@dataclass(frozen=True)
class Paste:
    """A rehydrated powder at a given dry-solids fraction."""

    solids_fraction: float
    consistency_pa_sn: float = 250.0  # at the reference solids fraction
    flow_index: float = 0.35
    reference_solids: float = 0.25
    stiffening_exponent: float = 3.0
    effective_consistency_pa_sn: float = 0.0
    density_g_ml: float = 0.0
    powder_g: float = 0.0
    water_g: float = 0.0

    def __post_init__(self) -> None:
        if not 0.05 <= self.solids_fraction <= 0.6:
            raise ValueError("solids fraction must be between 5% and 60%")
        if self.flow_index <= 0 or self.flow_index > 1:
            raise ValueError("flow index of a shear-thinning paste is in (0, 1]")
        if self.density_g_ml == 0.0:
            s = self.solids_fraction
            # rule of mixtures on volumes: 1/rho = s/rho_powder + (1-s)/rho_water
            object.__setattr__(self, "density_g_ml", 1.0 / (s / POWDER_DENSITY + (1 - s) / WATER_DENSITY))
        if self.effective_consistency_pa_sn == 0.0:
            # A thicker paste is stiffer: consistency rises with the cube of the
            # solids ratio, the usual shape of the concentration dependence of
            # particulate pastes. The exponent is an assumption, named here so a
            # reader can move it.
            ratio = self.solids_fraction / self.reference_solids
            object.__setattr__(
                self, "effective_consistency_pa_sn", self.consistency_pa_sn * ratio ** self.stiffening_exponent
            )

    @classmethod
    def of_mass(cls, total_g: float, solids_fraction: float, **kwargs) -> "Paste":
        """A paste of ``total_g`` grams with this dry-solids fraction."""
        return cls(
            solids_fraction=solids_fraction,
            powder_g=total_g * solids_fraction,
            water_g=total_g * (1 - solids_fraction),
            **kwargs,
        )

    def volume_ml(self, total_g: float) -> float:
        return total_g / self.density_g_ml

    def mass_for_volume(self, volume_ml: float) -> float:
        return volume_ml * self.density_g_ml

    def shear_rate_1_s(self, flow_mm3_s: float, nozzle_mm: float) -> float:
        """Apparent wall shear rate in a round nozzle, 1/s."""
        radius_m = nozzle_mm / 2000.0
        q = flow_mm3_s * 1e-9
        return 4.0 * q / (math.pi * radius_m ** 3)

    def pressure_drop_kpa(self, flow_mm3_s: float, nozzle_mm: float, nozzle_length_mm: float = 10.0) -> float:
        """Pressure needed at the nozzle inlet to drive this flow, in kPa."""
        radius_m = nozzle_mm / 2000.0
        length_m = nozzle_length_mm / 1000.0
        q = flow_mm3_s * 1e-9
        n = self.flow_index
        term = (3.0 * n + 1.0) / n * q / (math.pi * radius_m ** 3)
        dp = (2.0 * length_m * self.effective_consistency_pa_sn / radius_m) * term ** n
        return dp / 1000.0

    def apparent_viscosity_pa_s(self, flow_mm3_s: float, nozzle_mm: float) -> float:
        """Apparent viscosity at the wall shear rate, Pa.s."""
        rate = self.shear_rate_1_s(flow_mm3_s, nozzle_mm)
        return self.effective_consistency_pa_sn * rate ** (self.flow_index - 1.0)


DEFAULT_PASTE = Paste(solids_fraction=0.25)


def mass_balance(paste: Paste, total_g: float) -> Dict[str, float]:
    """Powder and water for a paste of this mass, checked against the total."""
    powder = total_g * paste.solids_fraction
    water = total_g * (1.0 - paste.solids_fraction)
    return {
        "paste_g": total_g,
        "powder_g": powder,
        "water_g": water,
        "balance_error_g": powder + water - total_g,
        "powder_share_of_paste_pct": powder / total_g * 100.0,
    }


def launch_mass_g(paste_g: float, solids_fraction: float, water_recovery: float = 0.93) -> Dict[str, float]:
    """Mass that has to be launched for this much paste.

    Only the powder has to fly; the water comes from the station's recycling
    loop, and the share it cannot recover is what has to be topped up.
    """
    powder = paste_g * solids_fraction
    water = paste_g * (1.0 - solids_fraction)
    makeup = water * (1.0 - water_recovery)
    return {
        "powder_g": powder,
        "water_in_paste_g": water,
        "water_makeup_g": makeup,
        "launch_g": powder + makeup,
        "launch_share_of_paste_pct": (powder + makeup) / paste_g * 100.0,
    }
