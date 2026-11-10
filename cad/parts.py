"""Part builders for the RDS Orison seat display. Iteration 0: envelope-level geometry.

Frame (seat stowed, viewer facing the stowed seat): X right, Y up, Z toward the viewer.
Z = 0 is the OEM seat cover surface; the added housing occupies 0 <= Z <= sow.added_depth.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from build123d import (Axis, Box, Circle, Cylinder, Plane, Polygon, Pos, Rectangle,
                       RectangleRounded, Rot, SlotOverall, Spline, extrude, fillet, offset, sweep)

M5_MINOR = 4.134   # ISO 724 M5x0.8 internal minor diameter
M3_TAP = 2.5       # ISO 2306 M3x0.5 tap drill


@dataclass
class Item:
    name: str
    solid: object
    material: str            # abs | al6082 | glass | steel | datasheet | oem
    color: tuple
    group: str               # added | oem
    mass_g: float | None = None   # overrides volume x density
    threads_into: list = field(default_factory=list)  # parts this one is allowed to overlap


def prism(sketch, z0, z1):
    # dir is explicit: a clockwise polygon has a -Z normal and would otherwise extrude into the seat
    return Pos(0, 0, z0) * extrude(sketch, amount=z1 - z0, dir=(0, 0, 1))


def at(x, y, sketch):
    return Pos(x, y) * sketch


def cyl(x, y, dia, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(dia / 2, z1 - z0)


class Layout:
    """All derived positions, computed once from params so parts and checks agree."""

    def __init__(self, P):
        h, s, lcd, f = P.housing, P.sow, P.lcd, P.fasteners
        self.P = P
        self.D = s.added_depth
        self.y_split_lo = h.lower_height
        self.y_split_up = h.lower_height + h.split_gap
        self.y_top = self.y_split_up + h.top_to_split
        self.y_waist = self.y_top - h.waist_start_below_top
        self.y_act_top = self.y_top - h.display_top_below_top
        self.y_act_c = self.y_act_top - lcd.active_h / 2
        self.y_lcd_c = self.y_act_c - lcd.active_offset_down
        self.y_sensor = self.y_act_top - lcd.active_h - h.sensor_below_display
        self.glass_w = lcd.active_w + 2 * h.glass_border_side
        self.glass_h = lcd.active_h + 2 * h.glass_border_tb
        # Z stack, front to back
        self.z_glass_seat = self.D - (s.glass_thickness + h.glass_recess_extra)
        self.z_lcd_front = self.z_glass_seat - h.lcd_glass_gap
        self.z_lcd_back = self.z_lcd_front - lcd.thickness
        self.z_floor = self.D - h.front_wall
        self.z_cbore = self.D - 3.0                      # counterbore floor: head sits 0.25 mm sub-flush
        self.y_band = self.y_lcd_c - lcd.outline_h / 2 - 0.5 - 12.0   # bottom of the thick display frame
        # Fastener pattern (brief: 3 across the top, 2 near the split, 2 x 2 on the lower panel)
        yt = self.y_top - h.screw_edge_inset
        self.upper_screws = [(-140.0, yt), (0.0, yt), (140.0, yt),
                             (-110.0, self.y_split_up + 14.0), (110.0, self.y_split_up + 14.0)]
        self.lower_screws = [(-100.0, 35.0), (100.0, 35.0), (-100.0, 135.0), (100.0, 135.0)]
        self.clamp_screws = [(x, y) for x in (-120.0, 120.0)
                             for y in (self.y_split_up + 44.0, self.y_lcd_c - 20.0, self.y_top - 45.0)]
        self.lower_clamp_screws = [(-60.0, 85.0), (60.0, 85.0)]
        x_m4 = lcd.outline_w / 2 + 8.2
        self.m4_screws = [(sx * x_m4, self.y_lcd_c + sy * 60.0) for sx in (-1, 1) for sy in (-1, 1)]

    # 2D outlines -----------------------------------------------------------
    def upper_outline(self):
        h = self.P.housing
        a, b = h.upper_width / 2, h.lower_width / 2
        face = Polygon((-a, self.y_top), (a, self.y_top), (a, self.y_waist), (b, self.y_split_up),
                       (-b, self.y_split_up), (-a, self.y_waist), align=None)
        return fillet(face.vertices().group_by(Axis.Y)[-1], h.upper_corner_r)

    def lower_outline(self):
        h = self.P.housing
        a, b = h.lower_width / 2, h.lower_bottom_width / 2
        face = Polygon((-a, self.y_split_lo), (a, self.y_split_lo), (b, 0), (-b, 0), align=None)
        return fillet(face.vertices().group_by(Axis.Y)[0], h.lower_corner_r)


# --- machined ABS -----------------------------------------------------------

def _screw_hole(L, x, y):
    f = L.P.fasteners
    return cyl(x, y, f.m5_head_dia + 1.0, L.z_cbore, L.D) + cyl(x, y, f.m5_clearance, 0, L.z_cbore)


def upper_housing(L):
    P, h, lcd, b = L.P, L.P.housing, L.P.lcd, L.P.boards
    outline = L.upper_outline()
    inner = offset(outline, amount=-h.side_wall)
    body = prism(outline, 0, L.D)
    body = fillet(body.edges().group_by(Axis.Z)[-1], h.edge_fillet)
    body -= prism(inner, 0, L.z_lcd_back)                                    # rear cavity
    low = inner & at(0, (L.y_split_up + L.y_band) / 2, Rectangle(600, L.y_band - L.y_split_up))
    body -= prism(low, L.z_lcd_back, L.z_floor)                              # deep pocket for the boards
    body -= prism(at(0, L.y_lcd_c, Rectangle(lcd.outline_w + 1, lcd.outline_h + 1)), L.z_lcd_back, L.z_glass_seat)
    body -= prism(at(0, L.y_act_c, RectangleRounded(L.glass_w + 0.4, L.glass_h + 0.4, 2.0)), L.z_glass_seat, L.D)
    body -= cyl(0, L.y_sensor, h.sensor_dia, L.z_floor, L.D)
    for x, y in L.upper_screws[3:]:                                          # bosses where the floor is thin
        body += cyl(x, y, 14.0, L.z_lcd_back, L.z_floor)
    for cx, cy, w, hh in board_rects(L):                                     # board standoffs, M3 tapped
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = cx + sx * (w / 2 - 4), cy + sy * (hh / 2 - 4)
                body += cyl(x, y, 6.0, L.z_floor - b.standoff_h, L.z_floor)
                body -= cyl(x, y, M3_TAP, L.z_floor - b.standoff_h, L.z_floor + 1.5)
    for x, y in L.upper_screws:
        body -= _screw_hole(L, x, y)
    for x, y in L.m4_screws:                                                 # M4 tapped, blind
        body -= cyl(x, y, P.fasteners.m4_tap_drill, L.z_lcd_back, L.z_lcd_back + 7.0)
    body -= Pos(0, L.y_split_up + h.side_wall / 2, 5) * Box(30, h.side_wall + 2, 10)   # loom pass to lower panel
    return body


def lower_panel(L):
    h = L.P.housing
    outline = L.lower_outline()
    inner = offset(outline, amount=-h.side_wall)
    body = prism(outline, 0, L.D)
    body = fillet(body.edges().group_by(Axis.Z)[-1], h.edge_fillet)
    body -= prism(inner, 0, L.z_floor)
    for x, y in L.lower_screws:
        body += cyl(x, y, 14.0, L.z_lcd_back, L.z_floor)
    for x, y in L.lower_screws:
        body -= _screw_hole(L, x, y)
    body -= Pos(0, L.y_split_lo - h.side_wall / 2, 5) * Box(30, h.side_wall + 2, 10)
    x_exit = h.lower_bottom_width / 2                                        # cable exit through the right-hand wall
    body -= Pos(x_exit, 30, 9) * Rot(0, 90, 0) * Cylinder(h.cable_exit_dia / 2, 30)
    return body


# --- display stack ----------------------------------------------------------

def cover_glass(L):
    g = at(0, L.y_act_c, RectangleRounded(L.glass_w, L.glass_h, 2.0))
    return prism(g, L.D - L.P.sow.glass_thickness, L.D)


def lcd_module(L):
    lcd = L.P.lcd
    body = prism(at(0, L.y_lcd_c, Rectangle(lcd.outline_w, lcd.outline_h)), L.z_lcd_back, L.z_lcd_front)
    # eDP / backlight FPC tail folded onto the rear, bottom edge
    tail = Pos(40, L.y_lcd_c - lcd.outline_h / 2 + 12, L.z_lcd_back - 0.75) * Box(60, 14, 1.5)
    return body + tail


def lcd_bracket(L, side):
    br, lcd = L.P.brackets, L.P.lcd
    x_in = lcd.outline_w / 2 - 4.3
    xc = side * (x_in + br.lcd_bracket_w / 2)
    body = Pos(xc, L.y_lcd_c, L.z_lcd_back - br.lcd_bracket_t / 2) * Box(br.lcd_bracket_w, lcd.outline_h - 20, br.lcd_bracket_t)
    for x, y in L.m4_screws:
        if x * side > 0:
            body -= cyl(x, y, L.P.fasteners.m4_clearance, L.z_lcd_back - br.lcd_bracket_t, L.z_lcd_back)
    return body


# --- aluminium brackets -----------------------------------------------------

def main_bracket(L):
    t = L.P.brackets.thickness
    outline = offset(offset(L.upper_outline(), amount=-L.P.housing.side_wall), amount=-1.0)
    window = at(0, (L.y_split_up + 34 + L.y_top - 35) / 2, RectangleRounded(210, L.y_top - L.y_split_up - 69, 8))
    body = prism(outline - window, 0, t)
    for x, y in L.clamp_screws:
        body -= cyl(x, y, L.P.fasteners.m5_clearance, 0, t)
    return body


def lower_bracket(L):
    br = L.P.brackets
    t = br.thickness
    body = prism(at(0, 85, Rectangle(230, 120)), 0, t)
    for sx in (-1, 1):                                                       # folded ends
        body += Pos(sx * (115 - t / 2), 85, t + br.lower_fold_h / 2) * Box(t, 120, br.lower_fold_h)
    body -= prism(at(0, 85, SlotOverall(br.lower_slot_len, br.lower_slot_w)), 0, t)
    for x, y in L.lower_clamp_screws:
        body -= cyl(x, y, L.P.fasteners.m5_clearance, 0, t)
    return body


def insert(L, x, y):
    """M5 threaded standoff fixed to a bracket; the housing lands on its top face."""
    t = L.P.brackets.thickness
    return cyl(x, y, L.P.fasteners.insert_od, t, L.z_lcd_back) - cyl(x, y, M5_MINOR, t, L.z_lcd_back)


# --- fasteners --------------------------------------------------------------

def button_screw(x, y, z_seat, dia, head_dia, head_h, length, toward=-1):
    """ISO 7380 button head seated on z_seat; shank runs toward -Z (default) or +Z."""
    if toward < 0:
        return cyl(x, y, head_dia, z_seat, z_seat + head_h) + cyl(x, y, dia, z_seat - length, z_seat)
    return cyl(x, y, head_dia, z_seat - head_h, z_seat) + cyl(x, y, dia, z_seat, z_seat + length)


# --- electronics ------------------------------------------------------------

def board_rects(L):
    """(cx, cy, w, h) for the ADB/video board and the LED driver, below the display."""
    b = L.P.boards
    y_adb = L.y_band - 4 - b.adb_h / 2
    y_led = L.y_band - 14 - b.led_driver_h / 2
    return [(-30 - b.adb_w / 2, y_adb, b.adb_w, b.adb_h), (30 + b.led_driver_w / 2, y_led, b.led_driver_w, b.led_driver_h)]


def board(L, cx, cy, w, h):
    b = L.P.boards
    z1 = L.z_floor - b.standoff_h
    z0 = z1 - b.pcb_t
    pcb = prism(at(cx, cy, Rectangle(w, h)), z0, z1)
    parts = prism(at(cx, cy, Rectangle(w - 16, h - 16)), z0 - b.component_h, z0)
    return pcb + parts


def box_at(x, y, z0, w, h, d):
    return Pos(x, y, z0 + d / 2) * Box(w, h, d)


def cable_tail(L):
    h = L.P.housing
    x0 = h.lower_bottom_width / 2 - 2
    path = Spline((x0, 30, 9), (x0 + 35, 28, 9), (x0 + 62, 5, 9), (x0 + 68, -40, 10))
    profile = Plane(origin=path @ 0, z_dir=path % 0) * Circle(h.cable_exit_dia / 2 - 1.0)
    return sweep(profile, path=path)


# --- OEM seat reference -----------------------------------------------------

def seat_shell(L):
    s = L.P.seat
    y0, y1 = -s.shell_margin_bottom, L.y_top + s.shell_margin_top
    face = at(0, (y0 + y1) / 2, RectangleRounded(s.shell_width, y1 - y0, 25))
    body = prism(face, -s.shell_thickness, 0)
    for x, y in L.clamp_screws + L.lower_clamp_screws:                       # threaded plugs
        body -= cyl(x, y, M5_MINOR, -15, 0)
    return body


def seat_cushion(L):
    s = L.P.seat
    y0, y1 = -s.shell_margin_bottom, L.y_top + s.shell_margin_top
    face = at(0, (y0 + y1) / 2, RectangleRounded(s.shell_width, y1 - y0, 40))
    return prism(face, -s.shell_thickness - s.cushion_thickness, -s.shell_thickness)


def yellow_strip(L):
    s = L.P.seat
    y1 = L.y_top + s.shell_margin_top
    return Pos(0, y1 - 5, 0.5) * Box(s.shell_width - 60, 10, 1.0)


def hinge_bracket(L):
    s = L.P.seat
    pin = Pos(0, s.hinge_up, s.hinge_out) * Rot(0, 90, 0) * Cylinder(6, s.shell_width + 30)
    cheeks = [Pos(sx * (s.shell_width / 2 + 9), s.hinge_up + 15, s.hinge_out) * Box(6, 70, 40) for sx in (-1, 1)]
    return pin + cheeks[0] + cheeks[1]


# --- assembly ---------------------------------------------------------------

BLACK, GREY, YELLOW = (0.06, 0.06, 0.07), (0.55, 0.56, 0.58), (0.95, 0.80, 0.10)
GREEN, PURPLE, ORANGE, STEEL = (0.20, 0.65, 0.25), (0.55, 0.30, 0.70), (0.95, 0.55, 0.10), (0.15, 0.15, 0.16)


def build_items(P):
    L = Layout(P)
    f, b, am = P.fasteners, P.boards, P.ancillary_mass
    items = [
        Item("upper_housing", upper_housing(L), "abs", BLACK, "added"),
        Item("lower_panel", lower_panel(L), "abs", BLACK, "added"),
        Item("cover_glass", cover_glass(L), "glass", (0.02, 0.02, 0.03), "added"),
        Item("lcd_module", lcd_module(L), "datasheet", (0.3, 0.3, 0.35), "added", mass_g=P.lcd.mass),
        Item("lcd_bracket_L", lcd_bracket(L, -1), "al6082", PURPLE, "added"),
        Item("lcd_bracket_R", lcd_bracket(L, 1), "al6082", PURPLE, "added"),
        Item("main_bracket", main_bracket(L), "al6082", GREEN, "added"),
        Item("lower_bracket", lower_bracket(L), "al6082", YELLOW, "added"),
    ]
    (ax, ay, aw, ah), (lx, ly, lw, lh) = board_rects(L)
    items += [
        Item("adb_video_board", board(L, ax, ay, aw, ah), "datasheet", GREEN, "added", mass_g=b.adb_mass),
        Item("led_driver_board", board(L, lx, ly, lw, lh), "datasheet", ORANGE, "added", mass_g=b.led_driver_mass),
        Item("light_sensor_board", box_at(0, L.y_sensor, L.z_floor - 1.6, 15, 12, 1.6), "datasheet", GREEN, "added", mass_g=3.0),
        Item("dcdc_converter", box_at(-60, 85, L.z_floor - 15, 60, 45, 15), "datasheet", STEEL, "added", mass_g=am.dcdc),
        Item("usb_4g_dongle", box_at(60, 60, L.z_floor - 11, 88, 28, 11), "datasheet", (0.9, 0.9, 0.9), "added", mass_g=am.dongle),
        Item("terminal_driver_skip", box_at(60, 115, L.z_floor - 10, 10.2, 8, 10), "datasheet", GREEN, "added", mass_g=(am.sensor_and_terminals - 3) / 2),
        Item("terminal_trip_start", box_at(75, 115, L.z_floor - 10, 10.2, 8, 10), "datasheet", GREEN, "added", mass_g=(am.sensor_and_terminals - 3) / 2),
        Item("cable_tail", cable_tail(L), "datasheet", STEEL, "added", mass_g=am.cables),
    ]
    for i, (x, y) in enumerate(L.upper_screws + L.lower_screws):
        items.append(Item(f"insert_{i + 1}", insert(L, x, y), "steel", STEEL, "added"))
        items.append(Item(f"m5_housing_screw_{i + 1}",
                          button_screw(x, y, L.z_cbore, 5.0, f.m5_head_dia, f.m5_head_height, f.m5_length),
                          "steel", STEEL, "added", threads_into=[f"insert_{i + 1}"]))
    t = P.brackets.thickness
    for i, (x, y) in enumerate(L.clamp_screws + L.lower_clamp_screws):
        items.append(Item(f"m5_clamp_screw_{i + 1}",
                          button_screw(x, y, t, 5.0, f.m5_head_dia, f.m5_head_height, 12.0),
                          "steel", STEEL, "added", threads_into=["seat_shell"]))
    for i, (x, y) in enumerate(L.m4_screws):
        z_seat = L.z_lcd_back - P.brackets.lcd_bracket_t
        scr = button_screw(x, y, z_seat, 4.0, f.m4_head_dia, f.m4_head_height, f.m4_length, toward=+1)
        items.append(Item(f"m4_lcd_screw_{i + 1}", scr, "steel", STEEL, "added", threads_into=["upper_housing"]))
    items += [
        Item("seat_shell", seat_shell(L), "oem", GREY, "oem"),
        Item("seat_cushion", seat_cushion(L), "oem", (0.12, 0.12, 0.13), "oem"),
        Item("yellow_strip", yellow_strip(L), "oem", YELLOW, "oem"),
        Item("hinge_bracket", hinge_bracket(L), "oem", (0.1, 0.15, 0.5), "oem"),
    ]
    return L, items
