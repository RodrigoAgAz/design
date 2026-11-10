# Process log

## Status: blocked on the reference pack

The archive supplied as `Additional_Materials.zip` does not contain the reference pack. It
holds 27 unrelated PDFs (a named individual's tax returns, bank statements, property records
and utility bills). There is no SOW, no photo and no `REFERENCE_INDEX.md`. I listed the file
names only, opened none of the documents, deleted the extracted copy and committed none of it.

Consequence: nothing in this repository has been compared with an image of the RDS prototype.
There are no photo-matched renders, no `compare/` overlays, no drawings, no BOM, no
`dimensions.md` and no `fidelity.md`, because each of those would be invention without the
references. The independent-reviewer pass has not been run for the same reason.

## What exists (iteration 0)

Work that does not depend on the photos, built so that the reconstruction can start the moment
the references arrive:

| Piece | File | State |
|---|---|---|
| Tagged parameters + validator | `cad/params.yaml`, `cad/params.py` | 80 values; build refuses untagged numbers |
| Part builders | `cad/parts.py` | 50 bodies, envelope-level placeholders |
| Build + checks + export | `build.py` | interference, depth envelope, clearances, mass/CoG/hinge moment, STEP AP214 + STL |
| Renderer with explicit pinhole camera | `tools/render.py` | works headless (OSMesa) |
| Photo metrology | `tools/rectify.py` | homography, camera recovery, parallax correction |
| Metrology self-test | `tools/selftest_rectify.py` | synthetic, three camera poses |

Run: `pip install -r requirements.txt`, then `python build.py` and `python tools/selftest_rectify.py`.

Of the 80 parameters, 52 are `ASSUMED`. The eight housing dimensions that drive the outline are
the brief's own +/-10 % cross-check figures. The six `SOW` values are quoted from the brief; I
have not read them in the SOW. Shapes of both brackets, board sizes, wall thicknesses, corner
radii, screw positions, the seat body and the hinge location are guesses.

## Findings that hold regardless of the photos

1. **The compute board does not fit the stated depth.** Published AAEON UP TWLS envelope is
   85 x 56 x 25.13 mm. The housing adds about 24 mm, and with a 3 mm front wall the deepest
   pocket is 21 mm. So the board is either partly inside the seat-back cavity through a cut-out
   in the OEM cover, running without its stock cooler, or not in the seat unit at all. The
   model leaves it unplaced rather than hide the conflict. SOW p.9 should settle it. Caveat: I
   could not retrieve AAEON's own mechanical drawing (their site refused the request); 25.13 mm
   is from two trade-press articles quoting AAEON.
2. **Panel identity is open.** I found no 13.3 in FHD panel rated at exactly 900 nit. The active
   area (293.76 x 165.24 mm) is standard for the size and safe to use as the scale reference.
   The outline (307.6 x 183.05 x 5.5 mm) is from a distributor listing for a 1000-nit part and
   varies by a few millimetres between makers.
3. **Fastener count does not reconcile yet.** The brief counts nine visible screws; the SOW says
   six M5 into the brackets. Iteration 0 models nine and flags the mismatch.
4. **Preliminary mass: about 2.7 kg added, about 7 N.m about the hinge when deployed.** Glass and
   LCD (roughly 0.9 kg together) are reasonably grounded; brackets and housing are not. A fair
   range is 2.0 to 3.2 kg and 5 to 9 N.m. That is large against the gravity moment of a bare tip
   seat, so a seat that no longer self-returns is plausible, but I have no OEM spring data and
   cannot confirm it.

## Where I was wrong and corrected myself

- **Three bodies extruded into the seat.** Clockwise polygons have a -Z normal in build123d, so
  both housings and the main bracket were built backwards. The interference and depth checks
  caught it on the first run (1.3 million mm3 of overlap with the seat shell). Extrusion
  direction is now explicit.
- **Corner detection carried a 0.5 % scale bias.** Thresholding a blurred image pulled the screen
  corners inward by one to two pixels, which made everything read about 2 mm large over 370 mm.
  Replaced with a half-level edge search along each side's normal. On real photos screen bloom
  will push the other way; the half-level edge is the least biased option but not immune.
- **Silhouettes lie in oblique views.** The near-side silhouette of a thick part includes its
  side wall. Widths are now taken from the far-side half-width and doubled when the camera is
  well off-axis, which assumes symmetry about the display centreline.
- **Two self-test faults that were mine, not the method's:** measuring the housing bottom on a
  column that missed the lower panel, and letting the hinge pin count as housing.

## Metrology error floor (synthetic, not the prototype)

Known cameras at 0.8 to 1.0 m, up to 20 degrees off-axis, 2400 x 1800 px:

| Quantity | Worst error, parallax ignored | Worst error, corrected |
|---|---|---|
| Housing widths and top/bottom edges | 2.5 mm | 0.6 mm |
| Seat-shell width (24 mm behind the glass) | 9.8 mm | 1.8 mm |
| Split line height | 1.9 mm | 1.9 mm |
| Focal length / camera position | n/a | 0.6 % |

The split line sits in a groove between two radiused edges and shading moves its apparent
centre; about 2 mm is the floor for that feature from photos. Real photos add lens distortion,
bloom, glass refraction (the lit pixels sit about 3 mm under the surface) and soft edges, so
real spreads will be larger than this table.

## Iteration log

| Iteration | Change | Mean outline error vs photos |
|---|---|---|
| 0 | Placeholder geometry from the brief's figures | not measurable - no photos |
