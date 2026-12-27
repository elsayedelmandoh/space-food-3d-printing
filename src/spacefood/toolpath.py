"""Slice a shape into layers and build the path a nozzle would follow.

Two infill patterns are modelled, both of them filling a disc layer by layer:

``concentric``
    Rings spaced one bead apart, walking inward from the wall. For a solid fill
    the extruded length approaches the layer's area divided by the bead width,
    which is what makes the volume check in :func:`layer_stats` meaningful.
``raster``
    Parallel lines across the disc with a travel move between them, the pattern
    a slicer uses when straight lines print more cleanly than curves.

Time comes from the extruded length at the feed rate plus the travel moves at
the rapid rate plus a fixed layer change. Acceleration, retraction and the
pauses a real paste printer needs are not modelled, so every time here is a
floor, not a schedule.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .geometry import Shape

Point = Tuple[float, float]


@dataclass(frozen=True)
class Process:
    """The printer settings a toolpath is built for."""

    nozzle_mm: float = 1.2
    layer_mm: float = 0.8
    feed_mm_s: float = 30.0
    travel_mm_s: float = 60.0
    layer_change_s: float = 2.0
    infill: str = "concentric"

    def __post_init__(self) -> None:
        if self.nozzle_mm <= 0 or self.layer_mm <= 0 or self.feed_mm_s <= 0:
            raise ValueError("nozzle, layer and feed must be positive")
        if self.infill not in ("concentric", "raster"):
            raise ValueError(f"unknown infill: {self.infill!r}")

    @property
    def bead_volume_mm3_per_mm(self) -> float:
        """Volume laid down per millimetre of extruded path."""
        return self.nozzle_mm * self.layer_mm

    @property
    def flow_mm3_s(self) -> float:
        """Volumetric throughput while extruding."""
        return self.bead_volume_mm3_per_mm * self.feed_mm_s


def _concentric(radius_mm: float, process: Process) -> Tuple[float, List[float]]:
    """Extruded length for one layer filled with concentric rings.

    Rings sit half a bead in from the wall and step inward by one bead, so the
    solid fill spacing equals the bead width. Whatever is left in the middle
    is filled as a disc, its length being its area over the bead width.
    """
    bead = process.nozzle_mm
    if radius_mm <= bead / 2.0:
        return math.pi * radius_mm * radius_mm / bead, []
    rings: List[float] = []
    r = radius_mm - bead / 2.0
    while r >= bead / 2.0:
        rings.append(r)
        r -= bead
    length = sum(2.0 * math.pi * ring for ring in rings)
    core = max(0.0, r + bead)  # radius left unfilled after the last full ring
    if core > 0:
        length += math.pi * core * core / bead
    return length, rings


def _raster(radius_mm: float, process: Process) -> Tuple[float, float, int]:
    """Extruded and travel length for one layer filled with straight lines."""
    bead = process.nozzle_mm
    if radius_mm <= bead / 2.0:
        return math.pi * radius_mm * radius_mm / bead, 0.0, 1
    offsets = []
    y = radius_mm - bead / 2.0
    while y >= -radius_mm + bead / 2.0 - 1e-9:
        offsets.append(y)
        y -= bead
    extruded = 0.0
    for y in offsets:
        half_chord = math.sqrt(max(0.0, radius_mm * radius_mm - y * y))
        extruded += 2.0 * half_chord
    travel = max(0.0, (len(offsets) - 1)) * 2.0 * radius_mm
    return extruded, travel, len(offsets)


def slice_shape(shape: Shape, process: Process) -> List[Dict[str, float]]:
    """One entry per layer: height, radius, extruded length and travel length."""
    layers = max(1, int(round(shape.height_mm / process.layer_mm)))
    out: List[Dict[str, float]] = []
    for i in range(layers):
        z = (i + 1) * process.layer_mm
        r = shape.radius_at(min(z, shape.height_mm))
        if process.infill == "concentric":
            extruded, travel, rings = _concentric(r, process), 0.0, 0
            length, _ = extruded[0], extruded[1]
            rings = len(extruded[1])
        else:
            length, travel, rings = _raster(r, process)
        out.append(
            {
                "z_mm": round(z, 3),
                "radius_mm": round(r, 3),
                "extruded_mm": length,
                "travel_mm": travel,
                "rings": rings,
            }
        )
    return out


def layer_stats(shape: Shape, process: Process) -> Dict[str, float]:
    """Aggregate a sliced shape into the numbers the rest of the tool uses."""
    layers = slice_shape(shape, process)
    extruded_mm = sum(layer["extruded_mm"] for layer in layers)
    travel_mm = sum(layer["travel_mm"] for layer in layers)
    paste_mm3 = extruded_mm * process.bead_volume_mm3_per_mm
    paste_ml = paste_mm3 / 1000.0
    solid_ml = shape.volume_ml()
    staircase_ml = sum(math.pi * l["radius_mm"] ** 2 * process.layer_mm for l in layers) / 1000.0
    extruding_s = extruded_mm / process.feed_mm_s
    travel_s = travel_mm / process.travel_mm_s
    change_s = len(layers) * process.layer_change_s
    seconds = extruding_s + travel_s + change_s
    return {
        "shape": shape.name,
        "layers": len(layers),
        "extruded_m": extruded_mm / 1000.0,
        "travel_m": travel_mm / 1000.0,
        "paste_ml": paste_ml,
        "solid_ml": solid_ml,
        "fill_error_pct": (paste_ml - solid_ml) / solid_ml * 100.0 if solid_ml else 0.0,
        "staircase_ml": staircase_ml,
        "path_error_pct": (paste_ml - staircase_ml) / staircase_ml * 100.0 if staircase_ml else 0.0,
        "extruding_s": extruding_s,
        "travel_s": travel_s,
        "change_s": change_s,
        "print_s": seconds,
        "print_min": seconds / 60.0,
    }
