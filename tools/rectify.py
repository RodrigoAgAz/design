"""Photo metrology: turn a near-frontal photo into true-scale measurements.

Method
  1. Find the four corners of the lit display active area (auto, or --corners by hand).
  2. Homography from the image to the active-area plane in millimetres (datasheet active size).
  3. Recover the camera (focal length, rotation, position) from that homography.
  4. Measure features in the rectified image, then correct each for parallax using its
     height above/below the active-area plane (the seat shell is ~24 mm behind the glass,
     which is a 2-3 % scale error at arm's length if ignored).

Plane frame: origin at the centre of the active area, x right, y up, z toward the camera, mm.

    python tools/rectify.py photo.jpg --out reports/metrology/photo_18 [--corners "x,y x,y x,y x,y"]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

ACTIVE_W, ACTIVE_H = 293.76, 165.24   # overridden from params when run through the pipeline


def _line_fit_corners(contour, quad):
    """Refine a 4-corner approximation by fitting a line to the contour points along each side."""
    pts = contour.reshape(-1, 2).astype(np.float64)
    lines = []
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        ab = b - a
        n = np.array([-ab[1], ab[0]]) / (np.linalg.norm(ab) + 1e-9)
        t = (pts - a) @ ab / (ab @ ab)
        d = np.abs((pts - a) @ n)
        sel = pts[(t > 0.12) & (t < 0.88) & (d < 0.02 * np.linalg.norm(ab) + 3)]
        if len(sel) < 8:
            return quad
        vx, vy, x0, y0 = cv2.fitLine(sel.astype(np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append(np.cross([x0, y0, 1.0], [x0 + vx, y0 + vy, 1.0]))
    out = []
    for i in range(4):
        p = np.cross(lines[i - 1], lines[i])
        out.append(p[:2] / p[2])
    return np.array(out)


def refine_quad_subpixel(gray, quad, half=8.0, n=48):
    """Move each side to the half-level intensity crossing, sampled along the side's normal.

    Thresholding a blurred image pulls the corners inward by a pixel or two (about 0.5 % of
    scale at typical resolution); bloom on a real 900-nit screen pushes them outward. The
    half-level edge is the least biased estimate available from a single exposure.
    """
    from scipy.ndimage import map_coordinates

    g = gray.astype(np.float64)
    quad = np.asarray(quad, float)
    centre = quad.mean(axis=0)
    s = np.arange(-half, half + 0.125, 0.25)
    lines = []
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        ab = b - a
        nrm = np.array([-ab[1], ab[0]]) / np.linalg.norm(ab)
        if ((a + b) / 2 - centre) @ nrm < 0:
            nrm = -nrm
        pts = []
        for t in np.linspace(0.08, 0.92, n):
            p = a + t * ab
            prof = map_coordinates(g, [p[1] + s * nrm[1], p[0] + s * nrm[0]], order=1, mode="nearest")
            inner, outer = prof[:8].mean(), prof[-8:].mean()
            if abs(inner - outer) < 20:
                continue
            d = prof - (inner + outer) / 2
            k = np.flatnonzero((d[:-1] > 0) != (d[1:] > 0))
            if len(k) == 0:
                continue
            k = k[np.argmin(np.abs(s[k]))]
            pts.append(p + (s[k] + 0.25 * d[k] / (d[k] - d[k + 1])) * nrm)
        if len(pts) < 8:
            return quad
        vx, vy, x0, y0 = cv2.fitLine(np.array(pts, np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append(np.cross([x0, y0, 1.0], [x0 + vx, y0 + vy, 1.0]))
    out = []
    for i in range(4):
        p = np.cross(lines[i - 1], lines[i])
        out.append(p[:2] / p[2])
    return np.array(out)


def order_corners(q):
    """Return TL, TR, BR, BL in image coordinates."""
    q = np.asarray(q, float)
    c = q.mean(axis=0)
    ang = np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0])
    q = q[np.argsort(ang)]                   # clockwise in image coords starting near -pi (left/top)
    i = np.argmin(q[:, 0] + q[:, 1])
    return np.roll(q, -i, axis=0)


def find_screen_quad(bgr, min_frac=0.01):
    """Largest bright quadrilateral whose rectified aspect is plausible for a 16:9 screen."""
    sharp = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(sharp, (5, 5), 0)
    best, best_score = None, 0.0
    for thr in (250, 235, 215, 190, 160):
        _, bw = cv2.threshold(gray, thr, 255, cv2.THRESH_BINARY)
        bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        contours, _ = cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        for c in contours:
            area = cv2.contourArea(c)
            if area < min_frac * gray.size or area > 0.6 * gray.size:
                continue
            approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
            if len(approx) != 4 or not cv2.isContourConvex(approx):
                continue
            quad = order_corners(approx.reshape(4, 2))
            w = (np.linalg.norm(quad[1] - quad[0]) + np.linalg.norm(quad[2] - quad[3])) / 2
            h = (np.linalg.norm(quad[3] - quad[0]) + np.linalg.norm(quad[2] - quad[1])) / 2
            aspect = w / max(h, 1e-6)
            if not 1.2 < aspect < 2.6:
                continue
            fill = area / max(cv2.contourArea(quad.astype(np.float32)), 1e-6)
            score = area * min(fill, 1 / fill)
            if score > best_score:
                best, best_score = order_corners(_line_fit_corners(c, quad)), score
        if best is not None:
            break
    if best is None:
        raise RuntimeError("no screen quadrilateral found; pass --corners")
    return order_corners(refine_quad_subpixel(sharp, best))


def plane_corners(w=ACTIVE_W, h=ACTIVE_H):
    return np.array([[-w / 2, h / 2], [w / 2, h / 2], [w / 2, -h / 2], [-w / 2, -h / 2]])


def homography(corners_px, w=ACTIVE_W, h=ACTIVE_H):
    """H maps plane mm (x, y, 1) -> image px."""
    H, _ = cv2.findHomography(plane_corners(w, h), np.asarray(corners_px, float))
    return H


def camera_from_homography(H, size, f_px=None):
    """Return dict(f, R, t, C, f_source, f_conditioning). size = (width, height) in px.

    Focal length comes from the orthonormality of the plane axes unless the view is too
    frontal to condition it, in which case f_px (EXIF or assumed) is required.
    """
    w, h = size
    T = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1.0]])
    Hc = T @ H
    h1, h2 = Hc[:, 0], Hc[:, 1]
    est = []
    den_a = h1[2] * h2[2]
    den_b = h1[2] ** 2 - h2[2] ** 2
    scale = (np.linalg.norm(h1[:2]) * np.linalg.norm(h2[:2])) ** 0.5
    if abs(den_a) > 1e-12:
        est.append((-(h1[0] * h2[0] + h1[1] * h2[1]) / den_a, abs(den_a)))
    if abs(den_b) > 1e-12:
        est.append(((h2[0] ** 2 + h2[1] ** 2 - h1[0] ** 2 - h1[1] ** 2) / den_b, abs(den_b)))
    est = [(f2, wgt) for f2, wgt in est if f2 > 0]
    tilt = float(np.hypot(h1[2], h2[2]) * max(w, h) / max(scale, 1e-9))   # 0 for a fronto-parallel view
    source = "homography"
    if f_px is None:
        if not est or tilt < 0.02:
            raise RuntimeError(f"view too frontal to recover focal length (tilt index {tilt:.4f}); supply f_px")
        f_px = float(np.sqrt(sum(f2 * wgt for f2, wgt in est) / sum(wgt for _, wgt in est)))
    else:
        source = "supplied"
    Kinv = np.diag([1 / f_px, 1 / f_px, 1.0])
    A = Kinv @ Hc
    lam = 2.0 / (np.linalg.norm(A[:, 0]) + np.linalg.norm(A[:, 1]))
    if A[2, 2] * lam < 0:
        lam = -lam
    r1, r2, t = A[:, 0] * lam, A[:, 1] * lam, A[:, 2] * lam
    U, _, Vt = np.linalg.svd(np.column_stack([r1, r2, np.cross(r1, r2)]))
    R = U @ Vt
    if np.linalg.det(R) < 0:
        R = -R
    C = -R.T @ t
    return {"f": f_px, "R": R, "t": t, "C": C, "f_source": source, "tilt_index": tilt}


def px_to_plane(pts_px, H):
    p = cv2.perspectiveTransform(np.asarray(pts_px, np.float64).reshape(-1, 1, 2), np.linalg.inv(H))
    return p.reshape(-1, 2)


def width_at(mask, S, y_mm, z, C, oblique_mm=100.0):
    """Width of the masked run through x = 0 at y_mm, for an edge at height z, parallax-corrected.

    When the camera is well off to one side, the silhouette on the near side includes the
    part's side wall, so only the far-side half-width is trusted and doubled (this assumes the
    part is symmetric about the display centreline). Returns (raw, corrected, method).
    """
    e = row_extent(mask, S, y_mm)
    if e is None:
        return None
    left, right = parallax_correct([[e[0], y_mm], [e[1], y_mm]], z, C)[:, 0]
    if abs(C[0]) > oblique_mm:
        return e[1] - e[0], 2 * (abs(left) if C[0] > 0 else abs(right)), "far-side half x2"
    return e[1] - e[0], right - left, "full"


def parallax_correct(pts_plane, z, C):
    """A feature seen at pts_plane on the reference plane really sits at height z (mm, + toward camera)."""
    p = np.asarray(pts_plane, float)
    return C[:2] + (1.0 - z / C[2]) * (p - C[:2])


def rectify(bgr, H, extent=(-260, 260, -420, 140), px_per_mm=4.0):
    """Fronto-parallel image of the plane. extent = (xmin, xmax, ymin, ymax) in mm.

    Returns (image, S, valid): S maps plane mm to rectified px; valid is False where the
    rectified image falls outside the source photo (those pixels are black filler, not data).
    """
    x0, x1, y0, y1 = extent
    S = np.array([[px_per_mm, 0, -x0 * px_per_mm], [0, -px_per_mm, y1 * px_per_mm], [0, 0, 1.0]])  # mm -> rect px
    M = S @ np.linalg.inv(H)
    size = (int(round((x1 - x0) * px_per_mm)), int(round((y1 - y0) * px_per_mm)))
    valid = cv2.warpPerspective(np.full(bgr.shape[:2], 255, np.uint8), M, size, flags=cv2.INTER_NEAREST) > 0
    return cv2.warpPerspective(bgr, M, size, flags=cv2.INTER_LINEAR), S, valid


def rect_px_to_mm(pts, S):
    p = np.asarray(pts, float).reshape(-1, 2)
    return np.column_stack([(p[:, 0] - S[0, 2]) / S[0, 0], (p[:, 1] - S[1, 2]) / S[1, 1]])


def row_extent(mask, S, y_mm):
    """Left and right x (mm) of the True run that contains x = 0 on the row at y_mm."""
    r = int(round(S[1, 1] * y_mm + S[1, 2]))
    row = mask[r]
    c0 = int(round(S[0, 2]))
    if not row[c0]:
        return None
    left = c0 - np.argmax(~row[c0::-1]) + 1 if (~row[c0::-1]).any() else 0
    right = c0 + np.argmax(~row[c0:]) - 1 if (~row[c0:]).any() else len(row) - 1
    return (left - 0.5 - S[0, 2]) / S[0, 0], (right + 0.5 - S[0, 2]) / S[0, 0]


def col_run(mask, S, x_mm, y_seed):
    """Bottom and top y (mm) of the contiguous True run through (x_mm, y_seed).

    Use this rather than col_extent when other dark objects (hinge, cable, shadows) share the column.
    """
    c = int(round(S[0, 0] * x_mm + S[0, 2]))
    r0 = int(round(S[1, 1] * y_seed + S[1, 2]))
    col = mask[:, c]
    if not col[r0]:
        return None
    up = r0 - np.argmax(~col[r0::-1]) + 1 if (~col[r0::-1]).any() else 0
    down = r0 + np.argmax(~col[r0:]) - 1 if (~col[r0:]).any() else len(col) - 1
    return (down + 0.5 - S[1, 2]) / S[1, 1], (up - 0.5 - S[1, 2]) / S[1, 1]


def col_extent(mask, S, x_mm):
    """Bottom and top y (mm) of the True run on the column at x_mm, scanning the whole column."""
    c = int(round(S[0, 0] * x_mm + S[0, 2]))
    rows = np.flatnonzero(mask[:, c])
    if len(rows) == 0:
        return None
    return (rows.max() + 0.5 - S[1, 2]) / S[1, 1], (rows.min() - 0.5 - S[1, 2]) / S[1, 1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo")
    ap.add_argument("--out", required=True)
    ap.add_argument("--corners", help='"x,y x,y x,y x,y" TL TR BR BL in pixels, overrides auto-detect')
    ap.add_argument("--f-px", type=float, help="focal length in pixels (EXIF) for near-frontal shots")
    ap.add_argument("--px-per-mm", type=float, default=4.0)
    a = ap.parse_args()
    img = cv2.imread(a.photo)
    if img is None:
        raise SystemExit(f"cannot read {a.photo}")
    corners = (order_corners([[float(v) for v in p.split(",")] for p in a.corners.split()])
               if a.corners else find_screen_quad(img))
    H = homography(corners)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rec, S, _ = rectify(img, H, px_per_mm=a.px_per_mm)
    cv2.imwrite(str(out) + "_rectified.png", rec)
    info = {"photo": a.photo, "corners_px": corners.tolist(), "corner_source": "manual" if a.corners else "auto",
            "H_plane_to_px": H.tolist(), "rect_S": S.tolist()}
    try:
        cam = camera_from_homography(H, (img.shape[1], img.shape[0]), a.f_px)
        info["camera"] = {"f_px": cam["f"], "f_source": cam["f_source"], "tilt_index": cam["tilt_index"],
                          "R": cam["R"].tolist(), "C_mm": cam["C"].tolist()}
    except RuntimeError as e:
        info["camera"] = {"error": str(e)}
    Path(str(out) + ".json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info["camera"], indent=2))


if __name__ == "__main__":
    main()
