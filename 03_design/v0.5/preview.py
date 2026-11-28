#!/usr/bin/env python3
"""Quick shaded previews of the v0.5 model (matplotlib only, no ray tracing).
Run:  python3 preview.py [output_dir]      -> preview_front.png, preview_rear.png, preview_top.png, preview_cutaway.png"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import binocular_nvg as m

LIGHT = np.array([0.35, -0.5, 0.8]) / np.linalg.norm([0.35, -0.5, 0.8])


def mesh(shape, tol=0.25):
    v, f = shape.tessellate(tol, 0.4)
    v = np.array([(p.x, p.y, p.z) for p in v])
    return v[np.array(f)] if len(f) else np.zeros((0, 3, 3))


def draw(parts, path, elev, azim, title, keep=None):
    fig = plt.figure(figsize=(11, 8), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    pts = []
    for name, shape, mat in parts:
        if mat == "hidden" or "PLACEHOLDER" in name or (keep and not keep(name, shape)):
            continue
        tri = mesh(shape)
        if not len(tri):
            continue
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        shade = 0.45 + 0.55 * np.abs(n @ LIGHT)
        col = np.clip(np.outer(shade, m.COLORS[mat]) + 0.06, 0, 1)
        alpha = 0.35 if mat in ("window", "glass") else 1.0
        ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[col, np.full(len(col), alpha)], linewidths=0))
        pts.append(tri.reshape(-1, 3))
    p = np.vstack(pts)
    c, r = (p.max(0) + p.min(0)) / 2, (p.max(0) - p.min(0)).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=elev, azim=azim); ax.set_axis_off()
    ax.set_title(title, fontsize=11)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    pod, br, parts = m.build_all()
    tag = f"v{m.VERSION} model (a drawing, not a photo: nothing has been built)"
    draw(parts, f"{out}/preview_front.png", 22, 118, "Front, " + tag)
    draw(parts, f"{out}/preview_rear.png", 20, -62, "Rear (wearer's side), " + tag)
    draw(parts, f"{out}/preview_top.png", 89, -90, "Top, " + tag)
    half = m.box(-300, 300, -300, 300, -300, 0)                       # keep the lower half of the right pod: look down into it
    cutp = [(n, s.intersect(half) if n.startswith(("pod_body_R", "cap_R", "ocular_R")) else s, mt)
            for n, s, mt in parts if "_R" in n and "_out" not in n.replace("pod_body", "")]
    draw(cutp, f"{out}/preview_cutaway.png", 60, -90, "Right pod, top half removed, " + tag)
