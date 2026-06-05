"""Reusable helpers for generating Bambu Studio .3mf projects from code.

A .3mf is a ZIP containing standard 3MF XML plus Bambu's own config files.
The two things that make a file "good" in Bambu Studio:

  1. ONE object made of multiple PARTS (not several separate objects).
     -> a wrapper <object> whose <components> reference the leaf meshes,
        and a single <build><item> pointing at the wrapper.
     -> several top-level <item>s instead triggers the
        "multiple objects positioned at multiple heights" prompt.

  2. Per-part color via Metadata/model_settings.config, where each <part>
     is bound to an `extruder` (1,2,3...). Color comes from the filament /
     AMS slot, NOT from the mesh — two colors == two parts on two extruders.

Pipeline: build 2D shapes with shapely -> extrude to watertight meshes with
trimesh -> hand them to write_3mf() as (mesh, name, extruder) parts.

Deps (install into a venv):
    pip install trimesh shapely numpy matplotlib mapbox_earcut
Verifying a written file additionally needs: networkx lxml
"""
import math
import zipfile
from functools import reduce

import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.affinity import scale as shp_scale, translate as shp_translate
from shapely.geometry import MultiPolygon, Polygon

# ---------------------------------------------------------------------------
# 2D geometry
# ---------------------------------------------------------------------------


def rounded_rect(w, h, r, x0=0.0, y0=0.0):
    """Axis-aligned rectangle with rounded corners (radius r)."""
    from shapely.geometry import box
    return box(x0, y0, x0 + w, y0 + h).buffer(-r, join_style=1).buffer(r, join_style=1)


def _line_polygon(line, font_family="DejaVu Sans", weight="bold"):
    """Filled outline of one line of text at nominal size 100.

    Uses even-odd fill (symmetric_difference) so holes in letters like
    A/R/B/O come out as actual holes. DejaVu fonts ship with matplotlib,
    so no system font is required.
    """
    fp = FontProperties(family=font_family, weight=weight)
    tp = TextPath((0, 0), line, size=100.0, prop=fp)
    rings = [Polygon(p) for p in tp.to_polygons() if len(p) >= 3]
    if not rings:
        raise ValueError(f"no glyph outlines for {line!r}")
    return reduce(lambda a, b: a.symmetric_difference(b), rings)


def text_block(lines, max_w, max_h, cx, cy, line_gap=0.30, **font):
    """Stack `lines` into one uniformly-scaled, centered shapely geometry.

    The block is scaled to fit within (max_w, max_h) — whichever limit is
    hit first — then centered on (cx, cy). `line_gap` is the gap between
    lines as a fraction of cap height. Pass a single-item list for one line.
    """
    measured, cap_h = [], 0.0
    for line in lines:
        g = _line_polygon(line, **font)
        minx, miny, maxx, maxy = g.bounds
        g = shp_translate(g, xoff=-minx, yoff=-miny)  # normalize to origin
        w, h = maxx - minx, maxy - miny
        measured.append((g, w, h))
        cap_h = max(cap_h, h)

    gap = line_gap * cap_h
    block_w = max(w for _, w, _ in measured)
    block_h = sum(h for _, _, h in measured) + gap * (len(measured) - 1)

    placed, y = [], block_h
    for g, w, h in measured:                       # first line ends up on top
        placed.append(shp_translate(g, xoff=(block_w - w) / 2, yoff=y - h))
        y -= h + gap
    block = reduce(lambda a, b: a.union(b), placed)

    s = min(max_w / block_w, max_h / block_h)
    block = shp_scale(block, xfact=s, yfact=s, origin=(0, 0))
    minx, miny, maxx, maxy = block.bounds
    return shp_translate(block, xoff=cx - (minx + maxx) / 2,
                         yoff=cy - (miny + maxy) / 2)


# ---------------------------------------------------------------------------
# 2D -> 3D
# ---------------------------------------------------------------------------


def extrude(geom, height, zbase=0.0):
    """Extrude a shapely Polygon/MultiPolygon to a watertight trimesh mesh."""
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    meshes = [trimesh.creation.extrude_polygon(p, height=height) for p in polys]
    mesh = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0]
    if zbase:
        mesh.apply_translation([0, 0, zbase])
    return mesh


def rounded_rect_points(w, h, r, x0=0.0, y0=0.0, n=8):
    """Ordered CCW point ring for a rounded rectangle, with a FIXED count.

    Every call with the same `n` returns 4*(n+1) points in the same order,
    so two such rings can be lofted together (see loft()). Use this instead
    of rounded_rect() when you need tapered/chamfered walls.
    """
    r = min(r, w / 2, h / 2)
    cl, cb = x0 + r, y0 + r                      # corner arc centers
    cr, ct = x0 + w - r, y0 + h - r
    pts = []
    for cx, cy, a0 in [(cr, cb, -90), (cr, ct, 0), (cl, ct, 90), (cl, cb, 180)]:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def loft(rings):
    """Build a watertight mesh by bridging stacked rings (tapers/chamfers).

    `rings`: list of (points, z) where every `points` is a same-length,
    same-order ring (e.g. from rounded_rect_points). Side walls connect
    consecutive rings; the first and last rings are capped. Rings should be
    convex for the simple fan caps to stay inside the outline.
    """
    n = len(rings[0][0])
    verts = [(x, y, z) for pts, z in rings for (x, y) in pts]
    faces, R = [], len(rings)
    for k in range(R - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces += [(a + i, b + i, b + j), (a + i, b + j, a + j)]
    V = np.array(verts)
    cb_i, ct_i = len(verts), len(verts) + 1
    verts.append(tuple(V[:n].mean(axis=0)))                 # bottom centroid
    verts.append(tuple(V[(R - 1) * n:R * n].mean(axis=0)))  # top centroid
    for i in range(n):
        j = (i + 1) % n
        faces.append((cb_i, j, i))                          # bottom cap
        faces.append((ct_i, (R - 1) * n + i, (R - 1) * n + j))  # top cap
    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces),
                        process=True)
    m.fix_normals()
    return m


def union(meshes):
    """Boolean union (manifold engine). Returns a watertight mesh."""
    return trimesh.boolean.union(list(meshes), engine="manifold")


def difference(mesh, *cutters):
    """Boolean subtract `cutters` from `mesh` (manifold engine)."""
    return trimesh.boolean.difference([mesh, *cutters], engine="manifold")


# ---------------------------------------------------------------------------
# Gridfinity
# ---------------------------------------------------------------------------

GF_GRID = 42.0      # grid pitch
GF_CLEAR = 0.5      # total gap so a unit drops into a baseplate cell
GF_R = 3.75         # outer corner radius
GF_BASE_H = 4.75    # height of the chamfered foot profile
GF_UNIT_H = 7.0     # vertical height unit ("U")
# foot cross-section, bottom->top: (z, how far the edge is inset from full width)
_GF_FOOT = [(0.0, 2.95), (0.8, 2.15), (2.6, 2.15), (GF_BASE_H, 0.0)]
GF_LIP_H = 4.4      # stacking-lip height (matches the foot it cradles)


def _profile_loft(w, h, r_out, profile, cx=0.0, cy=0.0):
    """Loft a rounded-rect profile: profile = [(z, inset_from_outer), ...].

    `inset` shrinks the rounded rect symmetrically (negative = grow). Used for
    Gridfinity feet, sockets and lips. Rings are taken in ascending z.
    """
    rings = []
    for z, inset in sorted(profile):
        ww, hh = w - 2 * inset, h - 2 * inset
        rings.append((rounded_rect_points(ww, hh, max(r_out - inset, 0.1),
                                          cx - ww / 2, cy - hh / 2), z))
    return loft(rings)


def _gf_foot(cx, cy):
    """One chamfered Gridfinity foot, centered at (cx, cy)."""
    cell = GF_GRID - GF_CLEAR
    return _profile_loft(cell, cell, GF_R, _GF_FOOT, cx, cy)


def gridfinity_bin(units_x, units_y, height_u, wall=1.2, floor=1.0,
                   lip=True):
    """A spec-compatible Gridfinity bin: chamfered feet + hollow pocket.

    Footprint is units_x x units_y grid cells (42 mm pitch); total height is
    height_u * 7 mm. One foot per cell so it seats in a baseplate. With
    `lip=True` the top rim gets a stacking lip (a socket that cradles the feet
    of a bin stacked on top). Returns one watertight mesh, centered in X/Y,
    bottom at z=0.

    The lip follows the standard profile but exact stacking fit depends on
    your printer/tolerances — confirm with a test print.
    """
    gw, gh = units_x * GF_GRID, units_y * GF_GRID
    total_h = height_u * GF_UNIT_H
    iw, ih = gw - GF_CLEAR, gh - GF_CLEAR        # outer footprint (X/Y)
    floor_z = GF_BASE_H + floor

    feet = [_gf_foot((i + 0.5) * GF_GRID, (j + 0.5) * GF_GRID)
            for i in range(units_x) for j in range(units_y)]
    body = extrude(rounded_rect(iw, ih, GF_R, GF_CLEAR / 2, GF_CLEAR / 2),
                   total_h - GF_BASE_H, zbase=GF_BASE_H)
    solid = union(feet + [body])

    if lip:
        # cavity widens into a baseplate-style socket at the top rim:
        # main wall -> 45 underside ramp up to the load ledge -> 45/vert/45
        # socket opening (widest at the very top).
        lw = wall - 0.2                          # thin lip wall at the opening
        prof = [(floor_z, wall),
                (total_h - GF_LIP_H - 2.4, wall),
                (total_h - GF_LIP_H, wall + 2.4),     # ledge (load-bearing)
                (total_h - GF_LIP_H + 1.9, lw + 0.7),
                (total_h - 0.7, lw + 0.7),
                (total_h + 1.0, lw)]
        pocket = _profile_loft(iw, ih, GF_R, prof,
                               GF_CLEAR / 2 + iw / 2, GF_CLEAR / 2 + ih / 2)
    else:
        pocket = extrude(rounded_rect(iw - 2 * wall, ih - 2 * wall,
                                      max(GF_R - wall, 0.5),
                                      GF_CLEAR / 2 + wall, GF_CLEAR / 2 + wall),
                         total_h, zbase=floor_z)

    binmesh = difference(solid, pocket)
    binmesh.apply_translation([-gw / 2, -gh / 2, 0])  # center in X/Y
    return binmesh


def gridfinity_baseplate(units_x, units_y, floor=1.2, clearance=0.25):
    """A Gridfinity baseplate: a grid of foot-shaped sockets in a thin plate.

    `clearance` (total, mm) is how much larger each socket is than a foot, so
    bins drop in — tune it to your printer. Returns one watertight mesh,
    centered in X/Y, bottom at z=0.
    """
    gw, gh = units_x * GF_GRID, units_y * GF_GRID
    Tp = GF_BASE_H + floor
    plate = extrude(rounded_rect(gw, gh, GF_R, 0, 0), Tp)

    play = clearance / 2
    socket_prof = [(z, off - play) for z, off in _GF_FOOT]
    socket_prof.append((GF_BASE_H + 1.0, -play))     # poke above the top face
    sockets = []
    for i in range(units_x):
        for j in range(units_y):
            s = _profile_loft(GF_GRID - GF_CLEAR, GF_GRID - GF_CLEAR, GF_R,
                              socket_prof, (i + 0.5) * GF_GRID,
                              (j + 0.5) * GF_GRID)
            s.apply_translation([0, 0, Tp - GF_BASE_H])
            sockets.append(s)

    plate = difference(plate, *sockets)
    plate.apply_translation([-gw / 2, -gh / 2, 0])
    return plate


# ---------------------------------------------------------------------------
# .3mf packaging  (single object, multiple parts)
# ---------------------------------------------------------------------------

_CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    '</Types>')
_RELS = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Target="/3D/3dmodel.model" Id="rel-1" '
    'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
_IDENTITY = "1 0 0 0 1 0 0 0 1 0 0 0"
_IDENTITY4 = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"


def _mesh_xml(mesh):
    v = "".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>'
                for x, y, z in mesh.vertices)
    t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>'
                for a, b, c in mesh.faces)
    return f'<mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh>'


def write_3mf(path, parts, name="Model", bed=256.0):
    """Write a Bambu .3mf: a single object composed of `parts`.

    `parts`: list of (mesh, part_name, extruder_int). Each mesh becomes a
    leaf object; one wrapper object references them all as components, so
    Bambu Studio loads ONE object with multiple parts, each on its own
    extruder/filament. The object is centered on a `bed`-sized square plate.

    Color/filament assignment lives in Metadata/model_settings.config. No
    print profile is embedded, so Bambu applies the user's current profile
    on open and they confirm the AMS slot mapping.
    """
    # bounds across all parts, to center the object on the bed
    mins = [min(m.bounds[0][i] for m, _, _ in parts) for i in range(2)]
    maxs = [max(m.bounds[1][i] for m, _, _ in parts) for i in range(2)]
    tx = bed / 2 - (mins[0] + maxs[0]) / 2
    ty = bed / 2 - (mins[1] + maxs[1]) / 2

    leaf_objs, components, cfg_parts = [], [], []
    for i, (mesh, pname, extruder) in enumerate(parts):
        pid = i + 1  # leaf object / part ids: 1, 2, ...
        leaf_objs.append(f'<object id="{pid}" type="model">{_mesh_xml(mesh)}</object>')
        components.append(f'<component objectid="{pid}" transform="{_IDENTITY}"/>')
        cfg_parts.append(
            f'<part id="{pid}" subtype="normal_part">'
            f'<metadata key="name" value="{pname}"/>'
            f'<metadata key="matrix" value="{_IDENTITY4}"/>'
            f'<metadata key="extruder" value="{extruder}"/></part>')

    wrap_id = len(parts) + 1
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{_CORE}" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
        '<metadata name="Application">bambu3mf.py</metadata>'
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

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CONTENT_TYPES)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", model_settings)


def verify_3mf(path):
    """Reload a written .3mf and return (#geometries, all_watertight).

    Needs `networkx` and `lxml` in addition to the base deps.
    """
    scene = trimesh.load(path)
    geoms = scene.geometry if hasattr(scene, "geometry") else {"m": scene}
    return len(geoms), all(g.is_watertight for g in geoms.values())


def preview_png(path, layers, xlim, ylim, bg="#555555"):
    """Render a flat top-view of stacked (shapely_geom, fill_color) layers.

    Cheap visual check before slicing — catches text overflow, slot
    placement, proportions. `layers` are drawn back-to-front.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    def patch(geom, fc):
        polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
        verts, codes = [], []
        for poly in polys:
            for ring in [poly.exterior, *poly.interiors]:
                pts = list(ring.coords)
                verts += pts
                codes += [Path.MOVETO] + [Path.LINETO] * (len(pts) - 1)
        return PathPatch(Path(verts, codes), facecolor=fc, edgecolor="none")

    fig, ax = plt.subplots(figsize=(3, 6))
    for geom, fc in layers:
        ax.add_patch(patch(geom, fc))
    ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(path, dpi=120, bbox_inches="tight", facecolor=bg)
    plt.close(fig)
