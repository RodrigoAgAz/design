"""Offscreen renders of the assembly with an explicit pinhole camera.

The same camera model (position, look-at, up, focal length in pixels) is what tools/rectify.py
recovers from a photo, so a render can be made from a photo's viewpoint.
"""
from __future__ import annotations

import math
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


def render(items, path, cam_pos, look_at, up=(0, 1, 0), f_px=None, size=(1600, 1200), fov_deg=30.0,
           hide=(), offsets=None, lit_quad=None, background="white"):
    """offsets: {name: (dx,dy,dz)} for exploded views. lit_quad: 4x3 corners drawn unlit white (screen content)."""
    w, h = size
    pl = pv.Plotter(off_screen=True, window_size=[w, h])
    pl.set_background(background)
    for it in items:
        if it.name in hide:
            continue
        m = mesh_of(it.solid)
        if offsets and it.name in offsets:
            m.translate(offsets[it.name], inplace=True)
        pl.add_mesh(m, color=it.color, smooth_shading=False, specular=0.15, ambient=0.25)
    if lit_quad is not None:
        q = pv.PolyData(np.asarray(lit_quad, float), np.array([4, 0, 1, 2, 3]))
        pl.add_mesh(q, color="white", lighting=False)
    if f_px is not None:
        fov_deg = math.degrees(2 * math.atan(h / (2 * f_px)))
    pl.camera.position, pl.camera.focal_point, pl.camera.up = cam_pos, look_at, up
    pl.camera.view_angle = fov_deg
    pl.camera.clipping_range = (1.0, 20000.0)
    img = pl.screenshot(str(path) if path else None, return_img=True)
    pl.close()
    return img


if __name__ == "__main__":
    from cad import params
    from cad.parts import build_items

    P, _ = params.load()
    L, items = build_items(P)
    out = ROOT / "renders"
    out.mkdir(exist_ok=True)
    c = (0, L.y_top / 2, 0)
    render(items, out / "iter0_front.png", (0, L.y_top / 2, 1500), c)
    render(items, out / "iter0_three_quarter.png", (900, 700, 1100), c)
    hide = ("seat_shell", "seat_cushion", "yellow_strip", "hinge_bracket")
    render(items, out / "iter0_rear_internal.png", (-500, 500, -1300), c, hide=hide)
    off = {"cover_glass": (0, 0, 120), "upper_housing": (0, 0, 60), "lower_panel": (0, 0, 60), "lcd_module": (0, 0, 30)}
    for it in items:
        if it.name.startswith("m5_housing"):
            off[it.name] = (0, 0, 150)
        if it.name in ("lcd_bracket_L", "lcd_bracket_R") or it.name.startswith("m4_"):
            off[it.name] = (0, 0, 5)
        if it.name.endswith("board") or it.name.startswith(("dcdc", "usb", "terminal", "light")):
            off[it.name] = (0, 0, 40)
    render(items, out / "iter0_exploded.png", (1100, 800, 1000), c, offsets=off, hide=hide)
    print("ok")
