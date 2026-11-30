# Digital quad night-vision goggle (GPNVG-style, for airsoft)

**Active design: v0.8.** Four working tubes, digital video; the v0.6 goggle in a housing shaped after the real GPNVG. It is designed and checked on the
computer; nothing has been bought, printed or measured.

![Front view of the v0.8 model](hardware/v0.8/render_front.png)

## Where things are

| Folder | Contents | State |
|---|---|---|
| `hardware/v0.8/` | housing model (`quad_nvg.py`), STEP, STL files, check results, renders, `BUILD_NOTES.md`, `BENCH_TEST.md`; `variant_0.5in/` for the larger display | active |
| `software/` | Raspberry Pi set-up for one channel | active, never run on hardware |
| `analysis/` | ray trace of the eyepiece and the low-light estimate (unchanged since v0.6) | active |
| `docs/design/` | the v0.6 note (optics, electronics, expected performance, parts and prices), the v0.7 note (restyle) and the v0.8 note (GPNVG shape) | active |
| `archive/` | v0.7, v0.6, v0.5, v0.4.1 and v0.1 to v0.3, each as it was left | reference only |

## Read first

1. `docs/design/2026-11-28-v0.6-digital-quad.md`: how the goggle works, what it should do, what is unknown.
2. `docs/design/2026-11-30-v0.8-gpnvg-look.md`: what v0.8 changed on the outside, and what that cost.
3. `hardware/v0.8/BENCH_TEST.md`: the one-channel test to run before buying four of anything.
4. `hardware/v0.8/BUILD_NOTES.md`: what is checked, what is assumed, print list.

## v0.8 in short

- Per tube: 8 mm lens, IMX462 camera, Raspberry Pi Zero 2 W, HDMI, 0.39" micro-OLED, three-lens eyepiece.
- View: 27 x 20 deg per tube, 69 x 20 deg in total (real goggle: 97 x 40 deg).
- Sharpness: about 20/30 to 20/35 in the centre, on paper.
- 801 g without battery, 230 mm wide, 75.5 mm tall, pods 155 mm long.
- Parts: about EUR 1,380. One bench channel: about EUR 330.

## Next step

Buy three of the eyepiece lenses (about EUR 42) and measure the centre thickness of one. That is
test 0 in `BENCH_TEST.md`, and it decides whether the eyepiece works.

## Open decisions

- Display size: 0.39" (in budget) or 0.5" (wider view, about EUR 290 over budget).
- Camera: Kurokesu 462M (EUR 108, no filter, standard driver) or Arducam B0444 (EUR 55, filter to remove, own driver).

## Rules for this repository

- A new version goes in a new folder (`hardware/v0.9/`). The version it replaces moves to `archive/`.
- Archived versions are not edited.
