"""Two-view reconstruction from the two independent studio exposures.

A = frontal exposure (photos 05/07/10/13/15/18), B = three-quarter exposure (01/04/06/08/09/17).
Frame: origin at the centre of the display window, x right, y up, z toward the viewer, mm.
Scale: window = 13.3in active area, 293.76 x 165.24 mm.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares

import features as F
import rectify as rz

AW, AH = 293.76, 165.24
SIZE = (2048, 1366)
OUT = Path(__file__).resolve().parent.parent / "work" / "met"
NAMES = ["top_L", "top_C", "top_R", "mid_L", "mid_R", "low1_L", "low1_R", "low2_L", "low2_R", "sensor"]
SEED = {"A": [(763, 310), (1019, 310), (1277, 310), (802, 835), (1232, 835), (799, 953), (1237, 953), (799, 1088), (1236, 1088), (1017, 725)],
        "B": [(767, 360), (941, 333), (1141, 305), (771, 813), (1080, 827), (767, 920), (1083, 947), (772, 1038), (1088, 1083), (919, 719)]}


class View:
    def __init__(self, tag, names):
        self.tag = tag
        self.img = F.darkest(names)
        self.gray = cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY)
        self.quad = F.quad_from_mask(F.composite_quad_mask(names))
        self.H = rz.homography(self.quad, AW, AH)
        self.pts, self.dia = {}, {}
        for n, (x, y) in zip(NAMES, SEED[tag]):
            r = F.refine_disc(self.gray, x, y, r=14, darker=(n != "sensor"))
            if r:
                self.pts[n], self.dia[n] = np.array(r[:2]), r[2]

    def set_f(self, f):
        c = rz.camera_from_homography(self.H, SIZE, f_px=f)
        self.f, self.R, self.t, self.C = f, c["R"], c["t"], c["C"]
        self.K = np.array([[f, 0, SIZE[0] / 2], [0, f, SIZE[1] / 2], [0, 0, 1.0]])
        return self

    def ray(self, px):
        d = self.R.T @ np.linalg.inv(self.K) @ np.array([px[0], px[1], 1.0])
        return self.C, d / np.linalg.norm(d)

    def project(self, X):
        p = self.K @ (self.R @ np.asarray(X, float).reshape(-1, 3).T + self.t[:, None])
        return (p[:2] / p[2]).T

    def to_surface(self, px, plane_point, plane_normal):
        """Intersect the pixel ray with an arbitrary plane."""
        C, d = self.ray(px)
        s = ((plane_point - C) @ plane_normal) / (d @ plane_normal)
        return C + s * d


def triangulate(v1, p1, v2, p2):
    (C1, d1), (C2, d2) = v1.ray(p1), v2.ray(p2)
    A = np.array([[d1 @ d1, -d1 @ d2], [d1 @ d2, -d2 @ d2]])
    b = np.array([(C2 - C1) @ d1, (C2 - C1) @ d2])
    s, u = np.linalg.solve(A, b)
    X = (C1 + s * d1 + C2 + u * d2) / 2
    return X, np.linalg.norm(C1 + s * d1 - C2 - u * d2)


def solve(A, B, names):
    def resid(fs):
        A.set_f(fs[0]); B.set_f(fs[1])
        r = []
        for n in names:
            X, _ = triangulate(A, A.pts[n], B, B.pts[n])
            r += list((A.project(X)[0] - A.pts[n])) + list((B.project(X)[0] - B.pts[n]))
        for v in (A, B):                                   # window corners must reproject too
            P3 = np.c_[rz.plane_corners(AW, AH), np.zeros(4)]
            r += list((v.project(P3) - v.quad).ravel())
        return np.array(r)
    best = least_squares(resid, [2400.0, 2050.0], bounds=([1200, 1200], [9000, 9000]), x_scale=500)
    return best, resid


if __name__ == "__main__":
    A, B = View("A", F.FRONT), View("B", F.THREEQ)
    common = [n for n in NAMES if n in A.pts and n in B.pts]
    best, resid = solve(A, B, common)
    fa, fb = best.x
    print("f_A %.0f  f_B %.0f  rms reproj %.2f px" % (fa, fb, np.sqrt((best.fun ** 2).mean())))
    for f in (1800, 2050, 2400, 2800, 3400, 4500):
        print("   f_A=%d fixed: rms %.2f" % (f, np.sqrt((resid([f, fb]) ** 2).mean())))
    A.set_f(fa); B.set_f(fb)
    print("C_A", np.round(A.C, 0), "C_B", np.round(B.C, 0))
    pts = {}
    for n in common:
        X, gap = triangulate(A, A.pts[n], B, B.pts[n])
        pts[n] = X
        print(f"{n:7s} X {X[0]:8.1f} {X[1]:8.1f} {X[2]:7.1f}  ray gap {gap:4.1f} mm  head dia A {A.dia[n] * AW / 562.2:4.1f} mm")
    json.dump({"f_A": fa, "f_B": fb, "C_A": A.C.tolist(), "C_B": B.C.tolist(), "R_A": A.R.tolist(), "R_B": B.R.tolist(),
               "quad_A": A.quad.tolist(), "quad_B": B.quad.tolist(),
               "points": {k: v.tolist() for k, v in pts.items()},
               "px_A": {k: v.tolist() for k, v in A.pts.items()}, "px_B": {k: v.tolist() for k, v in B.pts.items()}},
              open(OUT / "two_view.json", "w"), indent=1)
