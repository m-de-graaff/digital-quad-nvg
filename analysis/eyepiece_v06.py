#!/usr/bin/env python3
"""v0.6 eyepiece: three cemented achromats 24 mm dia x 41 mm FL (AliExpress item 1005008142795854, variant 24F41G).
The seller publishes no prescription. STAND-IN used here: the catalogue 20 x 40 mm achromat of stock2.py
(R 27.63 / -17.58 / -171.25, CT 8.0 + 2.0, N-BAF10 / N-SF10) scaled by 1.025. Treat every number as a
prediction to be measured on the first lenses; focal length and back focus depend on the real glass thickness."""
import json
from math import atan, degrees
import numpy as np
import optics as o

o.GLASS.update(BAF10=(1.6700, 47.11), SF10=(1.7283, 28.53))
K, AP1, AP, GAP = 1.025, 11.25, 10.9, 0.5
PANELS = {"0.39": (7.92, 6.00, 1024, 768), "0.5": (10.14, 7.64, 1024, 768)}
SENSOR_PX, SENSOR_W, SENSOR_H = 2.9e-3, 1920, 1080          # IMX462


def stack():
    els = []
    for i in range(3):
        a = AP1 if i == 0 else AP
        els += [("lens", 27.63 * K, -17.58 * K, 8.0 * K, "BAF10", a), ("lens", -17.58 * K, -171.25 * K, 2.0 * K, "SF10", AP)]
        if i < 2:
            els.append(("gap", GAP))
    return els


def chief(surfs, zb, th):
    P, D = o.bundle(th, 0.05)
    Po, Do, _ = o.trace(surfs, P, D, 0.53)
    return float(np.mean(o.at_plane(Po, Do, zb)[:, 0]))


def angle_for(surfs, zb, h):
    lo, hi = 0.0, 30.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if chief(surfs, zb, mid) < h else (lo, mid)
    return (lo + hi) / 2


def main():
    els, out = stack(), {}
    for name, (w, h, nx, ny) in PANELS.items():
        a = o.analyse(els, er=22.0, half_w=w / 2, nf=7)
        surfs = o.build(els, 22.0)
        zb = 22.0 + a["length"] + a["bfl"]
        hh, hv = angle_for(surfs, zb, w / 2), angle_for(surfs, zb, h / 2)
        px = w / nx
        pix = lambda th: 60 * 0.02 / ((chief(surfs, zb, th + 0.01) - chief(surfs, zb, th - 0.01)) / px)
        r = dict(efl=a["efl"], bfl=a["bfl"], length=a["length"], half_fov_h=round(hh, 2), half_fov_v=round(hv, 2),
                 pixel_arcmin_centre=round(pix(0.0), 2), pixel_arcmin_edge=round(pix(hh - 0.1), 2),
                 blur_refocused_arcmin=[f["blur_refocused_arcmin"] for f in a["fields"]], field_angles=[f["angle"] for f in a["fields"]],
                 edge_distortion_pct=a["fields"][-1]["distortion_pct"], edge_light_pct=a["fields"][-1]["light_pct"],
                 colour_fringe_arcmin=max(f["colour_fringe_arcmin"] for f in a["fields"]),
                 field_curvature_dioptres=a["fields"][-1]["refocus_dioptres"], dioptres_per_mm=round(1000 / a["efl"] ** 2, 2))
        # camera crop that gives 1:1 with an f mm lens: the sensor patch that the panel shows
        for f in (6.0, 8.0):
            cw = 2 * f * np.tan(np.radians(hh)) / SENSOR_PX
            chh = 2 * f * np.tan(np.radians(hv)) / SENSOR_PX
            r[f"crop_px_for_unity_f{f:.0f}"] = [int(round(cw)), int(round(chh)), "fits" if cw <= SENSOR_W and chh <= SENSOR_H else "DOES NOT FIT"]
        r["sensitivity"] = {}
        for er, rp in ((18.0, 2.0), (26.0, 2.0), (22.0, 3.0)):
            s = o.analyse(els, er=er, half_w=w / 2, rp=rp)
            r["sensitivity"][f"eye relief {er:.0f} mm, pupil {2 * rp:.0f} mm"] = dict(worst_refocused=s["worst_blur_refocused"], edge_light=s["fields"][-1]["light_pct"])
        out[name] = r
    json.dump(out, open("eyepiece_v06.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
