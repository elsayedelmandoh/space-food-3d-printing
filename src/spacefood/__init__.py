"""Design and simulation tooling for 3D-printed food on long missions.

The tool answers four questions for a proposed printed meal, all of them from
geometry and arithmetic rather than from a printer:

* how much paste a shape needs and how long one nozzle takes to lay it down
  (:mod:`spacefood.geometry`, :mod:`spacefood.toolpath`),
* what pressure that paste needs at the nozzle to flow (:mod:`spacefood.material`),
* what the portion delivers nutritionally, and what a full meal costs to print
  (:mod:`spacefood.nutrition`),
* what a crew needs per day in printers, powder and water (:mod:`spacefood.schedule`).

Nothing here controls a printer and nothing here was printed. See ``docs/model.md``
for the assumptions each number rests on.
"""

__version__ = "1.0.0"
