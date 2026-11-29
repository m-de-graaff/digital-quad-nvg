#!/usr/bin/env python3
"""As-built check of the chosen eyepiece: real clear apertures from the CAD (seat lip, spacer rings),
true field angle at the panel edges, and what happens when the eye is not exactly on axis."""
import json
from math import radians, tan, degrees, atan
import numpy as np
import optics as o

d = json.load(open("optics.json"))
els = [tuple(e) for e in d["three achromats"]["elements"]]
AP = [9.25, 8.9, 8.9, 8.9, 8.9, 8.9]                      # crown/flint of lens 1, 2, 3 (lip, then spacer-ring bore)
built, i = [], 0
for e in els:
    if e[0] == "lens":
        e = e[:5] + (AP[i],) + e[6:]; i += 1
    built.append(e)

out = {}
a = o.analyse(built, nf=9)
out["as_built"] = a
efl, zb = a["efl"], 22.0 + a["length"] + a["bfl"]
surfs = o.build(built, 22.0)
k = 3437.75 / efl


def chief_x(th, wl=0.53, dx=0.0):
    P, D = o.bundle(th, 0.05); P[:, 0] += dx
    Po, Do, al = o.trace(surfs, P, D, wl)
    return float(np.mean(o.at_plane(Po, Do, zb)[:, 0]))


def angle_for(h):
    lo, hi = 0.0, 25.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if chief_x(mid) < h: lo = mid
        else: hi = mid
    return (lo + hi) / 2


out["true_half_fov_deg"] = dict(horizontal=round(angle_for(5.07), 2), vertical=round(angle_for(3.82), 2), diagonal=round(angle_for(6.35), 2))
# local angular size of one pixel (9.9 um pitch on a 1024-wide 10.14 mm panel) at centre and edge
px = 10.14 / 1024
def pix_arcmin(th):
    return 60 * 0.02 / ((chief_x(th + 0.01) - chief_x(th - 0.01)) / px)
out["pixel_arcmin"] = dict(centre=round(pix_arcmin(0.0), 2), edge=round(pix_arcmin(out["true_half_fov_deg"]["horizontal"] - 0.1), 2))

# eye off axis: decentre the 4 mm pupil
def blur_dec(th, dx, refocus=True):
    best = 1e9
    for z in (np.linspace(zb - 1.2, zb + 1.2, 97) if refocus else [zb]):
        pts = []
        tot = got = 0
        for wl in o.WL_WHITE:
            P, D = o.bundle(th, 2.0); P[:, 0] += dx
            Po, Do, al = o.trace(surfs, P, D, wl)
            tot += len(al); got += al.sum()
            pts.append(o.at_plane(Po[al], Do[al], z))
        pts = np.vstack(pts)
        b = 2 * k * float(np.sqrt(np.mean(np.sum((pts - pts.mean(axis=0)) ** 2, axis=1))))
        best = min(best, b)
    return round(best, 2), round(100 * got / tot)

out["eye_off_axis"] = {}
for dx in (0.0, 2.0, 4.0):
    out["eye_off_axis"][f"{dx:.0f} mm"] = {f"{th:.0f} deg": blur_dec(th, dx) for th in (0.0, 8.0, 14.0, -14.0)}
json.dump(out, open("asbuilt.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "as_built"}, indent=1))
print({k: a[k] for k in ("efl", "bfl", "length", "hfov")})
for f in a["fields"]:
    print(f)
