"""General renders of the assembly: exploded view, side section, internal layout, stowed and deployed.

Photo-matched renders live in tools/compare.py. Run:  python tools/render.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pyvista as pv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def mesh_of(solid, tol=0.1):
    verts, tris = solid.tessellate(tol, 0.3)
    v = np.array([(p.X, p.Y, p.Z) for p in verts], dtype=float)
    f = np.hstack([np.full((len(tris), 1), 3), np.array(tris)]).astype(np.int64)
    return pv.PolyData(v, f.ravel())


def render(named_meshes, path, cam_pos, look_at, up=(0, 1, 0), size=(1800, 1400), fov=22.0, hide=(), offsets=None,
           clip_x=None, parallel=None, background="white", opacity=None):
    """named_meshes: [(name, PolyData, colour)]. offsets: {name-prefix: (dx,dy,dz)}. clip_x: keep x <= clip_x (section)."""
    pl = pv.Plotter(off_screen=True, window_size=list(size))
    pl.set_background(background)
    for name, mesh, color in named_meshes:
        if name.startswith(tuple(hide)) if hide else False:
            continue
        m = mesh
        for pre, d in (offsets or {}).items():
            if name.startswith(pre):
                m = mesh.translate(d, inplace=False)
                break
        if clip_x is not None:
            m = m.clip(normal=(1, 0, 0), origin=(clip_x, 0, 0), invert=True)
            if m.n_points == 0:
                continue
        op = 1.0
        for pre, o in (opacity or {}).items():
            if name.startswith(pre):
                op = o
        pl.add_mesh(m, color=color, smooth_shading=True, split_sharp_edges=True, feature_angle=35, specular=0.1,
                    ambient=0.35, diffuse=0.75, opacity=op)
    pl.camera.position, pl.camera.focal_point, pl.camera.up = cam_pos, look_at, up
    if parallel:
        pl.enable_parallel_projection()
        pl.camera.parallel_scale = parallel
    else:
        pl.camera.view_angle = fov
    pl.camera.clipping_range = (10.0, 30000.0)
    pl.screenshot(str(path))
    pl.close()


if __name__ == "__main__":
    from build123d import Pos, Rot
    from cad import params
    from cad.parts import build_items

    P, _ = params.load()
    L, items = build_items(P)
    nm = [(it.name, mesh_of(it.solid, 0.05), it.color) for it in items]
    out = ROOT / "renders"
    out.mkdir(exist_ok=True)
    c = (0, -125, -20)
    oem = ("seat_", "yellow_strip", "hinge_")
    render(nm, out / "stowed_three_quarter.png", (900, 150, 1500), c)
    # internal layout, same view as SOW p.9: front on, housings and glass removed
    render(nm, out / "internal_layout_front.png", (0, -125, 2000), c, parallel=290, size=(1500, 1800),
           hide=("upper_housing", "lower_panel", "cover_glass", "m5_housing_screw", "sensor_window", "seat_cushion", "yellow", "hinge"),
           opacity={"seat_cover": 0.35})
    # side section on the centreline, viewed from the +X side (compare SOW p.10)
    render(nm, out / "section_side_centreline.png", (2000, -125, -40), (0, -125, -40), up=(0, 1, 0), parallel=300, size=(1300, 1800), clip_x=0.0)
    # section through a housing screw column
    render(nm, out / "section_side_screw_column.png", (2000, -125, -40), (0, -125, -40), up=(0, 1, 0), parallel=300, size=(1300, 1800),
           clip_x=P.fasteners.mid_x)
    off = {"cover_glass": (0, 0, 150), "sensor_window": (0, 0, 150), "m5_housing_screw": (0, 0, 190), "upper_housing": (0, 0, 110),
           "lower_panel": (0, 0, 110), "lcd_module": (0, 0, 70), "lcd_bracket": (0, 0, 45), "m4_lcd": (0, 0, 20),
           "adb": (0, 0, 60), "led_driver": (0, 0, 60), "sensor_dimmer": (0, 0, 85), "led_strip": (0, 0, 70), "compute": (0, 0, 55), "dcdc": (0, 0, 55),
           "usb_4g": (0, 0, 55), "terminal": (0, 0, 55), "standoff": (0, 0, 10), "seat_": (0, 0, -60), "yellow": (0, 0, -60), "hinge": (0, 0, -60)}
    render(nm, out / "exploded.png", (1150, 420, 1150), (0, -125, 30), offsets=off, size=(2000, 1700), fov=26)
    # deployed (seat folded down): everything except the cab-side bracket rotates about the hinge
    hy, hz = P.seat.hinge_y, P.seat.hinge_z
    T = Pos(0, hy, hz) * Rot(P.seat.deploy_angle, 0, 0) * Pos(0, -hy, -hz)
    nd = [(it.name, mesh_of(it.solid if it.name == "hinge_bracket" else T * it.solid, 0.1), it.color) for it in items]
    render(nd, out / "deployed_from_below.png", (900, -1000, 900), (0, hy - 20, hz + 250), fov=26)
    print("ok")
