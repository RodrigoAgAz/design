"""2D drawings (PDF) for the two housings and the three bracket types.

Orthographic hidden-line views from the CAD solids, dimensioned from cad/params.yaml.
General tolerance ISO 2768-mK. These are reverse-engineered drawings: every dimension carries the
uncertainty listed in reports/dimensions.md and must be verified against the part before manufacture.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cad import params  # noqa: E402
from cad.parts import build_items  # noqa: E402

VIEWS = {  # name: (viewport origin direction, up)
    "front": ((0, 0, 1), (0, 1, 0)),
    "side": ((1, 0, 0), (0, 1, 0)),
    "rear": ((0, 0, -1), (0, 1, 0)),
}


def project(solid, view):
    d, up = VIEWS[view]
    c = solid.center()
    origin = (c.X + 2000 * d[0], c.Y + 2000 * d[1], c.Z + 2000 * d[2])
    vis, hid = solid.project_to_viewport(origin, viewport_up=up, look_at=(c.X, c.Y, c.Z))

    def poly(edges):
        out = []
        for e in edges:
            n = 2 if e.geom_type == "LINE" else 24
            out.append(np.array([[(e @ t).X, (e @ t).Y] for t in np.linspace(0, 1, n)]))
        return out
    return poly(vis), poly(hid)


def draw_view(ax, solid, view, origin=(0, 0), hidden=True):
    vis, hid = project(solid, view)
    allp = np.vstack(vis)
    off = np.array(origin) - (allp.min(axis=0) + allp.max(axis=0)) / 2
    if hidden:
        for p in hid:
            ax.plot(p[:, 0] + off[0], p[:, 1] + off[1], color="0.6", lw=0.25, ls=(0, (4, 3)))
    for p in vis:
        ax.plot(p[:, 0] + off[0], p[:, 1] + off[1], color="k", lw=0.55)
    lo, hi = allp.min(axis=0) + off, allp.max(axis=0) + off
    return lo, hi


def dim_h(ax, x0, x1, y, text, ext_from=None, above=True):
    ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<->", lw=0.4, color="tab:blue", shrinkA=0, shrinkB=0))
    ax.text((x0 + x1) / 2, y + (1.5 if above else -1.5), text, ha="center", va="bottom" if above else "top", fontsize=5.5, color="tab:blue")
    if ext_from is not None:
        for x in (x0, x1):
            ax.plot([x, x], [ext_from, y], color="tab:blue", lw=0.2)


def dim_v(ax, y0, y1, x, text, ext_from=None, left=True):
    ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<->", lw=0.4, color="tab:blue", shrinkA=0, shrinkB=0))
    ax.text(x + (-1.5 if left else 1.5), (y0 + y1) / 2, text, ha="right" if left else "left", va="center", fontsize=5.5, color="tab:blue", rotation=90)
    if ext_from is not None:
        for y in (y0, y1):
            ax.plot([ext_from, x], [y, y], color="tab:blue", lw=0.2)


def note(ax, x, y, text, tx, ty):
    ax.annotate(text, (x, y), (tx, ty), fontsize=5.5, color="tab:blue", arrowprops=dict(arrowstyle="-", lw=0.3, color="tab:blue"))


def sheet(title, material, finish, scale_txt, size=(16.54, 11.69)):
    fig = plt.figure(figsize=size)
    ax = fig.add_axes([0.02, 0.10, 0.96, 0.88])
    ax.set_aspect("equal")
    ax.axis("off")
    tb = fig.add_axes([0.02, 0.01, 0.96, 0.08])
    tb.axis("off")
    tb.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=0.8, transform=tb.transAxes))
    cells = [("PART", title), ("MATERIAL", material), ("FINISH", finish), ("GENERAL TOLERANCE", "ISO 2768-mK"),
             ("SCALE / UNITS", scale_txt + " / mm"), ("STATUS", "Reverse-engineered from photos and SOW v1.0.\nVerify before manufacture. See reports/dimensions.md")]
    for i, (k, v) in enumerate(cells):
        x = i / len(cells)
        tb.plot([x, x], [0, 1], color="k", lw=0.5, transform=tb.transAxes)
        tb.text(x + 0.006, 0.78, k, fontsize=5.5, color="0.4", transform=tb.transAxes, va="center")
        tb.text(x + 0.006, 0.36, v, fontsize=7.2 if i < 5 else 5.6, transform=tb.transAxes, va="center")
    return fig, ax


def main():
    P, recs = params.load()
    L, items = build_items(P)
    d = {i.name: i.solid for i in items}
    h, f, b = P.housing, P.fasteners, P.brackets
    out = ROOT / "drawings"
    out.mkdir(exist_ok=True)
    unc = {r["key"]: r.get("spread") for r in recs}

    def pm(key):
        return f" ±{unc[key]:g}" if unc.get(key) is not None else ""

    # ---- upper housing ------------------------------------------------------
    fig, ax = sheet("Upper display housing", "ABS, black, machined from plate", "As machined, matt; front edges R8", "NTS")
    s = d["upper_housing"]
    lo, hi = draw_view(ax, s, "front", (0, 0))
    cy = (L.y_top + L.y_ub) / 2            # view is centred on the part: drawing y = model y - cy
    Y = lambda y: y - cy                   # noqa: E731
    W = h.upper_half_width
    dim_h(ax, -W, W, hi[1] + 14, f"{2 * W:.1f}{pm('housing.upper_half_width')}", ext_from=hi[1])
    dim_h(ax, -h.split_half_width, h.split_half_width, lo[1] - 10, f"{2 * h.split_half_width:.1f}{pm('housing.split_half_width')}", ext_from=lo[1], above=False)
    dim_v(ax, lo[1], hi[1], lo[0] - 16, f"{L.y_top - L.y_ub:.1f} ±1.5", ext_from=lo[0])
    dim_v(ax, Y(h.waist_y), hi[1], lo[0] - 8, f"{L.y_top - h.waist_y:.1f}{pm('housing.waist_y')} (taper start)", ext_from=lo[0])
    dim_h(ax, -L.AW / 2 - 0.3, L.AW / 2 + 0.3, Y(L.AH / 2) + 6, f"aperture {L.AW + 0.6:.2f} (active {L.AW})")
    dim_v(ax, Y(-L.AH / 2 - 0.3), Y(L.AH / 2 + 0.3), L.AW / 2 + 10, f"{L.AH + 0.6:.2f}", left=False)
    dim_v(ax, Y(L.AH / 2), hi[1], 60, f"{L.y_top - L.AH / 2:.1f}{pm('housing.top_y')}", left=False)
    dim_h(ax, -f.top_x, f.top_x, Y(f.top_y) - 7, f"{2 * f.top_x:.1f}{pm('fasteners.top_x')}", above=False)
    dim_v(ax, Y(f.top_y), hi[1], -f.top_x - 8, f"{L.y_top - f.top_y:.1f}")
    dim_h(ax, -f.mid_x, f.mid_x, Y(f.mid_y) + 7, f"{2 * f.mid_x:.1f}{pm('fasteners.mid_x')}")
    dim_v(ax, lo[1], Y(f.mid_y), f.mid_x + 9, f"{f.mid_y - L.y_ub:.1f}", left=False)
    dim_v(ax, Y(h.sensor_y), Y(-L.AH / 2), 14, f"{-L.AH / 2 - h.sensor_y:.1f}{pm('housing.sensor_y')}", left=False)
    note(ax, 0, Y(h.sensor_y), f"Ø{h.sensor_dia:g} light-sensor window", -70, Y(h.sensor_y) - 22)
    note(ax, f.top_x, Y(f.top_y), f"5 × Ø{f.m5_clearance:g} THRU, M5 ISO 7380 head proud", 40, hi[1] + 4)
    note(ax, W - 8, hi[1] - 8, f"R{h.upper_corner_r:g}{pm('housing.upper_corner_r')}", W + 6, hi[1] - 2)
    note(ax, L.AW / 2 + 2, Y(-L.AH / 2 - 2), f"bevel {h.bezel_w:g} wide × {h.bezel_depth:g} deep all round", 40, Y(-L.AH / 2) - 16)
    lo2, hi2 = draw_view(ax, s, "side", (W + 70, 0))
    dim_h(ax, lo2[0], hi2[0], hi2[1] + 8, f"{L.D:g} (SOW: approx. 24)", ext_from=hi2[1])
    note(ax, hi2[0], hi2[1] - 3, f"R{h.edge_fillet:g}{pm('housing.edge_fillet')} front perimeter", hi2[0] + 6, hi2[1] - 20)
    note(ax, hi2[0] - 1, 0, f"front wall {h.front_wall:g} (assumed)", hi2[0] + 6, -20)
    lo3, hi3 = draw_view(ax, s, "rear", (-W * 2 - 110, 0))
    ax.text((lo3[0] + hi3[0]) / 2, lo3[1] - 8, "REAR VIEW: bosses for 5 × M5, 4 × M4 tapped (LCD brackets), 8 × M3 tapped (boards).\n"
            f"Side wall {h.side_wall:g}. Internal features are inferred, not observed.", ha="center", va="top", fontsize=5.5)
    ax.text(0, lo[1] - 24, "FRONT VIEW", ha="center", fontsize=6)
    ax.text(W + 70, lo2[1] - 8, "SIDE VIEW", ha="center", fontsize=6)
    fig.savefig(out / "upper_housing.pdf")
    plt.close(fig)

    # ---- lower panel (drawn flat; installed tilted) -------------------------
    fig, ax = sheet("Lower cover panel", "ABS, black, machined from plate", "As machined, matt; front edges R8", "NTS")
    s = L.untilt(d["lower_panel"])
    lo, hi = draw_view(ax, s, "front", (0, 0))
    cy = (L.y_lt + L.y_lb) / 2
    Y = lambda y: y - cy                   # noqa: E731
    a, bb = h.lower_top_half_width, h.lower_bottom_half_width
    dim_h(ax, -a, a, hi[1] + 10, f"{2 * a:.1f}{pm('housing.lower_top_half_width')}", ext_from=hi[1])
    dim_h(ax, -bb, bb, lo[1] - 10, f"{2 * bb:.1f}{pm('housing.lower_bottom_half_width')}", ext_from=lo[1], above=False)
    dim_v(ax, lo[1], hi[1], lo[0] - 12, f"{h.lower_height:.1f}{pm('housing.lower_height')}", ext_from=lo[0])
    y1, y2 = L.lower_screws[0][1], L.lower_screws[2][1]
    dim_h(ax, -f.low_x, f.low_x, Y(y1) + 7, f"{2 * f.low_x:.1f}{pm('fasteners.low_x')}")
    dim_v(ax, Y(y1), hi[1], -f.low_x - 9, f"{L.y_lt - y1:.1f}{pm('fasteners.low1_s')}")
    dim_v(ax, Y(y2), hi[1], f.low_x + 9, f"{L.y_lt - y2:.1f}{pm('fasteners.low2_s')}", left=False)
    note(ax, f.low_x, Y(y2), f"4 × Ø{f.m5_clearance:g} THRU, M5 ISO 7380 head proud", 20, lo[1] - 6)
    note(ax, bb - 5, lo[1] + 5, f"R{h.lower_corner_r:g}{pm('housing.lower_corner_r')}", bb + 8, lo[1] + 2)
    lo2, hi2 = draw_view(ax, s, "side", (a + 70, 0))
    dim_h(ax, lo2[0], hi2[0], hi2[1] + 8, f"{L.D:g}", ext_from=hi2[1])
    note(ax, (lo2[0] + hi2[0]) / 2, Y(L.y_exit), f"Ø{h.cable_exit_dia:g}{pm('housing.cable_exit_dia')} connector bore, RH wall,\n{h.cable_exit_s:g}{pm('housing.cable_exit_s')} below top edge (in-cab unit)", hi2[0] + 8, Y(L.y_exit) - 10)
    ax.text(0, lo[1] - 24, f"FRONT VIEW (drawn flat). Installed face tilts back {h.lower_tilt_deg:g}°{pm('housing.lower_tilt_deg')} from the split line;\n"
            "top edge is trimmed square to the split after tilting.", ha="center", va="top", fontsize=5.5)
    lo3, hi3 = draw_view(ax, s, "rear", (-a * 2 - 90, 0))
    ax.text((lo3[0] + hi3[0]) / 2, lo3[1] - 8, "REAR VIEW (internal features inferred)", ha="center", va="top", fontsize=5.5)
    fig.savefig(out / "lower_panel.pdf")
    plt.close(fig)

    # ---- main bracket -------------------------------------------------------
    fig, ax = sheet("Main support bracket (green)", "Aluminium 6082-T6 sheet, 3 mm (thickness assumed)", "Natural or clear anodise", "NTS")
    s = d["main_bracket"]
    lo, hi = draw_view(ax, s, "front", (0, 0), hidden=False)
    cy = (b.main_top_y + b.main_bottom_y) / 2
    Y = lambda y: y - cy                   # noqa: E731
    dim_h(ax, -b.main_tab_half_w, b.main_tab_half_w, hi[1] + 10, f"{2 * b.main_tab_half_w:.1f} ±2", ext_from=hi[1])
    dim_h(ax, -b.main_half_w, b.main_half_w, lo[1] - 10, f"{2 * b.main_half_w:.1f} ±2", ext_from=lo[1], above=False)
    dim_v(ax, lo[1], hi[1], lo[0] - 12, f"{b.main_top_y - b.main_bottom_y:.1f} ±2", ext_from=lo[0])
    dim_v(ax, hi[1] - b.main_tab_h, hi[1], hi[0] + 10, f"{b.main_tab_h:.1f}", left=False)
    dim_h(ax, -b.clamp_x, b.clamp_x, Y(b.clamp_y_low) - 8, f"{2 * b.clamp_x:.1f} ±2", above=False)
    for x, y in L.upper_screws:
        ax.add_patch(plt.Circle((x, Y(y)), 4, fill=False, lw=0.5, color="tab:red"))
    note(ax, L.upper_screws[4][0], Y(L.upper_screws[4][1]), "5 × M5 threaded standoff, 9 long (red): housing screws", 30, lo[1] - 22)
    note(ax, L.clamp_screws[0][0], Y(L.clamp_screws[0][1]), f"6 × Ø{f.m5_clearance:g} THRU: clamp to seat back.\nLowest pair from SOW p.9; upper two rows assumed", -60, lo[1] - 26)
    draw_view(ax, s, "side", (b.main_tab_half_w + 50, 0), hidden=False)
    ax.text(b.main_tab_half_w + 50, lo[1] - 6, f"t = {b.thickness:g}", ha="center", fontsize=6)
    ax.text(0, hi[1] + 22, "Outline from SOW p.9 at 0.798 mm/px. The SOW shows two top tabs joined by a narrower strip;\nthe strip is drawn full height here to carry the as-built top-centre screw.", ha="center", fontsize=5.5)
    fig.savefig(out / "main_bracket.pdf")
    plt.close(fig)

    # ---- lower bracket ------------------------------------------------------
    fig, ax = sheet("Lower support bracket (yellow)", "Aluminium 6082-T6 sheet, 3 mm (thickness assumed)", "Natural or clear anodise", "NTS", size=(11.69, 8.27))
    s = L.untilt(d["lower_bracket"])
    lo, hi = draw_view(ax, s, "front", (0, 0), hidden=False)
    dim_h(ax, -b.lower_plate_half_w, b.lower_plate_half_w, hi[1] + 8, f"{2 * b.lower_plate_half_w:.1f} ±2", ext_from=hi[1])
    dim_h(ax, -b.lower_tab_half_w, b.lower_tab_half_w, lo[1] - 8, f"{2 * b.lower_tab_half_w:.1f} (SOW 236; widened for as-built screws)", ext_from=lo[1], above=False)
    dim_v(ax, lo[1], hi[1], lo[0] - 10, f"{b.lower_plate_h:.1f} ±2", ext_from=lo[0])
    dim_h(ax, -b.lower_slot_len / 2, b.lower_slot_len / 2, b.lower_slot_w / 2 + 4, f"slot {b.lower_slot_len:g} × {b.lower_slot_w:g} ±3")
    dim_h(ax, -f.low_x, f.low_x, -b.lower_tab_h / 2 + 4, f"{2 * f.low_x:.1f}{pm('fasteners.low_x')} M5", above=False)
    lo2, hi2 = draw_view(ax, s, "side", (0, -b.lower_plate_h - 30), hidden=False)
    ax.text(0, lo2[1] - 14, f"t = {b.thickness:g}; end tabs joggled up 6 (joggle height assumed). 4 × Ø5.5 × 12 slots for seat fixings (count and use assumed).",
            ha="center", fontsize=5.5)
    fig.savefig(out / "lower_bracket.pdf")
    plt.close(fig)

    # ---- LCD side bracket ---------------------------------------------------
    fig, ax = sheet("LCD side bracket (purple), 2 off, handed", "Aluminium 6082-T6 sheet, 2 mm (thickness assumed)", "Natural", "NTS", size=(11.69, 8.27))
    s = d["lcd_bracket_R"]
    lo, hi = draw_view(ax, s, "front", (0, 0), hidden=False)
    dim_v(ax, lo[1], hi[1], lo[0] - 8, f"{b.lcd_bracket_len:.1f} ±2", ext_from=lo[0])
    dim_h(ax, lo[0], hi[0], hi[1] + 6, f"{b.lcd_bracket_w:.1f} ±1.5", ext_from=hi[1])
    dim_v(ax, -55, 55, hi[0] + 8, "110 (assumed)", left=False)
    note(ax, hi[0] - 4, 55, f"2 × Ø{f.m4_clearance:g} THRU for M4 into housing", hi[0] + 14, 66)
    lo2, hi2 = draw_view(ax, s, "side", (60, 0), hidden=False)
    ax.text(60, lo2[1] - 8, f"L-section: flange {b.lcd_bracket_w:g} × leg 5, t = {b.lcd_bracket_t:g}.\nLeg fixes to the LCD's side-mount holes (pattern per panel datasheet, not known).", ha="center", va="top", fontsize=5.5)
    fig.savefig(out / "lcd_side_bracket.pdf")
    plt.close(fig)
    print("drawings:", sorted(p.name for p in out.glob("*.pdf")))


if __name__ == "__main__":
    main()
