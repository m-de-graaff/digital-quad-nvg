# Digital quad NVG housing - v0.4.1 (sealed design, image-quality revision)

GPNVG-style housing for four analog low-light cameras and four 0.5" micro-OLEDs.
**Not yet printed, assembled, water-tested or looked through.** Everything below about sharpness
comes from ray tracing and geometry, not from a built unit.

## What changed from v0.3
- **Eyepiece:** three cemented achromats per channel instead of one lens. One lens (the v0.3
  assumption) cannot give a sharp picture off-centre; see `clarity_budget.png`.
- **Display:** 0.5" (1024 x 768) panel instead of 0.39". The longer eyepiece needs the bigger panel
  to fill the view.
- **Tube angle:** 24 deg between inner and outer tube instead of 28.5 deg (reason below).
- **Tube axes cross 5 mm behind the eye pupil** instead of at the pupil, so the outer tubes stay
  sharp when you glance into them.
- **Camera aiming mount:** each camera sits in a collar on three screws, so the four pictures can
  be lined up. v0.3 relied on print accuracy, which is not good enough.
- Pod is 135 mm long (was 120), 228 mm wide, estimated 553 g.
- v0.4.1: the display pocket now matches the 17.8 x 15.2 mm module outline given in seller
  listings (v0.4 assumed 17.5 x 14.5). All checks re-run.

## Image clarity: what to expect
Numbers are the smallest detail each stage can show, in arc-minutes (1 = 20/20 vision).

| Stage | Detail | Note |
|---|---|---|
| Eyepiece, centre | 0.5 | ray-traced, catalogue lens prescription |
| Eyepiece, edge of a channel | 3.2 | with the eye refocusing by about 1 dioptre |
| Display pixel | 1.8 | 1024 pixels across 31.7 deg |
| Composite video | about 3.6 | about 520 picture elements per line; **this is the limit** |

- The picture will look like roughly 20/70 vision: fine for moving, recognising people and
  aiming at airsoft distances, not for reading small text.
- Sharper than that needs a digital camera and a digital display driver (about 1.8, roughly
  20/35). That is a different set of electronics; the eyepiece and housing would carry over.
- In real darkness, sensor noise and motion blur will cost more than the optics. An 850 nm
  illuminator is what makes the picture clean.

### Field of view
- Per channel 31.7 x 23.5 deg, 7.7 deg overlap between inner and outer tube, about 80 deg in total.
  The real goggle shows 97 x 40 deg from four 40 deg tubes.
- Why 24 deg and not 28.5 deg: with a 31.7 deg picture per tube, 28.5 deg leaves 3 deg of overlap
  and the seam shows as a band at 30-40 % brightness. At 24 deg the worst dip is to about 60 %,
  over 1-2 deg (`clarity_glance.png`). `toe_deg` in `quad_nvg.py` is one parameter: 28.5 gives
  89 deg in total with the more visible seam.
- Glancing outwards: blur stays under the video limit to about 24 deg, then grows to about 8
  at 32 deg. Beyond that the eye leaves the eyepiece's sweet spot and the picture dims; turn your head.
- Sliding the goggle 1-2 mm closer or further on the mount trades seam visibility against
  outer-tube sharpness. Try it before changing the model.

## Eyepiece
- 12x cemented achromat, **20 mm diameter, 50 mm focal length**, 6.8 mm centre thickness.
  The model uses the published prescription of the Edmund Optics 49-945 family
  (R 36.92 / -25.65 / -77.89 mm, 4.8 + 2.0 mm, N-SSK8 / N-SF56). Other makers' 20 x 50 achromats
  have other prescriptions: the spacers are printed, so they can be re-cut, but the sharpness
  figures then no longer apply. Buy three, build one channel, look through it, then buy the rest.
- All three lenses face the same way: **more strongly curved side towards the eye**.
- Stack from the eye: lens 1 in its seat (bonded with neutral-cure silicone, this is a seal),
  spacer 1, lens 2, spacer 2, lens 3, retainer (a drop of glue). 0.5 mm air gaps.
- Combined focal length 18.96 mm, display 10.7 mm behind the last lens, 22 mm eye relief.
- **Seam flats:** the lenses of the two tubes overlap. Grind a flat on every lens, parallel to its
  axis, at 5.8 mm (lens 1), 7.3 mm (lens 2) and 8.8 mm (lens 3) from the centre. Wet, on a diamond
  plate, cemented side supported. This is the hardest job in the build.
- Blacken the lens edges and flats (matte paint or marker).

## Focus (display to eyepiece)
- 1 mm of core travel is 2.8 dioptres; travel is -2 / +3.5 mm.
- The edge of the picture focuses about 1 dioptre "further" than the centre. Set the focus so the
  edge is at infinity; the centre then sits at about 1 m, which a young eye holds without effort.
- How: with the camera running, slide the core forward (away from the eye) until the picture just
  starts to go soft, then pull it back about 0.3 mm and lock it. Coming from the other side your
  eye hides the error by straining.

## Camera lens and focus
- 8 mm M12 lens. With the 4:3 image area of a 1/2.8" sensor (4.17 mm wide, assumed) this gives a
  29 deg view and a picture 1.03x life size. A 6 mm lens would show everything 0.8x and doubled
  at the seam.
- If you can, measure the camera's real horizontal view with the lens fitted: the target is 29-30 deg.
- Focus the lens at about 5 m and lock it. At f/1.4 everything from about 2.7 m to infinity is
  then within the video limit. For indoor-only play, focus at 3 m (1.9 m to 7 m).
- Focus under the light you will play in: infrared focuses slightly differently from visible light.

## Lining up the four pictures (needs doing once, with the caps off)
Each camera has three M2 screws on soft pads. One turn is about 0.8 deg sideways or 1.2 deg
up/down; range about +/-2.5 deg.
1. Mount the goggle on something solid, look at a target at least 30 m away.
2. Inner tubes: adjust one of them until the two pictures merge without strain. Check by closing
   one eye, then the other: the target must not jump up or down. Vertical error is what causes
   eye strain, so get that right first.
3. Outer tubes: adjust until a vertical edge and the horizon run through the seam without a step.
   Expect about 1.3 deg inwards with an 8 mm lens.
4. Lock the screws with a dab of nail varnish. Fit the caps.
Roll cannot be adjusted: seat each camera square in its collar before tightening its side screws.

## Seals

| # | Joint | Seal | Squeeze |
|---|---|---|---|
| 1 | Window in objective cap | O-ring 26 x 1.5 on a ledge + internal circlip (30 mm bore) | 27 % |
| 2 | Objective cap in tube mouth | O-ring 34 x 2.0, radial; 2x M2.5 screws on the wet side | 20 % |
| 3 | Focus-lock screw | O-ring 3 x 1.5 under the screw head | about 27 % |
| 4 | Eyepiece module on rear flange | 2.0 mm O-ring cord, about 157 mm loop, 4x M3 | 25 % |
| 5 | First eyepiece lens in the module | bonded with neutral-cure silicone | - |
| 6 | Cable exit in the saddle | potted with epoxy around the wires | - |
| 7 | Bridge junction pocket | 1.5 mm cord about 106 mm under the cover, potted wire tunnels, waterproof panel socket | 27 % |

Checked in CAD: with all seals in place there is no open path from outside to inside; removing
any one of seals 1, 2, 3, 4 or 6 opens a path (so the test does detect leaks).

Not covered by any CAD check:
- **FDM prints are porous.** Print the pod bodies, caps and eyepiece modules with 4+ walls and
  seal them (thin epoxy coat inside, or solvent/paint sealing). Resin or SLS/MJF prints are better.
- The seam between the two first lenses is glass against glass: fill it with silicone as well.
- O-ring grooves need smooth surfaces: the rear flange groove is on the print bed side on purpose.
- Use a panel socket that is itself rated waterproof (GX12 with seal, or SP13 - then change
  `pwr_conn_dia` to 13.2).
- A sealed housing fogs: put a small silica-gel sachet in each pod.

## Print list

| Part | Qty | Colour | Orientation in the STL |
|---|---|---|---|
| pod_body_R / _L | 1 each | tan | rear flange on the bed, tubes pointing up |
| eyepiece_module_R / _L | 1 each | black | flange face on the bed |
| objective_cap_x4 | 4 | black | front face on the bed |
| core_x4 | 4 | black | on its side |
| camera_mount_x4 | 4 | black | flat |
| lens_spacer_1_x4, lens_spacer_2_x4, lens_retainer_x4 | 4 each | matte black | flat |
| bridge | 1 | tan | upside down |
| bridge_cover | 1 | tan | flat |

Inside of the pods and eyepiece modules must be matte black.

## Hardware
- 12x achromat 20 x 50 mm (above), 4x 0.5" micro-OLED with composite-video driver board (28 x 28 mm),
  4x 19 x 19 mm low-light analog camera, 4x 8 mm M12 lens
- Inserts: 14x M3 heat-set (8 rear flanges, 4 saddles, 2 mount shoe)
- 8x M3x10 countersunk (eyepiece modules) - 4x M3x8 + washers (IPD slots) - 2x M3x6 (mount shoe)
- 4x M3x8 button head + 4x M3 square nut DIN 562 (focus lock)
- 8x M2.5x6 (objective caps) - 4x M2.5x8 (bridge cover)
- 12x M2x10 socket head (aiming screws, self-tapping into the core) with 12 soft pads: silicone
  tube 2 mm bore, 5 mm outside, cut 4 mm long (compressed to 3 mm), or small compression springs
- 8x M2x4 (collar to the camera's side holes; M2x3 if the holes are shallow) - 4x M2x5 + washer (board keepers)
- O-rings: 4x 34x2.0, 4x 26x1.5, 4x 3x1.5, 0.35 m of 2.0 mm cord, 0.15 m of 1.5 mm cord
- 4x internal circlip for 30 mm bore, 4x polycarbonate window 30 x 2.5
- Waterproof 2-pin panel socket + plug, 470 uF / 10 V capacitor, 4x inline 2-pin micro connectors,
  silicone wire 26-28 AWG (red / black / yellow), epoxy, neutral-cure silicone

## Wiring (see preview_wiring.png)
Unchanged from v0.3.
- One 5 V feed: supply -> panel socket -> junction in the bridge (capacitor across 5 V / ground)
  -> one pair of wires per pod, potted where they enter the pod.
- Inside a pod the pair splits (inside the potting) into two leads with inline 2-pin sockets.
- On each core: plug -> driver board VIN / GND; camera +5 V and ground are taken from the same
  pads; camera video (yellow) -> driver CVBS input; OLED flex -> driver board connector.
- About 1.4 A at 5 V in total.
- The driver-board layout in the model is representative: pad and connector positions on your
  board will differ, the wire lengths have slack for that.

## Assembly order
1. Grind and blacken the lenses. Build the eyepiece stacks into the modules, let the silicone
   cure. Fit the cord O-ring, bolt the modules on.
2. Solder the pod harness, pull it through the saddle hole, pot the hole.
3. Dress each core on the bench: OLED + flex, driver board (keeper screw), camera in its collar
   on the three screws and pads, wires. Drop the square nut into its slot. Power it up and check
   the picture before it goes in.
4. Slide the outer core in (plug the 2-pin connector as it goes), then the inner core.
   Start the focus-lock screw (with O-ring) into the nut from below.
5. Focus each channel (above), tighten the lock screws.
6. Line up the four pictures (above).
7. Window: O-ring, window, circlip. Cap: O-ring on the spigot, light grease, push in, 2 screws.
8. Bridge: wires through the tunnels into the pocket, solder, pot the tunnels, cover with O-ring.

## Checked in CAD (report.json)
- No part overlaps another, over the whole focus travel and at IPD 56, 64 and 74 mm.
- Smallest clearances: 0.2 mm lens to bore (a fit), 0.5 mm core to cap, 0.7 mm camera at full
  +/-2.5 deg tilt, about 1 mm wires to walls.
- Both cores slide in from the front with the other one fitted; the caps plug in.
- Leak-path test as above. All printable parts are single closed solids.

## Still assumed, not measured
- 0.5" OLED module: outline 17.8 x 15.2 mm is from seller listings; its 3.0 mm thickness and the flex position are assumed
- Driver board thickness and connector positions
- Camera: position and depth of the M2 side holes, image area in 4:3 mode
- Eye model for the glance figures: 4 mm pupil, centre of rotation 10.5 mm behind it
- Mount shoe geometry (placeholder on a flat pad)

## Known limitations
- Nothing has been built. The optical figures assume lenses made to the catalogue prescription,
  centred and spaced as modelled; printed seats will not be perfect.
- Vertical view is 23.5 deg, a letterbox compared with the real goggle's 40 deg.
- About 5 % pincushion distortion at the edge of each channel; straight lines bow slightly there.
- Twelve lenses need a ground flat.
- No battery box yet.

## Files
`quad_nvg.py` (model + checks) and `render.py` (previews) are in this folder. The ray tracer and
the scripts behind the optical figures are in `05_analysis_code/`; images are in `04_images/`.
