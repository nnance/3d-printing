#!/usr/bin/env python3
"""Example: a labeled, two-color Gridfinity bin built with bambu3mf.

Shows the non-prismatic path: chamfered feet via loft + a hollowed pocket via
boolean difference, then a raised text label as a second color part.

Run with the venv:  ../../../build/venv/bin/python example_gridfinity.py
"""
import os

import bambu3mf as b

HERE = os.path.dirname(os.path.abspath(__file__))

# --- parameters ------------------------------------------------------------
UNITS_X, UNITS_Y, HEIGHT_U = 2, 1, 3     # 2x1 cells, 3U tall (84 x 42 x 21 mm)
LABEL = "SCREWS"
WALL = 1.2

# --- bin body (feet + walls + pocket), centered at origin ------------------
binmesh = b.gridfinity_bin(UNITS_X, UNITS_Y, HEIGHT_U, wall=WALL)
hx = (UNITS_X * b.GF_GRID - b.GF_CLEAR) / 2     # footprint half-extents
hy = (UNITS_Y * b.GF_GRID - b.GF_CLEAR) / 2
top = HEIGHT_U * b.GF_UNIT_H

# --- label tab on the top front edge (same color, merged into the body) ----
TAB_W, TAB_D, TAB_T = 2 * hx - 12, 14.0, 2.4
tab = b.extrude(b.rounded_rect(TAB_W, TAB_D, 3.0, -TAB_W / 2, -hy), TAB_T,
                zbase=top - TAB_T)
body = b.union([binmesh, tab])

# --- raised label text (second color, sits on the tab) ---------------------
text2d = b.text_block([LABEL], max_w=TAB_W - 8, max_h=TAB_D - 6,
                      cx=0, cy=-hy + TAB_D / 2)
text = b.extrude(text2d, 0.6, zbase=top)

# --- write + verify + preview ----------------------------------------------
out = os.path.join(HERE, "example-bin.3mf")
b.write_3mf(out, [(body, "Bin (color 1)", 1), (text, "Label (color 2)", 2)],
            name=f"Gridfinity {UNITS_X}x{UNITS_Y} {LABEL}")
print("verify (geometries, watertight):", b.verify_3mf(out))

outer = b.rounded_rect(2 * hx, 2 * hy, b.GF_R, -hx, -hy)
pocket = b.rounded_rect(2 * hx - 2 * WALL, 2 * hy - 2 * WALL, b.GF_R - WALL,
                        -hx + WALL, -hy + WALL)
tab2d = b.rounded_rect(TAB_W, TAB_D, 3.0, -TAB_W / 2, -hy)
b.preview_png(os.path.join(HERE, "example-bin.png"),
              layers=[(outer, "#888888"), (pocket, "#555555"),
                      (tab2d, "#888888"), (text2d, "#ffffff")],
              xlim=(-hx - 4, hx + 4), ylim=(-hy - 4, hy + 4), bg="#222222")
print("wrote", out)
