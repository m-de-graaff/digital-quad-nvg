# Design history

| Version | Request | What changed | Result |
|---|---|---|---|
| research 1 | real goggle's dimensions | reference data on the GPNVG-18 | see `01_real_gpnvg_reference.md` |
| research 2 | components, analog allowed | analog low-light camera, composite micro-OLED, M12 lens, one 5 V feed | see `02_components.md` |
| v0.1 | "design the CAD" | first parametric model: four tubes, bridge, pods split in halves | fits checked with an interference test |
| v0.2 | "look more like a GPNVG, make everything fit" | proportions and details of the real goggle, eyecups, caps, bridge; fit checks found and fixed three collisions | parts fit, GPNVG-like look |
| - | "are you 100 % sure this would work?" | answered no, with the risk list | see `04_risks_and_open_questions.md` |
| v0.3 | "add wiring, realistic components, waterproof" | one-piece pods, seven seals, slide-in electronics cores, modelled wires and connectors, CAD leak-path test | 230 mm wide, 120 mm long, about 447 g |
| - | "bigger or circular screens?" | 0.5" panel is the practical step up; round panels are not sold, use a round mask | adopted in v0.4 |
| v0.4 | "make sure the image is actually clear" | three-achromat eyepiece, 0.5" panel, camera aiming screws, 24 deg tube angle, axes crossing 5 mm behind the pupil | 228 mm wide, 135 mm long, about 553 g, about 80 x 23.5 deg |
| v0.4.1 | this package | display pocket corrected to the 17.8 x 15.2 mm outline found in seller listings | checks re-run |

## How it looked at each step

![v0.1 overview](../04_images/older_versions/v0.1/preview_overview.png)

*v0.1: first model.*

![v0.2 render](../04_images/older_versions/v0.2/preview_hero.png)

*v0.2: reworked to look like the real goggle.*

![v0.3 render](../04_images/older_versions/v0.3/preview_hero.png)

*v0.3: sealed, with electronics and wiring.*

![v0.4.1 render](../04_images/preview_hero.png)

*v0.4.1: longer eyepieces, 24 deg between the tubes.*

The renders of the earlier versions were made by the `render.py` inside each zip in `03_design/previous_versions/`.

## Corrections made along the way
- v0.1-v0.3 assumed a single 20 mm f = 14 mm eyepiece lens. Ray tracing showed that cannot be
  sharp off-centre.
- An early recommendation of a 6 mm camera lens was wrong for this eyepiece; 8 mm is right.
- v0.3 had strap screws poking through the tube wall; the checks did not include fasteners
  then. They do now.
- In v0.4 a rendering exposed that the lens solids were only half-modelled; fixed, and the
  checks re-run on the full lenses.
- A first v0.4 eyepiece used a made-up lens prescription. It was replaced by a real catalogue
  lens, which also turned out to match an 8 mm camera lens.

Older versions are kept in `03_design/previous_versions/` for reference. Build from v0.4.1 only.
