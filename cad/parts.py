"""Part builders for the RDS Orison seat display, driven by cad/params.yaml.

Frame (seat stowed, viewer facing it): origin at the centre of the display window, X right, Y up,
Z toward the viewer. Z = 0 is the upper housing's front face; the OEM cover surface is at Z = -D.
Everything on the lower panel is built flat (as if the panel were coplanar with the upper housing)
and then rotated about the split line by housing.lower_tilt_deg via Layout.tilt().
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import (Axis, Box, Circle, Cylinder, Plane, Polygon, Pos, Rectangle, RectangleRounded,
                       Rot, SlotOverall, Spline, extrude, fillet, loft, offset, sweep)

M5_MINOR = 4.134   # ISO 724 M5x0.8 internal minor diameter
M3_TAP = 2.5       # ISO 2306 M3x0.5 tap drill


@dataclass
class Item:
    name: str
    solid: object
    material: str            # abs | al6082 | glass | steel | datasheet | oem
    color: tuple
    group: str               # added | oem
    zone: str = "upper"      # upper | lower (lower = lives in the tilted lower-panel frame)
    mass_g: float | None = None
    threads_into: list = field(default_factory=list)
    part_no: str = ""


def prism(sketch, z0, z1):
    # dir is explicit: a clockwise polygon has a -Z normal and would otherwise extrude the wrong way
    return Pos(0, 0, z0) * extrude(sketch, amount=z1 - z0, dir=(0, 0, 1))


def at(x, y, sketch):
    return Pos(x, y) * sketch


def cyl(x, y, dia, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(dia / 2, z1 - z0)


def box(x, y, z0, w, h, d):
    return Pos(x, y, z0 + d / 2) * Box(w, h, d)


class Layout:
    """Derived positions, computed once so parts, checks, renders and drawings agree."""

    def __init__(self, P):
        self.P = P
        h, f, s = P.housing, P.fasteners, P.sow
        self.D = h.depth
        self.AW, self.AH = P.scale.window_w, P.scale.window_h
        self.tau = h.lower_tilt_deg
        self.y_top = h.top_y
        self.y_ub = h.split_y + h.split_gap / 2          # upper housing bottom edge
        self.y_lt = h.split_y - h.split_gap / 2          # lower panel top edge (tilt axis, at Z = 0)
        self.y_lb = self.y_lt - h.lower_height           # lower panel bottom edge, flat coordinates
        self.fw = h.front_wall
        self.z_glass0 = -self.fw - s.glass_thickness     # glass rear face
        self.z_lcd0 = self.z_glass0 - P.lcd.thickness    # LCD rear face
        self.z_seat = -self.D
        self.z_brk = -self.D + P.brackets.thickness      # bracket top face
        self.z_boss = -12.0                              # housing boss / standoff meeting plane
        self.y_lcd = P.lcd.outline_offset_y
        self.upper_screws = [(-f.top_x, f.top_y), (0.0, f.top_y), (f.top_x, f.top_y), (-f.mid_x, f.mid_y), (f.mid_x, f.mid_y)]
        self.lower_screws = [(-f.low_x, h.split_y - f.low1_s), (f.low_x, h.split_y - f.low1_s),
                             (-f.low_x, h.split_y - f.low2_s), (f.low_x, h.split_y - f.low2_s)]
        b = P.brackets
        self.clamp_screws = [(sx * b.clamp_x, y) for sx in (-1, 1) for y in (b.clamp_y_low, -40.0, 60.0)]
        self.y_lower_brk = h.split_y - b.lower_centre_s
        self.lower_clamp = [(sx * 84.0, self.y_lower_brk + sy * 28.0) for sx in (-1, 1) for sy in (-1, 1)]
        self.x_m4 = P.lcd.outline_w / 2 + 0.3 + 7.0
        self.m4_screws = [(sx * self.x_m4, self.y_lcd + sy * P.boards.lcd_bracket_hole_pitch / 2) for sx in (-1, 1) for sy in (-1, 1)]
        self.y_exit = h.split_y - h.cable_exit_s
        self.yc_seat = self.y_lt + self.D * math.tan(math.radians(self.tau) / 2)   # seat crease, at Z = -D

    # transforms ----------------------------------------------------------------
    def tilt(self, solid):
        return Pos(0, self.y_lt, 0) * Rot(self.tau, 0, 0) * Pos(0, -self.y_lt, 0) * solid

    def untilt(self, solid):
        return Pos(0, self.y_lt, 0) * Rot(-self.tau, 0, 0) * Pos(0, -self.y_lt, 0) * solid

    def tilt_point(self, x, y, z):
        t = math.radians(self.tau)
        dy, dz = y - self.y_lt, z
        return x, self.y_lt + dy * math.cos(t) - dz * math.sin(t), dy * math.sin(t) + dz * math.cos(t)

    def upper_half_width(self, y):
        h = self.P.housing
        if y >= h.waist_y:
            return h.upper_half_width
        return h.upper_half_width - (h.upper_half_width - h.split_half_width) * (h.waist_y - y) / (h.waist_y - self.y_ub)

    def lower_half_width(self, y_flat):
        h = self.P.housing
        return h.lower_top_half_width - (h.lower_top_half_width - h.lower_bottom_half_width) * (self.y_lt - y_flat) / h.lower_height

    # outlines ------------------------------------------------------------------
    def upper_outline(self):
        h = self.P.housing
        a, b = h.upper_half_width, h.split_half_width
        face = Polygon((-a, self.y_top), (a, self.y_top), (a, h.waist_y), (b, self.y_ub),
                       (-b, self.y_ub), (-a, h.waist_y), align=None)
        face = fillet(face.vertices().group_by(Axis.Y)[-1], h.upper_corner_r)
        waist = [v for v in face.vertices() if abs(v.Y - h.waist_y) < 1e-3]
        return fillet(waist, h.waist_blend_r)

    def lower_outline(self):
        h = self.P.housing
        a, b = h.lower_top_half_width, h.lower_bottom_half_width
        face = Polygon((-a, self.y_lt), (a, self.y_lt), (b, self.y_lb), (-b, self.y_lb), align=None)
        return fillet(face.vertices().group_by(Axis.Y)[0], h.lower_corner_r)

    def seat_outline(self):
        s = self.P.seat
        a, b = s.half_width_upper, s.half_width_lower
        ys, ye = s.shoulder_y_start, s.shoulder_y_end
        right = [(a, s.top_y), (a, ys), (191.0, -121.7), (181.5, -161.6), (176.0, -185.5), (168.8, -209.5),
                 (b + 0.6, ye), (b, s.bottom_y)]                     # intermediate points read off SOW p.9
        pts = [(-x, y) for x, y in right] + [(x, y) for x, y in reversed(right)]
        face = Polygon(*pts, align=None)
        face = fillet(face.vertices().group_by(Axis.Y)[-1], 40.0)
        return fillet(face.vertices().group_by(Axis.Y)[0], 15.0)


# --- machined ABS -----------------------------------------------------------

def _front_fillet(body, r, skip=None):
    edges = [e for e in body.edges().group_by(Axis.Z)[-1] if skip is None or not skip(e)]
    return fillet(edges, r)


def upper_housing(L):
    P, h, b = L.P, L.P.housing, L.P.boards
    outline = L.upper_outline()
    inner = offset(outline, amount=-h.side_wall)
    body = _front_fillet(prism(outline, -L.D, 0), h.edge_fillet)
    body -= prism(inner, -L.D, -L.fw)
    # display aperture: active area plus a shallow bevel
    ap = Rectangle(L.AW + 0.6, L.AH + 0.6)
    body -= loft([Rectangle(L.AW + 2 * h.bezel_w, L.AH + 2 * h.bezel_w), Pos(0, 0, -h.bezel_depth) * ap])
    body -= prism(ap, -L.fw - 0.1, 0)
    body -= cyl(0, h.sensor_y, h.sensor_dia, -L.fw, 0)
    for x, y in L.upper_screws:                                              # bosses for the M5 housing screws
        body += cyl(x, y, 12.0, L.z_boss, -L.fw)
    for x, y in L.m4_screws:                                                 # bosses for the LCD brackets, M4 tapped blind
        body += cyl(x, y, 9.0, L.z_lcd0, -L.fw)
    for cx, cy, w, hh in board_rects(L):                                     # board standoffs, M3 tapped
        for sx in (-1, 1):
            for sy in (-1, 1):
                body += cyl(cx + sx * (w / 2 - 4), cy + sy * (hh / 2 - 4), 6.0, -L.fw - b.standoff_h, -L.fw)
    for cx, cy, w, hh in board_rects(L):
        for sx in (-1, 1):
            for sy in (-1, 1):
                body -= cyl(cx + sx * (w / 2 - 4), cy + sy * (hh / 2 - 4), M3_TAP, -L.fw - b.standoff_h, -1.0)
    for x, y in L.upper_screws:
        body -= cyl(x, y, P.fasteners.m5_clearance, L.z_boss, 0)
    for x, y in L.m4_screws:
        body -= cyl(x, y, P.fasteners.m4_tap_drill, L.z_lcd0, -1.2)
    body -= box(0, L.y_ub + h.side_wall / 2, -L.D, 40, h.side_wall + 2, 10)  # loom pass to the lower panel
    return body


def lower_panel(L):
    """Built flat, tilted about the split line, then trimmed square to the split."""
    P, h = L.P, L.P.housing
    outline = L.lower_outline()
    inner = offset(outline, amount=-h.side_wall) & at(0, (L.y_lt - 7.0 + L.y_lb) / 2, Rectangle(400, L.y_lt - 7.0 - L.y_lb))
    body = _front_fillet(prism(outline, -L.D, 0), h.edge_fillet)
    body -= prism(inner, -L.D, -L.fw)
    for x, y in L.lower_screws:
        body += cyl(x, y, 12.0, L.z_boss, -L.fw)
    for x, y in L.lower_screws:
        body -= cyl(x, y, P.fasteners.m5_clearance, L.z_boss, 0)
    body -= box(0, L.y_lt - 3.5, -L.D, 40, 9, 10)                             # loom pass
    x_wall = L.lower_half_width(L.y_exit)
    body -= Pos(x_wall - 2, L.y_exit, -12) * Rot(0, 90, 0) * Cylinder(h.cable_exit_dia / 2, 16)
    body = L.tilt(body)
    return body - Pos(0, L.y_lt + 50, -20) * Box(400, 100, 140)               # nothing above the split plane


# --- display stack ----------------------------------------------------------

def cover_glass(L):
    lcd = L.P.lcd
    return prism(at(0, L.y_lcd, RectangleRounded(lcd.outline_w, lcd.outline_h, 1.5)), L.z_glass0, -L.fw)


def lcd_module(L):
    lcd = L.P.lcd
    return prism(at(0, L.y_lcd, Rectangle(lcd.outline_w, lcd.outline_h)), L.z_lcd0, L.z_glass0)


def led_strip(L):
    """Orange strip directly under the LCD on SOW p.9 (the SOW text calls orange the LED driver)."""
    lcd = L.P.lcd
    return box(1.7, L.y_lcd - lcd.outline_h / 2 - lcd.tail_h / 2 - 0.2, L.z_lcd0, lcd.tail_w, lcd.tail_h, 3.0)


def lcd_bracket(L, side):
    br, lcd, f = L.P.brackets, L.P.lcd, L.P.fasteners
    x0 = lcd.outline_w / 2 + 0.3
    flange = box(side * (x0 + br.lcd_bracket_w / 2), L.y_lcd, L.z_lcd0 - br.lcd_bracket_t, br.lcd_bracket_w, br.lcd_bracket_len, br.lcd_bracket_t)
    leg = box(side * (x0 + br.lcd_bracket_t / 2), L.y_lcd, L.z_lcd0, br.lcd_bracket_t, br.lcd_bracket_len, 5.0)
    body = flange + leg
    for x, y in L.m4_screws:
        if x * side > 0:
            body -= cyl(x, y, f.m4_clearance, L.z_lcd0 - br.lcd_bracket_t, L.z_lcd0)
    return body


# --- aluminium brackets -----------------------------------------------------

def main_bracket(L):
    b, f = L.P.brackets, L.P.fasteners
    plate = at(0, (b.main_top_y + b.main_bottom_y) / 2, RectangleRounded(2 * b.main_half_w, b.main_top_y - b.main_bottom_y, 4))
    band = at(0, b.main_top_y - b.main_tab_h / 2, RectangleRounded(2 * b.main_tab_half_w, b.main_tab_h, 3))
    body = prism(plate + band, L.z_seat, L.z_brk)
    for x, y in L.clamp_screws:
        body -= cyl(x, y, f.m5_clearance, L.z_seat, L.z_brk)
    return body


def lower_bracket_flat(L):
    """Yellow bracket: plate on the seat, joggled-up end tabs that carry the bottom pair of housing screws."""
    b, f = L.P.brackets, L.P.fasteners
    t, yc = b.thickness, L.y_lower_brk
    body = prism(at(0, yc, RectangleRounded(2 * b.lower_plate_half_w, b.lower_plate_h, 4)), L.z_seat, L.z_brk)
    rise = 6.0
    tab_w = b.lower_tab_half_w - b.lower_plate_half_w
    for sx in (-1, 1):
        body += box(sx * (b.lower_plate_half_w + t / 2), yc, L.z_seat, t, b.lower_tab_h, rise + t)              # fold
        body += box(sx * (b.lower_plate_half_w + tab_w / 2), yc, L.z_seat + rise, tab_w, b.lower_tab_h, t)      # raised tab
    body -= prism(at(0, yc, SlotOverall(b.lower_slot_len, b.lower_slot_w)), L.z_seat, L.z_brk)
    for x, y in L.lower_clamp:
        body -= prism(Pos(x, y) * Rot(0, 0, 90) * SlotOverall(12, f.m5_clearance), L.z_seat, L.z_brk)
    for x, y in L.lower_screws[2:]:
        body -= cyl(x, y, M5_MINOR, L.z_seat + rise, L.z_seat + rise + t)
    return body


def low1_tab_flat(L, side):
    """Assumed: small plate carrying the lower panel's upper screw, which the SOW design does not have."""
    x, y = L.lower_screws[1]
    xs = side * (x - 12.0)
    body = prism(at(xs, y, RectangleRounded(44, 22, 3)), L.z_seat, L.z_brk)
    return body - cyl(side * (x - 26.0), y, L.P.fasteners.m5_clearance, L.z_seat, L.z_brk)


def standoff(L, x, y, z0):
    return cyl(x, y, L.P.fasteners.insert_od, z0, L.z_boss) - cyl(x, y, M5_MINOR, z0, L.z_boss)


def button_screw(x, y, z_seat, dia, head_dia, head_h, length, toward=-1):
    """ISO 7380 button head seated on z_seat; shank runs toward -Z (default) or +Z."""
    if toward < 0:
        return cyl(x, y, head_dia, z_seat, z_seat + head_h) + cyl(x, y, dia, z_seat - length, z_seat)
    return cyl(x, y, head_dia, z_seat - head_h, z_seat) + cyl(x, y, dia, z_seat, z_seat + length)


# --- electronics ------------------------------------------------------------

def board_rects(L):
    b = L.P.boards
    return [(b.adb_cx, b.adb_cy, b.adb_w, b.adb_h), (b.led_driver_cx, b.led_driver_cy, b.led_driver_w, b.led_driver_h)]


def board(L, cx, cy, w, h):
    b = L.P.boards
    z1 = -L.fw - b.standoff_h
    z0 = z1 - b.pcb_t
    return prism(at(cx, cy, Rectangle(w, h)), z0, z1) + prism(at(cx, cy, Rectangle(w - 16, h - 16 if h > 30 else h - 10)), z0 - b.component_h, z0)


def cable_flat(L):
    """Circular connector on the right-hand wall and a sleeved tail curving down (photo_14)."""
    h = L.P.housing
    x0 = L.lower_half_width(L.y_exit)
    conn = Pos(x0 + 8, L.y_exit, -12) * Rot(0, 90, 0) * Cylinder(h.cable_exit_dia / 2 - 0.6, 30)
    p0 = (x0 + 22, L.y_exit, -12)
    path = Spline(p0, (x0 + 38, L.y_exit + 2, -16), (x0 + 50, L.y_exit + 6, -34), (x0 + 46, L.y_exit + 8, -70),
                  tangents=((1, 0, 0), (-0.2, 0, -1)))                          # conduit runs back behind the shell
    tail = sweep(Plane(origin=path @ 0, z_dir=path % 0) * Circle(4.5), path=path)
    return conn + tail


# --- OEM seat reference -----------------------------------------------------

def _rolled(face, z_back, z_front, roll_depth, shrink):
    """`face` as a slab from z_back, with its front `roll_depth` mm tapering in by `shrink` (the cover's rolled edge)."""
    z_mid = z_front - roll_depth
    front = Pos(0, 0, z_mid) * extrude(face, amount=roll_depth, dir=(0, 0, 1), taper=math.degrees(math.atan(shrink / roll_depth)))
    return prism(face, z_back, z_mid) + front


def seat_cover(L):
    """Grey OEM cover: SOW p.9 outline at its widest, rolling in toward the mounting face; lower section tilted."""
    s = L.P.seat
    z0, z1 = L.z_seat - s.cover_depth, L.z_seat
    yc = L.yc_seat
    full = _rolled(L.seat_outline(), z0, z1, s.cover_roll_depth, s.cover_roll_upper)
    up = full & Pos(0, yc + 300, z1 - 50) * Box(600, 600, 200)
    lo = full & Pos(0, yc - 300, z1 - 50) * Box(600, 600, 200)
    lo += prism(offset(L.seat_outline(), amount=-6.0) & at(0, (yc - 40 + s.bottom_y) / 2, Rectangle(500, yc - 40 - s.bottom_y)), z0 - 35, z0)   # lower end is deeper (SOW side profile)
    lo = Pos(0, yc, z1) * Rot(L.tau, 0, 0) * Pos(0, -yc, -z1) * lo
    body = up + lo
    for x, y in L.clamp_screws:                                              # threaded plugs for the main bracket
        body -= cyl(x, y, M5_MINOR, L.z_seat - 14, L.z_seat)
    c = L.P.compute                                                          # relief for the compute module (assumed)
    body -= L.tilt(box(c.centre_x, c.centre_y_flat, L.z_seat - s.compute_pocket_depth, c.board_w + 6, c.board_d + 6, s.compute_pocket_depth))
    return body


def seat_cushion(L):
    s = L.P.seat
    z0, z1 = L.z_seat - s.total_thickness, L.z_seat - s.cover_depth
    face = offset(L.seat_outline(), amount=2.0) & at(0, (s.top_y + 6 - 226) / 2, Rectangle(500, s.top_y + 6 + 226))
    return fillet(prism(face, z0, z1).edges().group_by(Axis.Z)[0], 10.0)


def yellow_strip(L):
    """Yellow contrast strip: a front-facing band set back behind the cover's rolled top edge."""
    s = L.P.seat
    return box(0, s.top_y + 1.0, L.z_seat - s.cover_roll_depth - 26.0, 2 * s.yellow_half_len, 12.0, 24.0)


def hinge_bracket(L):
    """Cab-side pivot bracket (dark blue in the SOW side profiles); sits behind the lower end of the seat."""
    s = L.P.seat
    w = 2 * s.half_width_lower - 60
    pin = Pos(0, s.hinge_y, s.hinge_z) * Rot(0, 90, 0) * Cylinder(8, w + 24)
    cheeks = [Pos(sx * (w / 2 + 8), s.hinge_y + 5, s.hinge_z - 8) * Box(6, 50, 46) for sx in (-1, 1)]
    return pin + cheeks[0] + cheeks[1]


def hinge_arms(L):
    """Seat-side arms from the lower end of the cover back to the pivot (grey in the SOW side profile)."""
    s = L.P.seat
    w = 2 * s.half_width_lower - 60
    _, yb, zb = L.tilt_point(0, s.bottom_y + 40, L.z_seat - 30)
    arms = None
    for sx in (-1, 1):
        a = Pos(sx * (w / 2 - 6), (yb + s.hinge_y) / 2, (zb + s.hinge_z) / 2) * Box(12, abs(yb - s.hinge_y) + 40, abs(zb - s.hinge_z) + 24)
        arms = a if arms is None else arms + a
    return arms


def cable_studio_flat(L):
    """Studio unit: loom leaves at the bottom-left corner and loops down (frontal studio exposure)."""
    x0 = -L.P.housing.lower_bottom_half_width + 6
    y0 = L.y_lb + 14
    path = Spline((x0 + 6, y0, -14), (x0 - 6, y0 - 2, -16), (x0 - 12, y0 - 14, -20), (x0 - 4, y0 - 26, -26), (x0 + 14, y0 - 30, -34),
                  tangents=((-1, 0, 0), (1, 0, -0.3)))
    return sweep(Plane(origin=path @ 0, z_dir=path % 0) * Circle(1.5), path=path)


# --- assembly ---------------------------------------------------------------

BLACK, GREY, YELLOW = (0.20, 0.20, 0.22), (0.56, 0.57, 0.59), (0.93, 0.72, 0.12)
GREEN, PURPLE, ORANGE, STEEL = (0.18, 0.55, 0.22), (0.50, 0.15, 0.55), (0.85, 0.40, 0.05), (0.13, 0.13, 0.14)
BRKT_YELLOW, PCB = (0.80, 0.78, 0.35), (0.10, 0.35, 0.15)


def build_items(P):
    L = Layout(P)
    f, b, am, c = P.fasteners, P.boards, P.ancillary_mass, P.compute
    T = L.tilt
    items = [
        Item("upper_housing", upper_housing(L), "abs", BLACK, "added"),
        Item("lower_panel", lower_panel(L), "abs", BLACK, "added", zone="lower"),
        Item("cover_glass", cover_glass(L), "glass", (0.01, 0.01, 0.015), "added", part_no="custom 3 mm IK08, black-printed border"),
        Item("lcd_module", lcd_module(L), "datasheet", (0.25, 0.25, 0.3), "added", mass_g=P.lcd.mass, part_no="13.3in FHD high-bright eDP, MTF133FD16A-V1 class"),
        Item("lcd_bracket_L", lcd_bracket(L, -1), "al6082", PURPLE, "added"),
        Item("lcd_bracket_R", lcd_bracket(L, 1), "al6082", PURPLE, "added"),
        Item("main_bracket", main_bracket(L), "al6082", GREEN, "added"),
        Item("lower_bracket", T(lower_bracket_flat(L)), "al6082", BRKT_YELLOW, "added", zone="lower"),
        Item("low1_tab_L", T(low1_tab_flat(L, -1)), "al6082", BRKT_YELLOW, "added", zone="lower"),
        Item("low1_tab_R", T(low1_tab_flat(L, 1)), "al6082", BRKT_YELLOW, "added", zone="lower"),
    ]
    (ax, ay, aw, ah), (lx, ly, lw, lh) = board_rects(L)
    zw = -L.fw
    items += [
        Item("adb_video_board", board(L, ax, ay, aw, ah), "datasheet", PCB, "added", mass_g=b.adb_mass, part_no="HDMI-to-eDP driver board"),
        Item("led_driver_board", board(L, lx, ly, lw, lh), "datasheet", ORANGE, "added", mass_g=b.led_driver_mass, part_no="LED backlight driver"),
        Item("led_strip", led_strip(L), "datasheet", ORANGE, "added", mass_g=15.0, part_no="LED strip / driver under LCD (orange on SOW p.9)"),
        Item("sensor_dimmer_seat_pcba", box(-10, P.housing.sensor_y + 0.5, zw - 1.6, b.sensor_pcba_w, b.sensor_pcba_h, 1.6), "datasheet", PCB, "added", mass_g=12.0,
             part_no="custom PCBA: light sensor + LED dimmer + seat detection (SOW p.11)"),
        Item("compute_up_twls", T(box(c.centre_x, c.centre_y_flat, zw - c.height, c.board_w, c.board_d, c.height)), "datasheet",
             (0.2, 0.3, 0.6), "added", zone="lower", mass_g=c.mass, part_no="AAEON UP TWLS (N150, 8 GB, 64 GB)"),
        Item("dcdc_converter", T(box(72, -252, zw - 15, 60, 40, 15)), "datasheet", STEEL, "added", zone="lower", mass_g=am.dcdc, part_no="automotive DC/DC 9-36 V in, 12 V out"),
        Item("usb_4g_dongle", T(box(0, L.y_lb + 28, zw - 11, 88, 28, 11)), "datasheet", (0.85, 0.85, 0.85), "added", zone="lower", mass_g=am.dongle, part_no="USB 4G modem"),
        Item("terminal_driver_skip", T(box(55, -288, zw - 10, 10.2, 8, 10)), "datasheet", PCB, "added", zone="lower", mass_g=(am.sensor_and_terminals - 3) / 2, part_no="2-way PCB terminal block"),
        Item("terminal_trip_start", T(box(72, -288, zw - 10, 10.2, 8, 10)), "datasheet", PCB, "added", zone="lower", mass_g=(am.sensor_and_terminals - 3) / 2, part_no="2-way PCB terminal block"),
        Item("cable_and_connector", T(cable_flat(L)), "datasheet", STEEL, "added", zone="lower", mass_g=am.cables, part_no="circular connector + braided loom"),
        Item("sensor_window", cyl(0, P.housing.sensor_y, P.housing.sensor_dia - 0.2, -L.fw, -0.3), "datasheet", (0.8, 0.8, 0.82), "added", mass_g=0.1, part_no="clear light-pipe / lens"),
    ]
    n_up = len(L.upper_screws)
    for i, (x, y) in enumerate(L.upper_screws + L.lower_screws):
        low = i >= n_up
        tf = T if low else (lambda s: s)
        zone = "lower" if low else "upper"
        z0 = L.z_seat + 6.0 + P.brackets.thickness if i >= n_up + 2 else L.z_brk    # bottom pair sits on the raised tabs
        items.append(Item(f"standoff_{i + 1}", tf(standoff(L, x, y, z0)), "steel", STEEL, "added", zone=zone, part_no="M5 threaded standoff"))
        hosts = [f"standoff_{i + 1}"] + (["lower_bracket"] if i >= n_up + 2 else [])
        items.append(Item(f"m5_housing_screw_{i + 1}", tf(button_screw(x, y, 0.0, 5.0, f.m5_head_dia, f.m5_head_height, f.m5_length)),
                          "steel", STEEL, "added", zone=zone, threads_into=hosts, part_no="ISO 7380-1 M5x20 black"))
    k = 0
    for x, y in L.clamp_screws:
        k += 1
        items.append(Item(f"m5_clamp_screw_{k}", button_screw(x, y, L.z_brk, 5.0, f.m5_head_dia, f.m5_head_height, 12.0),
                          "steel", STEEL, "added", threads_into=["seat_cover"], part_no="ISO 7380-1 M5x12"))
    low1 = [(sx * (f.low_x - 26.0), L.lower_screws[1][1]) for sx in (-1, 1)]
    for x, y in L.lower_clamp + low1:
        k += 1
        items.append(Item(f"m5_clamp_screw_{k}", T(button_screw(x, y, L.z_brk, 5.0, f.m5_head_dia, f.m5_head_height, 12.0)),
                          "steel", STEEL, "added", zone="lower", threads_into=["seat_cover"], part_no="ISO 7380-1 M5x12"))
    z_fl = L.z_lcd0 - P.brackets.lcd_bracket_t
    for i, (x, y) in enumerate(L.m4_screws):
        items.append(Item(f"m4_lcd_screw_{i + 1}", button_screw(x, y, z_fl, 4.0, f.m4_head_dia, f.m4_head_height, f.m4_length, toward=+1),
                          "steel", STEEL, "added", threads_into=["upper_housing"], part_no="ISO 7380-1 M4x8"))
    items += [
        Item("seat_cover", seat_cover(L), "oem", GREY, "oem"),
        Item("seat_cushion", seat_cushion(L), "oem", (0.16, 0.16, 0.17), "oem"),
        Item("yellow_strip", yellow_strip(L), "oem", YELLOW, "oem"),
        Item("hinge_arms", hinge_arms(L), "oem", GREY, "oem"),
        Item("hinge_bracket", hinge_bracket(L), "oem", (0.72, 0.73, 0.75), "oem"),   # dark blue in the SOW CAD; bare metal in the photos
    ]
    # Alternative loom routing seen on the studio unit; rendered for the studio photos only, not exported or weighed.
    variants = {"cable_studio": Item("cable_studio", T(cable_studio_flat(L)), "datasheet", STEEL, "variant", zone="lower", mass_g=0.0)}
    L.variants = variants
    return L, items
