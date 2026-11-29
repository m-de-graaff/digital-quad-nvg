#!/usr/bin/env python3
"""Would a field-flattening lens in front of the display remove the eyepiece's field curvature?"""
import json
import optics as o
d = json.load(open("optics.json"))
els = [tuple(e) for e in d["three achromats"]["elements"]]
AP = [9.25, 8.9, 8.9, 8.9, 8.9, 8.9]
built, i = [], 0
for e in els:
    if e[0] == "lens":
        e = e[:5] + (AP[i],) + e[6:]; i += 1
    built.append(e)
res = []
for glass in ("BK7", "SF5"):
    for R in (9, 10, 11, 12, 13, 15, 17, 20, 25, 30):
        for gap in (0.5, 1.5, 2.5, 3.5):
            for orient in ("concave to eye", "concave to display"):
                fl = ("lens", -R, 0, 1.5, glass, 7.5) if orient == "concave to eye" else ("lens", 0, R, 1.5, glass, 7.5)
                try:
                    a = o.analyse(built + [("gap", gap), fl], nf=5)
                except Exception as ex:
                    continue
                if a["bfl"] < 0.8:
                    continue
                res.append(dict(glass=glass, R=R, gap=gap, orient=orient, efl=a["efl"], bfl=a["bfl"], hfov=a["hfov"], worst_fixed=a["worst_blur"],
                                worst_refocus=a["worst_blur_refocused"], curv=[f["refocus_dioptres"] for f in a["fields"]],
                                dist=a["fields"][-1]["distortion_pct"], light=a["fields"][-1]["light_pct"], fringe=max(f["colour_fringe_arcmin"] for f in a["fields"])))
res.sort(key=lambda r: r["worst_fixed"])
json.dump(res, open("flattener.json", "w"), indent=1)
for r in res[:14]:
    print(r)
