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

## License

Personal print files. Please respect the original designers' licenses for any models sourced from MakerWorld, Printables, or Thingiverse.
