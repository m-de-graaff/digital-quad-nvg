#!/usr/bin/env python3
"""Small sequential ray tracer to compare eyepiece options for the micro-OLED channels.
Reverse trace: parallel bundles leave the eye pupil at a field angle, pass the eyepiece and
land on the display plane. Spot size on the display / focal length = angular blur seen by the eye."""
import json
import sys
from math import atan, degrees, radians, sqrt, tan

import numpy as np

GLASS = dict(BK7=(1.5168, 64.17), SF5=(1.6727, 32.21), SF2=(1.6477, 33.85), PMMA=(1.4918, 57.4), AIR=(1.0, 1e9))
WL_WHITE = (0.46, 0.53, 0.62)        # micro-OLED blue / green / red peaks (um)
WL_GREEN = (0.515, 0.53, 0.55)       # green sub-pixel only (or a green filter)


def n_of(glass, wl):
    nd, vd = GLASS[glass]
    if glass == "AIR":
        return 1.0
    B = (nd - 1) / vd / (1 / 0.4861 ** 2 - 1 / 0.6563 ** 2)
    return nd - B / 0.5876 ** 2 + B / wl ** 2


def build(elements, er):
    """elements: list of ('lens', R1, R2, t, glass, semi_ap[, k1, k2]) / ('gap', t). Returns surface list."""
    z, surfs = er, []
    for e in elements:
        if e[0] == "gap":
            z += e[1]
            continue
        _, R1, R2, t, glass, ap = e[:6]
        k1, k2 = (e[6], e[7]) if len(e) > 6 else (0.0, 0.0)
        cem = surfs and abs(surfs[-1]["z"] - z) < 1e-9          # cemented to the previous lens
        if cem:
            surfs[-1]["n_after"] = glass
        else:
            surfs.append(dict(z=z, c=0.0 if R1 == 0 else 1.0 / R1, k=k1, n_after=glass, ap=ap))
        z += t
        surfs.append(dict(z=z, c=0.0 if R2 == 0 else 1.0 / R2, k=k2, n_after="AIR", ap=ap))
    return surfs


def trace(surfs, P, D, wl):
    """P, D: (N,3) arrays. Returns positions/directions after the last surface and an 'alive' mask."""
    P, D = P.copy(), D.copy()
    alive = np.ones(len(P), bool)
    n1 = 1.0
    for s in surfs:
        c, k = s["c"], s["k"]
        o = P - np.array([0, 0, s["z"]])
        if abs(c) < 1e-12:
            t = -o[:, 2] / D[:, 2]
        else:
            A = c * (D[:, 0] ** 2 + D[:, 1] ** 2 + (1 + k) * D[:, 2] ** 2)
            B = 2 * c * (o[:, 0] * D[:, 0] + o[:, 1] * D[:, 1] + (1 + k) * o[:, 2] * D[:, 2]) - 2 * D[:, 2]
            C = c * (o[:, 0] ** 2 + o[:, 1] ** 2 + (1 + k) * o[:, 2] ** 2) - 2 * o[:, 2]
            disc = B * B - 4 * A * C
            alive &= disc >= 0
            disc = np.maximum(disc, 0)
            t = 2 * C / (-B + np.sqrt(disc))                   # root nearest the vertex
        P = P + D * t[:, None]
        o = P - np.array([0, 0, s["z"]])
        alive &= (o[:, 0] ** 2 + o[:, 1] ** 2) <= s["ap"] ** 2
        N = np.stack([-c * o[:, 0], -c * o[:, 1], 1 - c * (1 + k) * o[:, 2]], axis=1)
        N /= np.linalg.norm(N, axis=1)[:, None]
        n2 = n_of(s["n_after"], wl)
        mu = n1 / n2
        cosi = np.einsum("ij,ij->i", D, N)
        sin2 = mu * mu * (1 - cosi ** 2)
        alive &= sin2 <= 1
        cost = np.sqrt(np.maximum(1 - sin2, 0))
        D = mu * D + (cost - mu * cosi)[:, None] * N
        D /= np.linalg.norm(D, axis=1)[:, None]
        n1 = n2
    return P, D, alive


def pupil(rp, rings=4):
    pts = [(0.0, 0.0)]
    for i in range(1, rings + 1):
        r = rp * i / rings
        for j in range(6 * i):
            a = 2 * np.pi * j / (6 * i)
            pts.append((r * np.cos(a), r * np.sin(a)))
    return np.array(pts)


def bundle(theta_deg, rp=2.0):
    pp = pupil(rp)
    P = np.column_stack([pp, np.zeros(len(pp))])
    th = radians(theta_deg)
    D = np.tile([np.sin(th), 0.0, np.cos(th)], (len(pp), 1))
    return P, D


def at_plane(P, D, z):
    t = (z - P[:, 2]) / D[:, 2]
    return P[:, :2] + D[:, :2] * t[:, None]


def analyse(elements, er=22.0, half_w=5.07, wls=WL_WHITE, rp=2.0, nf=4):
    surfs = build(elements, er)
    z_last = surfs[-1]["z"]
    # paraxial focus and focal length from a narrow on-axis / 0.5 deg bundle in green
    P, D = bundle(0.0, 0.3)
    Po, Do, _ = trace(surfs, P, D, 0.53)
    m = np.abs(Po[:, 0]) > 1e-6
    zf = float(np.mean(Po[m, 2] - Po[m, 0] * Do[m, 2] / Do[m, 0]))
    P, D = bundle(0.5, 0.01)
    Po, Do, _ = trace(surfs, P, D, 0.53)
    efl = float(np.mean(at_plane(Po, Do, zf)[:, 0]) / tan(radians(0.5)))
    edge = degrees(atan(half_w / efl))
    fields = [0.0, 0.35 * edge, 0.7 * edge, edge] if nf == 4 else [edge * i / (nf - 1) for i in range(nf)]
    rays = {}
    for th in fields:
        for wl in wls:
            P, D = bundle(th, rp)
            rays[(th, wl)] = trace(surfs, P, D, wl)

    def blur(z, th, mono=False):
        pts = []
        for wl in ([wls[1]] if mono else wls):
            Po, Do, al = rays[(th, wl)]
            if al.sum() < 3:
                return 1e3
            pts.append(at_plane(Po[al], Do[al], z))
        pts = np.vstack(pts)
        return float(np.sqrt(np.mean(np.sum((pts - pts.mean(axis=0)) ** 2, axis=1))))

    zs = np.linspace(zf - 2.0, zf + 2.0, 201)
    zb = float(zs[int(np.argmin([blur(z, fields[0]) for z in zs]))])            # the user focuses the centre
    k = 3437.75 / efl
    out = dict(efl=round(efl, 2), bfl=round(zb - z_last, 2), length=round(z_last - er, 2), hfov=round(2 * edge, 1), fields=[])
    for th in fields:
        cx = {}
        for wl in wls:
            Po, Do, al = rays[(th, wl)]
            cx[wl] = float(np.mean(at_plane(Po[al], Do[al], zb)[:, 0])) if al.sum() else float("nan")
        al = rays[(th, wls[1])][2]
        ideal = efl * tan(radians(th))
        bz = [blur(z, th) for z in zs]
        zi = float(zs[int(np.argmin(bz))])
        out["fields"].append(dict(
            angle=round(th, 1),
            blur_arcmin=round(2 * blur(zb, th) * k, 2),                 # RMS blur diameter, fixed focus
            blur_refocused_arcmin=round(2 * min(bz) * k, 2),            # if the eye refocuses for this part of the field
            refocus_dioptres=round((zi - zb) * 1000 / efl ** 2, 2),
            blur_mono_arcmin=round(2 * blur(zb, th, True) * k, 2),
            colour_fringe_arcmin=round(abs(cx[wls[0]] - cx[wls[2]]) * k, 2),
            distortion_pct=round(100 * (cx[wls[1]] - ideal) / ideal, 1) if th > 0 else 0.0,
            light_pct=round(100 * al.mean())))
    out["worst_blur"] = max(f["blur_arcmin"] for f in out["fields"])
    out["worst_blur_refocused"] = max(f["blur_refocused_arcmin"] for f in out["fields"])
    return out


def sag(R, r):
    return abs(R) - sqrt(R * R - r * r)


def achromat(f, dia, crown="BK7", flint="SF5"):
    """cemented doublet, crown first (equi-convex crown). Returns element list [crown, flint]."""
    v1, v2 = GLASS[crown][1], GLASS[flint][1]
    n1, n2 = GLASS[crown][0], GLASS[flint][0]
    f1, f2 = f * (v1 - v2) / v1, -f * (v1 - v2) / v2
    R1 = 2 * (n1 - 1) * f1
    R3 = 1 / (-1 / R1 - 1 / (f2 * (n2 - 1)))
    r = dia / 2
    tc = 2 * sag(R1, r) + 1.2
    return [("lens", R1, -R1, round(tc, 2), crown, r * 0.94), ("lens", -R1, R3, 1.5, flint, r * 0.94)]


def flipped(els):
    out = []
    for e in reversed(els):
        out.append(("lens", -e[2], -e[1], e[3], e[4], e[5]))
    return out


CANDIDATES = {}


def register():
    C = CANDIDATES
    # 1) what v0.3 assumed: one thick glass lens
    C["single glass lens"] = [("lens", 14.2, -14.2, 9.0, "BK7", 9.4)]
    # 2) one plastic aspheric lens (stand-in for a moulded kit optic): plano-convex, best conic found below
    best = None
    for k in np.arange(-2.5, 0.01, 0.1):
        els = [("lens", 0, -6.9, 7.0, "PMMA", 9.4, 0.0, float(k))]
        try:
            a = analyse(els)
            score = a["worst_blur_refocused"]
            if best is None or score < best[0]:
                best = (score, els)
        except Exception:
            pass
    C["single plastic asphere"] = best[1]
    # 3) two plano-convex lenses, curved sides facing
    C["two plano-convex lenses"] = [("lens", 0, -15.5, 4.8, "BK7", 9.4), ("gap", 1.0), ("lens", 15.5, 0, 4.8, "BK7", 9.4)]
    # 4) two cemented achromats, crowns facing (Ploessl layout), in two sizes
    d = achromat(34, 22)
    C["two achromats"] = flipped(d) + [("gap", 2.0)] + d
    d = achromat(45, 20)
    C["three achromats"] = d + [("gap", 0.5)] + d + [("gap", 0.5)] + d


def show(name, w):
    print(f"\n{name}:  EFL {w['efl']}  BFL {w['bfl']}  length {w['length']}  HFOV(0.5in) {w['hfov']}")
    for f in w["fields"]:
        print(f"   {f['angle']:5.1f} deg  blur {f['blur_arcmin']:7.2f}'  refocused {f['blur_refocused_arcmin']:6.2f}' ({f['refocus_dioptres']:+.2f} D)"
              f"  fringe {f['colour_fringe_arcmin']:6.2f}'  dist {f['distortion_pct']:5.1f}%  light {f['light_pct']}%")


if __name__ == "__main__":
    register()
    res = {}
    for name, els in CANDIDATES.items():
        res[name] = dict(white=analyse(els), curve=analyse(els, nf=9), elements=[[round(v, 3) if isinstance(v, float) else v for v in e] for e in els])
        show(name, res[name]["white"])
    # sensitivity of the chosen design: eye relief and pupil size
    els = CANDIDATES["three achromats"]
    for er, rp in ((18.0, 2.0), (26.0, 2.0), (22.0, 3.0)):
        a = analyse(els, er=er, rp=rp)
        print(f"three achromats @ eye relief {er}, pupil {2*rp} mm: worst refocused blur {a['worst_blur_refocused']}', edge light {a['fields'][-1]['light_pct']}%")
        res[f"three achromats er{er} pupil{2*rp}"] = dict(white=a)
    json.dump(res, open(sys.argv[1] if len(sys.argv) > 1 else "optics.json", "w"), indent=1)
