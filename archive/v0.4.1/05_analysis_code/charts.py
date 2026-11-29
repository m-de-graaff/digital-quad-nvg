#!/usr/bin/env python3
"""Image-clarity charts for the build notes. Data comes from the ray traces (optics.json, final_optics.json).
Colours: validated categorical palette (blue, orange, aqua, yellow); text in text ink, never in a series colour."""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, MUTED, GRID, REF = "#191919", "#666666", "#e6e6e6", "#8a8a8a"
VIDEO = 3.6           # arcmin: finest detail composite video can carry across a 31.7 deg wide picture (about 520 elements per line)

plt.rcParams.update({"font.size": 10.5, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 12.5,
                     "axes.titlelocation": "left", "font.family": "DejaVu Sans"})


def style(ax):
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.tick_params(length=0)


def end_label(ax, x, y, text, dy=0.0, ha="left"):
    ax.annotate(text, (x, y), xytext=(6 if ha == "left" else -6, dy), textcoords="offset points", ha=ha, va="center", fontsize=9.5, color=INK)


def fig_budget(out):
    old = json.load(open("optics.json"))
    fin = json.load(open("final_optics.json"))
    px = fin["pixel_arcmin"]["centre"]
    fig, axs = plt.subplots(1, 2, figsize=(14.5, 5.9), dpi=130, gridspec_kw=dict(width_ratios=[1, 1.25], wspace=0.28))

    # ---- left: what limits the detail you can see
    ax = axs[0]
    f = fin["eyepiece"]["fields"]
    rows = [("Human eye, 20/20 vision", 1.0, False), ("Eyepiece, centre of the picture", f[0]["blur_refocused_arcmin"], False),
            ("Eyepiece, edge of the picture", f[-1]["blur_refocused_arcmin"], False), ('Display pixel (0.5" 1024 x 768)', px, False),
            ("Composite video signal", VIDEO, True)]
    ys = list(range(len(rows)))[::-1]
    for y, (name, v, lim) in zip(ys, rows):
        ax.barh(y, v, height=0.52, color=BLUE, edgecolor="white", linewidth=0)
        ax.text(v + 0.07, y, f"{v:.1f}" + ("   the limit: about 20/70 vision" if lim else ""), va="center", fontsize=10, color=INK)
    ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows], color=INK)
    ax.set_xlim(0, 6.6); ax.set_xlabel("Smallest detail it can show (arc-minutes, smaller is sharper)")
    ax.set_title("What limits the detail you can see")
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)

    # ---- right: eyepiece type
    ax = axs[1]
    series = [("Three achromats (this design)", BLUE, [(p["angle"], p["blur_refocused_arcmin"]) for p in f]),
              ("Two plano-convex lenses", ORANGE, [(p["angle"], p["blur_refocused_arcmin"]) for p in old["two plano-convex lenses"]["curve"]["fields"]]),
              ("One plastic aspheric lens", AQUA, [(p["angle"], p["blur_refocused_arcmin"]) for p in old["single plastic asphere"]["curve"]["fields"]]),
              ("One glass lens (v0.3 assumption)", YELLOW, [(p["angle"], p["blur_refocused_arcmin"]) for p in old["single glass lens"]["curve"]["fields"]])]
    xmax = 15.0
    for name, col, pts in series:
        pts = [p for p in pts if p[0] <= xmax + 1.5]
        xs, vs = [p[0] for p in pts], [p[1] for p in pts]
        ax.plot(xs, vs, color=col, lw=2, marker="o", ms=4.5, markeredgecolor="white", markeredgewidth=1.0, label=name, clip_on=True)
    ax.axhline(VIDEO, color=REF, lw=1.2, ls=(0, (4, 3)))
    ax.text(0.15, VIDEO * 1.12, "finest detail composite video can carry (3.6)", fontsize=9.5, color=MUTED, va="bottom")
    ax.set_yscale("log"); ax.set_ylim(0.3, 1500); ax.set_xlim(0, xmax + 0.6)
    ax.set_yticks([0.5, 1, 2, 5, 10, 20, 50, 100, 500, 1000]); ax.set_yticklabels(["0.5", "1", "2", "5", "10", "20", "50", "100", "500", "1000"])
    ax.minorticks_off()
    ax.set_xlabel("Angle from the centre of the picture (degrees)"); ax.set_ylabel("Blur (arc-minutes, log scale)")
    ax.set_title("Blur by eyepiece type")
    style(ax)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0), frameon=False, fontsize=9.5, ncol=1, handlelength=1.6)
    for text, y, dy in (("this design", 3.17, 0), ("two plano-convex", 49.0, -7), ("plastic asphere", 52.4, 7), ("one glass lens", 900.0, 0)):
        ax.annotate(text, (xmax + 0.6, y), xytext=(6, dy), textcoords="offset points", ha="left", va="center", fontsize=9.5, color=INK, annotation_clip=False)
    fig.text(0.125, 0.01, "Ray-traced, white light, 4 mm eye pupil, 22 mm eye relief, eye refocusing as it looks around. 1 arc-minute is 20/20 vision.",
             fontsize=9, color=MUTED)
    fig.savefig(os.path.join(out, "clarity_budget.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)


def fig_glance(out):
    fin = json.load(open("final_optics.json"))
    new, old = fin["gaze"]["5.0"], fin["gaze"]["0.0"]
    fig, axs = plt.subplots(1, 2, figsize=(14.5, 5.6), dpi=130, gridspec_kw=dict(wspace=0.22))
    seam = 12.0

    ax = axs[0]
    for data, col, name, lw in ((old, "#a8a8a8", "Tube axes crossing at the pupil", 2), (new, BLUE, "This design: axes cross 5 mm behind the pupil", 2)):
        pts = [(r["gaze"], r["blur"]) for r in data["gaze"] if r["blur"] is not None and r["light"] >= 0.6]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=col, lw=lw, label=name)
    ax.axhline(VIDEO, color=REF, lw=1.2, ls=(0, (4, 3)))
    ax.text(0.4, VIDEO + 0.25, "video limit (3.6)", fontsize=9.5, color=MUTED)
    ax.axvline(seam, color="#cfcfcf", lw=1.0); ax.text(seam + 0.4, 0.35, "seam", fontsize=9.5, color=MUTED)
    ax.annotate("axes crossing at the pupil", (25.2, 10.0), xytext=(-8, 0), textcoords="offset points", ha="right", va="center", fontsize=9.5, color=INK)
    ax.annotate("this design", (27.8, 5.3), xytext=(8, -4), textcoords="offset points", ha="left", va="center", fontsize=9.5, color=INK)
    ax.text(seam / 2, 13.3, "inner tube", fontsize=9.5, color=MUTED, ha="center"); ax.text(24, 13.3, "outer tube", fontsize=9.5, color=MUTED, ha="center")
    ax.set_xlim(0, 36); ax.set_ylim(0, 14); ax.set_xlabel("How far you glance to the side (degrees)"); ax.set_ylabel("Blur where you are looking (arc-minutes)")
    ax.set_title("Sharpness where you look, as the eye turns outwards")
    style(ax); ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.88), frameon=False, fontsize=9.5)

    ax = axs[1]
    g = [(r["gaze"], 100 * r["light"]) for r in new["gaze"]]
    s = [(p["theta"], 100 * p["light"]) for p in new["straight"]]
    ax.plot([p[0] for p in g], [p[1] for p in g], color=BLUE, lw=2, label="At the spot you glance at")
    ax.plot([p[0] for p in s], [p[1] for p in s], color=ORANGE, lw=2, label="In the corner of your eye, looking straight ahead")
    ax.axvline(seam, color="#cfcfcf", lw=1.0); ax.text(seam + 0.4, 4, "seam", fontsize=9.5, color=MUTED)
    ax.annotate("glancing", (7.8, 77), xytext=(-6, -6), textcoords="offset points", ha="right", va="center", fontsize=9.5, color=INK)
    ax.annotate("looking straight ahead", (16.3, 60), xytext=(10, 0), textcoords="offset points", ha="left", va="center", fontsize=9.5, color=INK)
    ax.set_xlim(0, 41); ax.set_ylim(0, 112); ax.set_yticks([0, 25, 50, 75, 100]); ax.set_yticklabels(["0", "25", "50", "75", "100%"])
    ax.set_xlabel("Direction (degrees from straight ahead)"); ax.set_ylabel("Brightness")
    ax.set_title("Brightness across the seam between inner and outer tube")
    style(ax); ax.legend(loc="lower left", bbox_to_anchor=(0.02, 0.10), frameon=False, fontsize=9.5)
    fig.text(0.125, 0.0, "Ray-traced for one eye: 4 mm pupil, centre of rotation 10.5 mm behind it, tubes 24 degrees apart. Blur shown only where at least 60% of the light gets through.",
             fontsize=9, color=MUTED)
    fig.savefig(os.path.join(out, "clarity_glance.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    fig_budget(out); fig_glance(out)
