#!/usr/bin/env python3
"""Example: a two-color doorknob-hanger sign built with bambu3mf.

Demonstrates the whole pattern in ~25 lines: build 2D shapes -> extrude to
parts -> write a single-object/multi-part .3mf -> verify -> preview.

Run with the venv:  ../../../build/venv/bin/python example_sign.py
(adjust the path to wherever you created the venv; see SKILL.md)
"""
import os

from shapely.geometry import Point, box

import bambu3mf as b

HERE = os.path.dirname(os.path.abspath(__file__))

# --- parameters (mm) -------------------------------------------------------
W, H, T, R = 80.0, 160.0, 2.0, 8.0      # plate w/h/thickness/corner radius
                                         # (text is raised on top, so a thin
                                         #  backing is enough — saves filament)
HOLE_D, THROAT_W = 35.0, 16.0           # doorknob hole + side-slot width
HOLE_CY = H - 38.0                       # hole center height (top stays solid)
LINES = ["TRASH", "BIN"]
RAISE = 0.8                              # how far the text stands proud

# --- 2D shapes -------------------------------------------------------------
plate = b.rounded_rect(W, H, R)
hole = Point(W / 2, HOLE_CY).buffer(HOLE_D / 2, resolution=64)
throat = box(W / 2, HOLE_CY - THROAT_W / 2, W + 1, HOLE_CY + THROAT_W / 2)  # opens RIGHT
plate = plate.difference(hole).difference(throat)
text = b.text_block(LINES, max_w=W - 14, max_h=78, cx=W / 2, cy=50)

# --- extrude to parts (text sits proud, so it's a distinct color part) -----
base = b.extrude(plate, T)
raised = b.extrude(text, RAISE, zbase=T)

# --- write + verify + preview ----------------------------------------------
out = os.path.join(HERE, "example-sign.3mf")
b.write_3mf(out, [(base, "Plate (black)", 1), (raised, "Text (white)", 2)],
            name=" ".join(LINES).title())
print("verify (geometries, watertight):", b.verify_3mf(out))
b.preview_png(os.path.join(HERE, "example-sign.png"),
              layers=[(plate, "#1a1a1a"), (text, "#ffffff")],
              xlim=(-5, W + 5), ylim=(-5, H + 5))
print("wrote", out)
