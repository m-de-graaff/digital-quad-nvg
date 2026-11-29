#!/usr/bin/env python3
"""Eyepiece from a real catalogue lens: three 20 mm dia x 50 mm FL cemented achromats
(published prescription of the Edmund Optics 49-945 family: R 36.92 / -25.65 / -77.89, CT 4.8 + 2.0, N-SSK8 / N-SF56)."""
import itertools, json
import optics as o
o.GLASS["SSK8"] = (1.6177, 49.83)
o.GLASS["SF56"] = (1.7847, 26.08)
A = [("lens", 36.92, -25.65, 4.8, "SSK8", 9.25), ("lens", -25.65, -77.89, 2.0, "SF56", 9.25)]       # crown towards the eye
B = [("lens", 77.89, 25.65, 2.0, "SF56", 9.25), ("lens", 25.65, -36.92, 4.8, "SSK8", 9.25)]        # flint towards the eye
res = []
for combo in itertools.product("AB", repeat=3):
    for g in (0.4, 1.0, 2.0):
        els = []
        for i, c in enumerate(combo):
            els += (A if c == "A" else B)
            if i < 2:
                els.append(("gap", g))
        a = o.analyse(els, nf=5)
        res.append(dict(order="".join(combo), gap=g, efl=a["efl"], bfl=a["bfl"], length=a["length"], centre=a["fields"][0]["blur_arcmin"],
                        refocused=[f["blur_refocused_arcmin"] for f in a["fields"]], curv=[f["refocus_dioptres"] for f in a["fields"]],
                        fringe=max(f["colour_fringe_arcmin"] for f in a["fields"]), dist=a["fields"][-1]["distortion_pct"], light=a["fields"][-1]["light_pct"], els=els))
res.sort(key=lambda r: max(r["refocused"]))
for r in res[:10]:
    print({k: v for k, v in r.items() if k != "els"})
json.dump(res, open("stock.json", "w"), indent=1)
