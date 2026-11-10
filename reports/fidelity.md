# Fidelity scorecard

**Bottom line.** The outside of the housing is reconstructed to roughly ±2 mm on a 346 × 481 mm part and
its fastener pattern to about ±1 mm. The inside is a plausible arrangement that agrees with the SOW's
one layout picture in plan, with every depth, thickness and internal feature inferred. The OEM seat is a
reference prop, not a reconstruction. Where the compute board sits is unknown.

An engineer comparing the frontal overlays would see small differences in the grey seat rim and lighting,
and little in the black housing. In the three-quarter view they would see that my seat body is wrong in
detail and that the housing's visible side wall is a few millimetres shallower than the real one.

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

## Scale: tested, not assumed

The brief suggested taking the screen content as the 293.76 mm active area. The content is composited, so
that needed checking. Three independent checks agree:

1. SOW p.9's checkerboard is exactly 16:9 (368 × 207 px), giving 0.798 mm/px. At that scale its LCD frame
   is 308.1 × 182.8 mm, against 307.6 × 183.05 for the panel class I had identified from datasheets.
2. At that scale the six SOW screw positions land on six photo screws within 1–4 mm, only if the photo
   window is 293.76 mm wide.
3. M5 button heads measure 9.2–9.5 mm in A and 9.3–10.0 mm in P14 (ISO 7380-1: 9.5 mm).

Residual scale uncertainty is about +1.5 % / −0.5 %: the aperture is probably a fraction of a millimetre
larger than the active area, which would make everything slightly bigger than I report.

## Numbers

Model against photo, at each photo's recovered camera (`reports/outline_error.json`, `feature_error.json`):

| View | Housing outline, mean / p95 | Nine screws, rms / max | Sensor |
|---|---|---|---|
| A (studio frontal) | 1.3 / 2.6 mm | 0.9 / 1.4 mm | 0.9 mm |
| P14 (in-cab) | 2.3 / 5.4 mm | 1.3 / 2.7 mm | 0.2 mm |
| B (studio 3/4) | 4.0 / 10.0 mm | 1.7 / 2.6 mm | 1.5 mm |

The outline metric searches ±7 mm either side of the model's silhouette for the strongest photo edge, so
it cannot report an error larger than that and it will sometimes lock onto the wrong edge. Treat it as a
ranking tool between iterations more than an absolute. The screw figures are direct and more trustworthy.

## Scorecard

| Feature | Confidence | Why |
|---|---|---|
| Scale | **High** | Three independent checks above |
| Upper housing outline | **High** | A and P14 agree to 1–2 mm; width 346.4 ± 4, height 311.9 ± 3. Corner radius (25 ± 5) and where the taper starts (± 5) are softer |
| Split line | **High** | −196.0 / −196.0 / −196.2 mm in three views |
| Display window | **High** for size and position, **low** for construction | Position follows from the scale result. Whether the glass sits behind an ABS lip (as modelled) or in a front recess is not determinable; the 4 mm shaded band reads as a shallow bevel about 1 mm deep, ± 1.5 |
| Light sensor | **High** | On centre, 35.7 ± 0.8 mm below the active area, Ø5 ± 1 |
| Fastener pattern | **High** | Nine screws, positions ± 0.5 mm (upper) to ± 2 mm (lower). Reconciled with the SOW: its six are four on the main bracket and two on the yellow bracket; top-centre and the lower panel's upper pair were added when the housing became two parts |
| Lower panel outline | **Medium** | One good view (A). Width ± 3, height 169 ± 4; P14 reads the bottom edge 4–5 mm higher |
| Lower panel tilt | **Medium** | 7.5° ± 1.5 from triangulated screw depths. The SOW profile shows about 12° between the seat's two segments, with the bend centred some 35 mm lower. I modelled a single plane hinged at the split; the real part may have a flat band then a steeper bend |
| Depth (24 mm) | **Medium** | SOW says approximately 24. B's side wall reads 27 ± 3; a 27–30 mm model fits B slightly better and A/P14 cannot tell. Kept at 24 |
| Front edge radius | **Medium** | R8 ± 3 from B |
| Internal layout, in plan | **Medium** | Bracket outlines, board sizes and positions are scaled straight from SOW p.9, and that image's screws match the as-built to 1–4 mm. But it is a pre-build CAD screenshot of a one-piece design; the as-built internals are not shown anywhere |
| Internal layout, in depth | **Low** | Every Z dimension inside the housing is mine: wall thicknesses, boss heights, the glass/LCD stack, standoff lengths |
| Brackets | **Medium** outline, **low** detail | Outlines from SOW p.9. Thickness (3 mm) assumed, and it drives a 0.6 kg main bracket; fold details, lightening cut-outs and the four hidden clamp positions are guesses. The two small tabs under the lower panel's upper screws are invented: something must hold those screws |
| Electronics placement | **Low** | LED and video boards follow SOW p.9. Compute, DC/DC, 4G dongle and terminal blocks are placed where they fit, with no evidence |
| OEM seat | **Low** | Outline from SOW p.9 (which the photos confirm in silhouette); everything else is a prop. Hinge position ± 10 mm from the SOW side profile |
| Cable exit | **Medium** for P14 unit | Connector on the right-hand wall, 126 ± 6 mm below the split. The studio unit instead has a loom at the bottom-left; both are modelled, the in-cab one is exported |

## Checks (`python build.py`, `reports/checks.json`)

- **Interference at nominal:** none (59 bodies; 27 declared thread engagements excluded).
- **24 mm envelope:** every added part sits between the seat cover and the front face, except by design
  the proud screw heads, the clamp screws entering the seat, the cable, and the compute board.
- **Tightest clearances:** 0.3 mm LCD to side bracket leg, 0.6 mm glass to bracket, 0.6 mm connector to its
  bore, 1.0 mm across the split. These are consequences of my assumed internals, not findings about the real unit.
- **Compute board:** does not fit. 25.13 mm tall against a 21.5 mm cavity; as placed it needs 3.6 mm of
  relief in the OEM cover, which I modelled as a 6 mm pocket. The SOW layout shows no compute board at all.
- **Mass:** 2.75 kg added. Glass and LCD (0.84 kg) are reasonably grounded; the main bracket (0.62 kg) and
  housings (0.43 kg) depend on assumed thicknesses. Honest range 2.2–3.3 kg.
- **Hinge moment:** 6.7 N·m with the seat down, 7.3 N·m peak at about 65°, and 2.9 N·m pulling the seat
  open when stowed, because the unit's centre of mass sits about 110 mm in front of the pivot.
- **Does that explain a seat that will not self-return?** It is consistent with it. The SOW (item 11)
  promised the seat would "fold up automatically". Adding roughly 7 N·m to a mechanism presumably sized
  for the bare seat plus a margin is a credible cause. I have no spring rate or bare-seat mass, so I
  cannot show it, and friction or cable drag could equally be involved.
- **Fold sweep:** the added unit stays 23 mm inside the seat's own swept radius, so it adds no reach. It
  hangs 27 mm below the seat when deployed. Cab clearance is not evaluated: there is no dimensioned cab
  geometry. Low confidence.

## What I could not determine, and what would close each gap

| Unknown | Single input that would settle it |
|---|---|
| Where the compute board is, and how it fits 24 mm | One photo of the unit opened up |
| Internal construction: glass mounting, wall thicknesses, bosses | The same photo, or the parts on a bench with calipers |
| True housing depth and whether the walls are drafted | Caliper reading of the housing edge, or a true side-on photo with a scale |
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
- "Split line roughly 60–65 % of the way down": measured 65 % (312 of 481 mm).
- Cross-check figures: upper width 345 (mine 346.4), lower 275 (277), top-to-split 300 (**312**), lower
  height 170 (169), overall 470 (**481**), shell width 370 (**399** from the SOW's CAD; 379 is its apparent
  width in the photo because the rim is ~50 mm further from the camera), display 30 below top (**33.8**),
  sensor 35 below display (35.7).
