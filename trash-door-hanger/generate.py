#!/usr/bin/env python3
"""Generate a two-color "TRASH" doorknob hanger.

Produces:
  - trash-hanger-base.stl   (the black plate with doorknob slot)
  - trash-hanger-text.stl   (the raised white "TRASH" lettering)
  - TRASH-Door-Hanger.3mf   (both objects + black/white base materials, opens in Bambu Studio)
  - preview.png             (top-view layout preview)

Run with the project venv:  ../build/venv/bin/python generate.py
"""
import os
import zipfile
from functools import reduce

import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import box, Point, MultiPolygon, Polygon
from shapely.affinity import scale as shp_scale, translate as shp_translate

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- Dimensions (mm) -------------------------------------------------------
W, H = 80.0, 160.0      # plate width / height
T = 2.0                 # plate thickness (text is raised on top, so a thin
                        # backing is fine — halved from 4 mm to save filament)
R = 8.0                 # corner radius
HOLE_D = 35.0           # doorknob hole diameter
THROAT_W = 16.0         # width of the slot connecting hole to the top edge
HOLE_CY = H - 38.0      # hole center height
TEXT_LINES = ["TRASH", "BIN"]   # one all-caps word per line
LINE_GAP = 0.30         # space between lines, as a fraction of cap height
TEXT_MAX_W = 66.0       # the text block is scaled to fit within this width...
TEXT_MAX_H = 78.0       # ...and this height (whichever limit is hit first)
RAISE = 0.8             # how far the text stands proud of the plate face
TEXT_CY = 50.0          # text-block center height (lower-middle of the plate)


def rounded_plate():
    """Rounded rectangle with a doorknob hole opening through the side edge.

    The top stays closed; the slot runs horizontally from the hole out through
    the right edge so the hanger slides sideways onto the knob.
    """
    plate = box(0, 0, W, H).buffer(-R, join_style=1).buffer(R, join_style=1)
    hole = Point(W / 2, HOLE_CY).buffer(HOLE_D / 2, resolution=64)
    throat = box(W / 2, HOLE_CY - THROAT_W / 2, W + 1, HOLE_CY + THROAT_W / 2)
    return plate.difference(hole).difference(throat)


def _line_polygon(line):
    """Even-odd union of the glyph outlines for one line of text."""
    fp = FontProperties(family="DejaVu Sans", weight="bold")
    tp = TextPath((0, 0), line, size=100.0, prop=fp)
    rings = [Polygon(p) for p in tp.to_polygons() if len(p) >= 3]
    # symmetric_difference implements even-odd fill -> letter holes come out right
    return reduce(lambda a, b: a.symmetric_difference(b), rings)


def text_polygon():
    """Stack TEXT_LINES into one centered, uniformly-scaled block."""
    lines = []
    cap_h = 0.0
    for line in TEXT_LINES:
        g = _line_polygon(line)
        minx, miny, maxx, maxy = g.bounds
        g = shp_translate(g, xoff=-minx, yoff=-miny)  # normalize to origin
        w, h = maxx - minx, maxy - miny
        lines.append((g, w, h))
        cap_h = max(cap_h, h)

    gap = LINE_GAP * cap_h
    max_w = max(w for _, w, _ in lines)
    total_h = sum(h for _, _, h in lines) + gap * (len(lines) - 1)

    placed, y = [], total_h
    for g, w, h in lines:                      # first line ends up on top
        placed.append(shp_translate(g, xoff=(max_w - w) / 2, yoff=y - h))
        y -= h + gap
    block = reduce(lambda a, b: a.union(b), placed)

    s = min(TEXT_MAX_W / max_w, TEXT_MAX_H / total_h)
    block = shp_scale(block, xfact=s, yfact=s, origin=(0, 0))
    minx, miny, maxx, maxy = block.bounds
    return shp_translate(block, xoff=W / 2 - (minx + maxx) / 2,
                         yoff=TEXT_CY - (miny + maxy) / 2)


def extrude(geom, height, zbase=0.0):
    polys = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    meshes = [trimesh.creation.extrude_polygon(p, height=height) for p in polys]
    mesh = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0]
    if zbase:
        mesh.apply_translation([0, 0, zbase])
    return mesh


BED = 256.0  # X1C / P2S build-plate size, used to center the object


def _mesh_xml(mesh):
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>'
                for x, y, z in mesh.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>'
                for a, b, c in mesh.faces)
    return f'<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>'


def write_3mf(path, parts, name="TRASH Door Hanger"):
    """Write a Bambu-style 3MF: one object made of several parts.

    `parts` is a list of (mesh, part_name, extruder). Each mesh becomes a
    leaf object; a single wrapper object references them as components, so
    Bambu Studio loads ONE object with multiple parts (each on its own
    filament/extruder) instead of several separate objects.
    """
    core = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"

    leaf_objs, components, cfg_parts = [], [], []
    for i, (mesh, pname, extruder) in enumerate(parts):
        pid = i + 1  # leaf object / part ids: 1, 2, ...
        leaf_objs.append(f'<object id="{pid}" type="model">{_mesh_xml(mesh)}</object>')
        components.append(f'<component objectid="{pid}" '
                          f'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
        cfg_parts.append(
            f'<part id="{pid}" subtype="normal_part">'
            f'<metadata key="name" value="{pname}"/>'
            f'<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>'
            f'<metadata key="extruder" value="{extruder}"/></part>')

    wrap_id = len(parts) + 1
    tx, ty = BED / 2 - W / 2, BED / 2 - H / 2  # center the plate on the bed

    model = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{core}" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
        '<metadata name="Application">Claude 3MF generator</metadata>'
        '<metadata name="BambuStudio:3mfVersion">1</metadata>'
        f'<resources>{"".join(leaf_objs)}'
        f'<object id="{wrap_id}" type="model"><components>{"".join(components)}'
        '</components></object></resources>'
        f'<build><item objectid="{wrap_id}" '
        f'transform="1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} 0" printable="1"/></build></model>')

    model_settings = (
        '<?xml version="1.0" encoding="UTF-8"?><config>'
        f'<object id="{wrap_id}"><metadata key="name" value="{name}"/>'
        '<metadata key="extruder" value="1"/>'
        f'{"".join(cfg_parts)}</object></config>')

    content_types = ('<?xml version="1.0" encoding="UTF-8"?>'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
                     '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel-1" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", model_settings)


def preview(plate_geom, text_geom, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    def to_patch(geom, fc):
        polys = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
        verts, codes = [], []
        for poly in polys:
            for ring in [poly.exterior, *poly.interiors]:
                pts = list(ring.coords)
                verts += pts
                codes += [Path.MOVETO] + [Path.LINETO] * (len(pts) - 1)
        return PathPatch(Path(verts, codes), facecolor=fc, edgecolor="none")

    fig, ax = plt.subplots(figsize=(3, 7))
    ax.add_patch(to_patch(plate_geom, "#1a1a1a"))
    ax.add_patch(to_patch(text_geom, "#ffffff"))
    ax.set_xlim(-5, W + 5); ax.set_ylim(-5, H + 5)
    ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(path, dpi=120, bbox_inches="tight", facecolor="#555555")
    plt.close(fig)


def main():
    plate_geom = rounded_plate()
    text_geom = text_polygon()

    base = extrude(plate_geom, T)
    text = extrude(text_geom, RAISE, zbase=T)

    base.export(os.path.join(HERE, "trash-hanger-base.stl"))
    text.export(os.path.join(HERE, "trash-hanger-text.stl"))
    write_3mf(os.path.join(HERE, "TRASH-Door-Hanger.3mf"),
              [(base, "Plate (black)", 1), (text, "TRASH text (white)", 2)])
    preview(plate_geom, text_geom, os.path.join(HERE, "preview.png"))

    print(f"plate: watertight={base.is_watertight}  verts={len(base.vertices)} faces={len(base.faces)}")
    print(f"text : watertight={text.is_watertight}  verts={len(text.vertices)} faces={len(text.faces)}")
    print(f"bbox plate {base.bounds.tolist()}")
    print(f"bbox text  {text.bounds.tolist()}")


if __name__ == "__main__":
    main()
