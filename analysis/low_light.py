#!/usr/bin/env python3
"""Rough photon budget for one v0.6 channel: electrons collected per displayed pixel per frame, and the
signal-to-noise ratio that follows (shot noise + read noise). An estimate to compare cases, not a measurement.
Every input marked [A] is an assumption."""
import json
from math import pi, sqrt

PH_PER_LUX = 4.1e15        # photons / m2 / s in 1 lux of 555 nm light
NIR_GAIN = {"moon": 1.8, "stars": 3.0}   # [A] extra photons a sensor without an IR-cut filter collects, relative to the visible ones
RHO = 0.3                  # [A] scene reflectance
T_LENS, F_NUM = 0.85, 1.2  # [A] lens transmission and aperture (8 mm M12 "starlight" lens)
QE, QE_850 = 0.6, 0.4      # [A] IMX462 averaged over visible + near infrared, and at 850 nm
READ = 1.0                 # [A] read noise at high gain, electrons
PATCH = (1335 / 1024 * 2.9e-6) ** 2      # sensor area shown by one display pixel (0.39" variant, 8 mm lens)
SCENES = {"full moon (0.2 lux)": (0.2, "moon"), "quarter moon (0.02 lux)": (0.02, "moon"), "starlight (0.001 lux)": (0.001, "stars"),
          "overcast, no moon (0.0001 lux)": (0.0001, "stars")}


def snr(e):
    return e / sqrt(e + READ ** 2)


def passive(lux, kind, t):
    return lux * PH_PER_LUX * NIR_GAIN[kind] * RHO * T_LENS / (4 * F_NUM ** 2) * PATCH * t * QE


def lit(watts, cone_deg, dist, t, rho=0.4):
    from math import cos, radians
    omega = 2 * pi * (1 - cos(radians(cone_deg / 2)))
    irr = watts / (omega * dist ** 2)                         # W / m2 on the scene
    ph = irr / (6.626e-34 * 3e8 / 850e-9)
    return ph * rho * T_LENS / (4 * F_NUM ** 2) * PATCH * t * QE_850


out = {"passive": {}, "infrared_light_1W_60deg": {}}
for name, (lux, kind) in SCENES.items():
    out["passive"][name] = {f"1/{n} s": dict(electrons=round(passive(lux, kind, 1 / n), 2), snr=round(snr(passive(lux, kind, 1 / n)), 1)) for n in (30, 8)}
for d in (10, 20, 50, 80):
    e = lit(1.0, 60, d, 1 / 30)
    out["infrared_light_1W_60deg"][f"{d} m"] = dict(electrons=round(e, 1), snr=round(snr(e), 1))
json.dump(out, open("low_light.json", "w"), indent=1)
print(json.dumps(out, indent=1))
