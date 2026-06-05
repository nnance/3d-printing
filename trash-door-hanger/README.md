# TRASH BIN Door Hanger

A two-color doorknob hanger: a black plate with raised white **TRASH / BIN**
lettering on two lines. The top is closed and the doorknob hole opens through
the right edge, so it slides sideways onto a knob or lever handle.

![preview](preview.png)

## Specs

| | |
| --- | --- |
| Plate | 80 × 160 × 2 mm, 8 mm rounded corners |
| Text | raised 0.8 mm above the face (z 2.0–2.8 mm) |
| Doorknob hole | 35 mm diameter, 16 mm side slot |
| Colors | Plate → extruder/filament 1 (black), Text → extruder/filament 2 (white) |

## Files

| File | Description |
| --- | --- |
| `TRASH-Door-Hanger.3mf` | Bambu Studio project — one object with two parts, colors pre-assigned |
| `trash-hanger-base.stl` | Plate mesh (black) |
| `trash-hanger-text.stl` | Raised text mesh (white) |
| `preview.png` | Top-view render |

## Printing

Open `TRASH-Door-Hanger.3mf` in Bambu Studio. It loads as a single object with
two parts; assign your black filament to part 1 (Plate) and white to part 2
(Text), then slice. No supports needed — it's a flat plate printed face-up.
Without an AMS you can instead do a single-extruder color change at the 2.0 mm
layer (everything below = black, the raised text = white).

## Regenerating / customizing

This model was generated with the repo's **bambu-3mf** skill
(`.claude/skills/bambu-3mf/`). Its `example_sign.py` reproduces this hanger and
is the place to change the text, size, slot side, or thickness.
