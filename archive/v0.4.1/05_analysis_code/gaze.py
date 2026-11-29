#!/usr/bin/env python3
"""What the eye actually sees as it glances sideways across the inner and outer channel.
Eye model: pupil 4 mm, centre of rotation 10.5 mm behind the pupil.
b = how far behind the (straight-ahead) pupil the two channel axes cross."""
import json
from math import radians, sin, cos, tan
import numpy as np
import optics as o

d = json.load(open("optics.json"))
els = [tuple(e) for e in d["three achromats"]["elements"]]
AP = [9.25, 8.9, 8.9, 8.9, 8.9, 8.9]
built, i = [], 0
for e in els:
    if e[0] == "lens":
        e = e[:5] + (AP[i],) + e[6:]; i += 1
    built.append(e)
TOE, HALF, RE, EDGE = 28.5, 14.25, 10.5, 17.78
EFL = 17.7
K = 3437.75 / EFL


def channel_view(b, gaze, theta, ch):
    """bundle from the pupil (eye turned to `gaze`) in world direction `theta`, through channel ch.
    Returns (light fraction, refocused blur arcmin)."""
    er = 22.0 + b
    surfs = o.build(built, er)
    z_img = er + 22.72 + 7.31
    # pupil centre in the convergence frame (x right/outward, y along the inner axis)
    px, py = RE * sin(radians(gaze)), b - RE + RE * cos(radians(gaze))
    rot = 0.0 if ch == "in" else TOE
    c, s = cos(radians(rot)), sin(radians(rot))
    cx, cz = px * c - py * s, px * s + py * c                 # pupil centre in the channel frame (x lateral, z along the axis)
    phi = theta - rot
    if abs(phi) > EDGE:
        return 0.0, None
    pp = o.pupil(2.0, 5)
    # pupil disc is perpendicular to the gaze direction
    ga = radians(gaze - rot)
    P = np.column_stack([cx + pp[:, 0] * cos(ga), pp[:, 1], cz - pp[:, 0] * sin(ga)])
    D = np.tile([sin(radians(phi)), 0.0, cos(radians(phi))], (len(pp), 1))
    best, light = None, 0.0
    pts_by_wl = []
    for wl in o.WL_WHITE:
        Po, Do, al = o.trace(surfs, P, D, wl)
        # seam: where the ray crosses the plane of the first lens vertex
        t = (er - P[:, 2]) / D[:, 2]
        x1 = P[:, 0] + D[:, 0] * t
        lim = er * tan(radians(HALF)) - 0.2
        al = al & ((x1 < lim) if ch == "in" else (x1 > -lim))
        light += al.mean() / 3
        pts_by_wl.append((Po[al], Do[al]))
    if light < 0.03:
        return light, None
    best = 1e9
    for z in np.linspace(z_img - 1.3, z_img + 1.3, 105):
        pts = np.vstack([o.at_plane(Po, Do, z) for Po, Do in pts_by_wl if len(Po)])
        best = min(best, 2 * K * float(np.sqrt(np.mean(np.sum((pts - pts.mean(axis=0)) ** 2, axis=1)))))
    return light, best


out = {}
for b in (0.0, 4.0, 10.5):
    rows = []
    for g in np.arange(0.0, 44.1, 2.0):
        li, bi = channel_view(b, g, g, "in")
        lo, bo = channel_view(b, g, g, "out")
        # the eye sees the sum; the blur of whichever channel carries more light dominates
        tot = li + lo
        blur = None
        if tot > 0.03:
            blur = ((bi or 0) * li + (bo or 0) * lo) / tot
        rows.append(dict(gaze=float(g), light_in=round(li, 2), light_out=round(lo, 2), light=round(tot, 2), blur=None if blur is None else round(blur, 2)))
    # looking straight ahead: brightness across the seam in peripheral vision
    per = []
    for th in np.arange(4.0, 34.1, 1.0):
        li, _ = channel_view(b, 0.0, th, "in"); lo, _ = channel_view(b, 0.0, th, "out")
        per.append(dict(theta=float(th), light=round(li + lo, 2)))
    out[str(b)] = dict(gaze=rows, straight=per)
    print(f"\nb = {b} mm   (looking where you glance)")
    print("  gaze  light  blur'   | " + "  ".join(f"{r['gaze']:.0f}:{r['light']:.2f}/{r['blur']}" for r in rows))
    print("  straight-ahead brightness vs angle | " + " ".join(f"{p['theta']:.0f}:{p['light']:.2f}" for p in per))
json.dump(out, open("gaze.json", "w"), indent=1)
