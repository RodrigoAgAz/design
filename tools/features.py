"""Feature extraction shared by the metrology scripts (window quad, screw heads, outlines)."""
from __future__ import annotations

import glob
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PH = ROOT / "reference" / "photos"
FRONT = ["photo_05", "photo_07", "photo_10", "photo_13", "photo_15", "photo_18"]   # one exposure, six composites
THREEQ = ["photo_01", "photo_04", "photo_06", "photo_08", "photo_09", "photo_17"]  # one exposure, six composites


def load(name):
    return cv2.imread(str(PH / f"{name}.jpg"))


def stack(names):
    return np.stack([load(n) for n in names]).astype(np.int16)


def composite_quad_mask(names, thr=10):
    """Pixels that differ between composites of the same exposure = the retoucher's screen quad."""
    s = stack(names)
    return (s.max(axis=0) - s.min(axis=0)).max(axis=2) > thr


def darkest(names):
    """Per-pixel darkest version across composites: the screen region with the least content."""
    s = stack(names)
    idx = s.sum(axis=3).argmin(axis=0)
    return np.take_along_axis(s, idx[None, :, :, None], axis=0)[0].astype(np.uint8)


def quad_from_mask(mask):
    """Four corners (TL, TR, BR, BL) of a filled quadrilateral mask, by line fits to its boundary."""
    m = cv2.morphologyEx(mask.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    hull = cv2.convexHull(c)
    approx = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True).reshape(-1, 2).astype(float)
    assert len(approx) == 4, len(approx)
    import rectify as rz
    quad = rz.order_corners(approx)
    return rz.order_corners(rz._line_fit_corners(hull if len(hull) > 200 else c, quad))


def refine_disc(gray, x, y, r=16, darker=True):
    """Centre and diameter of the dark (or bright) blob nearest (x, y). Returns (cx, cy, dia_px)."""
    x0, y0 = int(round(x)) - r, int(round(y)) - r
    roi = gray[y0:y0 + 2 * r + 1, x0:x0 + 2 * r + 1].astype(np.float32)
    big = cv2.resize(roi, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    ring = np.concatenate([big[:6].ravel(), big[-6:].ravel(), big[:, :6].ravel(), big[:, -6:].ravel()])
    base = np.median(ring)
    ext = big.min() if darker else big.max()
    level = (base + ext) / 2
    m = (big < level) if darker else (big > level)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
    if n < 2:
        return None
    c0 = np.array([big.shape[1] / 2, big.shape[0] / 2])
    near = [k for k in range(1, n) if np.linalg.norm(cen[k] - c0) < 2.0 * r]   # within r/2 of the seed (4x upsampled)
    if not near:
        return None
    i = max(near, key=lambda k: st[k, 4])
    cs, _ = cv2.findContours((lab == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    hull = cv2.convexHull(cs[0])
    (cx, cy), rad = cv2.minEnclosingCircle(hull)
    area_d = 2 * (cv2.contourArea(hull) / np.pi) ** 0.5
    return x0 + cx / 4 - 0.375, y0 + cy / 4 - 0.375, area_d / 4, 2 * rad / 4
