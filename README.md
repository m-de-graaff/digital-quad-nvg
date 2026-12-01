# Digital quad night-vision goggle (GPNVG-style, for airsoft)

**Active design: v0.9.** Four working tubes, digital video; the v0.6 goggle in a housing shaped after the real GPNVG, with the electronics in the pods. It is designed and checked on the
computer; nothing has been bought, printed or measured.

![Front view of the v0.9 model](hardware/v0.9/render_front.png)

## Where things are

| Folder | Contents | State |
|---|---|---|
| `hardware/v0.9/` | housing model (`quad_nvg.py`), STEP, STL files, check results, renders, `BUILD_NOTES.md`, `BENCH_TEST.md`; `variant_0.5in/` for the larger display | active |
| `software/` | Raspberry Pi set-up for one channel | active, never run on hardware |
| `analysis/` | ray trace of the eyepiece and the low-light estimate (unchanged since v0.6) | active |
| `docs/design/` | the v0.6 note (optics, electronics, expected performance, parts and prices), and the notes on what v0.7, v0.8 and v0.9 changed on the outside | active |
| `archive/` | v0.8, v0.7, v0.6, v0.5, v0.4.1 and v0.1 to v0.3, each as it was left | reference only |

## Read first

1. `docs/design/2026-11-28-v0.6-digital-quad.md`: how the goggle works, what it should do, what is unknown.
2. `docs/design/2026-12-01-v0.9-pod-decks.md`: what v0.9 changed, and what that cost.
3. `hardware/v0.9/BENCH_TEST.md`: the one-channel test to run before buying four of anything.
4. `hardware/v0.9/BUILD_NOTES.md`: what is checked, what is assumed, print list.

## v0.9 in short

- Per tube: 8 mm lens, IMX462 camera, Raspberry Pi Zero 2 W, HDMI, 0.39" micro-OLED, three-lens eyepiece.
- View: 27 x 20 deg per tube, 69 x 20 deg in total (real goggle: 97 x 40 deg).
- Sharpness: about 20/30 to 20/35 in the centre, on paper.
- 825 g without battery, 238 mm wide, 80 mm tall, pods 159 mm long.
- Parts: about EUR 1,380. One bench channel: about EUR 330.

## Next step

Buy three of the eyepiece lenses (about EUR 42) and measure the centre thickness of one. That is
test 0 in `BENCH_TEST.md`, and it decides whether the eyepiece works.

## Open decisions

- Display size: 0.39" (in budget) or 0.5" (wider view, about EUR 290 over budget).
- Camera: Kurokesu 462M (EUR 108, no filter, standard driver) or Arducam B0444 (EUR 55, filter to remove, own driver).

## Rules for this repository

- A new version goes in a new folder (`hardware/v1.0/`). The version it replaces moves to `archive/`.
- Archived versions are not edited.
