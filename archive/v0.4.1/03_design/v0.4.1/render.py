#!/usr/bin/env python3
"""Preview renderer for the quad NVG model: orthographic z-buffer raster + deferred shading
(smooth normals, key/fill light, shadow map, screen-space ambient occlusion, soft outlines)."""
import os
import sys
from math import cos, radians, sin

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from numba import njit

import quad_nvg as q
from quad_nvg import P, S, V

#            albedo                spec  shin  kind
MAT = dict(
    tan=((0.69, 0.57, 0.39), 0.10, 18, 0), tan2=((0.66, 0.54, 0.37), 0.10, 18, 0),
    black=((0.060, 0.060, 0.066), 0.30, 26, 0), lensmetal=((0.05, 0.05, 0.055), 0.45, 40, 0),
    metal=((0.27, 0.27, 0.29), 0.55, 45, 0), shoe=((0.20, 0.20, 0.215), 0.35, 30, 0),
    window=((0.05, 0.06, 0.12), 0.9, 90, 1), glass=((0.20, 0.30, 0.38), 0.9, 90, 2),
    oled=((0.12, 0.22, 0.75), 0.4, 40, 0), pcb=((0.06, 0.36, 0.16), 0.25, 30, 0),
    cam=((0.10, 0.10, 0.115), 0.25, 25, 0), core=((0.30, 0.31, 0.34), 0.12, 18, 0),
    white=((0.86, 0.85, 0.80), 0.2, 20, 0), beige=((0.74, 0.69, 0.55), 0.2, 20, 0),
    chip=((0.05, 0.05, 0.055), 0.35, 40, 0), gold=((0.80, 0.62, 0.18), 0.6, 40, 0),
    steel=((0.52, 0.53, 0.55), 0.6, 50, 0), oring=((0.75, 0.10, 0.45), 0.25, 25, 0),
    epoxy=((0.42, 0.30, 0.12), 0.35, 30, 0), fpc=((0.85, 0.48, 0.08), 0.3, 30, 0),
    red=((0.78, 0.07, 0.07), 0.3, 30, 0), blackwire=((0.04, 0.04, 0.045), 0.3, 30, 0),
    yellow=((0.90, 0.78, 0.08), 0.3, 30, 0), capblue=((0.08, 0.14, 0.42), 0.4, 40, 0),
    ground=((1, 1, 1), 0, 1, 3),
)
MAT_NAMES = list(MAT)
_tess_cache = {}


def tess(shape, tol=0.04, ang=0.18):
    key = id(shape)
    if key not in _tess_cache:
        v, t = shape.tessellate(tol, ang)
        _tess_cache[key] = (np.array([(p.x, p.y, p.z) for p in v], dtype=np.float64), np.array(t, dtype=np.int64), shape)
    return _tess_cache[key][:2]


def build_mesh(parts):
    Vs, Ts, Ms, Is, off = [], [], [], [], 0
    for i, (shape, mat) in enumerate(parts):
        v, t = tess(shape)
        Vs.append(v); Ts.append(t + off); off += len(v)
        Ms.append(np.full(len(t), MAT_NAMES.index(mat))); Is.append(np.full(len(t), i))
    Vv, T = np.vstack(Vs), np.vstack(Ts)
    tn = np.cross(Vv[T[:, 1]] - Vv[T[:, 0]], Vv[T[:, 2]] - Vv[T[:, 0]])
    vn = np.zeros_like(Vv)
    for k in range(3):
        np.add.at(vn, T[:, k], tn)
    ln = np.linalg.norm(vn, axis=1); ln[ln == 0] = 1
    return Vv, vn / ln[:, None], T, np.concatenate(Ms), np.concatenate(Is)


@njit(cache=True)
def _raster(sx, sy, sz, tris, vn, tmat, tpart, W, H, attrs):
    zbuf = np.full((H, W), 1e30, dtype=np.float32)
    nbuf = np.zeros((H, W, 3), dtype=np.float32)
    mbuf = np.full((H, W), -1, dtype=np.int16)
    pbuf = np.full((H, W), -1, dtype=np.int32)
    for t in range(tris.shape[0]):
        a, b, c = tris[t, 0], tris[t, 1], tris[t, 2]
        x0, y0, x1, y1, x2, y2 = sx[a], sy[a], sx[b], sy[b], sx[c], sy[c]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-10:
            continue
        xmin = max(int(np.floor(min(x0, x1, x2))), 0)
        xmax = min(int(np.ceil(max(x0, x1, x2))), W - 1)
        ymin = max(int(np.floor(min(y0, y1, y2))), 0)
        ymax = min(int(np.ceil(max(y0, y1, y2))), H - 1)
        for py in range(ymin, ymax + 1):
            for px in range(xmin, xmax + 1):
                cx, cy = px + 0.5, py + 0.5
                w0 = ((x1 - cx) * (y2 - cy) - (x2 - cx) * (y1 - cy)) / area
                w1 = ((x2 - cx) * (y0 - cy) - (x0 - cx) * (y2 - cy)) / area
                w2 = 1.0 - w0 - w1
                if w0 < -1e-5 or w1 < -1e-5 or w2 < -1e-5:
                    continue
                z = w0 * sz[a] + w1 * sz[b] + w2 * sz[c]
                if z < zbuf[py, px]:
                    zbuf[py, px] = z
                    if attrs:
                        for k in range(3):
                            nbuf[py, px, k] = w0 * vn[a, k] + w1 * vn[b, k] + w2 * vn[c, k]
                        mbuf[py, px] = tmat[t]
                        pbuf[py, px] = tpart[t]
    return zbuf, nbuf, mbuf, pbuf


def blur(a, r):
    """separable box blur (applied twice ~ gaussian), radius r px"""
    r = int(max(1, r))
    for _ in range(2):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode="edge"), axis=ax, dtype=np.float64)
            n = a.shape[ax]
            hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax); lo = np.take(c, np.arange(0, n), axis=ax)
            a = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return a


def _basis(fwd, up):
    f = np.array(fwd, float); f /= np.linalg.norm(f)
    r = np.cross(f, np.array(up, float)); r /= np.linalg.norm(r)
    return r, np.cross(r, f), f


def render(parts, fwd, up=(0, 0, 1), ppmm=7.0, ss=2, margin=8.0, ground=False, studio=True, light=None):
    """parts: [(shape, material)]. Returns (image, extent, project) with project(xyz)->view (x, y) in mm."""
    r, u, f = _basis(fwd, up)
    Vv, vn, T, M, I = build_mesh(parts)
    x, y = Vv @ r, Vv @ u
    xmin, xmax, ymin, ymax = x.min() - margin, x.max() + margin, y.min() - margin, y.max() + margin
    zmin_world = Vv[:, 2].min()
    if ground:
        g = 600.0
        gv = np.array([[-g, -g, zmin_world - 0.2], [g, -g, zmin_world - 0.2], [g, g, zmin_world - 0.2], [-g, g, zmin_world - 0.2]])
        n0 = len(Vv)
        Vv = np.vstack([Vv, gv]); vn = np.vstack([vn, np.tile([0, 0, 1.0], (4, 1))])
        T = np.vstack([T, [[n0, n0 + 1, n0 + 2], [n0, n0 + 2, n0 + 3]]])
        M = np.concatenate([M, [MAT_NAMES.index("ground")] * 2]); I = np.concatenate([I, [-2, -2]])
        ymin -= 14
    k = ppmm * ss
    W, H = int((xmax - xmin) * k), int((ymax - ymin) * k)
    x, y, z = Vv @ r, Vv @ u, Vv @ f
    zb, nb, mb, pb = _raster((x - xmin) * k, (ymax - y) * k, z, T, vn, M, I, W, H, True)
    hit = mb >= 0

    # ---- reconstruct world position per pixel
    px = (np.arange(W, dtype=np.float32) + 0.5) / k + xmin
    py = ymax - (np.arange(H, dtype=np.float32) + 0.5) / k
    Pw = (px[None, :, None] * r[None, None, :] + py[:, None, None] * u[None, None, :] + zb[:, :, None] * f[None, None, :]).astype(np.float32)
    n = nb / np.maximum(np.linalg.norm(nb, axis=2, keepdims=True), 1e-6)
    nf = n @ f.astype(np.float32)
    n = np.where((nf > 0)[:, :, None], -n, n)
    nf = -np.abs(nf)
    v = -f.astype(np.float32)

    # ---- lights (world): key from upper front-left of the camera, soft fill from the right
    Lk = light if light is not None else (-0.55 * r - 0.35 * f + 0.95 * np.array([0, 0, 1.0]))
    Lk = (Lk / np.linalg.norm(Lk)).astype(np.float32)
    Lf = (0.8 * r - 0.5 * f + 0.25 * u); Lf = (Lf / np.linalg.norm(Lf)).astype(np.float32)

    # ---- shadow map
    lit = np.ones((H, W), dtype=np.float32)
    if studio:
        rl, ul, fl = _basis(-Lk, (0, 0, 1) if abs(Lk[2]) < 0.95 else (0, 1, 0))
        body = Vv[:-4] if ground else Vv
        lx, ly = body @ rl, body @ ul
        lx0, lx1, ly0, ly1 = lx.min() - 3, lx.max() + 3, ly.min() - 3, ly.max() + 3
        kl = 9.0
        Wl, Hl = int((lx1 - lx0) * kl), int((ly1 - ly0) * kl)
        Tb = T[:-2] if ground else T
        zl = _raster((Vv @ rl - lx0) * kl, (ly1 - Vv @ ul) * kl, Vv @ fl, Tb, vn, M, I, Wl, Hl, False)[0]
        sxp = (Pw @ rl.astype(np.float32) - lx0) * kl
        syp = (ly1 - Pw @ ul.astype(np.float32)) * kl
        szp = Pw @ fl.astype(np.float32)
        acc = np.zeros((H, W), dtype=np.float32)
        taps = [(0, 0), (1.6, 0.5), (-1.6, -0.5), (0.5, -1.6), (-0.5, 1.6), (2.6, 2.2), (-2.6, -2.2), (2.2, -2.6), (-2.2, 2.6)]
        ndl = np.clip(n @ Lk, 0.05, 1)
        bias = 0.35 + 0.9 * (1 - ndl)
        for dx, dy in taps:
            ix = np.clip((sxp + dx).astype(np.int32), 0, Wl - 1); iy = np.clip((syp + dy).astype(np.int32), 0, Hl - 1)
            inside = (sxp + dx >= 0) & (sxp + dx < Wl) & (syp + dy >= 0) & (syp + dy < Hl)
            acc += np.where(inside, (szp <= zl[iy, ix] + bias), True)
        lit = acc / len(taps)
        lit = np.where(mb == MAT_NAMES.index("ground"), blur(lit, 1.1 * k), blur(lit, 0.22 * k))

    # ---- screen-space ambient occlusion (plane-corrected)
    ao = np.ones((H, W), dtype=np.float32)
    if studio:
        nr, nu = n @ r.astype(np.float32), n @ u.astype(np.float32)
        nfs = np.minimum(nf, -0.2)
        occ = np.zeros((H, W), dtype=np.float32)
        zc = np.where(hit, zb, 1e6).astype(np.float32)
        samples = []
        for rad_mm in (1.2, 2.4, 4.0, 6.0, 9.0):
            for a in range(8):
                ang = a * np.pi / 4 + rad_mm * 1.7
                samples.append((rad_mm * cos(ang), rad_mm * sin(ang)))
        for dxm, dym in samples:
            dxp, dyp = int(round(dxm * k)), int(round(-dym * k))
            zs = np.roll(np.roll(zc, -dyp, axis=0), -dxp, axis=1)
            zexp = zb - (dxm * nr + dym * nu) / nfs
            d = zexp - zs - 0.25
            occ += np.clip(d / 2.5, 0, 1) * (d < 14)
        ao = 1 - 0.72 * np.clip(blur(occ, 0.5 * k) / len(samples) * 2.4, 0, 1)

    # ---- shading
    alb = np.array([MAT[m][0] for m in MAT_NAMES], dtype=np.float32)[np.maximum(mb, 0)]
    ks = np.array([MAT[m][1] for m in MAT_NAMES], dtype=np.float32)[np.maximum(mb, 0)]
    sh = np.array([MAT[m][2] for m in MAT_NAMES], dtype=np.float32)[np.maximum(mb, 0)]
    kind = np.array([MAT[m][3] for m in MAT_NAMES], dtype=np.int8)[np.maximum(mb, 0)]
    dk = np.clip(n @ Lk, 0, 1); dfl = np.clip(n @ Lf, 0, 1)
    hemi = 0.5 + 0.5 * n[:, :, 2]
    ndv = np.clip(n @ v, 0, 1)
    h = Lk + v; h /= np.linalg.norm(h)
    spec = ks * np.clip(n @ h.astype(np.float32), 0, 1) ** sh * lit
    if studio:
        diff = (0.34 + 0.22 * hemi) * ao + 0.78 * dk * lit + 0.20 * dfl * (0.4 + 0.6 * ao)
    else:
        diff = 0.50 + 0.22 * hemi + 0.42 * dk
    col = alb * diff[:, :, None] + spec[:, :, None] + (0.10 * (1 - ndv) ** 3 * (0.3 + 0.7 * ao))[:, :, None]
    # glass: fake studio reflection
    R = 2 * ndv[:, :, None] * n - v[None, None, :]
    env = np.clip(0.15 + 0.85 * np.clip(R[:, :, 2] * 1.6 + 0.25, 0, 1), 0, 1) * (0.55 + 0.45 * np.clip(0.5 + R @ r.astype(np.float32), 0, 1))
    fres = 0.22 + 0.78 * (1 - ndv) ** 2.5
    gz = np.clip((Pw[:, :, 2] + 15) / 30, 0, 1) ** 2
    gx = np.clip(0.5 + (Pw @ r.astype(np.float32) % 60 - 30) / 60, 0, 1)
    sheen = (0.05 + 0.30 * gz * (0.5 + 0.5 * gx))[:, :, None] * np.array([0.50, 0.42, 0.95], dtype=np.float32)
    gl_win = alb * 0.6 + sheen + (env * fres)[:, :, None] * np.array([0.55, 0.62, 1.0], dtype=np.float32) + spec[:, :, None]
    gl_eye = alb * 0.7 + (env * fres)[:, :, None] * np.array([0.75, 0.95, 1.0], dtype=np.float32) + spec[:, :, None]
    col = np.where((kind == 1)[:, :, None], gl_win, col)
    col = np.where((kind == 2)[:, :, None], gl_eye, col)

    # ---- background + ground (shadow catcher)
    gy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    bg = (np.array([0.955, 0.958, 0.962], dtype=np.float32)[None, None, :] * (1 - gy)[:, :, None]
          + np.array([0.80, 0.81, 0.83], dtype=np.float32)[None, None, :] * gy[:, :, None]) if studio else np.ones((H, 1, 3), dtype=np.float32)
    bg = np.broadcast_to(bg, (H, W, 3))
    col = np.where((kind == 3)[:, :, None], bg * ((0.52 + 0.48 * lit) * (0.35 + 0.65 * ao))[:, :, None], col)
    col = np.where(hit[:, :, None], col, bg)

    # ---- soft outlines at silhouettes / part boundaries
    edge = np.zeros((H, W), dtype=np.float32)
    zc = np.where(hit, zb, 1e4)
    pid = np.where(mb == MAT_NAMES.index("ground"), -1, pb)
    for ax in (0, 1):
        e = ((np.abs(np.diff(zc, axis=ax)) > 1.2) | (np.diff(pid, axis=ax) != 0)).astype(np.float32)
        if ax == 0:
            edge[:-1] = np.maximum(edge[:-1], e); edge[1:] = np.maximum(edge[1:], e)
        else:
            edge[:, :-1] = np.maximum(edge[:, :-1], e); edge[:, 1:] = np.maximum(edge[:, 1:], e)
    col = col * (1 - (0.55 if not studio else 0.38) * edge)[:, :, None]

    col = np.clip(col, 0, 1) ** (1 / 1.12)
    Hc, Wc = H // ss * ss, W // ss * ss
    img = col[:Hc, :Wc].reshape(Hc // ss, ss, Wc // ss, ss, 3).mean(axis=(1, 3))
    project = lambda p: (float(np.dot(p, r)), float(np.dot(p, u)))
    return img, (xmin, xmin + Wc / k, ymax - Hc / k, ymax), project


# ------------------------------------------------------------------------------------------
def dim(ax, p0, p1, text, off=(0, 0), color="#a3241c", fs=9.5):
    ax.annotate("", xy=p0, xytext=p1, arrowprops=dict(arrowstyle="<->", color=color, lw=1.1, shrinkA=0, shrinkB=0))
    ax.text((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1], text, color=color, fontsize=fs,
            ha="center", va="center", bbox=dict(fc="white", ec="none", pad=1.5, alpha=0.92))


def label(ax, xy, xytext, text, fs=9):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=fs, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color="#222", lw=0.8, shrinkB=1),
                bbox=dict(fc="white", ec="#777", lw=0.6, pad=2.5, alpha=0.96))


def show(ax, img, ext, title=None):
    ax.imshow(img, extent=ext, interpolation="lanczos")
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.axis("off")
    if title:
        ax.set_title(title, fontsize=12.5, pad=6)



def schematic(ax):
    """wiring diagram"""
    from matplotlib.patches import FancyBboxPatch
    ax.set_xlim(0, 100); ax.set_ylim(0, 62); ax.axis("off")
    ax.set_title("Wiring: one 5 V feed, four identical channels", fontsize=12.5, pad=6)

    def blk(x, y, w, h, text, fc="#f3f1ea", fs=8.5):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1", fc=fc, ec="#444", lw=0.9))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)

    def ln(pts, c, lw=1.8, ls="-"):
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=c, lw=lw, ls=ls, solid_capstyle="round", zorder=3)

    RED, BLK, YEL, ORG = "#c81e1e", "#151515", "#d9b300", "#e07b10"
    blk(1, 26, 13, 10, "5 V supply\n(battery pack\non the helmet)", "#e8eef7")
    blk(19, 26, 11, 10, "GX12\nsocket\n(sealed)", "#e9e9e9")
    blk(35, 24, 14, 14, "junction in\nthe bridge\n470 µF buffer\n(potted exits)", "#f6ecd9")
    ln([(14, 32.5), (19, 32.5)], RED); ln([(14, 29.5), (19, 29.5)], BLK)
    ln([(30, 32.5), (35, 32.5)], RED); ln([(30, 29.5), (35, 29.5)], BLK)
    ax.text(16.5, 34, "cable", fontsize=7.5, ha="center", color="#444")
    # two pods
    for y0, name in ((33, "RIGHT POD"), (2, "LEFT POD (same)")):
        ax.add_patch(FancyBboxPatch((54, y0), 45, 27, boxstyle="round,pad=0.3,rounding_size=1.5", fc="#fbfaf6", ec="#888", lw=0.9, ls="--"))
        ax.text(55, y0 + 25.2, name, fontsize=8.5, color="#555", va="center")
        yb = y0 + 13.5
        ln([(49, 32.5), (51.5, 32.5), (51.5, yb + 1), (54, yb + 1)], RED); ln([(49, 29.5), (52.7, 29.5), (52.7, yb - 1), (54, yb - 1)], BLK)
        ax.text(54.3, yb + 2.6, "potted\nexit", fontsize=6.8, color="#444", va="bottom")
        for k, (yc, cname) in enumerate(((y0 + 17.5, "inner channel"), (y0 + 5.5, "outer channel"))):
            ln([(54, yb + 1), (57, yb + 1), (57, yc + 1.0), (60.5, yc + 1.0)], RED); ln([(54, yb - 1), (58, yb - 1), (58, yc - 1.0), (60.5, yc - 1.0)], BLK)
            blk(60.5, yc - 2.0, 4.2, 4.0, "2-pin", "#ffffff", 6.5)
            blk(68, yc - 3.2, 11, 6.4, "driver\nboard", "#dcefdc", 8)
            ln([(64.7, yc + 1.0), (68, yc + 1.0)], RED); ln([(64.7, yc - 1.0), (68, yc - 1.0)], BLK)
            blk(84, yc + 0.6, 9, 4.2, "camera", "#e3e3e6", 8)
            blk(84, yc - 4.6, 9, 4.2, "OLED", "#dfe6fb", 8)
            ln([(79, yc + 2.6), (84, yc + 3.4)], RED, 1.4); ln([(79, yc + 1.7), (84, yc + 2.5)], BLK, 1.4); ln([(84, yc + 1.5), (79, yc + 0.6)], YEL, 2.0)
            ln([(79, yc - 1.8), (84, yc - 2.5)], ORG, 3.0)
            ax.text(96.5, yc + 2.7, cname, fontsize=7, color="#555", rotation=90, va="center", ha="center") if False else None
            ax.text(66.3, yc + 4.4, cname, fontsize=7.5, color="#555")
    y = 21
    for c, t in ((RED, "+5 V"), (BLK, "ground"), (YEL, "composite video, camera → driver"), (ORG, "OLED flex cable")):
        ln([(1, y), (5, y)], c, 2.2); ax.text(6, y, t, fontsize=8, va="center"); y -= 3.2
    ax.text(1, 6.0, "Total draw ≈ 1.4 A at 5 V (4 cameras ≈ 1.0 A, 4 displays ≈ 0.4 A)", fontsize=8, color="#333")
    ax.text(1, 3.2, "Camera OSD/menu wires are left unconnected and tied back.", fontsize=8, color="#333")


def main(out, checks=True):
    rep, parts, pod, br = q.main(out, checks)
    vis = [(n, s, m) for n, s, m in parts if m != "hidden"]
    allp = [(s, m) for n, s, m in vis]
    ipd, th = P["ipd"], radians(P["toe_deg"])
    ov, op = rep["overall_mm"], rep["optics"]
    x0 = ipd / 2
    pt = lambda ch, s, lat=0.0: (x0 + q.axis_pt(ch, s, lat)[0], q.axis_pt(ch, s, lat)[1])
    core_keys = set(pod["core"].keys())
    is_core = lambda n: any(n == f"{k}_R_in" or n == f"{k}_R_out" for k in core_keys)

    # ============ 1) hero
    img, ext, _ = render(allp, fwd=(-0.60, -1.0, -0.40), ppmm=8.5, ground=True)
    fig = plt.figure(figsize=(img.shape[1] / 140, img.shape[0] / 140), dpi=140)
    ax = fig.add_axes([0, 0, 1, 1]); show(ax, img, ext)
    fig.savefig(os.path.join(out, "preview_hero.png"), facecolor="white"); plt.close(fig)

    # ============ 2) views
    fig = plt.figure(figsize=(18, 13.2), dpi=105)
    gs = fig.add_gridspec(2, 2, hspace=0.10, wspace=0.04, height_ratios=[1, 1.05])
    ax = fig.add_subplot(gs[0, 0])
    img, ext, _ = render(allp, fwd=(0.55, 1.0, -0.42), ppmm=6.5, ground=True)
    show(ax, img, ext, "Wearer side: eyepiece modules bolted to the rear flanges")
    ax = fig.add_subplot(gs[0, 1])
    img, ext, _ = render(allp, fwd=(-0.45, -0.75, 0.80), ppmm=6.5, ground=False)
    show(ax, img, ext, "Underside: focus-lock screws and objective-cap screws")

    ax = fig.add_subplot(gs[1, 0])
    img, ext, pr = render(allp, fwd=(0, 0, -1), up=(0, 1, 0), ppmm=6.5, studio=False)
    show(ax, img, ext, "Top view (mm)")
    hw = ov["width_x"] / 2
    dim(ax, (-hw, S.cap_front + 5), (hw, S.cap_front + 5), f'{ov["width_x"]:.0f} overall  (real GPNVG-18: 231)')
    dim(ax, (-ipd / 2, S.rear - 5), (ipd / 2, S.rear - 5), f'IPD {ipd:.0f}  (adjustable {P["ipd_min"]:.0f}-{P["ipd_max"]:.0f})')
    dim(ax, (-hw - 5, S.rear), (-hw - 5, S.cap_front), f'{S.cap_front - S.rear:.0f}')
    for sgn in (-1, 1):
        ax.plot([sgn * ipd / 2] * 2, [0, S.cap_front + 2], color="#1a56b0", lw=0.8, ls="--")
        ax.plot([sgn * ipd / 2, sgn * (ipd / 2 + (S.cap_front + 8) * sin(th))], [0, (S.cap_front + 8) * cos(th)], color="#1a56b0", lw=0.8, ls="--")
        ax.plot(sgn * ipd / 2, P["conv_back"], "o", color="#1a56b0", ms=4.5)
    ax.text(ipd / 2 + 24.5, 96, f'{P["toe_deg"]:.0f}°', color="#1a56b0", fontsize=10.5, bbox=dict(fc="white", ec="none", pad=1, alpha=0.9))
    ax.text(0, -7, f'eye pupils (tube axes cross {P["conv_back"]:.0f} mm behind them)', color="#1a56b0", fontsize=8.5, ha="center", va="center")
    ax.set_xlim(ext[0] - 10, ext[1] + 4); ax.set_ylim(-12, ext[3] + 8)

    ax = fig.add_subplot(gs[1, 1])
    img, ext, pr = render(allp, fwd=(0, -1, 0), up=(0, 0, 1), ppmm=6.5, studio=False)
    show(ax, img, ext, "Front view (mm)")
    zt = P["saddle_top"]
    rb = P["r_body"] + 0.8
    dim(ax, (ext[0] + 3, -rb), (ext[0] + 3, zt + 23), f'{zt + 23 + rb:.0f}')
    dim(ax, (ext[1] - 3, -rb), (ext[1] - 3, zt + 37), f'{zt + 37 + rb:.0f} with shoe\n(real: 104)')
    dim(ax, (ipd / 2 - 21.8, -rb - 8), (ipd / 2 + 21.8, -rb - 8), "Ø43.6 objective cap")
    ax.text(0, -rb - 18, f'Per channel {op["channel_hfov_deg"]}° × {op["channel_vfov_deg"]}°   |   panoramic ≈ {op["total_hfov_deg"]}°   |   '
            f'est. mass ≈ {rep["mass_g"]["total_estimate"]} g', ha="center", fontsize=10.5)
    ax.set_ylim(-rb - 24, ext[3] + 2)
    fig.suptitle(f"Digital quad NVG housing v{q.VERSION} - sealed design, image-quality revision", fontsize=16, y=0.955)
    fig.savefig(os.path.join(out, "preview_views.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

    # ============ 3) internals: top cutaway and lengthwise section with the seals
    def halved(shape, tool):
        try:
            c = shape.cut(tool)
            return c if c.isValid() and c.Volume() > 0.01 else None
        except Exception:
            return shape

    top_half = q.box(-500, 500, -500, 500, 0.02, 500)
    cutaway = []
    for n, s, m in vis:
        if "_R" not in n:
            continue
        if is_core(n) or n.startswith(("h_", "sock_")):
            cutaway.append((s, m))
        else:
            c = halved(s, top_half)
            if c is not None:
                cutaway.append((c, m))
    fig, axs = plt.subplots(1, 2, figsize=(20, 9.6), dpi=105, gridspec_kw=dict(width_ratios=[1, 1.25], wspace=0.02))
    ax = axs[0]
    img, ext, pr = render(cutaway, fwd=(0, 0, -1), up=(0, 1, 0), ppmm=10, studio=False)
    show(ax, img, ext, "Right pod cut open at mid-height (top view)")
    lx = ext[0] - 28
    left = [(pt("in", S.rear + 4, -13), "eyepiece module"), (pt("in", S.lens_s[1] + 3, -7), "3 achromats per\nchannel + spacers"),
            (pt("in", S.oled + 1.5, -6), "0.5\" OLED on the\ncore's mast"), (pt("in", S.drv0 + 3, 2.5), "flex cable into\nthe driver board"),
            (pt("in", S.drv0 + 13, -8.7), "inline 2-pin\npower connector"), (pt("in", S.drv1 - 5, 0), "driver board"),
            (pt("in", S.cam0 - 6, 3), "video / +5 V / ground\ncamera → board"), (pt("in", S.mount0 + 1, -13.8), "camera in its\naiming collar"),
            (pt("in", S.camf + 12, -7), "8 mm M12 lens")]
    for i, (xy, t) in enumerate(left):
        label(ax, xy, (lx, ext[2] + 12 + i * (ext[3] - ext[2] - 30) / (len(left) - 1)), t)
    rx = ext[1] + 22
    label(ax, pt("out", S.ep0 + 3, 6), (rx - 8, S.rear - 6), "lenses ground flat\nat the seam")
    label(ax, (x0 + 13.4, 64.5), (rx, 52), "outer-channel harness\ncrosses between the tubes")
    label(ax, pt("out", S.spig0 + 2.8, 18.0), (rx, 84), "cap O-ring")
    label(ax, pt("out", S.win0 + 1.2, 10), (rx, 108), "window on its\nO-ring + circlip")
    ax.set_xlim(ext[0] - 56, ext[1] + 46)

    ax = axs[1]
    right_half = q.box(x0 + 0.02, 500, -500, 500, -500, 500)       # 0.02 off the axis plane: a cut exactly through the revolve seams fails silently
    sec = []
    for n, s, m in vis:
        if "_R" not in n or n.endswith("_out") or n.startswith(("h_out", "sock_out")):
            continue
        if is_core(n) or n.startswith(("h_", "sock_")):
            sec.append((s, m))
        else:
            c = halved(s, right_half)
            if c is not None:
                sec.append((c, m))
    for n, s, m in vis:                                   # bridge, cut on the same plane
        if "_R" in n or "_L" in n:
            continue
        c = halved(s, right_half) if not n.startswith("w_") else s
        if c is not None and n not in ("bridge_screws",):
            sec.append((c.cut(q.box(-500, 2.0, -500, 500, -500, 500)) if n in ("bridge", "bridge_cover", "o_cover") else c, m))
    img, ext, pr = render(sec, fwd=(-1, 0, 0), up=(0, 0, 1), ppmm=10, studio=False)
    show(ax, img, ext, "Section along the right inner channel - where the water is kept out (seals in magenta)")
    rbd = P["r_body"]

    def call(num, xy, xytext, text):
        ax.annotate(f"{num}  {text}", xy=xy, xytext=xytext, fontsize=9, ha="center", va="center",
                    arrowprops=dict(arrowstyle="-", color="#7a0f4a", lw=1.0, shrinkB=1),
                    bbox=dict(fc="#fff4fa", ec="#7a0f4a", lw=0.8, pad=2.5))

    yb, yt = ext[2] + 5, ext[3] - 4
    call(1, (S.win0 - 0.5, -13.8), (S.win0 - 4, yb), "window: O-ring face seal\n+ circlip")
    call(2, (S.spig0 + 2.8, -18.0), (S.spig0 - 16, yb), "objective cap:\nradial O-ring")
    call(3, (S.lock, -(rbd + 2.5) + 1.9), (S.lock - 30, yb), "focus-lock screw:\nO-ring under the head")
    call(4, (S.plane / q.BY - 0.6, -RGv()), (S.plane - 8, yb), "eyepiece module:\ncord O-ring in the flange")
    call(5, (S.lip + 0.3, 9.7), (S.rear - 6, yt - 22), "first lens bonded in\nwith silicone")
    call(6, (S.wire_s, 23.0), (S.wire_s - 30, yt), "cable exit\npotted in epoxy")
    call(7, (67.5, zt + 0.5), (118, yt), "bridge pocket: cord O-ring,\npotted wire tunnels,\nsealed GX12 socket")
    ax.set_xlim(ext[0] - 6, ext[1] + 4); ax.set_ylim(ext[2] - 6, ext[3] + 4)
    fig.savefig(os.path.join(out, "preview_internals.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

    # ============ 4) electronics core close-up + wiring diagram
    fig, axs = plt.subplots(1, 2, figsize=(20, 8.6), dpi=105, gridspec_kw=dict(width_ratios=[1.15, 1], wspace=0.04))
    ax = axs[0]
    corep = [(s, m) for k, (s, m) in pod["core"].items() if m != "hidden"]
    f3 = (-0.70, 0.42, -0.50)
    img, ext, pr = render(corep, fwd=f3, ppmm=13, ground=True)
    show(ax, img, ext, "One electronics core (four identical): slides into a tube from the front")
    L = lambda p, f, t: label(ax, pr(np.array(p, float)), (ext[0] + f[0] * (ext[1] - ext[0]), ext[2] + f[1] * (ext[3] - ext[2])), t)
    L((0, S.oled, 8.5), (0.10, 0.95), "0.5\" OLED\nin the mast")
    L((-8.7, S.drv0 + 16, 11.5), (0.30, 0.95), "2-pin power\nconnector")
    L((0, S.drv1 + 1.3, 16), (0.50, 0.95), "board keeper\nscrew")
    L((0, S.bh0 + 2, 17.0), (0.70, 0.95), "frame for the\naiming screws")
    L((9.5, S.mount1 + 1.5, 4), (0.90, 0.95), "19 × 19 camera\nin its collar")
    L((10.5, S.oled + 5, 0), (0.08, 0.06), "flex cable")
    L((2.0, S.drv0 + 7, 6), (0.24, 0.06), "flex\nconnector")
    L((1.2, S.drv0 + 16, -1), (0.40, 0.06), "28 × 28\ndriver board")
    L((5.4, S.cam0 - 7.5, 7), (0.57, 0.06), "video, ground,\n+5 V")
    L((0, S.lock, -14), (0.75, 0.06), "T-slot + square nut\n(focus lock)")
    L((0, S.camf + 13, 7.5), (0.92, 0.06), "8 mm lens")
    schematic(axs[1])
    fig.savefig(os.path.join(out, "preview_wiring.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)

    # ============ 5) the two assemblies that decide image quality: eyepiece stack and camera aiming mount
    fig, axs = plt.subplots(1, 2, figsize=(20, 8.2), dpi=105, gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.05))
    ax = axs[0]
    keep = ("pod_body_R", "eyepiece_module_R", "o_rear_R", "eyepiece_R_in", "lens_rings_R_in")
    zone = q.box(-500, 500, S.rear - 2, S.drv0 + 9, -60, 60).translate(V(x0, 0, 0))
    eps = []
    for n, s_, m in vis:
        if n in keep or (is_core(n) and n.endswith("_R_in") and n.split("_R_in")[0] in ("core", "oled", "oled_active", "fpc", "drv_pcb", "drv_zif")):
            c = s_ if is_core(n) else halved(s_, right_half)
            if c is None:
                continue
            try:
                c2 = c.intersect(zone)
                c = c2 if c2.isValid() and c2.Volume() > 0.01 else c
            except Exception:
                pass
            eps.append((c, m))
    img, ext, pr = render(eps, fwd=(-1, 0, 0), up=(0, 0, 1), ppmm=20, studio=False)
    show(ax, img, ext, "Eyepiece, section along the inner channel (mm)")
    cb = P["conv_back"]
    ax.plot(cb, 0, "o", color="#1a56b0", ms=7); ax.plot([cb, S.oled], [0, 0], color="#1a56b0", lw=0.8, ls="--")
    ax.text(cb, 4.5, "eye\npupil", color="#1a56b0", fontsize=9.5, ha="center")
    dim(ax, (cb, -15.5), (S.ep0, -15.5), f'{P["eye_relief"]:.0f}')
    ax.text(cb - 2, -15.5, "eye relief", color="#a3241c", fontsize=9.5, ha="right", va="center")
    dim(ax, (S.ep_last, -15.5), (S.oled, -15.5), f'{P["ep_bfl"]:.1f}')
    yt = ext[3] + 9
    label(ax, (S.lens_s[1] + 2.5, 6.0), (S.lens_s[0] + 2, yt), "3 cemented achromats, 20 mm dia. x 50 mm focal length,\nmore strongly curved (crown) side towards the eye")
    label(ax, (S.lens_s[2] + S.ring_b - 0.6, -9.5), (S.lens_s[1] - 4, ext[2] - 9), "printed spacer rings\nand retainer")
    label(ax, (S.oled + 0.6, 3.0), (S.oled + 16, yt - 12), f'0.5" OLED, slides -{S.foc_neg:.0f} / +{S.foc_pos:.1f} mm\nfor focus ({rep["optics"]["dioptres_per_mm"]} dioptres per mm)')
    label(ax, (S.plane / q.BY - 0.6, -q.RG), (S.oled + 10, ext[2] - 9), "module flange with\ncord O-ring")
    ax.set_xlim(ext[0] - 26, ext[1] + 22); ax.set_ylim(ext[2] - 16, ext[3] + 16)

    ax = axs[1]
    front = q.box(-60, 60, S.drv1 - 5, 400, -60, 60)
    names = ("core", "camera", "cam_pcb", "cam_mount", "lens", "lens_glass", "drv_pcb", "keeper", "w_video", "w_cam_gnd", "w_cam_5v",
             "aim_screw0", "aim_screw1", "aim_screw2", "aim_pad0", "aim_pad1", "aim_pad2", "cam_screw1", "cam_screw-1")
    aimp = []
    for k in names:
        s_, m = pod["core"][k]
        aimp.append((s_.intersect(front) if k in ("core", "drv_pcb") else s_, m))
    img, ext, pr = render(aimp, fwd=(-0.62, -0.70, -0.36), ppmm=17, ground=True)
    show(ax, img, ext, "Camera aiming mount (front of one core)")
    L = lambda p_, f, t: label(ax, pr(np.array(p_, float)), (ext[0] + f[0] * (ext[1] - ext[0]), ext[2] + f[1] * (ext[3] - ext[2])), t)
    ax0, az0 = q.AIM_PTS[0]; ax2, az2 = q.AIM_PTS[2]
    L((ax0, S.mount0 + 3.5, az0), (0.30, 0.97), "3 x M2 aiming screws,\nreached from the front with the cap off")
    L((ax2, (S.bh1 + S.mount0) / 2, az2), (0.80, 0.97), "soft pads (magenta)\nbetween collar and frame")
    L((P["cam_w"] / 2 + 2.0, S.cam_screw, 0), (0.88, 0.50), "collar screwed to the\ncamera's side holes")
    L((12.0, S.bh0 + 2, 11.0), (0.12, 0.60), "frame on the core")
    L((0, S.camf + 14, 7.0), (0.20, 0.05), "8 mm M12 lens")
    ax.text(0.5, -0.04, "One turn of a screw moves the picture about 0.8 deg sideways or 1.2 deg up/down; range about +/-2.5 deg.",
            transform=ax.transAxes, ha="center", fontsize=9.5, color="#333")
    fig.savefig(os.path.join(out, "preview_optics.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)


def RGv():
    return q.RG


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out", checks="nocheck" not in sys.argv)
