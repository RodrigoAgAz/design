# Dimensions

Generated from `cad/params.yaml` by `python build.py`. Frame: origin at the centre of the display window, X right, Y up,
Z toward the viewer, seat stowed. `spread` is the half-range between independent views or the stated measurement uncertainty.
Views: A = studio frontal exposure, B = studio three-quarter exposure, P14 = in-cab photo_14, L9 = SOW p.9 layout, S10 = SOW p.10 profile.

| Parameter | Value | Unit | Source | Views | +/- | Checked | Basis |
|---|---|---|---|---|---|---|---|
| `sow.added_depth` | 24.0 | mm | SOW |  |  | yes | p.9 text and p.10 callout, 'approximately 24mm'. Housing is 61-63 px thick on p.10. This is the SOW design value and is recorded only; the model uses housing.depth, measured from photo B. |
| `sow.housing_screw_count` | 6 | count | SOW |  |  | yes | p.8 text and render: 2 top, 2 mid, 2 low. As-built has 9 (see fasteners.as_built_count). |
| `sow.clamp_fixing_count` | 6 | count | SOW |  |  | yes | p.9: main bracket clamped to the seat back with six M5. Only two are visible on p.9 (blue dots); the other four are behind the LCD. |
| `sow.lcd_bracket_screw_count` | 4 | count | SOW |  |  | yes | p.9: four M4 into tapped holes, two per purple bracket. |
| `sow.glass_thickness` | 3.0 | mm | SOW |  |  | yes | p.6 item 30 and p.10 table: 3.0 mm, IK08. |
| `sow.display_diagonal_in` | 13.3 | in | SOW |  |  | yes | p.10 table: 13.3 in, 1920x1080, 900 nit. |
| `scale.window_w` | 293.76 | mm | DATASHEET |  |  | yes | Visible window taken as the 13.3in FHD active area. Tested three ways: L9 screw layout matches photos to 1-2 mm at this scale; M5 heads read 9.2-9.5 mm in A (ISO 7380: 9.5); L9 LCD frame reads 308.1 x 182.8 mm vs 307.6 x 183.05 datasheet. Residual scale uncertainty +1.5 / -0.5 %. |
| `scale.window_h` | 165.24 | mm | DATASHEET |  |  | yes | 1080 x 0.153 mm. Rectified window aspect: A 1.804 before pitch correction, P14 1.787. |
| `lcd.outline_w` | 307.6 | mm | DATASHEET |  |  | yes | Microtech MTF133FD16A-V1 class (distributor listing). L9 frame measures 308.1. |
| `lcd.outline_h` | 183.05 | mm | DATASHEET |  |  | yes | Same. L9 frame measures 182.8. |
| `lcd.thickness` | 5.5 | mm | DATASHEET |  |  | yes | Same listing. Not checkable from the references. |
| `lcd.mass` | 420.0 | g | ASSUMED |  |  | no | Not listed. Typical 13.3in open-frame high-bright module 350-500 g. |
| `lcd.outline_offset_y` | -0.8 | mm | SOW |  |  | yes | L9: frame bottom bezel 12 px, top 10 px, so the outline centre sits 0.8 mm below the active centre. |
| `lcd.tail_w` | 272.5 | mm | SOW |  |  | yes | L9 orange strip under the LCD, 342 px. Taken as the LCD's own LED/source strip. |
| `lcd.tail_h` | 11.0 | mm | SOW |  |  | yes | L9: 14 px. |
| `compute.board_w` | 85.0 | mm | DATASHEET |  |  | yes | AAEON UP TWLS, Mouser + AAEON spec pages. |
| `compute.board_d` | 56.0 | mm | DATASHEET |  |  | yes | Same. |
| `compute.height` | 25.13 | mm | DATASHEET |  |  | yes | Overall height incl. I/O and cooler (trade press quoting AAEON). AAEON drawing not retrieved. |
| `compute.mass` | 150.0 | g | DATASHEET |  |  | yes | Net weight 0.15 kg. |
| `compute.centre_x` | -20.0 | mm | ASSUMED |  |  | no | Not shown anywhere in the references. Placed in the lower panel because L9 shows no room for it behind or below the LCD and photo_03 shows the lower panel fitted as a separate electronics cover with the cable exit. |
| `compute.centre_y_flat` | -250.0 | mm | ASSUMED |  |  | no | Lower-panel flat coordinate; between the split and the yellow bracket. |
| `fasteners.as_built_count` | 9 | count | PHOTO | A, B, P14, photo_03, photo_11 | 0 | yes | 3 top, 2 mid, 4 on the lower panel. Six coincide with the SOW positions; top-centre and the lower panel's upper pair were added when the housing became two parts. |
| `fasteners.m5_head_dia` | 9.5 | mm | STANDARD |  |  | yes | ISO 7380-1 M5 dk max. Measured 9.2-9.5 in A, 9.3-10.0 in P14. |
| `fasteners.m5_head_height` | 2.75 | mm | STANDARD |  |  | yes | ISO 7380-1 M5 k max. Heads stand proud: triangulated head centroids are 1.5 mm in front of the window plane. |
| `fasteners.m5_clearance` | 5.5 | mm | STANDARD |  |  | yes | ISO 273 medium. |
| `fasteners.m5_length` | 20.0 | mm | ASSUMED |  |  | no | Reaches a standoff on the bracket through the front wall and boss. |
| `fasteners.m4_head_dia` | 7.6 | mm | STANDARD |  |  | yes | ISO 7380-1 M4 dk max. |
| `fasteners.m4_head_height` | 2.2 | mm | STANDARD |  |  | yes | ISO 7380-1 M4 k max. |
| `fasteners.m4_clearance` | 4.5 | mm | STANDARD |  |  | yes | ISO 273 medium. |
| `fasteners.m4_tap_drill` | 3.3 | mm | STANDARD |  |  | yes | ISO 2306 M4x0.7. |
| `fasteners.m4_length` | 8.0 | mm | ASSUMED |  |  | no | Flange 2 mm + 6 mm engagement in ABS. |
| `fasteners.insert_od` | 8.0 | mm | ASSUMED |  |  | no | SOW: 'threaded inserts on internal aluminium support brackets'. Type unknown; modelled as M5 threaded standoffs. |
| `fasteners.top_x` | 136.1 | mm | PHOTO | A+B, P14 | 0.4 | yes | Half-spacing of top L/R screws. L9: 134.5. |
| `fasteners.top_y` | 100.5 | mm | PHOTO | A+B, P14 | 0.3 | yes | All three top screws. L9: 99.4. |
| `fasteners.mid_x` | 110.5 | mm | PHOTO | A+B, P14 | 0.5 | yes | L9: 109.3. |
| `fasteners.mid_y` | -174.0 | mm | PHOTO | A+B, P14 | 0.5 | yes | L9: -172. |
| `fasteners.low_x` | 113.3 | mm | PHOTO | A+B, P14 | 1.5 | yes | Both lower-panel pairs. L9 (bottom pair only): 109.3. |
| `fasteners.low1_s` | 39.5 | mm | PHOTO | A+B, P14 | 1.0 | yes | Distance below the split line, along the lower panel face. Not in the SOW design. |
| `fasteners.low2_s` | 110.6 | mm | PHOTO | A+B, P14 | 2.0 | yes | Same, bottom pair. L9 projects to 104.5 below the split. |
| `housing.upper_half_width` | 173.2 | mm | PHOTO | A, B, P14 | 2.0 | yes | Half-width; full width 346.4. A silhouette is +/-172.2 apparent and belongs to the wall's front edge (about 6 mm behind the face), giving 173.2. B's visible side wall then implies either 27 mm depth or about 2 mm of draft; neither is modelled. P14 171-173 apparent. |
| `housing.top_y` | 117.0 | mm | PHOTO | A, P14 | 1.4 | yes | Housing top edge. A gives 117.7, P14 gives 115.0 after depth correction. A is weighted more because its camera is the better determined. The active area starts 34.4 mm below the top edge. |
| `housing.split_y` | -196.0 | mm | PHOTO | A, B, P14 | 0.3 | yes | Split line centre. A -196.0, B -196.0, P14 -196.2. Top-to-split 313.5. |
| `housing.waist_y` | -62.0 | mm | PHOTO | A, P14 | 5.0 | yes | Where the inward taper starts; the transition is blended so the exact start is soft. |
| `housing.split_half_width` | 140.4 | mm | PHOTO | A, P14 | 2.0 | yes | Upper housing half-width at the split. A 139.6 apparent; taper 0.243 per side in A, 0.26 in P14. |
| `housing.upper_corner_r` | 25.0 | mm | PHOTO | A | 5.0 | yes | Silhouette inset 4 mm at 11 mm below the top edge. |
| `housing.waist_blend_r` | 60.0 | mm | ASSUMED |  |  | no | Taper start looks blended, not creased; radius is a visual estimate. |
| `housing.lower_top_half_width` | 138.0 | mm | PHOTO | A, P14 | 2.0 | yes | A 138.5 apparent just below the split; two pixel-level render checks (mine and the reviewer's) then trimmed it. Full width 276. |
| `housing.lower_bottom_half_width` | 131.0 | mm | PHOTO | A, P14 | 3.0 | yes | A 130.5 apparent near the bottom. P14 reads 3 mm narrower still on its left edge. |
| `housing.lower_height` | 170.0 | mm | PHOTO | A, P14 | 4.0 | yes | Developed height of the lower panel along its face. A puts the bottom edge at about 171; P14 reads 4-5 mm shorter but its camera distance is not recoverable (PnP is flat from f = 1300 to 4900 px). |
| `housing.lower_corner_r` | 18.0 | mm | PHOTO | A | 5.0 | yes | Visual estimate from the rectified view. |
| `housing.lower_tilt_deg` | 7.5 | deg | PHOTO | A+B | 2.5 | yes | Lower panel face tilts back from the split. Triangulated screw depths: z = -3.1 at 39 mm and -13.7 at 110 mm below the split. A plane hinged at the split fits at 7.2 deg; the two screw rows alone give 8.6 deg; S10 shows 12 deg between the seat's two segments with the bend centred ~35 mm lower. Plausible range 7-12 deg. Modelled as one plane. |
| `housing.split_gap` | 1.0 | mm | PHOTO | A, B | 0.5 | yes | Dark groove width between the two radiused edges. |
| `housing.depth` | 27.0 | mm | PHOTO | B | 3.0 | yes | As-built depth of both housings. The side wall visible in B solves to 27.2 mm for the measured width; an independent review of the same photo read about 30. The SOW CAD is 24.0 (S10: 62 px at 0.387 mm/px). One view only: a base flare or a shadow line could also explain it. A and P14 cannot discriminate. |
| `housing.front_wall` | 2.5 | mm | ASSUMED |  |  | no | Not visible. Machined ABS; must leave room for 3 mm glass + 5.5 mm LCD + bracket within 24 mm. |
| `housing.side_wall` | 4.0 | mm | ASSUMED |  |  | no | Not visible. |
| `housing.edge_fillet` | 8.0 | mm | PHOTO | B | 3.0 | yes | Front perimeter radius. In B the flat face ends at x = 167.5 and the base solves to 175.2. |
| `housing.bezel_w` | 4.0 | mm | PHOTO | A, B | 1.0 | yes | Shaded band around the window: lit on the left, shadowed on the right in both exposures. |
| `housing.bezel_depth` | 1.0 | mm | PHOTO | A, B | 1.5 | yes | From the band's apparent width difference left vs right in B. Poorly conditioned. |
| `housing.sensor_y` | -118.3 | mm | PHOTO | A+B, P14 | 0.8 | yes | On the centreline, 35.7 mm below the active area. A+B -117.7, P14 -119.3. |
| `housing.sensor_dia` | 5.0 | mm | PHOTO | A, B, P14 | 0.9 | yes | 4.7 (A), 5.7 (B), 4.0 (P14). |
| `housing.cable_exit_dia` | 15.0 | mm | PHOTO | P14, photo_03 | 3.0 | yes | Circular connector with a metal ring on the lower panel's right-hand wall; size scaled against the adjacent screw head. |
| `housing.cable_exit_s` | 140.0 | mm | PHOTO | P14, photo_03 | 4.0 | yes | Distance below the split. Connector axis is 23 mm below the bottom-right screw in P14 and photo_03. In A the loom instead appears at the lower-left corner: the two units differ, or the cable was re-routed. |
| `seat.half_width_upper` | 199.5 | mm | SOW |  |  | yes | L9: 500 px. Overall 399 mm. |
| `seat.half_width_lower` | 150.6 | mm | SOW |  |  | yes | L9: 377-379 px. Overall 301 mm. |
| `seat.top_y` | 145.6 | mm | SOW |  |  | yes | L9 outline top. |
| `seat.bottom_y` | -376.3 | mm | SOW |  |  | yes | L9 outline bottom; A shows the shell bottom at -378 apparent. Overall cover length 522 (L9) vs 521 (S10). |
| `seat.shoulder_y_start` | -82.0 | mm | SOW |  |  | yes | L9: outline starts narrowing. |
| `seat.shoulder_y_end` | -241.0 | mm | SOW |  |  | yes | L9: reaches the lower width. |
| `seat.cover_roll_upper` | 18.0 | mm | PHOTO | A, B | 6.0 | yes | How far the cover's edge rolls in between its widest section and the mounting face. Grey rim visible around the housing is 16-18 mm apparent in A. |
| `seat.cover_roll_depth` | 24.0 | mm | PHOTO | A, B | 8.0 | yes | Depth over which the roll happens. The yellow strip and the rim above the housing face the camera in A and B although the camera is below them, so the roll is front-facing, not a slab side. |
| `seat.cover_depth` | 50.0 | mm | ASSUMED |  |  | no | Depth of the grey cover behind the mounting face; S10 gives 71-79 mm for cover plus cushion. |
| `seat.total_thickness` | 75.0 | mm | SOW |  |  | yes | S10 / p.9 side profile: 168-188 px at 0.4215 mm/px. |
| `seat.bend_deg_sow` | 12.0 | deg | SOW |  |  | yes | S10: 9.9 + 1.9 deg between the two stowed-face segments (existing-seat profile gives 12.3). The model uses housing.lower_tilt_deg instead so the lower panel seats flat; this number is recorded, not used. |
| `seat.hinge_y` | -356.0 | mm | SOW |  |  | yes | S10: pivot hex centre, 476 mm below the housing top along the face. +/- 10 mm. |
| `seat.hinge_z` | -125.0 | mm | SOW |  |  | yes | S10: pivot centre 323 px behind the extended front-face line. +/- 10 mm. |
| `seat.deploy_angle` | 90.0 | deg | ASSUMED |  |  | no | Stowed to seat-down rotation; nominal. |
| `seat.yellow_half_len` | 129.0 | mm | PHOTO | A, B | 5.0 | yes | Yellow strip half-length; 249 mm apparent in A at about 40 mm behind the face. B puts it 20-30 mm behind the rim, between the black corner pads. |
| `seat.compute_pocket_depth` | 2.0 | mm | ASSUMED |  |  | no | Relief in the OEM cover so the 25.13 mm compute module clears. With the 27 mm photo-derived depth only 0.6 mm is needed; with the SOW's 24 mm it would be 3.6 mm. Not evidenced. |
| `brackets.thickness` | 3.0 | mm | ASSUMED |  |  | no | Not measurable. Drives ~40 % of the bracket mass. |
| `brackets.main_half_w` | 128.5 | mm | SOW |  |  | yes | L9 green plate, 322 px. |
| `brackets.main_bottom_y` | -180.8 | mm | SOW |  |  | yes | L9: lower tabs end at 424 px. An earlier reading (-189.5) had taken the video board's bottom edge for the bracket's; caught in review. |
| `brackets.main_top_y` | 107.3 | mm | SOW |  |  | yes | L9 top tabs. |
| `brackets.main_tab_half_w` | 150.0 | mm | SOW |  |  | yes | L9 top tabs outer edge (376 px overall). |
| `brackets.main_tab_h` | 16.7 | mm | SOW |  |  | yes | L9: 21 px. |
| `brackets.clamp_x` | 110.0 | mm | SOW |  |  | yes | L9 blue dots at +/-110, y = -151.6. Read as clamp fixings; could be something else. |
| `brackets.clamp_y_low` | -151.6 | mm | SOW |  |  | yes | L9. The other two rows are hidden behind the LCD and are placed by assumption. |
| `brackets.lcd_bracket_w` | 11.2 | mm | SOW |  |  | yes | L9 purple strip, 14 px. |
| `brackets.lcd_bracket_len` | 150.0 | mm | SOW |  |  | yes | L9: 188 px. |
| `brackets.lcd_bracket_t` | 2.0 | mm | ASSUMED |  |  | no | Typical sheet. |
| `brackets.lower_plate_half_w` | 96.5 | mm | SOW |  |  | yes | L9 yellow plate, 242 px. |
| `brackets.lower_plate_h` | 69.0 | mm | SOW |  |  | yes | L9: 86 px. |
| `brackets.lower_tab_half_w` | 122.0 | mm | SOW |  |  | yes | L9 end tabs reach 118; widened 4 mm to carry the as-built screw position. |
| `brackets.lower_tab_h` | 51.0 | mm | SOW |  |  | yes | L9: 64 px. |
| `brackets.lower_slot_len` | 80.0 | mm | SOW |  |  | yes | L9 central obround, about 100 px. |
| `brackets.lower_slot_w` | 31.0 | mm | SOW |  |  | yes | L9: about 39 px. |
| `brackets.lower_centre_s` | 119.0 | mm | SOW |  |  | yes | L9 plate centre is 119.6 below the split in projection. |
| `boards.led_driver_w` | 125.0 | mm | SOW |  |  | yes | L9 orange rectangle, 157 px. |
| `boards.led_driver_h` | 19.0 | mm | SOW |  |  | yes | L9: 24 px. |
| `boards.led_driver_cx` | 74.3 | mm | SOW |  |  | yes | L9. |
| `boards.led_driver_cy` | -123.4 | mm | SOW |  |  | yes | L9. |
| `boards.adb_w` | 113.0 | mm | SOW |  |  | yes | L9 dark-green PCB, about 142 px; edges read by eye, +/- 3 mm. |
| `boards.adb_h` | 55.0 | mm | SOW |  |  | yes | L9: about 69 px. |
| `boards.adb_cx` | 18.8 | mm | SOW |  |  | yes | L9. |
| `boards.adb_cy` | -163.5 | mm | SOW |  |  | yes | L9. Connectors face down toward the lower panel. |
| `boards.lcd_bracket_hole_pitch` | 99.8 | mm | SOW |  |  | yes | L9: the two holes on each purple bracket are 125 px apart. |
| `boards.sensor_pcba_w` | 40.0 | mm | ASSUMED |  |  | no | SOW p.11 shows an 'LED dimmer + seat detection' module fed by the light sensor, and p.13 prices a custom PCBA. Assumed to be one board behind the sensor window; size is a guess. |
| `boards.sensor_pcba_h` | 22.0 | mm | ASSUMED |  |  | no | Same. |
| `boards.pcb_t` | 1.6 | mm | STANDARD |  |  | yes | Standard FR4. |
| `boards.component_h` | 8.0 | mm | ASSUMED |  |  | no | Tallest part on a driver board. |
| `boards.standoff_h` | 4.0 | mm | ASSUMED |  |  | no | Bosses on the housing's inner face (SOW: tapped holes on the inner face). |
| `boards.led_driver_mass` | 25.0 | g | ASSUMED |  |  | no | Typical. |
| `boards.adb_mass` | 60.0 | g | ASSUMED |  |  | no | Typical. |
| `ancillary_mass.dongle` | 30.0 | g | ASSUMED |  |  | no | USB 4G stick. |
| `ancillary_mass.dcdc` | 150.0 | g | ASSUMED |  |  | no | Potted 12/24 V automotive converter. |
| `ancillary_mass.cables` | 150.0 | g | ASSUMED |  |  | no | Internal looms, connector and sleeved tail. |
| `ancillary_mass.sensor_and_terminals` | 25.0 | g | ASSUMED |  |  | no | Light sensor PCB and two terminal blocks. |
| `density.abs` | 1.05 | g/cm3 | STANDARD |  |  | yes | Given in brief. |
| `density.al6082` | 2.7 | g/cm3 | STANDARD |  |  | yes | Given in brief. |
| `density.glass` | 2.5 | g/cm3 | STANDARD |  |  | yes | Given in brief. |
| `density.steel` | 7.85 | g/cm3 | STANDARD |  |  | yes | Fasteners. |
