# Digital NVG housing - v0.9 (electronics in the pods, thin bridge plate)

**Nothing has been printed, wired or looked through.** The optics, the cores and the seals are
those of v0.6. Why the goggle is built the way it is: `docs/design/2026-11-28-v0.6-digital-quad.md`.
What changed in v0.9 and why: `docs/design/2026-12-01-v0.9-pod-decks.md`. v0.8 is unchanged in
`archive/v0.8/`.

![Front view of the v0.9 model](render_front.png)

![Rear view of the v0.9 model](render_rear.png)

![Top view of the v0.9 model](render_top.png)

## What changed from v0.8

| | v0.8 | v0.9 |
|---|---|---|
| Raspberry Pi boards | four in a box-shaped bar across the goggle | two in a low deck on top of each pod, part of the pod body |
| Bridge | bar 150 x 47.5 x 23.3 mm full of electronics | plate 200 x 40 x 6 mm with a mount block; carries only the power lead, the light and its dimmer |
| Ribbons | from each pod up into the bar | straight up through the tube roof into the deck above |
| Objective end | one ring with 12 teeth | collar, focus ring with two staggered rows of 12 teeth, deep hood in front of the window |
| Colour | black body, tan rings | tan all over, as on the reference goggle |
| Pod fixing | one screw in each rail of the bar, 54.5 mm apart | two screws through slots in the plate, 64 mm apart |
| Height without mount | 75.5 mm | 79.9 mm |
| Weight without battery | 801 g | 825 g |

## How one channel works

8 mm lens -> Kurokesu IMX462 camera board (26 x 26 mm) -> camera ribbon -> Raspberry Pi Zero 2 W (in the deck above) ->
HDMI ribbon -> driver board -> 0.39" micro-OLED -> three-lens eyepiece.

- The Pi crops the camera picture so that the view is life-size, and shifts the crop to line
  the four pictures up. There are no aiming screws.
- Focus: slide the core (-1 / +4.5 mm, 3.4 dioptres per mm) and lock it with the screw underneath.
- Each driver board gets 5 V on its own power pins; the HDMI plug is not trusted to power it.

## The deck on each pod

- A tray 77 x 76.5 mm, printed as part of the pod body, with a lid. Below the tray a 2.4 mm lip
  leans in towards the tubes; behind the lip the body is hollow.
- Two Pi boards lie flat, long side across the pod, HDMI sockets facing each other across an
  11 mm strip. The four ribbons of the pod come up through a slot in the floor of that strip.
- The lid has four standoffs that press on the boards. Its four screws are the outer two screws
  of each Pi board (M2.5 x 12, countersunk); the other four Pi screws are M2.5 x 5.
- Two bosses in the strip rise through the lid. The bridge plate screws into them.
- Air slots: ten in the outer side wall, nine in the rear wall, all under the lid.

## The bridge plate

- 6 mm thick, with slots for the four pod screws. The slots set the eye distance (56 to 74 mm).
- The block in the middle has room for the LED driver, the infrared light in its nose and two
  inserts on top for the helmet-mount shoe.
- Right end: dimmer knob for the light. Left end: power lead. A groove underneath takes the 5 V
  wires to a hole in each deck lid.
- Two lugs for a lanyard.

## Two versions from one script

| | 0.39" displays (default) | 0.5" displays |
|---|---|---|
| Command | `python quad_nvg.py .` | `NVG_DISPLAY=0.5 python quad_nvg.py variant_0.5in` |
| Tube angle | 21 deg | 28 deg |
| Total view | 69 x 20 deg | 92 x 26 deg |
| Camera lens | 8 mm | 6 mm |
| Weight, width | 825 g, 238 mm | 857 g, 267 mm |

The pod bodies, eyepiece modules and cores differ between the two; caps, lids and bridge plate are the same.

## Checked in CAD (`report.json`, and `variant_0.5in/report.json`)

Both versions give the same result:

- All nine printed parts are single closed solids.
- 1,115 pairs of parts checked for overlap, over the focus travel and at IPD 56, 64 and 74 mm: none.
- Each dressed core slides in from the front with the neighbouring core already fitted.
- The hull closes with all seals fitted, and the test opens when any one seal is removed.
- Smallest clearances (0.39" version): 0.4 mm Pi parts to the lid standoffs, 0.4 mm camera board
  to tube bore, 0.5 mm core to objective cap, 0.5 mm HDMI plug to the opposite Pi board.
- The two pods are 5.2 mm apart at the smallest eye distance (13.2 mm at 64 mm).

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
| HDMI ribbon plug | 12 x 17 x 7 mm at the driver board, 10 x 14 x 6 mm at the Pi | in `core_assembly()`, `deck_assembly()` |
| Infrared LED board | 16 mm round | `BRIDGE["led_r"]` |
| Dimmer knob and power lead entry | 11 mm cylinders; no part chosen | in `build_bridge()` |
| 0.5" panel thickness and flex direction | 3 mm, flex leaves upwards | `oled_t` |

From makers' drawings or tables: the 0.39" panel, the Pi Zero 2 W, the camera board (26 x 26 mm, holes on a 22 mm square).

## Print list

| Part | Qty |
|---|---|
| pod_body_R / _L (with the deck tray) | 1 each |
| pod_cover_R / _L (deck lid) | 1 each |
| eyepiece_module_R / _L | 1 each |
| objective_cap_x4 | 4 |
| core_x4 | 4 |
| lens_spacer_1_x4, lens_spacer_2_x4, lens_retainer_x4 | 4 each |
| bridge (plate with mount block) | 1 |

Use PETG or ASA, not PLA: the decks get warm. The pod body prints rear flange down, so the deck
walls and the lip print without support; the Pi posts and bosses are short overhangs.

## The lenses

Each of the twelve lenses needs one flat ground on its edge so two eyepieces can sit side by side.
Distance from lens centre to the flat, first to third lens: 5.3 / 7.2 / 9.2 mm (0.39" version),
7.0 / 9.6 / 12.2 mm (0.5" version, where the third lens needs no cut). Curved side towards the eye.

## Known weak points

- Cooling. Each deck holds two Pi boards in about 50 cm3 of air and has slots in two walls only;
  its floor is the roof of the sealed tubes, so there is no inlet from below. The tubes under the
  deck will be warmed by it. Bench test 8 decides whether this works.
- 825 g, 24 g more than v0.8. It needs a counterweight at the back.
- The pods are 159 mm long (0.39" version), about twice the real goggle's. The optics set that.
- The two pods are 5.2 mm apart at an eye distance of 56 mm. That is where the nose is.
- The plate holds each pod with two screws in one line. Tilting about that line is resisted only
  by the plate lying flat on the lid. Not tested.
- The deck screws are M2.5 into printed posts 4.3 mm deep.
- The decks are vented at the side and rear, so they are splash-proof from above only.
- The camera board clears the tube bore by 0.4 mm.

## Not in this version

- Ribbon and wire routing inside the decks (the slots are modelled, the ribbons are not).
- The LED driver and dimmer (space is reserved, no part is chosen).
- Battery pack and a real helmet-mount shoe (the shoe in the renders is a placeholder).

## Files

`quad_nvg.py` (model and checks; needs CadQuery), `render.py` + `render_blender.py` (pictures; need Blender),
`digital_quad_nvg_v0.9.step`, `stl/`, `report.json`, `render_*.png`, `variant_0.5in/` (STEP, STL and
report for 0.5" displays), `BENCH_TEST.md`, `tolerance.py` with its two result files.
