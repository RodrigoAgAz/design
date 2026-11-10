"""Render the model from each reference photo's recovered camera and compare.

Outputs  renders/<photo>.png, compare/<photo>_side.jpg, _overlay.jpg, _edges.jpg
and      reports/outline_error.json  (mean / p95 distance between model and photo housing outline).

Cameras: studio exposures A and B from the display-window homography with f = 2063 px (solved on B,
assumed equal on A). photo_14 from its window homography with an assumed f (near-frontal, long lens).
The photo's own screen content is warped onto the rendered window so the eye compares geometry,
not artwork; nothing else from the photo enters the render.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
import pyvista as pv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import features as F  # noqa: E402
import rectify as rz  # noqa: E402
from render import mesh_of  # noqa: E402
from cad import params  # noqa: E402
from cad.parts import build_items  # noqa: E402

F_STUDIO = 2063.0
F_P14 = 3000.0
HOUSING = ("upper_housing", "lower_panel", "cover_glass", "m5_housing_screw")


def camera(quad, size, f, AW, AH, z_plane):
    H = rz.homography(quad, AW, AH)
    c = rz.camera_from_homography(H, size, f_px=f)
    C = c["C"] + np.array([0, 0, z_plane])
    return {"C": C, "R": c["R"], "f": f, "size": size, "H": H}


def project(cam, X):
    X = np.asarray(X, float).reshape(-1, 3)
    w, h = cam["size"]
    K = np.array([[cam["f"], 0, w / 2], [0, cam["f"], h / 2], [0, 0, 1.0]])
    p = K @ (cam["R"] @ (X - cam["C"]).T)
    return (p[:2] / p[2]).T


def shoot(meshes, cam, background, mask_names=None):
    w, h = cam["size"]
    pl = pv.Plotter(off_screen=True, window_size=[w, h], lighting="none" if mask_names is not None else "light kit")
    pl.set_background(background)
    for name, mesh, color in meshes:
        if mask_names is not None:
            col = "white" if name.startswith(mask_names) else "black"
            pl.add_mesh(mesh, color=col, lighting=False)
        else:
            pl.add_mesh(mesh, color=color, smooth_shading=True, split_sharp_edges=True, feature_angle=35,
                        specular=0.08, ambient=0.35, diffuse=0.75)
    fwd, up = cam["R"].T @ [0, 0, 1.0], -(cam["R"].T @ [0, 1.0, 0])
    pl.camera.position = tuple(cam["C"])
    pl.camera.focal_point = tuple(cam["C"] + 1000 * fwd)
    pl.camera.up = tuple(up)
    pl.camera.view_angle = math.degrees(2 * math.atan(h / (2 * cam["f"])))
    pl.camera.clipping_range = (50.0, 30000.0)
    img = pl.screenshot(None, return_img=True)
    pl.close()
    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)


def outline_error(mask, photo_gray, mm_per_px, search=14, dump=None):
    """Distance from each model outline point to the strongest photo edge along the outline normal."""
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))   # bridge the split so both housings are one outline
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea).reshape(-1, 2).astype(float)
    g = cv2.GaussianBlur(photo_gray, (5, 5), 0).astype(float)
    n = len(c)
    d = []
    pts = []
    for i in range(0, n, 6):
        t = c[(i + 5) % n] - c[i - 5]
        nt = np.linalg.norm(t)
        if nt < 1e-6:
            continue
        nrm = np.array([-t[1], t[0]]) / nt
        s = np.arange(-search, search + 1)
        xs = np.clip(c[i, 0] + s * nrm[0], 0, g.shape[1] - 1).astype(int)
        ys = np.clip(c[i, 1] + s * nrm[1], 0, g.shape[0] - 1).astype(int)
        prof = g[ys, xs]
        grad = np.abs(np.gradient(prof))
        if grad.max() < 6:            # no edge here in the photo (e.g. housing against dark cushion)
            continue
        d.append(abs(s[int(np.argmax(grad))]))
        pts.append([c[i, 0], c[i, 1], s[int(np.argmax(grad))] * mm_per_px, nrm[0], nrm[1]])
    if dump is not None:
        np.save(dump, np.array(pts))
    d = np.array(d) * mm_per_px
    return {"mean_mm": round(float(d.mean()), 2), "median_mm": round(float(np.median(d)), 2), "p95_mm": round(float(np.percentile(d, 95)), 2),
            "points_used": int(len(d)), "points_total": int(n // 6)}, c


def edges(img):
    return cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0), 30, 90)


def run(tag=None):
    P, _ = params.load()
    L, items = build_items(P)
    meshes = [(it.name, mesh_of(it.solid, 0.05), it.color) for it in items]
    studio_cable = L.variants["cable_studio"]
    meshes_studio = [m for m in meshes if m[0] != "cable_and_connector"] + [(studio_cable.name, mesh_of(studio_cable.solid, 0.05), studio_cable.color)]
    AW, AH = L.AW, L.AH
    z_plane = -P.housing.bezel_depth
    qa = F.quad_from_mask(F.composite_quad_mask(F.FRONT))
    qb = F.quad_from_mask(F.composite_quad_mask(F.THREEQ))
    p14 = json.load(open(ROOT / "reference_derived" / "p14_cam.json")) if (ROOT / "reference_derived" / "p14_cam.json").exists() else None
    q14 = np.array(p14["quad"]) if p14 else None
    jobs = [(n, qa, F_STUDIO, (0.93, 0.93, 0.93)) for n in F.FRONT] + [(n, qb, F_STUDIO, (0.93, 0.93, 0.93)) for n in F.THREEQ]
    if q14 is not None:
        jobs.append(("photo_14", q14, F_P14, (0.45, 0.46, 0.47)))
    (ROOT / "renders").mkdir(exist_ok=True)
    (ROOT / "compare").mkdir(exist_ok=True)
    win = np.array([[-AW / 2, AH / 2, z_plane], [AW / 2, AH / 2, z_plane], [AW / 2, -AH / 2, z_plane], [-AW / 2, -AH / 2, z_plane]])
    cache, results = {}, {}
    for name, quad, f, bg in jobs:
        photo = F.load(name)
        size = (photo.shape[1], photo.shape[0])
        key = (quad.tobytes(), f)
        cam = camera(quad, size, f, AW, AH, z_plane)
        if name == "photo_14":      # pose from PnP on the triangulated screws; focal length is weakly determined
            cam = {"C": np.array(p14["C"]) + np.array([0, 0, z_plane]), "R": np.array(p14["R"]), "f": float(p14["f"]), "size": size}
        if key not in cache:
            ms = meshes if name == "photo_14" else meshes_studio      # the studio unit has no side connector
            cache[key] = (shoot(ms, cam, bg), shoot(ms, cam, "black", mask_names=HOUSING), cam)
        base, mask, _ = cache[key]
        ren = base.copy()
        # warp the photo's screen content onto the rendered window
        dst = project(cam, win).astype(np.float32)
        M = cv2.getPerspectiveTransform(quad.astype(np.float32), dst)
        content = cv2.warpPerspective(photo, M, size)
        wm = np.zeros(photo.shape[:2], np.uint8)
        cv2.fillConvexPoly(wm, np.round(dst).astype(np.int32), 255)
        ren[wm > 0] = content[wm > 0]
        cv2.imwrite(str(ROOT / "renders" / f"{name}.png"), ren)
        cv2.imwrite(str(ROOT / "compare" / f"{name}_side.jpg"), np.hstack([photo, ren]), [cv2.IMWRITE_JPEG_QUALITY, 88])
        cv2.imwrite(str(ROOT / "compare" / f"{name}_overlay.jpg"), cv2.addWeighted(photo, 0.5, ren, 0.5, 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
        ed = np.zeros_like(photo)
        ed[:, :, 2] = edges(photo)          # photo edges red
        ed[:, :, 1] = edges(ren)            # render edges green; coincident edges read yellow
        cv2.imwrite(str(ROOT / "compare" / f"{name}_edges.jpg"), ed, [cv2.IMWRITE_JPEG_QUALITY, 90])
        mpp = AW / ((np.linalg.norm(quad[1] - quad[0]) + np.linalg.norm(quad[2] - quad[3])) / 2)
        m = (cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY) > 127).astype(np.uint8)
        results[name], _ = outline_error(m, cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY), mpp, dump=ROOT / "work" / "met" / f"resid_{name}.npy")
        results[name]["mm_per_px"] = round(mpp, 4)
    uniq = {"A_studio_frontal": results["photo_18"], "B_studio_three_quarter": results["photo_08"]}
    if "photo_14" in results:
        uniq["P14_in_cab"] = results["photo_14"]
    out = {"independent_views": uniq, "per_photo": results}
    if tag:
        log = ROOT / "reports" / "iteration_log.json"
        hist = json.loads(log.read_text()) if log.exists() else []
        hist.append({"iteration": tag, **{k: v["mean_mm"] for k, v in uniq.items()}})
        log.write_text(json.dumps(hist, indent=1))
    (ROOT / "reports" / "outline_error.json").write_text(json.dumps(out, indent=1))
    for k, v in uniq.items():
        print(k, v)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else None)
