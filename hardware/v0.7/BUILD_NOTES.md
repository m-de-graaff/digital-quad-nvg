# Digital NVG housing - v0.7 (v0.6 restyled)

**Nothing has been printed, wired or looked through.** v0.7 changes the outside of v0.6 only:
the optics, the cores, the seals and the electronics are the same. Why v0.6 is built the way it
is: `docs/design/2026-11-28-v0.6-digital-quad.md`. What changed in v0.7 and why:
`docs/design/2026-11-29-v0.7-restyle.md`. v0.6 is unchanged in `archive/v0.6/`.

![Front view of the v0.7 model](render_front.png)

![Rear view of the v0.7 model](render_rear.png)

## What changed from v0.6

| | v0.6 | v0.7 |
|---|---|---|
| Electronics | box on the bridge, 50 x 74 x 42 mm, four Pi boards stacked | wing across both pods, 150 x 89 x 15.5 mm, four Pi boards lying flat |
| Height without mount | 100 mm | 70 mm |
| Objective end of each tube | plain, 42 mm | bell, 46.8 mm over the last 16 mm, with a matching cap |
| Infrared light | 20 mm LED board in the box wall | 16 mm LED board in a round housing at the tip of the wing |
| Ribbons from pod to electronics | through a channel under the bridge | straight up through the wing floor |
| Bridge screws per pod | two, one behind the other | two, side by side, reached with the lid off |
| Weight without battery | 744 g | 797 g |

## How one channel works

8 mm lens -> Kurokesu IMX462 camera board (26 x 26 mm) -> camera ribbon -> Raspberry Pi Zero 2 W (in the wing) ->
HDMI ribbon -> driver board -> 0.39" micro-OLED -> three-lens eyepiece.

- The Pi crops the camera picture so that the view is life-size, and shifts the crop to line
  the four pictures up. There are no aiming screws.
- Focus: slide the core (-1 / +4.5 mm, 3.4 dioptres per mm) and lock it with the screw underneath.
- Each driver board gets 5 V on its own power pins; the HDMI plug is not trusted to power it.

## The wing

- A tray with a flat lid on four countersunk screws. The four Pi boards sit on printed posts in
  two rows, HDMI sockets facing the channel between the rows.
- In that channel, per pod: the two bridge screws (they set the eye distance, 56 to 74 mm) and
  the slot where the four ribbons come up from the pod.
- Cool air enters through two slots in the floor between the pods and leaves through slots high
  in the rear and side walls. The lid is closed, so rain from above stays out.
- The power lead leaves on the left side. The helmet-mount block is at the rear, in the middle.

## Two versions from one script

| | 0.39" displays (default) | 0.5" displays |
|---|---|---|
| Command | `python quad_nvg.py .` | `NVG_DISPLAY=0.5 python quad_nvg.py variant_0.5in` |
| Tube angle | 21 deg | 28 deg |
| Total view | 69 x 20 deg | 92 x 26 deg |
| Camera lens | 8 mm | 6 mm |
| Weight, width | 797 g, 230 mm | 832 g, 259 mm |

The pod bodies, eyepiece modules and cores differ between the two; caps, wing and lid are the same.

## Checked in CAD (`report.json`, and `variant_0.5in/report.json`)

Both versions give the same result:

- All nine printed parts are single closed solids.
- 1,161 pairs of parts checked for overlap, over the focus travel and at IPD 56, 64 and 74 mm: none.
- Each dressed core slides in from the front with the neighbouring core already fitted.
- The hull closes with all seals fitted, and the test opens when any one seal is removed.
- Smallest clearances: 0.4 mm camera board to tube bore, 0.5 mm core to objective cap,
  0.8 mm Pi parts to the lid, 1.0 mm HDMI plug to camera bulkhead.

## Checked against wrong guesses (`tolerance.py`, `tolerance_*.json`)

The model is rebuilt and every check rerun with each uncertain size pushed to the ends of what
is plausible: the same nine cases as v0.6 (driver board size and height, camera board, camera
lens, eyepiece gap, display thickness). All nine pass for both display sizes. The tightest is the
driver board with 6 mm tall parts, with 0.06 mm left.

## Assumed, not measured

| Item | Assumed | Parameter |
|---|---|---|
| Eyepiece lens shape | radii 28.3 / 175.5 mm, 10.25 mm thick (a stand-in) | `ep_R1`, `ep_R3`, `ep_ct` |
| Eyepiece focal length and gap to the display | 17.24 mm, 3.5 mm | `ep_efl`, `ep_bfl` |
| HDMI driver board | 30 x 31 mm, plug at the front edge | `drv_w`, `drv_l` |
| Lens holder and lens | 22 mm diameter x 28 mm long | `lens_dia`, `lens_len` |
| HDMI ribbon plug | 12 x 17 x 7 mm at the driver board, 10 x 14 x 6 mm at the Pi | in `core_assembly()`, `build_bridge()` |
| Infrared LED board | 16 mm round | `WING["led_r"]` |
| 0.5" panel thickness and flex direction | 3 mm, flex leaves upwards | `oled_t` |

From makers' drawings or tables: the 0.39" panel, the Pi Zero 2 W, the camera board (26 x 26 mm, holes on a 22 mm square).

## Print list

| Part | Qty |
|---|---|
| pod_body_R / _L | 1 each |
| eyepiece_module_R / _L | 1 each |
| objective_cap_x4 | 4 |
| core_x4 | 4 |
| lens_spacer_1_x4, lens_spacer_2_x4, lens_retainer_x4 | 4 each |
| bridge (the wing tray), bridge_cover (its lid) | 1 each |

Use PETG or ASA, not PLA: the wing gets warm. The tray prints floor down, the lid flat.

## The lenses

Each of the twelve lenses needs one flat ground on its edge so two eyepieces can sit side by side.
Distance from lens centre to the flat, first to third lens: 5.3 / 7.2 / 9.2 mm (0.39" version),
7.0 / 9.6 / 12.2 mm (0.5" version, where the third lens needs no cut). Curved side towards the eye.

## Known weak points

- 797 g is 53 g more than v0.6: the bells, the fatter caps and the wider wing all add plastic.
  It needs a counterweight at the back.
- The pods are still 155 mm long (0.39" version). The optics set that; the restyle does not change it.
- The two bridge screws of a pod are 14 mm apart, side by side. That holds the pod against twisting
  less firmly than the v0.6 pair, which was 22 mm apart. Not tested.
- At the ends of the eye-distance range a bridge screw sits partly under an HDMI plug: unplug that
  ribbon to reach it.
- The wing is vented below and at the sides, so it is splash-proof from above only.
- The camera board clears the tube bore by 0.4 mm.
- The ribbon slot in the wing floor is longer than the pad under it at the narrowest eye distance,
  so a few millimetres of it stay open underneath.

## Not in this version

- Ribbon routing inside the wing (the slots are modelled, the ribbons are not).
- Battery pack and a real helmet-mount shoe (still a placeholder, left out of the renders).

## Files

`quad_nvg.py` (model and checks; needs CadQuery), `render.py` + `render_blender.py` (pictures; need Blender),
`digital_quad_nvg_v0.7.step`, `stl/`, `report.json`, `render_*.png`, `variant_0.5in/` (STEP, STL and
report for 0.5" displays), `BENCH_TEST.md`, `tolerance.py` with its two result files.
