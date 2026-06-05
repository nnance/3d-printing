#!/usr/bin/env python3
"""Example: a Gridfinity baseplate built with bambu3mf.

A grid of chamfered foot-shaped sockets in a thin plate — bins drop into the
cells. Single color, so one part. Tune `clearance` to your printer.

Run with the venv:  ../../../build/venv/bin/python example_baseplate.py
"""
import os

import bambu3mf as b

HERE = os.path.dirname(os.path.abspath(__file__))

UNITS_X, UNITS_Y = 3, 2          # 3x2 cells -> 126 x 84 mm

plate = b.gridfinity_baseplate(UNITS_X, UNITS_Y, clearance=0.25)

out = os.path.join(HERE, "example-baseplate.3mf")
b.write_3mf(out, [(plate, "Baseplate", 1)],
            name=f"Gridfinity {UNITS_X}x{UNITS_Y} baseplate")
print("verify (geometries, watertight):", b.verify_3mf(out))

# top-view preview: plate outline + each socket opening
gw, gh = UNITS_X * b.GF_GRID, UNITS_Y * b.GF_GRID
cell = b.GF_GRID - b.GF_CLEAR
layers = [(b.rounded_rect(gw, gh, b.GF_R, -gw / 2, -gh / 2), "#6f7f8f")]
for i in range(UNITS_X):
    for j in range(UNITS_Y):
        cx, cy = (i + 0.5) * b.GF_GRID - gw / 2, (j + 0.5) * b.GF_GRID - gh / 2
        layers.append((b.rounded_rect(cell, cell, b.GF_R,
                                      cx - cell / 2, cy - cell / 2), "#34424f"))
b.preview_png(os.path.join(HERE, "example-baseplate.png"), layers=layers,
              xlim=(-gw / 2 - 4, gw / 2 + 4), ylim=(-gh / 2 - 4, gh / 2 + 4),
              bg="#222222")
print("wrote", out)
