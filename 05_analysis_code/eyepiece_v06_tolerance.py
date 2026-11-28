#!/usr/bin/env python3
"""How much does the v0.6 eyepiece depend on the unknown prescription of the 24 x 41 mm achromats?
Traces the three-lens stack with four different plausible lens designs of the same diameter and focal length,
and with the focal length off by +/-5 %. The spread is what the housing has to absorb."""
import json
from math import sqrt
import numpy as np
import optics as o

o.GLASS.update(BAF10=(1.6700, 47.11), SF10=(1.7283, 28.53), SSK8=(1.6177, 49.83), SF56=(1.7847, 26.08), F2=(1.6200, 36.37), K9=(1.5168, 64.17), ZF2=(1.6727, 32.2))
AP1, AP = 11.25, 10.9


def scaled(R1, R2, R3, t1, t2, g1, g2, f_nom, f=41.0, t_min=None):
    k = f / f_nom
    t1k = t1 * k if t_min is None else max(t1 * k, t_min)
    return lambda a: [("lens", R1 * k, R2 * k, t1k, g1, a), ("lens", R2 * k, R3 * k, t2 * k, g2, AP)]


def generic(f, crown, flint, tc, tf=2.0):
    """thin-lens achromat with an equi-convex crown, as cheap doublets are often made"""
    n1, v1 = o.GLASS[crown]; n2, v2 = o.GLASS[flint]
    f1, f2 = f * (v1 - v2) / v1, -f * (v1 - v2) / v2
    R1 = 2 * (n1 - 1) * f1
    R3 = 1 / (-1 / R1 - 1 / (f2 * (n2 - 1)))
    return lambda a: [("lens", R1, -R1, tc, crown, a), ("lens", -R1, R3, tf, flint, AP)]


DESIGNS = {
    "stand-in used in the CAD (BAF10/SF10 catalogue lens, scaled)": scaled(27.63, -17.58, -171.25, 8.0, 2.0, "BAF10", "SF10", 40.0),
    "SSK8/SF56 catalogue lens, scaled, thick enough for 24 mm": scaled(36.92, -25.65, -77.89, 4.8, 2.0, "SSK8", "SF56", 50.0, t_min=7.5),
    "generic K9/ZF2 doublet, equi-convex crown": generic(41.0, "K9", "ZF2", 9.5),
    "generic K9/F2 doublet, equi-convex crown": generic(41.0, "K9", "F2", 11.0),
    "stand-in, focal length 5 % short (39 mm)": scaled(27.63, -17.58, -171.25, 8.0, 2.0, "BAF10", "SF10", 40.0, f=39.0),
    "stand-in, focal length 5 % long (43 mm)": scaled(27.63, -17.58, -171.25, 8.0, 2.0, "BAF10", "SF10", 40.0, f=43.0),
}
out = {}
for name, L in DESIGNS.items():
    els = L(AP1) + [("gap", 0.5)] + L(AP) + [("gap", 0.5)] + L(AP)
    try:
        r = {}
        for panel, hw in (("0.39", 3.96), ("0.5", 5.07)):
            a = o.analyse(els, er=22.0, half_w=hw, nf=5)
            f = a["fields"]
            r[panel] = dict(half_fov=f[-1]["angle"], blur_centre=f[0]["blur_refocused_arcmin"], blur_edge=max(x["blur_refocused_arcmin"] for x in f),
                            edge_light=f[-1]["light_pct"], fringe=max(x["colour_fringe_arcmin"] for x in f))
        out[name] = dict(efl=a["efl"], gap_to_display=a["bfl"], stack_length=a["length"], **r)
    except Exception as e:
        out[name] = dict(error=str(e))
ok = [v for v in out.values() if "efl" in v]
out["spread"] = dict(efl=[min(v["efl"] for v in ok), max(v["efl"] for v in ok)], gap_to_display=[min(v["gap_to_display"] for v in ok), max(v["gap_to_display"] for v in ok)],
                     stack_length=[min(v["stack_length"] for v in ok), max(v["stack_length"] for v in ok)],
                     worst_edge_blur=max(max(v["0.39"]["blur_edge"], v["0.5"]["blur_edge"]) for v in ok))
json.dump(out, open("eyepiece_v06_tolerance.json", "w"), indent=1)
for k, v in out.items():
    print(k, json.dumps(v))
