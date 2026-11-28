# Digital NVG housing - v0.6 (four working tubes, digital video)

**Nothing has been printed, wired or looked through.** Reasons and expected performance are in
`docs/design/2026-11-28-v0.6-digital-quad.md`. v0.4.1 and v0.5 are unchanged in their folders.

![Front view of the v0.6 model](preview_front.png)

## How one channel works

8 mm lens -> Kurokesu IMX462 camera board (26 x 26 mm) -> camera ribbon -> Raspberry Pi Zero 2 W (in the box on the
bridge) -> HDMI ribbon -> driver board -> 0.39" micro-OLED -> three-lens eyepiece.

- The Pi crops the camera picture so that the view is life-size, and shifts the crop to line
  the four pictures up. There are no aiming screws.
- Focus: slide the core (-1 / +4.5 mm, 3.4 dioptres per mm) and lock it with the screw underneath.
- Each driver board gets 5 V on its own power pins; the HDMI plug is not trusted to power it.
- The display flex leaves the panel upwards and folds forward into the driver board, which lies
  flat above the optical axis.

## Two versions from one script

| | 0.39" displays (default) | 0.5" displays |
|---|---|---|
| Command | `python quad_nvg.py .` | `NVG_DISPLAY=0.5 python quad_nvg.py variant_0.5in` |
| Tube angle | 21 deg | 28 deg |
| Total view | 69 x 20 deg | 92 x 26 deg |
| Camera lens | 8 mm | 6 mm |
| Weight, width | 744 g, 228 mm | 776 g, 257 mm |

The pod bodies, eyepiece modules and cores differ between the two; caps and bridge are the same.

## Checked in CAD (`report.json`, and `variant_0.5in/report.json`)

Both versions give the same result:

- All nine printed parts are single closed solids.
- 1,163 pairs of parts checked for overlap, over the focus travel and at IPD 56, 64 and 74 mm: none.
- Each dressed core slides in from the front with the neighbouring core already fitted.
- The hull closes with all seals fitted, and the test opens when any one seal is removed.
- Smallest clearances: 0.4 mm camera board to tube bore, 0.5 mm core to objective cap,
  0.5 mm Pi stack to box wall, 1.0 mm HDMI plug to camera bulkhead.

## Checked against wrong guesses (`tolerance.py`, `tolerance_*.json`)

The model was rebuilt and every check rerun with each uncertain size pushed to the ends of what
is plausible. All nine cases pass for both display sizes:

| Case | Result |
|---|---|
| Driver board 28 x 28 mm, or 33 x 36 mm | pass (0.1 mm left at the larger size) |
| Driver board parts 6 mm tall instead of 4 | pass (0.06 mm left: the limit) |
| Camera board 24 x 25 mm with other hole spacing | pass |
| Camera lens 34 mm long and 24 mm wide | pass |
| Gap from last eyepiece lens to display 2.5 mm, or 6.5 mm | pass |
| Display 3 mm thick | pass |

Not covered: an eyepiece gap below 2.5 mm (lenses thicker than about 10 mm), see `BENCH_TEST.md` test 0.

## Assumed, not measured

| Item | Assumed | Parameter |
|---|---|---|
| Eyepiece lens shape | radii 28.3 / 175.5 mm, 10.25 mm thick (a stand-in) | `ep_R1`, `ep_R3`, `ep_ct` |
| Eyepiece focal length and gap to the display | 17.24 mm, 3.5 mm | `ep_efl`, `ep_bfl` |
| HDMI driver board | 30 x 31 mm, plug at the front edge | `drv_w`, `drv_l` |
| Lens holder and lens | 22 mm diameter x 28 mm long | `lens_dia`, `lens_len` |
| HDMI ribbon plug | 12 x 17 x 7 mm | in `core_assembly()` |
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
| bridge, bridge_cover | 1 each |

Use PETG or ASA, not PLA: the electronics box gets warm.

## The lenses

Each of the twelve lenses needs one flat ground on its edge so two eyepieces can sit side by side.
Distance from lens centre to the flat, first to third lens: 5.3 / 7.2 / 9.2 mm (0.39" version),
7.0 / 9.6 / 12.2 mm (0.5" version, where the third lens needs no cut). Curved side towards the eye.

## Known weak points

- 744 g is 280 g more than v0.5; the glass alone is 156 g. It needs a counterweight at the back.
- The pods are 155 mm long (0.39" version).
- The electronics box is vented (slots in the cover and the rear wall), so it is splash-proof from above only.
- The camera board clears the tube bore by 0.4 mm.
- The ribbon channel takes 4.5 mm out of the 6.5 mm bridge wing over a 15 mm strip.

## Not in this version

- Ribbon routing from the cores to the box (the exit slot and the channel under the wing are modelled, the ribbons are not).
- Battery pack and a real helmet-mount shoe (still a placeholder).
- Detailed renders. `preview.py` draws simple shaded views with some see-through artefacts.

## Files

`quad_nvg.py` (model and checks; needs CadQuery), `preview.py`, `digital_quad_nvg_v0.6.step`,
`stl/`, `report.json`, `preview_*.png`, `variant_0.5in/` (the same set for 0.5" displays),
`BENCH_TEST.md`, `tolerance.py` with its two result files.
