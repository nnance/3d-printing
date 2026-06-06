# 3D Printing

A collection of 3D-printable models and print projects. Each top-level directory is a self-contained project containing the source `.3mf` project files and the exported `.stl` meshes ready to slice and print.

## Projects

### 🔋 CyberBrick Organizer

[`cyberbrick-organizer/`](cyberbrick-organizer/)

A Gridfinity-compatible organizer for storing CyberBrick LiPo batteries, designed to fit the Bambu Lab X1C build plate workflow.

| File | Description |
| --- | --- |
| `CyberBrick_Organizer_for_X1C_LiPo.3mf` | Bambu Studio project for the full organizer |
| `CyberBrick-LiPo-Gridfinity-Fixed.3mf` | Gridfinity-corrected project file |
| `CyberBrick-LiPo-Gridfinity-Fixed.stl` | Exported mesh of the Gridfinity organizer |
| `custom-1x1-Bin_3U.stl` | Custom 1×1, 3-unit-tall Gridfinity bin |

### ⚔️ Darth Maul Light Saber

[`darth-maul-light-saber/`](darth-maul-light-saber/)

A multi-part, double-bladed Darth Maul lightsaber. The handle splits into upper and lower halves (each printed in multiple segments) joined by a center junction, with separate parts for the blades and buttons.

| File | Description |
| --- | --- |
| `DMaulLS+AMS+P2S.3mf` | Bambu Studio project (AMS / P2S color setup) |
| `handle up p1–p3.stl` | Upper handle segments |
| `handle down p1–p4.stl` | Lower handle segments |
| `junction.stl` / `junction reinforcement.stl` | Center junction and its reinforcement insert |
| `Blade Full.stl_1–4.stl` | Blade sections |
| `Red Buton.stl` / `Silver Buton.stl` | Activation buttons |

### 🗑️ TRASH BIN Door Hanger

[`trash-door-hanger/`](trash-door-hanger/)

A two-color doorknob hanger — black plate with raised white "TRASH / BIN" text, closed top, side-opening doorknob slot. Generated from code with the [`bambu-3mf`](.claude/skills/bambu-3mf/) skill.

| File | Description |
| --- | --- |
| `TRASH-Door-Hanger.3mf` | Bambu Studio project — one object, two parts (plate + text) on separate filaments |
| `trash-hanger-base.stl` / `trash-hanger-text.stl` | Plate and raised-text meshes |
| `README.md` | Specs and print notes |

## Printing

The `.3mf` files are Bambu Studio / OrcaSlicer projects with print settings, plate layout, and (where applicable) AMS color assignments already configured — open these for a turnkey print. The `.stl` files are the raw meshes if you'd rather slice them yourself in another tool.

These projects target Bambu Lab printers (X1C, P2S) but the STL meshes will print on any FDM machine with a sufficiently large build volume.

## Generating models from code — the `bambu-3mf` skill

Some projects here (like the TRASH BIN hanger) are generated programmatically rather than drawn in a CAD GUI. That's done with a bundled [Claude Code](https://claude.com/claude-code) skill at [`.claude/skills/bambu-3mf/`](.claude/skills/bambu-3mf/).

### What it does

Builds printable Bambu Studio `.3mf` projects (and `.stl` meshes) from a short Python script:

- **Flat / prismatic parts** — signs, labels, plaques, brackets, spacers, washers, panels, stencils, keychains, hooks. Build a 2D shape with [shapely](https://shapely.readthedocs.io/) and extrude it.
- **Tapered / hollow parts** — via lofting + boolean ops, including spec-accurate **Gridfinity bins** (with optional stacking lip) and **baseplates**.
- **Multi-color / multi-part** — packages the result as a single Bambu object made of multiple parts, each assigned to its own filament/AMS slot (e.g. black plate + white text). This avoids Bambu's "multiple objects positioned at multiple heights" import error.

It does **not** embed a print/filament profile — Bambu applies your current profile on open and you confirm the AMS slot mapping.

### How to use it

**From Claude Code (easiest):** just describe what you want and the skill triggers automatically — e.g. *"make a two-color sign that says GARAGE"*, *"create a 1×3 Gridfinity bin with a SCREWS label"*, *"add my initials to this bracket"*. Claude writes/edits a generator script, renders a preview for you to approve, and produces the `.3mf`.

**Manually:** set up the venv once, then run (or copy) one of the example scripts.

```bash
# one-time setup
python3 -m venv build/venv
build/venv/bin/pip install -r .claude/skills/bambu-3mf/requirements.txt

# generate an example (writes a .3mf + preview png next to the script)
build/venv/bin/python .claude/skills/bambu-3mf/example_sign.py
```

The library API and the worked examples live in the skill folder:

| File | Purpose |
| --- | --- |
| [`SKILL.md`](.claude/skills/bambu-3mf/SKILL.md) | What it does, how to use it, and the Bambu `.3mf` format notes |
| [`bambu3mf.py`](.claude/skills/bambu-3mf/bambu3mf.py) | The library (geometry helpers + `.3mf` writer) |
| `example_sign.py` | Two-color sign / door hanger |
| `example_gridfinity.py` | Labeled two-color Gridfinity bin (with stacking lip) |
| `example_baseplate.py` | Gridfinity baseplate (grid of foot sockets) |

## License

Personal print files. Please respect the original designers' licenses for any models sourced from MakerWorld, Printables, or Thingiverse.
