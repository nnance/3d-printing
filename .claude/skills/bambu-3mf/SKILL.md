---
name: bambu-3mf
description: >-
  Generate printable Bambu Studio .3mf projects (and STL meshes) from code, no
  CAD GUI. Covers flat/prismatic parts (signs, labels, plaques, brackets,
  spacers, washers, gaskets, panels, stencils, keychains, cookie cutters, wall
  hooks, cable clips) AND tapered/chamfered/hollow parts via lofting + boolean
  ops — including spec-accurate Gridfinity bins and baseplates. Handles
  two-color / multi-color AMS prints and "single object with multiple parts"
  packaging. Use when the user wants to CREATE or MODIFY a 3D-printable
  model/part programmatically, add text/logos/cutouts to a part, make a
  Gridfinity bin, or fix a model that won't open right in Bambu Studio. Provides
  a Python library (bambu3mf.py). Triggers: "make an STL/3mf", "create a 3D
  print of...", "gridfinity bin", "two-color sign", "labeled organizer",
  "door hanger", "add text to a part", "multi-part 3mf".
---

# Building Bambu Studio .3mf projects from code

Produce real, printable `.3mf` projects (and/or STLs) without a CAD GUI. Two
geometry paths, both ending in a **Bambu-native single-object/multi-part**
`.3mf` written by `bambu3mf.py`:

- **Prismatic** (most parts): build 2D shapes with **shapely**, `extrude` to
  watertight meshes with **trimesh**. Great for signs, plates, brackets, etc.
- **Tapered / hollow** (chamfers, draft, pockets): `rounded_rect_points` +
  `loft` for sloped walls, and `union` / `difference` (manifold booleans) to
  combine and hollow. This is how `gridfinity_bin` builds chamfered feet and a
  pocket.

The `.3mf` packaging accepts **any** trimesh meshes — even ones loaded from
existing STLs — so the multi-part packaging is useful well beyond what the
geometry helpers generate.

## Setup (once per machine)

The repo root has a `build/venv` used for this. If it's missing, create it:

```bash
python3 -m venv build/venv
build/venv/bin/pip install -r .claude/skills/bambu-3mf/requirements.txt
```

Run scripts with `build/venv/bin/python <script>.py` (no need to activate).

## Examples (copy one as a starting point)

- **`example_sign.py`** — prismatic two-color doorknob hanger (plate + text).
- **`example_gridfinity.py`** — labeled two-color Gridfinity bin (chamfered
  feet via loft, hollow pocket via boolean, stacking lip, raised text label).
- **`example_baseplate.py`** — Gridfinity baseplate (grid of foot sockets).

The essential prismatic pattern:

```python
import bambu3mf as b
from shapely.geometry import Point, box

plate = b.rounded_rect(80, 160, 8)                      # 2D shapes
plate = plate.difference(Point(40, 122).buffer(17.5))   # boolean cut a hole
text  = b.text_block(["TRASH", "BIN"], max_w=66, max_h=78, cx=40, cy=50)

base   = b.extrude(plate, 4.0)                           # 2D -> 3D meshes
raised = b.extrude(text, 0.8, zbase=4.0)                 # text sits ON the face

b.write_3mf("out.3mf",
            [(base, "Plate (black)", 1), (raised, "Text (white)", 2)],
            name="Trash Bin")                            # parts -> one object
print(b.verify_3mf("out.3mf"))                           # (#geoms, watertight?)
```

A Gridfinity bin / baseplate in two lines (bin can take a label as part 2):

```python
binmesh = b.gridfinity_bin(units_x=2, units_y=1, height_u=3)  # 84x42x21 mm
plate   = b.gridfinity_baseplate(units_x=3, units_y=2)        # 126x84 mm
# each returns one watertight mesh, centered in X/Y.
```

## Library reference (`bambu3mf.py`)

| Function | Use |
| --- | --- |
| `rounded_rect(w,h,r,x0,y0)` | shapely rounded rectangle for 2D booleans/extrude |
| `text_block(lines, max_w, max_h, cx, cy)` | multi-line auto-fit, centered text outline |
| `extrude(geom, height, zbase)` | shapely 2D → watertight mesh (stack via `zbase`) |
| `rounded_rect_points(w,h,r,...,n)` | fixed-count ring for lofting |
| `loft(rings)` | bridge stacked rings → tapered/chamfered watertight mesh |
| `union(meshes)` / `difference(a, *cut)` | manifold booleans (combine / hollow) |
| `gridfinity_bin(ux, uy, hu, wall, floor, lip)` | spec bin: feet + walls + pocket + stacking lip |
| `gridfinity_baseplate(ux, uy, floor, clearance)` | plate with a foot socket per cell |
| `write_3mf(path, parts, name, bed)` | single object, N parts, one extruder each |
| `verify_3mf(path)` | reload → `(#geometries, all_watertight)` |
| `preview_png(path, layers, xlim, ylim)` | fast top-view sanity render |

## How a Bambu .3mf is structured (the part that bites you)

A `.3mf` is a ZIP. Minimum contents this skill writes:

| Path | Purpose |
| --- | --- |
| `[Content_Types].xml` | declares `rels` + `model` types (and `png`/`gcode` if present) |
| `_rels/.rels` | points the package at `/3D/3dmodel.model` |
| `3D/3dmodel.model` | the geometry: resources (objects) + a `<build>` |
| `Metadata/model_settings.config` | Bambu: object/part names + per-part extruder |

`.config` files are found by **path**, not by a content-type entry.

### Single object with multiple parts (NOT multiple objects)

This is the #1 gotcha. If you emit one top-level `<build><item>` per mesh,
Bambu Studio shows **"the file contains multiple objects positioned at
multiple heights"** and treats them as separate objects. Instead:

- each mesh is a leaf `<object>` with a `<mesh>`,
- a **wrapper** `<object>` lists them via `<components><component objectid=.../></components>`,
- the `<build>` has **one** `<item>` pointing at the wrapper.

`write_3mf()` does exactly this. Result: one object, several parts.

### Color = filament/extruder, not geometry

STL/3MF meshes carry no color. A two-color print is **two parts on two
extruders**. `model_settings.config` maps each `<part id>` (matching the
component `objectid`) to an `extruder` (1, 2, 3…). `write_3mf(parts=[(mesh,
name, extruder), …])` sets this. extruder N → the user's AMS filament slot N;
they confirm the slot mapping on import.

For a two-color *layered* effect (e.g. raised text), extrude the second part so
it sits on top of the first (`zbase=thickness`), as a separate part. Without
AMS this still prints as a single-extruder color change at that layer height.

### What is intentionally NOT included

No `project_settings.config` (print/filament profile) and no plate thumbnails.
Those are large and printer-specific; Bambu applies the user's current profile
on open. Don't hand-author them unless asked — it's fragile. (Reverse-engineer
structure from a real Bambu file by `unzip -l` + reading `3D/3dmodel.model` and
`Metadata/model_settings.config`, as was done for this skill.)

## Geometry tips learned

- **Text:** `text_block()` uses matplotlib `TextPath` (DejaVu fonts ship with
  matplotlib — no system font needed) and **even-odd fill**
  (`symmetric_difference` of the rings) so holes in A/B/O/R render correctly.
  It auto-scales to fit a width/height box and centers — text easily overflows
  if you scale by letter height alone (a 5-letter word at 26 mm cap height is
  ~126 mm wide).
- **Watertight check:** always `verify_3mf()` (or `mesh.is_watertight`). Non-
  manifold meshes slice badly. Everything `extrude`/`loft`/manifold-boolean
  produces is closed; still verify after composing.
- **Prefer 2D booleans, escalate to 3D when needed.** Holes/slots/fillets are
  simplest done in 2D with shapely *before* extruding (`rounded_rect()` rounds
  corners via `buffer(-r).buffer(r)`). For true Z-direction tapers/chamfers use
  `loft` of `rounded_rect_points` rings; to hollow or merge solids use `union`/
  `difference` (manifold engine — fast and reliably watertight).
- **Preview first:** `preview_png()` renders a flat top-view in ~1s. Always
  show it to the user before committing geometry — it catches overflow, slot
  placement, and proportions cheaply. (For 3D shapes, a quick matplotlib
  `Poly3DCollection` render of `mesh.vertices[mesh.faces]` confirms feet/walls.)
- **Centering:** `write_3mf` centers the object on a `bed`-sized plate
  (default 256 mm for X1C/P2S) via the build-item transform.

## Gridfinity specifics

Follows the standard: 42 mm grid pitch, 0.5 mm clearance, 3.75 mm corner
radius, a 4.75 mm chamfered foot **per cell** (so multi-unit bins seat in a
baseplate), and 7 mm height units. Constants are exposed as `GF_GRID`,
`GF_CLEAR`, `GF_R`, `GF_BASE_H`, `GF_UNIT_H`, `GF_LIP_H`. The shared building
block is `_profile_loft(w, h, r, [(z, inset), ...])`, which lofts a
rounded-rect profile — feet, sockets, and the lip are all expressed as
`(z, inset-from-outer)` profiles.

- `gridfinity_bin(ux, uy, hu, wall, floor, lip=True)` — feet + walls + pocket.
  With `lip=True` the top rim becomes a baseplate-style socket (45° load ledge
  + chamfered opening) so a bin's feet nest on top when stacked.
- `gridfinity_baseplate(ux, uy, floor, clearance)` — a plate with one
  foot-shaped socket per cell, carved with `difference`.

**Tune for your printer / verify with a test print:** the stacking-lip
engagement and the baseplate `clearance` (default 0.25 mm total) are
tolerance-sensitive. Print one cell first and adjust `clearance` (and, if
stacking is loose/tight, the lip) before committing to a big plate.

## What this skill does NOT do

- No `project_settings.config` / print profile / plate thumbnails (large,
  printer-specific). Bambu applies the user's current profile on open. Don't
  hand-author these unless asked — it's fragile. Reverse-engineer structure
  from a real Bambu file via `unzip -l` + reading `3D/3dmodel.model` and
  `Metadata/model_settings.config` (how this skill was built).
- No revolves/sweeps along curves, organic/sculpted surfaces, threads, or true
  edge fillets. For those, reach for OpenSCAD or build123d/CadQuery and still
  package the result with `write_3mf()`.

## Workflow for a new project

1. Sketch parameters (mm): overall size, thickness, features, text.
2. Build each part: 2D shapely + `extrude` for prismatic; `loft`/`union`/
   `difference` for chamfers/hollows.
3. `preview_png()` (and a 3D render for non-flat parts) → **show the user**,
   iterate on the design.
4. `write_3mf()` with one `(mesh, name, extruder)` tuple per part.
5. `verify_3mf()` → confirm geometry count + watertight.
6. Save the generator script alongside the output so it's reproducible
   (one folder per project, matching this repo's layout).
