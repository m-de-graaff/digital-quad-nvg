# Analysis code

Python 3 with numpy and matplotlib. Run from this folder.

| File | What it does | Output |
|---|---|---|
| `optics.py` | small sequential ray tracer; compares eyepiece types | `optics.json` |
| `stock.py`, `stock2.py` | eyepieces built from two catalogue achromats with published prescriptions | `stock.json`, `stock2.json` |
| `final_optics.py` | every optical figure quoted for the chosen eyepiece, camera match, glance simulation | `final_optics.json` |
| `eyepiece_v06.py` | v0.6 eyepiece (three 24 x 41 mm achromats, stand-in prescription) for both display sizes | `eyepiece_v06.json` |
| `eyepiece_v06_tolerance.py` | the same eyepiece traced with six plausible lens shapes: how much the unknown prescription matters | `eyepiece_v06_tolerance.json` |
| `low_light.py` | rough photon budget for one v0.6 channel, with and without the infrared light | `low_light.json` |
| `charts.py` | draws the two clarity charts from the JSON files | `clarity_*.png` |
| `search.py`, `asbuilt.py`, `flattener.py`, `gaze.py` | earlier steps: generic-lens search, aperture check, field-flattener test, first glance model. Kept as a record; they describe the superseded 45 mm lens design | their `.json` |

The CAD model and its checks are in `03_design/current_v0.4.1/` (`quad_nvg.py`, needs CadQuery;
`render.py`, needs numba and matplotlib).

## Which script makes which image

| Image in `04_images/` | Script | Needs |
|---|---|---|
| `clarity_budget.png`, `clarity_glance.png` | `charts.py` (run here; pass `../04_images` as the output folder) | `optics.json`, `final_optics.json` |
| `research_fov_comparison.png`, `research_cost_breakdown.png` | `research_figures.py` | `../02_shopping_list/shopping_list.xlsx` |
| `preview_hero.png`, `preview_views.png`, `preview_internals.png`, `preview_wiring.png`, `preview_optics.png` | `../03_design/current_v0.4.1/render.py out` (rebuilds the model and runs the checks first, about 3 minutes; add `nocheck` to skip them) | CadQuery, numba |
| `older_versions/` | the `render.py` inside each zip in `../03_design/previous_versions/` | CadQuery, numba |
| `../research_report.html` | `build_report.py` | Python `markdown` package |

To regenerate the data itself: `python3 optics.py`, then `python3 final_optics.py` (a few minutes).
