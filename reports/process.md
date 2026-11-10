# Process log

## How to run

```
pip install -r requirements.txt          # plus system packages libosmesa6 libegl1 for offscreen rendering
python build.py                          # validate params, build 60 bodies, run checks, write STEP/STL, BOM, dimensions.md
python tools/metrology_studio.py         # two-view triangulation from the studio exposures (needs reference/)
python tools/compare.py <tag>            # photo-matched renders, overlays, edge diffs, outline error (needs reference/)
python tools/render.py                   # exploded, section, internal layout, deployed
python tools/drawings.py                 # five PDFs
```

`reference/` is not committed (supplier document and photographs); `reference_derived/` holds the camera
solutions so the numbers can be audited.

## What was hard

**Finding out how little independent data there is.** The six studio "front" photos are one exposure with
different screens pasted in, and so are the six three-quarter photos. I only noticed because two of them
looked suspiciously alike and a pixel difference came back as exactly zero. That turned "trace on six
photos and report the spread" into a two-view triangulation problem plus one in-cab cross-check.

**Trusting the scale.** With composited screens, "screen edge = active area" is the retoucher's decision,
not a measurement. I spent the most thought here, and for a while believed the window was the whole cover
glass and therefore larger than the active area. The SOW layout image settled it: its checkerboard is
exactly 16:9, its screw positions then match the photos, and screw heads measure as M5.

**The lower panel.** It visibly tilts back, but two screw rows cannot distinguish a single 7.5° plane from
a flat band followed by a steeper bend, and the SOW's side profile suggests the latter at about 12°. I
modelled the simpler one and say so.

**The compute board.** It is on the block diagram, in Orison's records, and absent from every image.

## Where I was wrong and corrected myself

1. **Wrong archive, first pass.** The first upload was unrelated. I built the pipeline against placeholder
   numbers and said so; almost none of that geometry survived contact with the real references, though
   the harness, validator and metrology tool did.
2. **Extrusion direction.** Clockwise polygons extrude along −Z in build123d. Three bodies were built into
   the seat; the interference check caught it on the first run.
3. **Corner detection bias.** Thresholding a blurred image pulled screen corners inward by 1–2 px (0.5 %
   of scale). Found by the synthetic self-test, fixed with a half-level edge search.
4. **Screw-registration arithmetic.** I first scaled the SOW layout at 0.781 mm/px from an eyeballed
   checker width and concluded the window was about 287 mm, i.e. smaller than the panel. The measured
   width (368 px) gives 0.798 and everything then agrees.
5. **Split line position.** Eyeballed at −181 mm; measured at −196. The earlier value had me placing the
   seat's bend 30 mm below the split.
6. **Parallax direction for side walls.** I corrected the frontal silhouette as if it belonged to the
   wall's base, 24 mm behind the face. A wall's silhouette is its nearest edge. That made the housing 3 mm
   too wide per side until a pixel-level comparison of render and photo exposed it (iteration 3).
7. **A scripted parameter edit hit the wrong key.** Changing the housing's `top_y` overwrote the screw
   row's `top_y`. The interference check failed immediately (standoffs inside the top wall).
8. **Photo 14's camera.** I assumed a long lens from the shallow depth of field. It is not recoverable
   from the image; the fit is flat across a 4:1 range of focal length. I use the best-fit value and say
   the depth-dependent numbers from that photo are soft.
9. **Seat cover as a slab.** The rim and the yellow strip face a camera that is below them, so the cover
   rolls toward the front. First model had a square-edged slab with the strip on top.
10. **Main bracket outline.** Read the bottom edge 9 mm low by taking a green PCB's edge for the green
    bracket's. Caught by the reviewer, not by me.
11. **Housing depth.** I measured 27 mm from photo B, tested it, and kept the SOW's 24 because it was one
    view. The reviewer read the same photo independently and got more. I should have weighted a direct
    photo of the as-built above a pre-build CAD callout marked "approximately".
12. **Brief's "hinge at the bottom of the stowed face".** The SOW side profile puts the pivot about
    125 mm behind the face. That matters: it is why the unit pulls the stowed seat open.

## Iteration log (housing outline, mean distance to the photo edge, mm)

| Iteration | Change | A frontal | B 3/4 | P14 in-cab |
|---|---|---|---|---|
| 0 | Placeholder geometry, no references | – | – | – |
| 1 | First model from measurements | 2.62 | 3.93 | 3.93 |
| 2 | Seat cover roll, colours, studio cable variant (no housing change) | 2.62 | 3.95 | 3.93 |
| 3 | Silhouette correction (widths −2.3 to −2.6 mm per side), P14 camera from PnP | 1.46 | 4.31 | 2.80 |
| 4 | Parameter-file repair, lower panel −1 mm per side | 1.27 | 3.96 | 2.34 |
| 5 | Seat cover rebuilt, yellow strip, cable tail | 1.27 | 3.96 | 2.34 |
| test | Depth 27 mm instead of 24 | 1.70 | 3.42 | 2.34 |
| test | Depth 30 mm | 1.70 | 2.84 | 2.34 |
| 6 | After independent review: depth 27, lower panel narrower, connector moved, bracket edge, strip, extra boards | 1.65 | 3.24 | 2.26 |
| 7 | Top edge +0.6, lower panel +1 mm per side and +1 mm tall; **metric changed** (split bridged, all points) | 1.54 | 3.45 | 2.41 |

Iteration 7's figures are not comparable with earlier rows: until then the outline could break at the
split and measure only one housing. At iteration 7 a row-by-row pixel check on A has the sides within 3 px
(1.5 mm) and top and bottom within 2–3 px. I stopped there. Further gains in B need the seat body modelled
properly or a firmer depth figure, and I have neither.

## Independent review

A fresh reviewer, given only `reference/`, `compare/` and `reports/`, returned 24 findings. What I did:

| Finding | Action |
|---|---|
| Housing side wall about 6 mm too shallow in B | Adopted 27 mm from my own solve of that photo; SOW's 24 kept on record. I had tested this myself and declined to act on one view; a second independent reading tipped it |
| Cable connector 14 mm too high | Fixed; now within 1 mm of the photo. Tail re-routed back behind the shell |
| Lower panel too wide | Trimmed; then found I had over-trimmed by 1 mm and put half back |
| Yellow strip too short and at the wrong depth | Fixed |
| Main bracket bottom edge 9 mm too low | Fixed. I had read the video board's edge as the bracket's (green on green) |
| LCD bracket screw pitch 110 vs 100 | Fixed |
| Orange strip under the LCD rendered as part of the LCD | Now a separate orange part |
| "LED dimmer + seat detection" board missing | Added as an assumed board behind the sensor, and to the BOM |
| BOM: 12 clamp screws but 6 seat plugs | Fixed, with the assumption stated |
| Headline accuracy, scale confidence, tilt band, fastener tolerance, split tolerance overstated | Reports corrected |
| SOW item 13 and the interim unit not mentioned | Added |
| "p.10 thickness gives 26–27 mm" | Not accepted as stated: it applies the other side-profile image's scale. p.10's own scale gives 24.0 for the SOW CAD. The case for extra depth rests on photo B alone |
| OEM seat body wrong in several places | Partly: hinge bracket recoloured to bare metal, lower end deepened, strip moved. Black corner pads and headrest still absent. Left as low confidence |
| Screws render as plain discs | Not fixed. Positions are verified numerically instead |
| Top-edge bevel visible in P14 | Not fixed; noted |

## Metrology method error floor (synthetic, from `tools/selftest_rectify.py`)

Known cameras at 0.8–1.0 m, up to 20° off-axis: housing widths and edges within 0.6 mm; seat-shell width
within 1.8 mm (9.8 mm if parallax is ignored); split line within 1.9 mm; focal length and camera position
within 0.6 %. That test was written against the placeholder model's parameter names and does not run against
the final parameter set; `reports/metrology_selftest.json` is the placeholder-model result. Porting it is a
loose end.

## Not done, or done thinly

- Drawings are dimensioned hidden-line views generated from the solids, labelled not-to-scale. They are
  adequate to quote from, not to manufacture from, and say so in the title block.
- Renders are flat-shaded offscreen OpenGL. Lighting, material texture and scuffing are not matched.
- The fold sweep has no cab geometry behind it.
- Cables are one swept tail and a connector body, not a routed loom.
- The passenger skip button is in the BOM as a line item and not in the model.
