# Digital NVG housing - v0.8 (shaped after the real goggle)

**Nothing has been printed, wired or looked through.** v0.8 changes the outside only: the
optics, the cores, the seals and the electronics are those of v0.6. Why the goggle is built the
way it is: `docs/design/2026-11-28-v0.6-digital-quad.md`. What changed in v0.8 and why:
`docs/design/2026-11-30-v0.8-gpnvg-look.md`. v0.7 is unchanged in `archive/v0.7/`.

![Front view of the v0.8 model](render_front.png)

![Rear view of the v0.8 model](render_rear.png)

## What changed from v0.7

| | v0.7 | v0.8 |
|---|---|---|
| Electronics | wing 150 x 89 x 15.5 mm, four Pi boards lying flat | bar 150 x 47.5 x 23.3 mm, Pi boards two side by side and two high |
| Pod fixing | two screws 14 mm apart, inside the wing | one screw in a rail at the front of the bar and one at the rear, 54.5 mm apart, reached from above |
| Ends of the bar | plain | round housings: power lead (left), light dimmer (right) |
| Infrared light | at the pointed tip of the wing | round housing in the flat front face |
| Focus rings (caps) | fine ribs | twelve block teeth and a groove |
| Colours | tan | black pod bodies and bar, tan caps and eyepiece modules |
| Height without mount | 70 mm | 75.5 mm |
| Weight without battery | 797 g | 801 g |

## How one channel works

8 mm lens -> Kurokesu IMX462 camera board (26 x 26 mm) -> camera ribbon -> Raspberry Pi Zero 2 W (in the bar) ->
HDMI ribbon -> driver board -> 0.39" micro-OLED -> three-lens eyepiece.

- The Pi crops the camera picture so that the view is life-size, and shifts the crop to line
  the four pictures up. There are no aiming screws.
- Focus: slide the core (-1 / +4.5 mm, 3.4 dioptres per mm) and lock it with the screw underneath.
- Each driver board gets 5 V on its own power pins; the HDMI plug is not trusted to power it.

## The bridge bar

- A tray with a flat lid on four countersunk screws. The Pi boards lie with their long side
  across the goggle. The lower two sit on printed posts; the upper two sit 7.8 mm higher on
  spacers. One M2.5 x 14 screw goes through both boards into each post.
- All four HDMI sockets face an 11 mm strip along the front of the bar. The ribbons from each
  pod come up through a slot in the floor of that strip.
- A 7 mm rail runs along the front and the rear of the bar. Each pod hangs from one M3 screw in
  each rail. The screws run in slots, which set the eye distance (56 to 74 mm).
- Cool air enters through a slot in the floor between the pods and leaves through 16 slots high
  in the rear wall. The lid is closed, so rain from above stays out.
- The helmet-mount block is at the rear, in the middle.

## Two versions from one script

| | 0.39" displays (default) | 0.5" displays |
|---|---|---|
| Command | `python quad_nvg.py .` | `NVG_DISPLAY=0.5 python quad_nvg.py variant_0.5in` |
| Tube angle | 21 deg | 28 deg |
| Total view | 69 x 20 deg | 92 x 26 deg |
| Camera lens | 8 mm | 6 mm |
| Weight, width | 801 g, 230 mm | 840 g, 259 mm |

The pod bodies, eyepiece modules and cores differ between the two; caps, bar and lid are the same.

## Checked in CAD (`report.json`, and `variant_0.5in/report.json`)

Both versions give the same result:

- All nine printed parts are single closed solids.
- 1,153 pairs of parts checked for overlap, over the focus travel and at IPD 56, 64 and 74 mm: none.
- Each dressed core slides in from the front with the neighbouring core already fitted.
- The hull closes with all seals fitted, and the test opens when any one seal is removed.
- Smallest clearances (0.39" version): 0.4 mm camera board to tube bore, 0.5 mm core to
  objective cap, 0.5 mm HDMI plugs to the bar, 0.8 mm upper Pi boards to the lid.

## Checked against wrong guesses (`tolerance.py`, `tolerance_*.json`)

The model is rebuilt and every check rerun with each uncertain size pushed to the ends of what
is plausible: the same nine cases as v0.6 (driver board size and height, camera board, camera
lens, eyepiece gap, display thickness). All nine pass for both
display sizes. The tightest is the driver board with 6 mm tall parts, with 0.06 mm left.

## Assumed, not measured

| Item | Assumed | Parameter |
|---|---|---|
| Eyepiece lens shape | radii 28.3 / 175.5 mm, 10.25 mm thick (a stand-in) | `ep_R1`, `ep_R3`, `ep_ct` |
| Eyepiece focal length and gap to the display | 17.24 mm, 3.5 mm | `ep_efl`, `ep_bfl` |
| HDMI driver board | 30 x 31 mm, plug at the front edge | `drv_w`, `drv_l` |
| Lens holder and lens | 22 mm diameter x 28 mm long | `lens_dia`, `lens_len` |
| HDMI ribbon plug | 12 x 17 x 7 mm at the driver board, 10 x 14 x 6 mm at the Pi | in `core_assembly()`, `build_bridge()` |
| Infrared LED board | 16 mm round | `WING["led_r"]` |
| Dimmer knob and power gland | 16 mm cylinders; no part chosen | in `build_bridge()` |
| 0.5" panel thickness and flex direction | 3 mm, flex leaves upwards | `oled_t` |

From makers' drawings or tables: the 0.39" panel, the Pi Zero 2 W, the camera board (26 x 26 mm, holes on a 22 mm square).

## Print list

| Part | Qty | Colour |
|---|---|---|
| pod_body_R / _L | 1 each | black |
| eyepiece_module_R / _L | 1 each | tan |
| objective_cap_x4 | 4 | tan |
| core_x4 | 4 | any |
| lens_spacer_1_x4, lens_spacer_2_x4, lens_retainer_x4 | 4 each | black |
| bridge (the bar), bridge_cover (its lid) | 1 each | black |

Use PETG or ASA, not PLA: the bar gets warm. The bar prints floor down, the lid flat.

## The lenses

Each of the twelve lenses needs one flat ground on its edge so two eyepieces can sit side by side.
Distance from lens centre to the flat, first to third lens: 5.3 / 7.2 / 9.2 mm (0.39" version),
7.0 / 9.6 / 12.2 mm (0.5" version, where the third lens needs no cut). Curved side towards the eye.

## Known weak points

- Cooling is the main new risk. Two Pi boards are stacked 7.8 mm apart in each half of the bar,
  with one air inlet. v0.7 had every board in free air on both sides. Bench test 8 decides it.
- 801 g. It needs a counterweight at the back.
- The pods are 155 mm long (0.39" version), about twice the real goggle's. The optics set that.
- The lower Pi boards cannot be reached without taking the upper ones out.
- The camera ribbon sockets at the board ends have 3.5 mm to the wall. Whether a ribbon can
  bend there is not modelled.
- The bar is vented below and at the rear, so it is splash-proof from above only.
- The camera board clears the tube bore by 0.4 mm.

## Not in this version

- Ribbon routing inside the bar (the slots are modelled, the ribbons are not).
- Battery pack and a real helmet-mount shoe (still a placeholder, left out of the renders).

## Files

`quad_nvg.py` (model and checks; needs CadQuery), `render.py` + `render_blender.py` (pictures; need Blender),
`digital_quad_nvg_v0.8.step`, `stl/`, `report.json`, `render_*.png`, `variant_0.5in/` (STEP, STL and
report for 0.5" displays), `BENCH_TEST.md`, `tolerance.py` with its two result files.
