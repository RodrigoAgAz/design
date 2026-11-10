"""Synthetic end-to-end test of the photo-metrology method.

Renders the CAD model from known cameras with the screen lit, runs tools/rectify.py on the
renders exactly as it will be run on the reference photos, and compares what it recovers
(camera, housing width, lower-panel width, split height, seat-shell width) against the
model's true values. Writes reports/metrology_selftest.json.

This validates the method and gives its intrinsic error floor. It says nothing about the
real prototype.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import rectify as rz  # noqa: E402
from render import render  # noqa: E402
from cad import params  # noqa: E402
from cad.parts import build_items  # noqa: E402


def look_cam(target, dist, yaw_deg, pitch_deg):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    d = np.array([math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)])
    return tuple(np.asarray(target) + dist * d)


def run():
    P, _ = params.load()
    L, items = build_items(P)
    aw, ah, D = P.lcd.active_w, P.lcd.active_h, L.D
    zq = D + 0.05                                              # lit quad just proud of the glass
    quad = [(-aw / 2, L.y_act_top, zq), (aw / 2, L.y_act_top, zq),
            (aw / 2, L.y_act_top - ah, zq), (-aw / 2, L.y_act_top - ah, zq)]
    yc = L.y_act_c                                             # model Y of the plane origin
    truth = {"upper_width": P.housing.upper_width, "lower_width_at_mid": None, "shell_width": P.seat.shell_width,
             "split_y": (L.y_split_up + L.y_split_lo) / 2 - yc, "housing_top_y": L.y_top - yc, "housing_bottom_y": 0 - yc}
    y_low_mid = L.y_split_lo / 2
    hl = P.housing
    truth["lower_width_at_mid"] = hl.lower_bottom_width + (hl.lower_width - hl.lower_bottom_width) * y_low_mid / L.y_split_lo
    size, f_true = (2400, 1800), 2600.0
    target = (0.0, L.y_top / 2, 0.0)
    cases = [("frontal_0.9m", 900, 0, 0), ("yaw12_pitch6_1.0m", 1000, 12, 6), ("yaw-20_pitch10_0.8m", 800, -20, 10)]
    out_dir = ROOT / "reports" / "metrology_selftest"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for name, dist, yaw, pitch in cases:
        cam = look_cam(target, dist, yaw, pitch)
        rgb = render(items, None, cam, target, f_px=f_true, size=size, lit_quad=quad, background=(0.2, 0.6, 1.0))
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        cv2.imwrite(str(out_dir / f"{name}.png"), bgr)
        corners = rz.find_screen_quad(bgr)
        H = rz.homography(corners, aw, ah)
        res = {"case": name, "true_cam_mm": [round(v, 1) for v in (cam[0], cam[1] - yc, cam[2] - zq)], "true_f_px": f_true}
        try:
            c = rz.camera_from_homography(H, size)
        except RuntimeError as e:
            res["f_note"] = str(e)
            c = rz.camera_from_homography(H, size, f_px=f_true)
        res.update({"f_px": round(c["f"], 1), "f_source": c["f_source"], "tilt_index": round(c["tilt_index"], 4),
                    "cam_mm": [round(v, 1) for v in c["C"]]})
        rec, S, valid = rz.rectify(bgr, H, extent=(-260, 260, -420, 140), px_per_mm=4.0)
        cv2.imwrite(str(out_dir / f"{name}_rectified.png"), rec)
        g = cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY)
        dark = (g < 45) & valid                                # black housing, glass, screws
        notbg = ~((rec[:, :, 0] > 200) & (rec[:, :, 2] < 120)) & valid   # anything but the blue backdrop
        C = c["C"]
        z_edge = -hl.edge_fillet                               # housing silhouette is where the fillet ends
        z_shell = -D                                           # seat shell face
        y_row = -ah / 2 - 10.0                                 # just under the display, above the waist
        y_mid = y_low_mid - yc
        meas, raw, how = {}, {}, {}
        for key, mask, y_mm, z in (("upper_width", dark, y_row, z_edge), ("lower_width_at_mid", dark, y_mid, z_edge),
                                   ("shell_width", notbg, y_row, z_shell)):
            raw[key], meas[key], how[key] = rz.width_at(mask, S, y_mm, z, C)
        _, top = rz.col_run(dark, S, 100.0, ah / 2 + 5.0)       # seeded in the glass border above the screen
        bot, _ = rz.col_run(dark, S, 100.0, y_mid)              # seeded in the lower panel; ignores the hinge below
        raw["housing_top_y"], raw["housing_bottom_y"] = top, bot
        meas["housing_top_y"] = rz.parallax_correct([[0, top]], z_edge, C)[0, 1]
        meas["housing_bottom_y"] = rz.parallax_correct([[0, bot]], z_edge, C)[0, 1]
        # split line: strongest horizontal edge inside the dark body between the display and the bottom
        c0 = int(round(S[0, 2]))
        r_a = int(round(S[1, 1] * (y_row - 30) + S[1, 2]))
        r_b = int(round(S[1, 1] * (bot + 30) + S[1, 2]))
        prof = g[r_a:r_b, c0 - 160:c0 + 160].mean(axis=1).astype(np.float64)
        k = int(np.argmin(prof))                               # the gap reads darker than the faces
        lo, hi = max(k - 20, 0), min(k + 21, len(prof))        # +/-5 mm: centroid of the groove, not its darkest row
        wgt = np.clip(np.median(prof) - prof[lo:hi], 0, None)
        r_split = r_a + lo + float((wgt * np.arange(hi - lo)).sum() / max(wgt.sum(), 1e-9))
        raw["split_y"] = (r_split - S[1, 2]) / S[1, 1]
        meas["split_y"] = rz.parallax_correct([[0, raw["split_y"]]], 0.0, C)[0, 1]
        res["method"] = how
        res["errors_mm"] = {k: {"raw": round(raw[k] - truth[k], 2), "parallax_corrected": round(meas[k] - truth[k], 2)}
                            for k in truth}
        results.append(res)
    worst_raw = max(abs(v["raw"]) for r in results for v in r["errors_mm"].values())
    worst_cor = max(abs(v["parallax_corrected"]) for r in results for v in r["errors_mm"].values())
    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        return float(o) if isinstance(o, (np.floating, np.integer)) else o

    summary = clean({"what_this_is": "method error floor on synthetic renders of the iteration-0 model; not a measurement of the prototype",
                     "truth_mm": {k: round(v, 2) for k, v in truth.items()}, "cases": results,
                     "worst_abs_error_mm": {"raw": round(worst_raw, 2), "parallax_corrected": round(worst_cor, 2)}})
    results = summary["cases"]
    (ROOT / "reports" / "metrology_selftest.json").write_text(json.dumps(summary, indent=2))
    for r in results:
        print(r["case"], "f", r["f_px"], f"({r['f_source']})", "cam", r["cam_mm"], "true", r["true_cam_mm"])
        for k, v in r["errors_mm"].items():
            print(f"   {k:20s} raw {v['raw']:+7.2f}  corrected {v['parallax_corrected']:+7.2f}")
    print("worst |error| mm:", summary["worst_abs_error_mm"])


if __name__ == "__main__":
    run()
