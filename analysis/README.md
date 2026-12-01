# Analysis code (v0.6)

Python 3 with numpy. Run from this folder.

| File | What it does | Output |
|---|---|---|
| `optics.py` | small sequential ray tracer, used by the two eyepiece scripts | none when imported |
| `eyepiece_v06.py` | v0.6 eyepiece (three 24 x 41 mm achromats, stand-in prescription) for both display sizes | `eyepiece_v06.json` |
| `eyepiece_v06_tolerance.py` | the same eyepiece traced with six plausible lens shapes: how much the unknown prescription matters | `eyepiece_v06_tolerance.json` |
| `low_light.py` | rough photon budget for one channel, with and without the infrared light | `low_light.json` |

`optics.py` is a copy of the one in `archive/v0.4.1/05_analysis_code/`, where the scripts for the
older designs are kept.

The housing model and its checks are in `hardware/v0.9/`.
