# Fidelity scorecard

**Bottom line.** The front outline of the housing is reconstructed to about ±2 mm on the upper part and
±3–4 mm on the lower panel (overall 346 × 484 mm), plus a scale uncertainty of up to +1.5 % on everything.
The fastener pattern is good to about ±1 mm on the upper housing and ±2–3 mm on the lower panel. Depth is
the weakest outside dimension: 27 ± 3 mm from one photo against the SOW's "approximately 24". The inside is
a plausible arrangement that agrees with the SOW's one layout picture in plan, with every depth, thickness
and internal feature inferred. The OEM seat is a reference prop, not a reconstruction. Where the compute
board sits is unknown.

An engineer comparing the frontal overlays would see small differences in the grey seat rim and lighting,
and little in the black housing. In the three-quarter view they would see at once that my seat body is
wrong (flank proportions, missing black corner pads, no headrest, lower end too slim), and that the screws
are plain discs without sockets.

## What the evidence base actually is

The pack looks like 19 photos. It holds far fewer independent views than that.

| View | Photos | What it is |
|---|---|---|
| A | 05, 07, 10, 13, 15, 18 | **One** studio frontal exposure with six screen images composited in (pixel difference outside the screen is exactly zero) |
| B | 01, 04, 06, 08, 09, 17 | **One** studio three-quarter exposure, same treatment |
| P14 | 14 | In-cab, near-frontal, sharp |
| – | 11, 03 | In-cab, partly occluded; used qualitatively only |
| – | 02, 19 | Steep or distant; qualitative only |
| – | 12, 16 | No use |

So "mean and spread over four or more independent photos", as the brief asked, was not possible. Spreads
in `dimensions.md` are between A, B and P14 where a feature is visible in more than one, and are otherwise
my stated measurement uncertainty. The studio and in-cab units also differ (cable routing at least), so
some of the spread is real unit-to-unit difference.

No photo carries EXIF. Focal length was solved on B (2063 px, about a 35 mm lens), assumed equal on A,
and is not recoverable on P14 (the fit is flat from 1300 to 4900 px).

## Scale: tested, not proven

The brief suggested taking the screen content as the 293.76 mm active area. The content is composited, so
that needed checking. No photo shows an active-area boundary directly: with the display off (photo_03) or
dark (photo_14) the window is black edge to edge. The support is indirect, from three checks:

1. SOW p.9's checkerboard is exactly 16:9 (368 × 207 px), giving 0.798 mm/px. At that scale its LCD frame
   is 308.1 × 182.8 mm, against 307.6 × 183.05 for the panel class I had identified from datasheets.
2. At that scale the four SOW screw positions on the main bracket land on the photo screws within 1–2 mm,
   and the two on the lower bracket within 4–6 mm, only if the photo window is 293.76 mm wide. This assumes
   the as-built kept the SOW's bracket positions, which the closeness of the fit supports but does not prove.
3. M5 button heads measure 9.2–9.5 mm in A and 9.3–10.0 mm in P14 (ISO 7380-1: 9.5 mm). One pixel is 5 %
   of a head, so this rules out a gross error, not a 2 % one.

Check 1 is internal to the SOW; only 2 and 3 tie the SOW's scale to the photos, and 2 carries the weight.
I put the scale at −0.5 / +2 %. The aperture is probably slightly larger than the active area, which would
make everything slightly bigger than I report.

One further caveat: SOW p.13 describes an interim unit built with the proof-of-concept electronics and a
lower-resolution display "to support sales pitches". The studio photos may show that unit. Its housing
agrees with the in-cab unit to 1–2 mm, so the mechanical reconstruction stands either way, but the panel
identification would then rest on the in-cab unit and the SOW layout only.

## Numbers

Model against photo, at each photo's recovered camera (`reports/outline_error.json`, `feature_error.json`):

| View | Housing outline, mean / p95 | Nine screws, rms / max | Sensor |
|---|---|---|---|
| A (studio frontal) | 1.5 / 4.6 mm | 0.9 / 1.4 mm | 0.9 mm |
| P14 (in-cab) | 2.4 / 4.9 mm | 1.3 / 2.7 mm | 0.2 mm |
| B (studio 3/4) | 3.5 / 8.6 mm | 1.7 / 2.6 mm | 1.5 mm |

Read the outline column with care. The metric searches ±7 mm either side of the model's silhouette for the
strongest photo edge, so it is capped at 7 mm, it sometimes locks onto the wrong edge, and it skips points
where the photo has no edge (up to 10 % of them). It ranks iterations; it is not an accuracy statement. A
row-by-row pixel comparison on A puts the housing's sides within 3 px (1.5 mm) and its top and bottom within
2–3 px. The screw figures are direct measurements and more trustworthy. In the `compare/` images the photo's
own screen content is pasted into the rendered window, so agreement inside the window means nothing, and
because the screws render as plain dark discs the edge images do not test them; `feature_error.json` does.

## Scorecard

| Feature | Confidence | Why |
|---|---|---|
| Scale | **Medium-high** | Supported indirectly to about ±2 %; see above |
| Upper housing outline | **High** | A and P14 agree to 1–2 mm; width 346.4 ± 4, height 312.5 ± 3. Corner radius (25 ± 5) and where the taper starts (± 5) are softer. P14 shows a lit bevel of about 5 mm along the top edge that the model's plain R8 does not reproduce |
| Split line | **High** | −196.0 in A and B, −196.2 in P14, all read in the window plane where camera error does not enter; ± 1 mm |
| Display window | **High** for size and position, **low** for construction | Position follows from the scale result. Whether the glass sits behind an ABS lip (as modelled) or in a front recess is not determinable; the 4 mm shaded band reads as a shallow bevel about 1 mm deep, ± 1.5 |
| Light sensor | **High** | On centre, 35.7 ± 0.8 mm below the active area, Ø5 ± 1 |
| Fastener pattern | **High** | Nine screws. Positions ± 1 mm on the upper housing, ± 2–3 mm on the lower panel (one pixel is 0.5 mm; reprojection residuals reach 1.4 mm in A and 2.7 mm in B and P14). Reconciled with the SOW: its six are four on the main bracket and two on the yellow bracket; top-centre and the lower panel's upper pair were added when the housing became two parts. Heads stand proud, which sits awkwardly with SOW item 13 ("no ... exposed fixings") |
| Lower panel outline | **Medium** | One good view (A). Width 276 ± 3, height 170 ± 4; P14 reads the bottom edge 4–5 mm higher and the left edge 3 mm narrower |
| Lower panel tilt | **Low-medium** | 7.5° modelled; plausible range 7–12°. Triangulated screw depths give 7.2° (plane hinged at the split) or 8.6° (two screw rows). The SOW profile shows 12° between the seat's two segments, with the bend centred some 35 mm lower. The real part may have a flat band then a steeper bend. My seat prop is bent to suit the panel, so its lower end is up to 13 mm from where the SOW profile puts it |
| Depth | **Low-medium** | Modelled at 27 mm from the side wall visible in B (27.2 by my solve; the independent reviewer read about 30). The SOW CAD is 24.0 and says "approximately 24mm". One photo, and a base flare or shadow line could mimic depth. A and P14 cannot discriminate. Plausible range 24–30 |
| Front edge radius | **Medium** | R8 ± 3 from B |
| Internal layout, in plan | **Medium** | Bracket outlines, board sizes and positions are scaled straight from SOW p.9, and that image's screws match the as-built to 1–4 mm. But it is a pre-build CAD screenshot of a one-piece design; the as-built internals are not shown anywhere |
| Internal layout, in depth | **Low** | Every Z dimension inside the housing is mine: wall thicknesses, boss heights, the glass/LCD stack, standoff lengths |
| Brackets | **Medium** outline, **low** detail | Outlines from SOW p.9. Thickness (3 mm) assumed, and it drives a 0.6 kg main bracket; fold details and lightening cut-outs are guesses. The SOW shows the main bracket's top as two corner tabs joined by a lower strip with no fastener; mine is one full-height band, because the as-built top-centre screw needs something under it. The two small tabs under the lower panel's upper screws are invented for the same reason. Which six M5 "clamp" the main bracket to the seat is my reading: I took the two blue dots on p.9 as two of them and assumed four more behind the LCD. The four screw heads on the green tabs could instead be read as fixings into the seat, in which case my clamp screws are wrong |
| Electronics placement | **Low** | LED and video boards follow SOW p.9. The orange strip under the LCD is modelled as a separate LED strip, on the SOW's statement that orange is the LED driver. The "LED dimmer + seat detection" module on the block diagram is assumed to be one small board behind the sensor window. Compute, DC/DC, 4G dongle and terminal blocks are placed where they fit, with no evidence; SOW p.9 shows nothing but the yellow bracket in the lower compartment |
| OEM seat | **Low** | Outline from SOW p.9 (which the photos confirm in silhouette); everything else is a prop. Hinge position ± 10 mm from the SOW side profile |
| Cable exit | **Medium** for P14 unit | Connector on the right-hand wall, 140 ± 4 mm below the split (23 mm below the bottom-right screw in P14 and photo_03; my first value was 14 mm too high). The studio unit instead has a thin loom at the bottom-left; both are modelled, the in-cab one is exported |

## Checks (`python build.py`, `reports/checks.json`)

- **Interference at nominal:** none (60 bodies; 27 declared thread engagements excluded).
- **Depth envelope:** every added part sits between the seat cover and the front face, except by design
  the proud screw heads, the clamp screws entering the seat, the cable, and the compute board. This check
  tests my model against my own modelled depth. It shows the parts I invented fit the space I gave them; it
  says nothing about the real unit.
- **Tightest clearances:** 0.2 mm LED strip to LCD, 0.3 mm LCD to side bracket leg, 0.6 mm glass to bracket,
  0.6 mm connector to its bore. Consequences of my assumed internals, not findings.
- **Compute board:** the UP TWLS is named in the task brief, not in the reference pack (the SOW says "Intel
  N100 (or similar)"). At 25.13 mm tall it does not fit the SOW's 24 mm at all. At my photo-derived 27 mm it
  misses by 0.6 mm behind a 2.5 mm wall, which I absorbed with a 2 mm relief in the OEM cover. If the
  as-built really is 27–28 mm deep rather than 24, fitting this board is a plausible reason why. That is a
  hypothesis.
- **Mass:** 2.79 kg added. Glass and LCD (0.84 kg) are reasonably grounded; the main bracket (0.6 kg) and
  housings (0.46 kg) depend on assumed thicknesses, and every electronics mass is a typical value. Honest
  range 2.2–3.3 kg.
- **Hinge moment:** 6.8 N·m with the seat down, 7.4 N·m peak at about 65°, and 2.9 N·m pulling the seat
  open when stowed, because the unit's centre of mass sits about 108 mm in front of the pivot. These scale
  directly with the assumed masses and with a pivot position good to ± 10 mm.
- **Does that explain a seat that will not self-return?** It is consistent with it. The SOW (item 11)
  promised the seat would "fold up automatically". Adding roughly 7 N·m to a mechanism presumably sized
  for the bare seat plus a margin is a credible cause. I have no spring rate or bare-seat mass, so I
  cannot show it, and friction or cable drag could equally be involved.
- **Fold sweep:** the added unit stays 24 mm inside the seat's own swept radius, so it adds no reach. It
  hangs about 30 mm below the seat when deployed. Cab clearance is not evaluated: there is no dimensioned
  cab geometry. Low confidence.

## What I could not determine, and what would close each gap

| Unknown | Single input that would settle it |
|---|---|
| Where the compute board is, and how it fits 24 mm | One photo of the unit opened up |
| Internal construction: glass mounting, wall thicknesses, bosses | The same photo, or the parts on a bench with calipers |
| True housing depth (24, 27 or 30 mm) and whether the walls are drafted | One caliper reading of the housing edge |
| Whether the studio unit is the interim (PoC-display) unit | Ask RDS, or read the label on the unit |
| Lower panel profile: single tilt or flat band plus bend | A side-on photo of the stowed seat, or a straightedge and feeler reading |
| Bracket thicknesses and real mass | Weigh the assembled unit; one caliper reading per bracket |
| Passenger skip button | Not visible in any photo. Ask RDS whether it was fitted |
| OEM seat geometry | A scan, or LEVC's seat-back CAD |
| Spring margin on the seat return | Bare-seat mass and the return torque at the hinge |
| Cab clearances through the fold | Three tape measurements in the cab: seat face to partition, to the buckle, to the floor |
| P14 camera distance | The original file with EXIF |
| Exact panel part number | The label on the back of the LCD |

## Things in the brief that I checked and would correct

- "Flush black cover glass": the window is a framed aperture with a shaded 4 mm band; flush to within
  about 1 mm, but I cannot tell front-recessed glass from glass behind a lip.
- "Upper housing: 3 across the top and 2 near the split": correct. "Lower panel 2 × 2": correct.
- "Split line roughly 60–65 %" is right: 65 % (313 of 484 mm).
- "Approximately 24 mm" added depth: the one photo that shows the side wall reads 27 ± 3.
- Cross-check figures: upper width 345 (mine 346.4), lower 275 (276), top-to-split 300 (**313**), lower
  height 170 (170), overall 470 (**484**), shell width 370 (**399** from the SOW's CAD; 379 is its apparent
  width in the photo because the rim is ~50 mm further from the camera), display 30 below top (**34.4**),
  sensor 35 below display (35.7).
