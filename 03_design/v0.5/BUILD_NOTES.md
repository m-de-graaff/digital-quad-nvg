# Digital NVG housing - v0.5 (binocular first)

Four-tube GPNVG-style housing in which the two inner tubes work and the two outer tubes are
empty shells for now. **Nothing has been printed, wired or looked through.** The reasons for
this version are in `docs/design/2026-11-28-v0.5-binocular-first.md`. v0.4.1 is unchanged in
`../current_v0.4.1/`.

![Front view of the v0.5 model](preview_front.png)

## What changed from v0.4.1

- **Eyepiece:** one bought GY-NP18 18x ocular per working tube. It screws into the rear wall of
  the pod (M33 x 0.75). The three-achromat stack, the eyepiece module and the lens grinding are gone.
- **Display:** 0.39" 1024 x 768 with AV board instead of 0.5".
- **Camera:** Caddx Ratel 2 instead of the discontinued RunCam Night Eagle 3.
- **Working channels:** two (inner tubes). The outer tubes have a cap and window but nothing inside.
- **Sealing:** rain and splash. O-rings at the caps, windows and lock screw; PTFE tape on the
  ocular thread; a grommet at the cable exit. No potting in the pods.
- **Focus:** the ocular's own dioptre ring (-8 to +3) does the fine focus. The sliding core is
  kept, with -1.5 / +2.5 mm of travel, to absorb an error in the 6.8 mm back focus.

## Expected view

| | Value | Basis |
|---|---|---|
| Per tube | 31.8 x 24.0 deg | 18x ocular (13.9 mm focal length) on a 7.9 x 5.9 mm panel |
| Display pixel | 1.9 arc-minutes | 1024 pixels across 31.8 deg |
| Sharpness limit | about 3.6 arc-minutes (roughly 20/70) | composite video, as in v0.4.1 |
| Magnification | 0.95x | 12 mm camera lens, **assuming** the Ratel 2 image is 7.2 mm wide |

No ray trace backs these figures: the ocular's prescription is not published. Its listing
claims under 1 % distortion.

## Checked in CAD (`report.json`)

- All six printed parts are single closed solids.
- 91 pairs of parts checked for overlap over the core's travel and at IPD 56, 64 and 74 mm: none overlap.
- The dressed core slides in through the tube mouth.
- Smallest clearances: 0.3 mm display mast to the ocular thread with the core fully back,
  0.5 mm core to objective cap fully forward, 0.9 mm camera mount to tube bore.
- Oculars are 18 mm apart at IPD 56, 26 mm at IPD 64.
- Estimated weight 460 g without battery (228 g printed, 112 g oculars).
- Size 234 mm wide, 134 mm from ocular to cap.

## Assumed, not measured

Measure each of these on the first part you receive and change the parameter at the top of
`binocular_nvg.py`.

| Item | Assumed | Parameter |
|---|---|---|
| Ocular eye relief | 28.1 mm (listing gives 28.1 / 38.2) | `eye_relief` |
| Length of the ocular's male thread | 4 mm | `oc_thread_len` |
| 0.39" module outline and thickness | 13.0 x 11.5 x 2.5 mm | `oled_w`, `oled_h`, `oled_t` |
| AV driver board | 28 x 28 mm, 1.6 mm thick | `drv_w`, `drv_pcb` |
| Ratel 2 side screw holes | 9 mm from the back of the body | `S.cam_screw` |
| Ratel 2 image width in 4:3 | 7.2 mm | `cam_sensor_w` |
| Camera lens | 12 mm M12, up to 17 mm diameter x 24 mm long | `cam_f`, `lens_dia`, `lens_len` |

Also unconfirmed: that the Ratel 2 takes an M12 lens, and how well it sees 850 nm light.

## Print list

| Part | Qty | Orientation in the STL |
|---|---|---|
| pod_body_R / _L | 1 each | rear face on the bed, tubes pointing up |
| objective_cap_x4 | 4 | front face on the bed |
| core_x2 | 2 | on its side |
| camera_mount_x2 | 2 | flat |
| bridge | 1 | upside down |
| bridge_cover | 1 | flat |

The M33 x 0.75 thread is not printed. The rear wall has a 32.2 mm bore; the metal ocular cuts
its own thread on the way in and an M3 grub screw from below locks it. Try this on a test ring
before printing a pod.

## Not in this version

- Pod wiring harness (the wires on the core and in the bridge are modelled; the run between them is not).
- Anything inside the outer tubes. They are reserved for infrared lights now and for a
  purpose-built quad eyepiece later.
- Battery pack and a real helmet-mount shoe (the shoe is still a placeholder).
- The detailed renders of v0.4.1. `preview.py` draws simple shaded views.

## Files

`binocular_nvg.py` (model and checks; needs CadQuery), `preview.py` (previews; needs matplotlib),
`digital_nvg_v0.5.step`, `stl/`, `report.json`, `preview_*.png`.
