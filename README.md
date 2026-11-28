# Digital quad night-vision goggle (GPNVG-style, for airsoft) - complete project package

Status on 28 November 2026: **designed and checked on the computer; nothing has been built.**
Latest design: v0.6 (four working tubes, digital video), in `03_design/v0.6/`; start with
`docs/design/2026-11-28-v0.6-digital-quad.md` and `03_design/v0.6/BENCH_TEST.md`. v0.5 (two working
tubes, bought eyepieces) is the simpler, lighter fallback. The sections below describe v0.4.1, the
first four-channel design. All three are kept unchanged in their folders.

![Render of the v0.4.1 model](04_images/preview_hero.png)

## What is in here

| Folder | Contents |
|---|---|
| `research_report.html` | all research notes in one file with every image embedded; opens in any browser |
| `01_research/` | the same notes as Markdown, with the images linked in |
| `02_shopping_list/` | `shopping_list.xlsx` (all lines, sources, totals) and a one-page summary |
| `03_design/current_v0.4.1/` | STEP assembly, 12 STL files, `BUILD_NOTES.md`, `report.json` (check results), model source |
| `03_design/v0.5/` | binocular-first version: model source, STEP, 6 STL files, `BUILD_NOTES.md`, `report.json`, previews |
| `03_design/v0.6/` | digital quad: model source, STEP, STL files, `BUILD_NOTES.md`, `BENCH_TEST.md`, `report.json`, previews; `variant_0.5in/` for the larger display |
| `06_software/` | sketch of the Raspberry Pi set-up for one channel (never run on hardware) |
| `docs/design/` | design decisions, with the part prices found on 28 November 2026 |
| `03_design/previous_versions/` | v0.1, v0.2, v0.3 as delivered earlier (reference only) |
| `04_images/` | renders, cutaways, wiring diagram, clarity charts; older versions in a subfolder |
| `05_analysis_code/` | the ray tracer and the scripts behind every chart and figure; its README says which script makes which image |

## The design in ten lines
- Four channels: 8 mm lens -> analog low-light camera -> composite video -> 0.5" micro-OLED -> three-lens eyepiece.
- View: 31.7 x 23.5 deg per tube, about 80 x 23.5 deg in total (real goggle: 97 x 40 deg).
- Sharpness: about 20/70 vision, limited by composite video; the eyepiece is better than that.
- Tubes 24 deg apart, axes crossing 5 mm behind the eye pupil.
- Each camera on three aiming screws so the four pictures can be lined up.
- Sealed: one-piece pods, seven seals, potted cable exits.
- One 5 V feed, about 1.4 A.
- 228 mm wide, 135 mm long, estimated 553 g without battery.
- Parts cost: about $1,160 to $3,290 depending mainly on displays and eyepiece lenses.
- IPD adjustable 56-74 mm; focus by sliding each electronics core.

## Read first
1. `01_research/04_risks_and_open_questions.md` - what is proven and what is not.
2. `03_design/current_v0.4.1/BUILD_NOTES.md` - how to build, focus and align it.
3. `02_shopping_list/shopping_list.md` - what to buy first for one test channel.

## Decisions still open
- Tube angle: 24 deg (cleaner seam, about 80 deg) or 28.5 deg (the real goggle's splay, 89 deg, visible seam).
- Video chain: analog (about 20/70) or digital (about 20/35, different electronics).
- Eyepiece lenses: catalogue (known prescription, about $1,000 more) or generic.

## About the research notes
The first two research rounds were given as chat answers. The notes here were rewritten and
re-sourced on 27-28 November 2026; every link in them was found in that session. Prices move.
