# Image clarity: what the picture will look like, and why

All figures are from ray tracing (`05_analysis_code/`) and arithmetic. Nothing has been built.
Detail is given in arc-minutes: 1 is 20/20 vision, smaller is sharper.

## The budget

![What limits detail, and blur by eyepiece type](../04_images/clarity_budget.png)

*Left: the smallest detail each stage can show. Right: blur across the picture for four eyepiece types. Made by `05_analysis_code/charts.py` from `final_optics.json` and `optics.json`.*

| Stage | Smallest detail | How it was worked out |
|---|---|---|
| Eyepiece, centre | 0.5 | ray trace, white light, 4 mm pupil |
| Eyepiece, edge of a tube's picture | 3.2 | same, eye refocusing by about 1 dioptre |
| Display pixel | 1.8 | 1024 pixels over 31.7 deg |
| Composite video | about 3.6 | about 520 picture elements per line (5 MHz luminance x 52 microseconds x 2) over 31.7 deg; vertically 576 lines x 0.7 over 23.5 deg gives 3.5 |

- The video signal is the limit: roughly 20/70 vision.
- A digital camera and display driver would be limited by the pixel instead: 1.8, roughly 20/35.
- The composite figure is the standard PAL calculation, not a measurement of this camera and
  driver. A cheap chain can be worse.

## Eyepiece types compared
Blur at 0 / about 7 / about 14 deg from the centre, eye refocusing:

| Eyepiece | Centre | Mid | Edge |
|---|---|---|---|
| One glass lens (assumed up to v0.3) | 5.8 | 41 | about 500 |
| One plastic aspheric lens | 10 | 41 | 53 |
| Two plano-convex lenses | 5.3 | 16 | 41 |
| Three achromats 20 x 50 (v0.4) | 0.5 | 1.6 | 2.9 |

## Field curvature and focus
- The edge of the picture focuses about 1 dioptre differently from the centre.
- Set the focus so the edge is at infinity; the centre then sits at about 1 m. That matches how
  night-vision eyepieces are usually set (slightly negative).
- 1 mm of display travel is 2.8 dioptres, so focus must be set to about 0.1 mm.

## Glancing sideways

![Sharpness and brightness as the eye turns outwards](../04_images/clarity_glance.png)

*Left: blur where you are looking. Right: brightness across the seam. Made by `charts.py` from `final_optics.json`.*
- When the eye turns, the pupil moves sideways (the eye rotates about a point about 10.5 mm
  behind the pupil). An eyepiece is only sharp near its axis.
- If the tube axes cross at the pupil, looking into an outer tube puts the pupil 5 mm off that
  tube's axis and the picture blurs to 9-13 arc-minutes.
- With the axes crossing 5 mm behind the pupil (v0.4), blur stays under the video limit out to
  24 deg and reaches about 8 at 32 deg.
- The price is a dimmer seam when looking straight ahead: about 60 % brightness over 1-2 deg.
- Tube angle matters more: at 28.5 deg the seam dips to 30-40 %; at 24 deg to about 60-77 %.

## Camera side
- Lens: 8 mm gives 1.03x. The outer cameras need about 1.3 deg of inward aim to make the scene
  continuous across the seam; the aiming screws cover +/-2.5 deg.
- Depth of field at f/1.4, to the video limit: focus at 5 m gives 2.7 m to infinity; focus at
  3 m gives 1.9 m to 7 m.
- About 5 % pincushion distortion at the edge of each tube from the eyepiece.

## Alignment between the eyes
- The two inner pictures must point the same way, especially vertically; a vertical error is
  what causes eye strain.
- 0.1 mm of display position error is 0.3 deg, more than a print can guarantee, so each camera
  has three aiming screws (0.8 deg sideways or 1.2 deg up/down per turn).
- Roll cannot be adjusted.

## What would improve clarity further
1. Digital video chain (camera with HDMI or MIPI output and an HDMI display driver).
2. A purpose-designed eyepiece instead of stock doublets (wider and flatter).
3. A larger panel (wider view per tube, so the real 28.5 deg splay works).

## Limits of this analysis
- Lens prescriptions are from a catalogue; other makers' lenses differ.
- The tracer handles spherical and conic surfaces in sequence; it does not model tolerances,
  decentring, stray light or the printed seats.
- The eye model is a 4 mm pupil on a 10.5 mm rotation radius.
- The sources used for the earlier alignment-tolerance and composite-video searches were not
  saved with their links; those sections state only what can be recomputed.
