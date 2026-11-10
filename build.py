#!/usr/bin/env python
"""One command: validate params, build every part, run the checks, export STEP/STL.

    python build.py            # full build
    python build.py --no-export

Writes reports/checks.json and prints a summary. Exit code 1 on any FAIL.
OPEN items are known unresolved questions, not build failures.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from build123d import Compound, Color, Pos, Rot, export_step, export_stl  # noqa: E402

from cad import params  # noqa: E402
from cad.parts import build_items  # noqa: E402

G = 9.80665


def bbox(s):
    b = s.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z, b.max.X, b.max.Y, b.max.Z)


def bbox_gap(a, b):
    """Largest axis separation between two boxes; negative means they overlap on every axis."""
    return max(max(a[i] - b[i + 3], b[i] - a[i + 3]) for i in range(3))


def common_volume(a, b):
    c = a.intersect(b)
    if c is None:
        return 0.0
    try:
        return sum(s.volume for s in c.solids())
    except AttributeError:
        return sum(s.volume for x in c for s in x.solids())


def mass_g(item, P):
    if item.mass_g is not None:
        return item.mass_g
    return item.solid.volume / 1000.0 * getattr(P.density, item.material)


def run_checks(P, L, items, records):
    out = {"status": {}, "notes": []}
    added = [i for i in items if i.group == "added"]
    boxes = {i.name: bbox(i.solid) for i in items}
    D = L.D

    # 1. parameter provenance
    out["params"] = params.summary(records)

    # 2. interference at nominal
    hits, allowed = [], 0
    for a, b in itertools.combinations(items, 2):
        if a.group == "oem" and b.group == "oem":
            continue
        if bbox_gap(boxes[a.name], boxes[b.name]) > 0:
            continue
        v = common_volume(a.solid, b.solid)
        if v < 0.01:
            continue
        if b.name in a.threads_into or a.name in b.threads_into:
            allowed += 1
            continue
        hits.append({"a": a.name, "b": b.name, "volume_mm3": round(v, 2)})
    out["interference"] = {"hits": hits, "thread_engagements_excluded": allowed}
    out["status"]["interference"] = "PASS" if not hits else "FAIL"

    # 3. everything added stays inside 0..D (parts that enter the seat or leave the housing are exempt by design)
    exempt = ("m5_clamp_screw", "cable_tail")
    outside = []
    for i in added:
        if i.name.startswith(exempt):
            continue
        z0, z1 = boxes[i.name][2], boxes[i.name][5]
        if z0 < -1e-6 or z1 > D + 1e-6:
            outside.append({"part": i.name, "z_min": round(z0, 3), "z_max": round(z1, 3)})
    out["depth_envelope"] = {"limit_mm": D, "outside": outside}
    out["status"]["depth_envelope"] = "PASS" if not outside else "FAIL"

    # 4. tightest clearance between parts that are not in contact
    gaps = []
    internal = [i for i in added if not i.name.startswith(("m5_", "m4_", "insert_"))]
    for a, b in itertools.combinations(internal, 2):
        if bbox_gap(boxes[a.name], boxes[b.name]) > 6.0:
            continue
        d = a.solid.distance_to(b.solid)
        if d > 1e-4:
            gaps.append((round(d, 3), a.name, b.name))
    gaps.sort()
    out["clearance"] = {"tightest": [{"gap_mm": g, "a": a, "b": b} for g, a, b in gaps[:8]]}

    # 5. compute module: not placed, because it does not fit
    cavity = L.z_floor
    behind_lcd = L.z_lcd_back - P.brackets.thickness
    out["compute_fit"] = {
        "part": "AAEON UP TWLS",
        "required_depth_mm": P.compute.height,
        "sow_added_depth_mm": D,
        "deepest_cavity_mm": round(cavity, 2),
        "shortfall_vs_cavity_mm": round(P.compute.height - cavity, 2),
        "space_behind_lcd_mm": round(behind_lcd, 2),
        "placed_in_model": False,
    }
    out["status"]["compute_fit"] = "OPEN"
    out["notes"].append(
        f"UP TWLS envelope is {P.compute.height} mm tall; the housing adds {D} mm and the deepest pocket is "
        f"{cavity:.1f} mm. It cannot sit inside the added housing as specified. Either it sits partly inside the "
        "seat-back cavity through a cut-out in the OEM cover, runs without its stock cooler, or is not in the seat "
        "unit at all. The SOW p.9 internal layout should settle which.")

    # 6. fastener count against the SOW
    n = len(L.upper_screws) + len(L.lower_screws)
    out["fastener_count"] = {"sow_housing_m5": P.sow.housing_screw_count, "modelled_visible_m5": n,
                             "sow_clamp_m5": P.sow.clamp_fixing_count, "modelled_clamp_m5": len(L.clamp_screws),
                             "extra_lower_bracket_fixings_assumed": len(L.lower_clamp_screws)}
    out["status"]["fastener_count"] = "PASS" if n == P.sow.housing_screw_count else "OPEN"

    # 7. mass, CoG, hinge moment
    rows, m_tot, cx, cy, cz = [], 0.0, 0.0, 0.0, 0.0
    for i in added:
        m = mass_g(i, P)
        c = i.solid.center()
        rows.append({"part": i.name, "material": i.material, "mass_g": round(m, 1)})
        m_tot += m
        cx, cy, cz = cx + m * c.X, cy + m * c.Y, cz + m * c.Z
    m_tot += P.compute.mass                     # compute counted in mass even though unplaced
    lower_c = next(i for i in added if i.name == "lower_panel").solid.center()
    cx, cy, cz = cx + P.compute.mass * 0, cy + P.compute.mass * lower_c.Y, cz + P.compute.mass * D / 2
    cog = (cx / m_tot, cy / m_tot, cz / m_tot)
    ry, rz = cog[1] - P.seat.hinge_up, cog[2] - P.seat.hinge_out
    r = math.hypot(ry, rz)
    phi = math.atan2(rz, ry)                    # angle of the CoG arm from vertical, stowed
    kg = m_tot / 1000.0

    def moment(theta_deg):                      # gravity moment about the hinge, + = pulls toward deployed
        return kg * G * r * math.sin(phi + math.radians(theta_deg)) / 1000.0

    sweep = [(t, moment(t)) for t in range(0, int(P.seat.deploy_angle) + 1, 5)]
    rows.sort(key=lambda x: -x["mass_g"])
    by_mat = {}
    for row in rows:
        by_mat[row["material"]] = round(by_mat.get(row["material"], 0) + row["mass_g"], 1)
    out["mass"] = {
        "added_total_g": round(m_tot, 0), "by_material_g": by_mat, "compute_g_unplaced": P.compute.mass,
        "cog_mm": [round(v, 1) for v in cog], "cog_radius_from_hinge_mm": round(r, 1),
        "hinge_moment_Nm": {"stowed": round(moment(0), 2), "deployed": round(moment(P.seat.deploy_angle), 2),
                            "max": round(max(m for _, m in sweep), 2)},
        "top_parts": rows[:10],
    }

    # 8. fold sweep envelope (no cab geometry available)
    r_max = 0.0
    for i in added:
        x0, y0, z0, x1, y1, z1 = boxes[i.name]
        for y, z in itertools.product((y0, y1), (z0, z1)):
            r_max = max(r_max, math.hypot(y - P.seat.hinge_up, z - P.seat.hinge_out))
    r_oem = math.hypot(L.y_top + P.seat.shell_margin_top - P.seat.hinge_up, 0 - P.seat.hinge_out)
    out["fold_sweep"] = {"max_swept_radius_added_mm": round(r_max, 1), "max_swept_radius_oem_face_mm": round(r_oem, 1),
                         "added_hangs_below_seat_when_deployed_mm": D, "cab_clearance": "not evaluated - no cab geometry"}
    out["status"]["fold_sweep"] = "OPEN"
    return out


def deployed(solid, P):
    hy, hz = P.seat.hinge_up, P.seat.hinge_out
    return Pos(0, hy, hz) * Rot(P.seat.deploy_angle, 0, 0) * Pos(0, -hy, -hz) * solid


def assembly(items, P, fold=False):
    kids = []
    for i in items:
        s = i.solid if not fold or i.name == "hinge_bracket" else deployed(i.solid, P)
        c = Compound(children=[s]) if not isinstance(s, Compound) else s
        c.label, c.color = i.name, Color(*i.color)
        kids.append(c)
    return Compound(children=kids, label="orison_seat_display_" + ("deployed" if fold else "stowed"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()

    P, records = params.load()
    L, items = build_items(P)
    print(f"built {len(items)} bodies")
    checks = run_checks(P, L, items, records)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "checks.json").write_text(json.dumps(checks, indent=2))

    if not args.no_export:
        step, stl = ROOT / "cad" / "step", ROOT / "cad" / "stl"
        step.mkdir(parents=True, exist_ok=True)
        stl.mkdir(parents=True, exist_ok=True)
        for i in items:
            export_step(i.solid, str(step / f"{i.name}.step"))
            export_stl(i.solid, str(stl / f"{i.name}.stl"), tolerance=0.05, angular_tolerance=0.2)
        for fold in (False, True):
            a = assembly(items, P, fold)
            export_step(a, str(step / f"{a.label}.step"))
            export_stl(a, str(stl / f"{a.label}.stl"), tolerance=0.1, angular_tolerance=0.3)

    p, m = checks["params"], checks["mass"]
    print(f"params: {p['total']} tagged, {p['verified']} verified against source, {p['ASSUMED']} assumed, {p['PHOTO']} from photos")
    for k, v in checks["status"].items():
        print(f"  {v:5s} {k}")
    for h in checks["interference"]["hits"]:
        print(f"    clash {h['a']} x {h['b']}: {h['volume_mm3']} mm3")
    for o in checks["depth_envelope"]["outside"]:
        print(f"    outside 0..{checks['depth_envelope']['limit_mm']}: {o}")
    for c in checks["clearance"]["tightest"][:3]:
        print(f"    gap {c['gap_mm']} mm  {c['a']} / {c['b']}")
    print(f"added mass {m['added_total_g']:.0f} g, CoG {m['cog_mm']}, hinge moment {m['hinge_moment_Nm']} N.m")
    return 1 if "FAIL" in checks["status"].values() else 0


if __name__ == "__main__":
    sys.exit(main())
