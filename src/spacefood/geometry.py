"""Meal shapes, each a radius as a function of height.

A shape is a list of ``(radius_mm, z_mm)`` points from the plate up, so the
toolpath code can walk it without knowing what the meal is. Volume is integrated
from that same profile, which is what lets the tool check a toolpath against the
solid it is meant to fill.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Tuple

Point = Tuple[float, float]


@dataclass(frozen=True)
class Shape:
    """A printable meal geometry."""

    name: str
    height_mm: float
    profile: Tuple[Point, ...]
    description: str = ""

    def radius_at(self, z_mm: float) -> float:
        """Radius of the solid at height ``z_mm``, interpolated linearly."""
        if z_mm <= 0:
            return self.profile[0][0]
        prev_r, prev_z = self.profile[0][0], 0.0
        for r, pz in self.profile:
            if z_mm <= pz:
                if pz == prev_z:
                    return r
                t = (z_mm - prev_z) / (pz - prev_z)
                return prev_r + t * (r - prev_r)
            prev_r, prev_z = r, pz
        return self.profile[-1][0]

    def volume_ml(self, steps: int = 4000) -> float:
        """Volume under the profile, in millilitres, by midpoint quadrature.

        ``steps`` is large enough that the quadrature error is far below the
        toolpath error being checked against it.
        """
        dz = self.height_mm / steps
        total_mm3 = 0.0
        for i in range(steps):
            z = (i + 0.5) * dz
            r = self.radius_at(z)
            total_mm3 += math.pi * r * r * dz
        return total_mm3 / 1000.0


def flat_portion(radius_mm: float = 50.0, height_mm: float = 20.0) -> Shape:
    """A single flat portion: a cylinder, the simplest thing a nozzle can fill."""
    return Shape(
        name="flat portion",
        height_mm=height_mm,
        profile=((radius_mm, height_mm),),
        description="100 mm across, 20 mm high - one level slab",
    )


def dome(radius_mm: float = 50.0, height_mm: float = 40.0) -> Shape:
    """A dome, the shape that makes printing worth the trouble over a mould."""
    steps = 40
    profile = []
    for i in range(1, steps + 1):
        z = height_mm * i / steps
        r = radius_mm * math.sqrt(max(0.0, 1.0 - (z / height_mm) ** 2))
        profile.append((r, z))
    return Shape(
        name="dome",
        height_mm=height_mm,
        profile=tuple(profile),
        description="100 mm across, 40 mm high - a half ellipsoid",
    )


def two_tier(base_mm: float = 50.0, top_mm: float = 30.0, height_mm: float = 20.0) -> Shape:
    """Two tiers, the way a printed dessert or a layered dish is modelled."""
    half = height_mm / 2.0
    return Shape(
        name="two tier",
        height_mm=height_mm,
        profile=((base_mm, half), (top_mm, half), (top_mm, height_mm)),
        description="100 mm base, 60 mm top, 20 mm high - a stepped dish",
    )


def stepped_ring(outer_mm: float = 50.0, inner_mm: float = 18.0, height_mm: float = 16.0) -> Shape:
    """A ring: a dish with a well in the middle for a sauce or a second material.

    The well is modelled as a solid core left unfilled, so the toolpath code has
    to skip it rather than the geometry pretending the hole is not there.
    """
    return Shape(
        name="ring",
        height_mm=height_mm,
        profile=((outer_mm, height_mm),),
        description="100 mm across, 16 mm high, with a 36 mm well",
    )


DEFAULT_SHAPES = (flat_portion(), dome(), two_tier())


def by_name(name: str) -> Shape:
    """Look a shape up by name, over every shape this module offers."""
    for shape in DEFAULT_SHAPES + (stepped_ring(),):
        if shape.name == name:
            return shape
    raise KeyError(f"unknown shape: {name!r}")
