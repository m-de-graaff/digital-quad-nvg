#!/usr/bin/env python3
"""Final eyepiece, as built in the CAD: three 20 mm x 50 mm FL achromats (catalogue prescription), crown towards the eye.
Produces every optical number quoted in the build notes and the data for the charts."""
import json, sys
from math import radians, sin, cos, tan, atan, degrees
import numpy as np
import optics as o

o.GLASS["SSK8"] = (1.6177, 49.83)
o.GLASS["SF56"] = (1.7847, 26.08)
GAP = 0.5
AP1, AP = 9.25, 8.9                                   # seat lip, spacer-ring bore (from the CAD)
def stack(gap=GAP):
    els = []
    for i in range(3):
        a = AP1 if i == 0 else AP
        els += [("lens", 36.92, -25.65, 4.8, "SSK8", a), ("lens", -25.65, -77.89, 2.0, "SF56", AP)]
        if i < 2:
            els.append(("gap", gap))
    return els

ELS = stack()
TOE, HALF, RE = 24.0, 12.0, 10.5
PANEL_W, PANEL_H, NPX = 10.14, 7.64, 1024
SENSOR_W, CAM_F = 4.17, 8.0


def setup(er):
    a = o.analyse(ELS, er=er, nf=9)
    surfs = o.build(ELS, er)
    zb = er + a["length"] + a["bfl"]
    return a, surfs, zb


def chief_x(surfs, zb, th):
    P, D = o.bundle(th, 0.05)
    Po, Do, al = o.trace(surfs, P, D, 0.53)
    return float(np.mean(o.at_plane(Po, Do, zb)[:, 0]))


def angle_for(surfs, zb, h):
    lo, hi = 0.0, 25.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if chief_x(surfs, zb, mid) < h: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def channel_view(b, gaze, theta, ch, edge, efl, cache={}):
    er = 22.0 + b
    if er not in cache:
        a, surfs, zb = setup(er)
        cache[er] = (surfs, zb)
    surfs, z_img = cache[er]
    K = 3437.75 / efl
    px, py = RE * sin(radians(gaze)), b - RE + RE * cos(radians(gaze))
    rot = 0.0 if ch == "in" else TOE
    c, s = cos(radians(rot)), sin(radians(rot))
    cx, cz = px * c - py * s, px * s + py * c
    phi = theta - rot
    if abs(phi) > edge:
        return 0.0, None
    pp = o.pupil(2.0, 5)
    ga = radians(gaze - rot)
    P = np.column_stack([cx + pp[:, 0] * cos(ga), pp[:, 1], cz - pp[:, 0] * sin(ga)])
    D = np.tile([sin(radians(phi)), 0.0, cos(radians(phi))], (len(pp), 1))
    light, pts_by_wl = 0.0, []
    for wl in o.WL_WHITE:
        Po, Do, al = o.trace(surfs, P, D, wl)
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


def main():
    out = {}
    a, surfs, zb = setup(22.0)
    efl = a["efl"]
    out["eyepiece"] = dict(efl=a["efl"], bfl=a["bfl"], length=a["length"], fields=a["fields"])
    hh, hv = angle_for(surfs, zb, PANEL_W / 2), angle_for(surfs, zb, PANEL_H / 2)
    out["true_half_fov_deg"] = dict(horizontal=round(hh, 2), vertical=round(hv, 2))
    px = PANEL_W / NPX
    pix = lambda th: 60 * 0.02 / ((chief_x(surfs, zb, th + 0.01) - chief_x(surfs, zb, th - 0.01)) / px)
    out["pixel_arcmin"] = dict(centre=round(pix(0.0), 2), edge=round(pix(hh - 0.1), 2))
    # camera / eyepiece match (8 mm lens, 4:3 crop of a 1/2.8" sensor)
    cam_half = degrees(atan(SENSOR_W / 2 / CAM_F))
    seam_x = chief_x(surfs, zb, HALF)
    world_at_seam = degrees(atan(seam_x * SENSOR_W / PANEL_W / CAM_F))
    out["match"] = dict(camera_hfov_deg=round(2 * cam_half, 1), centre_magnification=round((CAM_F / efl) * (PANEL_W / SENSOR_W), 3),
                        world_angle_shown_at_seam_deg=round(world_at_seam, 2), seam_gap_deg=round(2 * (HALF - world_at_seam), 2),
                        outer_camera_yaw_to_close_seam_deg=round(2 * (HALF - world_at_seam), 2),
                        focal_for_unity_mm=round(efl * SENSOR_W / PANEL_W, 2))
    out["sensitivity"] = {}
    out["focus"] = dict(dioptres_per_mm=round(1000 / efl ** 2, 2))
    for er, rp in ((18.0, 2.0), (26.0, 2.0), (22.0, 3.0)):
        s = o.analyse(ELS, er=er, rp=rp)
        out["sensitivity"][f"eye relief {er:.0f} mm, pupil {2 * rp:.0f} mm"] = dict(worst_refocused=s["worst_blur_refocused"], edge_light=s["fields"][-1]["light_pct"])
    out["gaze"] = {}
    for b in (0.0, 5.0):
        rows = []
        for g in np.arange(0.0, 44.1, 1.0):
            li, bi = channel_view(b, g, g, "in", hh, efl); lo, bo = channel_view(b, g, g, "out", hh, efl)
            tot = li + lo
            blur = None if tot <= 0.03 else ((bi or 0) * li + (bo or 0) * lo) / tot
            rows.append(dict(gaze=float(g), light=round(tot, 2), blur=None if blur is None else round(blur, 2)))
        per = []
        for th in np.arange(0.0, 41.1, 0.5):
            li, _ = channel_view(b, 0.0, th, "in", hh, efl); lo, _ = channel_view(b, 0.0, th, "out", hh, efl)
            per.append(dict(theta=float(th), light=round(li + lo, 2)))
        out["gaze"][str(b)] = dict(gaze=rows, straight=per)
    json.dump(out, open("final_optics.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "gaze"}, indent=1))
    for b, v in out["gaze"].items():
        print(f"\nb={b}: glance -> " + "  ".join(f"{r['gaze']:.0f}:{r['light']:.2f}/{r['blur']}" for r in v["gaze"][::2]))
        print("   straight-ahead brightness -> " + " ".join(f"{p['theta']:.0f}:{p['light']:.2f}" for p in v["straight"][::2]))


if __name__ == "__main__":
    main()
