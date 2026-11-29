#!/usr/bin/env python3
"""Eyepiece stacks from two real catalogue achromats (20 mm dia): 50 mm FL (R 36.92/-25.65/-77.89, CT 4.8+2.0, N-SSK8/N-SF56)
and 40 mm FL (R 27.63/-17.58/-171.25, CT 8.0+2.0, N-BAF10/N-SF10). Crown side towards the eye."""
import itertools, json
from math import atan, degrees, tan, radians
import numpy as np
import optics as o
o.GLASS.update(SSK8=(1.6177, 49.83), SF56=(1.7847, 26.08), BAF10=(1.6700, 47.11), SF10=(1.7283, 28.53))
L = {"50": lambda a: [("lens", 36.92, -25.65, 4.8, "SSK8", a), ("lens", -25.65, -77.89, 2.0, "SF56", 8.9)],
     "40": lambda a: [("lens", 27.63, -17.58, 8.0, "BAF10", a), ("lens", -17.58, -171.25, 2.0, "SF10", 8.9)]}
res = []
for combo in itertools.product(("40", "50"), repeat=3):
    for g in (0.5, 1.5):
        els = []
        for i, c in enumerate(combo):
            els += L[c](9.25 if i == 0 else 8.9)
            if i < 2: els.append(("gap", g))
        a = o.analyse(els, nf=5)
        surfs = o.build(els, 22.0); zb = 22.0 + a["length"] + a["bfl"]
        def cx(th):
            P, D = o.bundle(th, 0.05); Po, Do, al = o.trace(surfs, P, D, 0.53)
            return float(np.mean(o.at_plane(Po, Do, zb)[:, 0])) if al.all() else 99.0
        lo, hi = 0.0, 28.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if cx(mid) < 5.07 else (lo, mid)
        hh = lo
        seam = cx(14.25) * 4.17 / 10.14
        res.append(dict(stack="/".join(combo), gap=g, efl=a["efl"], bfl=a["bfl"], length=a["length"], blur=[f["blur_refocused_arcmin"] for f in a["fields"]],
                        curv=a["fields"][-1]["refocus_dioptres"], fringe=max(f["colour_fringe_arcmin"] for f in a["fields"]), light=a["fields"][-1]["light_pct"],
                        half_fov=round(hh, 1), overlap=round(2 * hh - 28.5, 1), total=round(2 * (28.5 + hh), 1), unity_f=round(a["efl"] * 4.17 / 10.14, 2),
                        seam_gap_6mm=round(2 * (14.25 - degrees(atan(seam / 6))), 1), seam_gap_8mm=round(2 * (14.25 - degrees(atan(seam / 8))), 1)))
for r in sorted(res, key=lambda r: r["efl"]):
    print(r)
json.dump(res, open("stock2.json", "w"), indent=1)
