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
        if v < 0.05:
            continue
        if b.name in a.threads_into or a.name in b.threads_into:
            allowed += 1
            continue
        hits.append({"a": a.name, "b": b.name, "volume_mm3": round(v, 2)})
    out["interference"] = {"hits": hits, "thread_engagements_excluded": allowed}
    out["status"]["interference"] = "PASS" if not hits else "FAIL"

    # 3. everything added stays between the seat cover (Z = -D) and the front face (Z = 0),
    #    measured in each part's own frame (lower-panel parts are un-tilted first)
    exempt = ("m5_clamp_screw", "cable_and_connector", "m5_housing_screw", "compute_up_twls")
    outside, flat_boxes = [], {}
    for i in added:
        fb = bbox(L.untilt(i.solid)) if i.zone == "lower" else boxes[i.name]
        flat_boxes[i.name] = fb
        if i.name.startswith(exempt):
            continue
        if fb[2] < -D - 0.02 or fb[5] > 0.02:
            outside.append({"part": i.name, "z_min": round(fb[2], 3), "z_max": round(fb[5], 3)})
    out["depth_envelope"] = {"limit_mm": D, "outside": outside,
                             "exempt_by_design": "housing screw heads stand 2.75 mm proud; clamp screws enter the seat; cable leaves the housing; compute checked separately"}
    out["status"]["depth_envelope"] = "PASS" if not outside else "FAIL"

    # 4. tightest clearance between parts that are not in contact
    gaps = []
    internal = [i for i in added if not i.name.startswith(("m5_", "m4_", "standoff_"))]
    for a, b in itertools.combinations(internal, 2):
        if bbox_gap(boxes[a.name], boxes[b.name]) > 6.0:
            continue
        d = a.solid.distance_to(b.solid)
        if d > 1e-4:
            gaps.append((round(d, 2), a.name, b.name))
    gaps.sort()
    out["clearance"] = {"tightest": [{"gap_mm": g, "a": a, "b": b} for g, a, b in gaps[:10]]}

    # 5. compute module against the 24 mm depth
    cb = flat_boxes["compute_up_twls"]
    cavity = D - L.fw
    out["compute_fit"] = {
        "part": "AAEON UP TWLS", "required_depth_mm": P.compute.height, "sow_added_depth_mm": P.sow.added_depth, "modelled_depth_mm": D,
        "cavity_depth_mm": round(cavity, 2), "protrusion_into_seat_cover_mm": round(-D - cb[2], 2),
        "assumed_cover_relief_mm": P.seat.compute_pocket_depth, "placement_evidence": "none in the references",
    }
    out["status"]["compute_fit"] = "OPEN"
    out["notes"].append(
        f"UP TWLS is {P.compute.height} mm tall. At the modelled {D} mm depth the cavity behind a {L.fw} mm wall is {cavity:.1f} mm, "
        f"so it needs {-D - cb[2]:.1f} mm of relief in the OEM cover; at the SOW's {P.sow.added_depth} mm it would need "
        f"{P.compute.height + L.fw - P.sow.added_depth:.1f} mm. The SOW layout (p.9) shows no compute board, and the UP TWLS itself "
        "is named only in the task brief, not in the reference pack; the SOW says 'Intel N100 (or similar)'.")

    # 6. fastener count against the SOW
    n = len(L.upper_screws) + len(L.lower_screws)
    out["fastener_count"] = {"sow_housing_m5": P.sow.housing_screw_count, "as_built_visible_m5": P.fasteners.as_built_count,
                             "modelled_housing_m5": n, "sow_clamp_m5": P.sow.clamp_fixing_count,
                             "modelled_main_bracket_clamp_m5": len(L.clamp_screws),
                             "assumed_lower_bracket_fixings": len(L.lower_clamp) + 2,
                             "reconciliation": "six of the nine photo screws sit on the SOW p.9 positions within 1-4 mm; top-centre and the lower panel's upper pair are as-built additions"}
    out["status"]["fastener_count"] = "PASS" if n == P.fasteners.as_built_count else "FAIL"

    # 7. mass, CoG, hinge moment
    rows, m_tot, cy, cz, cx = [], 0.0, 0.0, 0.0, 0.0
    for i in added:
        m = mass_g(i, P)
        c = i.solid.center()
        rows.append({"part": i.name, "material": i.material, "mass_g": round(m, 1)})
        m_tot += m
        cx, cy, cz = cx + m * c.X, cy + m * c.Y, cz + m * c.Z
    cog = (cx / m_tot, cy / m_tot, cz / m_tot)
    ry, rz = cog[1] - P.seat.hinge_y, cog[2] - P.seat.hinge_z
    kg = m_tot / 1000.0

    def moment(theta_deg):          # gravity moment about the hinge; + pulls the seat toward deployed
        t = math.radians(theta_deg)
        return kg * G * (ry * math.sin(t) + rz * math.cos(t)) / 1000.0

    sweep = [(t, moment(t)) for t in range(0, int(P.seat.deploy_angle) + 1, 5)]
    by_mat, merged = {}, {}
    for row in rows:
        by_mat[row["material"]] = round(by_mat.get(row["material"], 0) + row["mass_g"], 1)
        key = row["part"].rstrip("0123456789").rstrip("_")
        merged[key] = round(merged.get(key, 0) + row["mass_g"], 1)
    top = sorted(merged.items(), key=lambda kv: -kv[1])
    out["mass"] = {
        "added_total_g": round(m_tot, 0), "by_material_g": by_mat,
        "cog_mm": [round(v, 1) for v in cog], "cog_from_hinge_mm": {"up": round(ry, 1), "forward": round(rz, 1)},
        "hinge_moment_Nm": {"stowed": round(moment(0), 2), "deployed": round(moment(P.seat.deploy_angle), 2),
                            "max": round(max(m for _, m in sweep), 2), "angle_of_max_deg": max(sweep, key=lambda tm: tm[1])[0]},
        "by_part_g": dict(top),
    }

    # 8. fold sweep envelope
    def r_of(y, z):
        return math.hypot(y - P.seat.hinge_y, z - P.seat.hinge_z)
    r_added = max(r_of(y, z) for i in added for y in (boxes[i.name][1], boxes[i.name][4]) for z in (boxes[i.name][2], boxes[i.name][5]))
    oem = [i for i in items if i.name in ("seat_cover", "seat_cushion", "yellow_strip")]
    r_oem = max(r_of(y, z) for i in oem for y in (boxes[i.name][1], boxes[i.name][4]) for z in (boxes[i.name][2], boxes[i.name][5]))
    out["fold_sweep"] = {
        "max_swept_radius_added_mm": round(r_added, 1), "max_swept_radius_oem_seat_mm": round(r_oem, 1),
        "extra_swept_radius_mm": round(r_added - r_oem, 1), "hangs_below_seat_when_deployed_mm": D + P.fasteners.m5_head_height,
        "cab_clearance": "photo_14: nearest fixed cab feature in the sweep is the belt buckle to the right of the lower panel, "
                         "which the cable connector points at; no dimensioned cab geometry, so not evaluated numerically",
        "confidence": "low",
    }
    out["status"]["fold_sweep"] = "OPEN"
    return out


def deployed(solid, P):
    hy, hz = P.seat.hinge_y, P.seat.hinge_z
    return Pos(0, hy, hz) * Rot(P.seat.deploy_angle, 0, 0) * Pos(0, -hy, -hz) * solid


def assembly(items, P, fold=False):
    kids = []
    for i in items:
        s = i.solid if not fold or i.name == "hinge_bracket" else deployed(i.solid, P)   # the bracket stays with the cab
        c = Compound(children=[s]) if not isinstance(s, Compound) else s
        c.label, c.color = i.name, Color(*i.color)
        kids.append(c)
    return Compound(children=kids, label="orison_seat_display_" + ("deployed" if fold else "stowed"))


COST_GBP = {  # rough one-off prototype prices, ex VAT; my estimates, not quotes
    "upper_housing": 450, "lower_panel": 280, "cover_glass": 60, "lcd_module": 180, "lcd_bracket": 25, "main_bracket": 90,
    "lower_bracket": 60, "low1_tab": 15, "adb_video_board": 45, "led_driver_board": 25, "sensor_dimmer_seat_pcba": 40, "led_strip": 10,
    "compute_up_twls": 230, "dcdc_converter": 40, "usb_4g_dongle": 45, "terminal": 2, "cable_and_connector": 35,
    "sensor_window": 3, "standoff": 1.2, "m5_housing_screw": 0.3, "m5_clamp_screw": 0.2, "m4_lcd_screw": 0.2,
}
MATERIAL = {"abs": "ABS, black, CNC machined", "al6082": "Aluminium 6082-T6 sheet", "glass": "Soda-lime glass, 3 mm, IK08, printed",
            "steel": "Steel, black oxide / zinc", "datasheet": "Bought-out"}


def write_bom(P, items):
    import csv
    groups = {}
    for i in items:
        if i.group != "added":
            continue
        key = i.name.rstrip("0123456789").rstrip("_")
        key = {"lcd_bracket_L": "lcd_bracket", "lcd_bracket_R": "lcd_bracket", "low1_tab_L": "low1_tab", "low1_tab_R": "low1_tab",
               "terminal_driver_skip": "terminal", "terminal_trip_start": "terminal"}.get(key, key)
        g = groups.setdefault(key, {"qty": 0, "mass": 0.0, "item": i})
        g["qty"] += 1
        g["mass"] += mass_g(i, P)
    rows, total = [], 0.0
    for key, g in groups.items():
        unit = COST_GBP[key]
        total += unit * g["qty"]
        rows.append([key, g["qty"], g["item"].part_no or MATERIAL[g["item"].material], MATERIAL[g["item"].material],
                     round(g["mass"] / g["qty"], 1), unit, round(unit * g["qty"], 2)])
    rows.append(["passenger_skip_button", 1, "momentary push button - on the SOW block diagram, not found in any photo, not modelled", "Bought-out", "", 8, 8])
    n_plug = groups["m5_clamp_screw"]["qty"]
    rows.append(["m5_threaded_plug_seat", n_plug, f"M5 threaded plug set into the seat back, one per clamp screw; not modelled as bodies. SOW item 10 says {P.sow.clamp_fixing_count}: the other {n_plug - P.sow.clamp_fixing_count} hold the lower bracket and tabs and are my assumption", "Steel", "", 0.5, 0.5 * n_plug])
    total += 8 + 0.5 * n_plug
    with open(ROOT / "bom.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["part", "qty", "manufacturer_part_or_description", "material", "unit_mass_g", "est_unit_cost_gbp", "est_line_cost_gbp"])
        w.writerows(rows)
        w.writerow(["TOTAL (estimate; SOW price was 1975 per screen sample)", "", "", "", "", "", round(total, 2)])
    return total


def write_dimensions(records):
    lines = ["# Dimensions", "",
             "Generated from `cad/params.yaml` by `python build.py`. Frame: origin at the centre of the display window, X right, Y up,",
             "Z toward the viewer, seat stowed. `spread` is the half-range between independent views or the stated measurement uncertainty.",
             "Views: A = studio frontal exposure, B = studio three-quarter exposure, P14 = in-cab photo_14, L9 = SOW p.9 layout, S10 = SOW p.10 profile.", "",
             "| Parameter | Value | Unit | Source | Views | +/- | Checked | Basis |", "|---|---|---|---|---|---|---|---|"]
    for r in records:
        views = ", ".join(str(v) for v in r.get("photos", [])) if r["source"] == "PHOTO" else ""
        sp = r.get("spread", "")
        lines.append(f"| `{r['key']}` | {r['value']} | {r['unit']} | {r['source']} | {views} | {sp} | {'yes' if r['verified'] else 'no'} | {r.get('note', '').replace('|', '/')} |")
    (ROOT / "reports" / "dimensions.md").write_text("\n".join(lines) + "\n")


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

    write_bom(P, items)
    write_dimensions(records)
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
    print(f"params: {p['total']} tagged, {p['verified']} verified against source, {p['PHOTO']} photo, {p['SOW']} SOW, {p['ASSUMED']} assumed")
    for k, v in checks["status"].items():
        print(f"  {v:5s} {k}")
    for h in checks["interference"]["hits"]:
        print(f"    clash {h['a']} x {h['b']}: {h['volume_mm3']} mm3")
    for o in checks["depth_envelope"]["outside"]:
        print(f"    outside: {o}")
    for c in checks["clearance"]["tightest"][:4]:
        print(f"    gap {c['gap_mm']} mm  {c['a']} / {c['b']}")
    print(f"added mass {m['added_total_g']:.0f} g, CoG {m['cog_mm']}, hinge moment {m['hinge_moment_Nm']} N.m")
    return 1 if "FAIL" in checks["status"].values() else 0


if __name__ == "__main__":
    sys.exit(main())
