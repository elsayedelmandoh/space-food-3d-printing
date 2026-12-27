"""Draw the figures in docs/images from the model itself.

    python -m spacefood.cli          # writes data/report.json
    python scripts/make_figures.py   # writes docs/images/*.png
"""
from __future__ import annotations

import json
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from spacefood.geometry import dome  # noqa: E402
from spacefood.nutrition import DEFAULT_RECIPE_OBJ, INGREDIENTS  # noqa: E402
from spacefood.schedule import Printer, design_sweep  # noqa: E402
from spacefood.toolpath import Process, slice_shape  # noqa: E402

INK = "#16202b"
GREY = "#5b6773"
ACCENT = "#22303c"
ACCENT2 = "#6b8ea6"
SAND = "#b9a88f"
WARN = "#8c5a4a"

OUT = os.path.join(ROOT, "docs", "images")


def _style(ax, title, xlabel=None, ylabel=None):
    ax.set_title(title, fontsize=10, color=INK, loc="left", pad=8)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8.5, color=GREY)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.5, color=GREY)
    ax.tick_params(labelsize=8, colors=GREY)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#c9ced3")
    ax.grid(True, color="#e7eaed", linewidth=0.6)
    ax.set_axisbelow(True)


def figure_toolpath(report):
    process = Process()
    shape = dome()
    layers = slice_shape(shape, process)
    mid = layers[len(layers) // 2]
    radius = mid["radius_mm"]

    fig, (left, right) = plt.subplots(1, 2, figsize=(9.2, 3.9), dpi=160, gridspec_kw={"width_ratios": [1, 1.15]})

    # one layer, drawn as the concentric rings the toolpath actually uses
    theta = [i * math.pi / 180 for i in range(0, 361)]
    bead = process.nozzle_mm
    r = radius - bead / 2
    first = True
    while r >= bead / 2:
        left.plot([r * math.cos(t) for t in theta], [r * math.sin(t) for t in theta],
                  color=ACCENT if first else ACCENT2, linewidth=0.9 if first else 0.6)
        first = False
        r -= bead
    left.set_aspect("equal")
    left.set_xlim(-radius * 1.05, radius * 1.05)
    left.set_ylim(-radius * 1.05, radius * 1.05)
    _style(left, f"One layer's path: {len(layers)} rings at {mid['z_mm']:.0f} mm up", "x (mm)", "y (mm)")

    # the sliced section
    zs = [layer["z_mm"] for layer in layers]
    rs = [layer["radius_mm"] for layer in layers]
    right.plot(rs, zs, color=ACCENT, linewidth=1.4, label="radius the slicer prints")
    smooth_r = [shape.radius_at(z) for z in zs]
    right.plot(smooth_r, zs, color=SAND, linewidth=1.2, linestyle="--", label="the dome itself")
    right.fill_betweenx(zs, 0, rs, color="#eef1f4")
    right.set_xlim(0, 55)
    right.set_ylim(0, 42)
    _style(right, "The dome as layers: the staircase is what gets printed", "radius (mm)", "height (mm)")
    right.legend(fontsize=7.5, frameon=False, loc="upper right")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "toolpath.png"), facecolor="white")
    plt.close(fig)


def figure_design_space(report):
    process = Process()
    printer = Printer(process=process)
    rows = design_sweep(report["assumptions"]["crew"]["size"], DEFAULT_RECIPE_OBJ, printer)
    feeds = sorted({row["feed_mm_s"] for row in rows})
    nozzles = sorted({row["nozzle_mm"] for row in rows})

    fig, (left, right) = plt.subplots(1, 2, figsize=(9.4, 3.9), dpi=160)

    for solids, style in ((0.25, "-"), (0.40, "--")):
        for i, nozzle in enumerate(nozzles):
            series = [row for row in rows if row["solids_fraction"] == solids and row["nozzle_mm"] == nozzle]
            series.sort(key=lambda row: row["feed_mm_s"])
            color = [ACCENT, ACCENT2, SAND, GREY][i]
            left.plot([row["feed_mm_s"] for row in series], [row["meal_print_min"] for row in series],
                      color=color, linestyle=style, linewidth=1.4, marker="o", markersize=3,
                      label=f"{nozzle} mm nozzle, {int(solids * 100)}% solids")
    left.set_yscale("log")
    _style(left, "One meal's print time against feed rate", "feed while extruding (mm/s)", "minutes for one 833 kcal meal")
    left.legend(fontsize=6.5, frameon=False, ncol=2)

    # pressure at the nozzle at the baseline feed, for the two paste thicknesses
    baseline_rows = [row for row in rows if row["feed_mm_s"] == 30.0]
    nozzles_present = sorted({row["nozzle_mm"] for row in baseline_rows})
    thin = [next(row["pressure_kpa"] for row in baseline_rows if row["nozzle_mm"] == n and row["solids_fraction"] == 0.25)
            for n in nozzles_present]
    thick = [next(row["pressure_kpa"] for row in baseline_rows if row["nozzle_mm"] == n and row["solids_fraction"] == 0.40)
             for n in nozzles_present]
    positions = range(len(nozzles_present))
    right.bar([p - 0.19 for p in positions], thin, width=0.36, color=ACCENT, label="25% solids")
    right.bar([p + 0.19 for p in positions], thick, width=0.36, color=ACCENT2, label="40% solids")
    for x, value in list(zip(positions, thin)):
        right.text(x - 0.19, value + 3, f"{value:.0f}", ha="center", fontsize=7.5, color=INK)
    for x, value in list(zip(positions, thick)):
        right.text(x + 0.19, value + 3, f"{value:.0f}", ha="center", fontsize=7.5, color=INK)
    right.axhline(printer.available_pressure_kpa, color=WARN, linewidth=1.0, linestyle=":")
    right.text(-0.45, printer.available_pressure_kpa + 9, f"extruder ceiling, {printer.available_pressure_kpa:.0f} kPa",
               fontsize=7.5, color=WARN)
    right.set_xticks(list(positions))
    right.set_xticklabels([f"{n} mm" for n in nozzles_present])
    right.set_ylim(0, max(max(thin), max(thick)) * 1.25)
    _style(right, "Pressure at the nozzle at 30 mm/s, by nozzle", "nozzle diameter", "pressure needed (kPa)")
    right.legend(fontsize=7.5, frameon=False, loc="upper right")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "design-space.png"), facecolor="white")
    plt.close(fig)


def figure_crew(report):
    crew_sizes = list(range(2, 15, 2))
    process = Process()
    baseline, best = [], []
    for crew in crew_sizes:
        from spacefood.material import Paste
        from spacefood.schedule import daily_plan

        base = daily_plan(crew, DEFAULT_RECIPE_OBJ, Paste(solids_fraction=0.25), Printer(process=process))
        tuned = daily_plan(
            crew,
            DEFAULT_RECIPE_OBJ,
            Paste(solids_fraction=0.40),
            Printer(process=Process(nozzle_mm=2.0, feed_mm_s=80.0, travel_mm_s=160.0)),
        )
        baseline.append(base["printers_needed"])
        best.append(tuned["printers_needed"])

    fig, (left, right) = plt.subplots(1, 2, figsize=(9.4, 3.8), dpi=160)
    width = 0.8
    left.bar([c - 0.2 for c in crew_sizes], baseline, width=0.4, color=ACCENT, label="1.2 mm nozzle, 30 mm/s, 25% solids")
    left.bar([c + 0.2 for c in crew_sizes], best, width=0.4, color=ACCENT2, label="2.0 mm nozzle, 80 mm/s, 40% solids")
    left.set_xticks(crew_sizes)
    _style(left, "Printers needed for a crew", "crew size", "printers")
    left.legend(fontsize=7, frameon=False)

    daily = report["logistics"]["daily"]
    labels = ["paste to print", "water in it", "launched instead"]
    values = [daily["paste_kg_day"], daily["water_kg_day"], daily["launch_mass_kg_day"]]
    right.bar(labels, values, color=[SAND, ACCENT2, ACCENT], width=0.55)
    for x, value in enumerate(values):
        right.text(x, value + 0.4, f"{value:.1f} kg", ha="center", fontsize=8, color=INK)
    right.set_ylim(0, max(values) * 1.25)
    _style(right, f"One day for {int(daily['crew'])} crew, {int(daily['meals_per_day'])} meals each", None, "kg")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "crew.png"), facecolor="white")
    plt.close(fig)


def figure_nutrition(report):
    per_100 = report["nutrition"]["per_100g_dry"]
    portion = report["nutrition"]["portion"]
    meal = report["nutrition"]["meal"]

    fig, (left, right) = plt.subplots(1, 2, figsize=(9.2, 3.6), dpi=160, gridspec_kw={"width_ratios": [1.2, 1]})

    names = list(DEFAULT_RECIPE_OBJ.parts)
    fractions = [DEFAULT_RECIPE_OBJ.parts[n] * 100 for n in names]
    colours = [SAND, ACCENT, ACCENT2, GREY, "#7f8f7a", "#c9b8a4"]
    left.barh(names[::-1], fractions[::-1], color=colours[: len(names)][::-1], height=0.6)
    for i, value in enumerate(fractions[::-1]):
        left.text(value + 1, i, f"{value:.0f}%", va="center", fontsize=8, color=INK)
    left.set_xlim(0, max(fractions) * 1.25)
    _style(left, "The dry mix, by mass", "share of the powder (%)", None)

    labels = ["one portion\nas drawn", "a meal that\nhits 833 kcal"]
    energies = [portion["kcal"], meal["kcal_target"]]
    right.bar(labels, energies, color=[ACCENT2, ACCENT], width=0.5)
    for x, value in enumerate(energies):
        right.text(x, value + 18, f"{value:.0f} kcal", ha="center", fontsize=8.5, color=INK)
    right.set_ylim(0, max(energies) * 1.2)
    _style(right, f"{per_100['protein']:.0f} g protein and {per_100['fibre']:.0f} g fibre per 100 g dry", None, "kcal")

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "nutrition.png"), facecolor="white")
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(ROOT, "data", "report.json"), encoding="utf-8") as fh:
        report = json.load(fh)
    figure_toolpath(report)
    figure_design_space(report)
    figure_crew(report)
    figure_nutrition(report)
    print("figures written to docs/images")


if __name__ == "__main__":
    main()
