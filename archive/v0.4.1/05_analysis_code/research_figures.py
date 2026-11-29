#!/usr/bin/env python3
"""Figures for the research notes: field-of-view comparison and cost breakdown.
Run from anywhere; reads ../02_shopping_list/shopping_list.xlsx, writes to ../04_images/."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "04_images")
BLUE, ORANGE = "#257de0", "#f47230"            # validated pair (see dataviz palette check in the project notes)
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10.5, "font.family": "DejaVu Sans", "axes.edgecolor": "#bdbdbd", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 12.5, "axes.titlelocation": "left"})


def fov():
    """What each design shows, in angle space, both eyes together."""
    fig, axs = plt.subplots(2, 1, figsize=(8.6, 7.6), dpi=130, sharex=True, gridspec_kw=dict(hspace=0.32))
    # real goggle: four round 40 deg fields, outer tubes 28.5 deg out
    ax = axs[0]
    for cx, col in ((-28.5, ORANGE), (28.5, ORANGE), (0.0, BLUE)):
        ax.add_patch(Circle((cx, 0), 20, facecolor=col, alpha=0.22, edgecolor="none"))
        ax.add_patch(Circle((cx, 0), 20, facecolor="none", edgecolor=col, lw=2))
    ax.set_title("Real GPNVG-18: four 40-degree tubes, 28.5 degrees apart")
    ax.annotate("", (-48.5, -24.5), (48.5, -24.5), arrowprops=dict(arrowstyle="<->", color=MUTED, lw=1.2))
    ax.text(0, -27.2, "97 degrees", ha="center", va="top", color=INK)
    ax.text(0, 0, "two inner tubes\n(both eyes, overlapping)", ha="center", va="center", color=INK, fontsize=9.5)
    ax.text(-34, 0, "outer tube\n(left eye)", ha="center", va="center", color=INK, fontsize=9.5)
    ax.text(34, 0, "outer tube\n(right eye)", ha="center", va="center", color=INK, fontsize=9.5)
    # this design: rectangular 31.7 x 23.5 deg fields, outer tubes 24 deg out
    ax = axs[1]
    w, h, toe = 31.7, 23.5, 24.0
    for cx, col in ((-toe, ORANGE), (toe, ORANGE), (0.0, BLUE)):
        ax.add_patch(Rectangle((cx - w / 2, -h / 2), w, h, facecolor=col, alpha=0.22, edgecolor="none"))
        ax.add_patch(Rectangle((cx - w / 2, -h / 2), w, h, facecolor="none", edgecolor=col, lw=2))
    ax.set_title("This design: four 31.7 x 23.5-degree pictures, 24 degrees apart")
    ax.annotate("", (-toe - w / 2, -24.5), (toe + w / 2, -24.5), arrowprops=dict(arrowstyle="<->", color=MUTED, lw=1.2))
    ax.text(0, -27.2, "about 80 degrees", ha="center", va="top", color=INK)
    ax.text(0, 0, "two inner tubes", ha="center", va="center", color=INK, fontsize=9.5)
    ax.text(-30, 0, "outer tube", ha="center", va="center", color=INK, fontsize=9.5)
    ax.text(30, 0, "outer tube", ha="center", va="center", color=INK, fontsize=9.5)
    for ax in axs:
        ax.set_xlim(-56, 56); ax.set_ylim(-33, 24); ax.set_aspect("equal")
        ax.set_yticks([-20, -10, 0, 10, 20]); ax.set_ylabel("Up / down (degrees)")
        ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    axs[1].set_xlabel("Left / right (degrees from straight ahead)")
    handles = [Rectangle((0, 0), 1, 1, facecolor=BLUE, alpha=0.35, edgecolor=BLUE, lw=2), Rectangle((0, 0), 1, 1, facecolor=ORANGE, alpha=0.35, edgecolor=ORANGE, lw=2)]
    axs[0].legend(handles, ["Inner tubes", "Outer tubes"], loc="upper right", frameon=False, fontsize=9.5)
    fig.text(0.125, 0.015, "Real goggle: maker's figures and patent. This design: ray-traced, not built.", fontsize=9, color=MUTED)
    fig.savefig(os.path.join(OUT, "research_fov_comparison.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)


def cost():
    """Low-to-high price range per group, from the shopping list."""
    ws = load_workbook(os.path.join(HERE, "..", "02_shopping_list", "shopping_list.xlsx"), data_only=True)["Shopping list"]
    groups, start = [], None
    for r in range(1, ws.max_row + 1):
        if ws.cell(r, 2).value == "By group":
            start = r + 1
        elif ws.cell(r, 2).value == "Total":
            total = (ws.cell(r, 7).value, ws.cell(r, 8).value)
    r = start
    while ws.cell(r, 2).value:
        groups.append((ws.cell(r, 2).value, ws.cell(r, 7).value, ws.cell(r, 8).value)); r += 1
    names = {"Electronics": "Electronics\n(4 cameras, 4 displays)", "Optics": "Optics\n(12 eyepiece lenses, 4 camera lenses, IR light)", "Housing": "Housing\n(print material, seals, screws)"}
    fig, ax = plt.subplots(figsize=(11.5, 4.6), dpi=130)
    ys = list(range(len(groups)))[::-1]
    for y, (g, lo, hi) in zip(ys, groups):
        ax.barh(y, hi - lo, left=lo, height=0.5, color=BLUE)
        ax.text(hi + 25, y, f"\\${lo:,.0f} to \\${hi:,.0f}", va="center", color=INK, fontsize=10)
    ax.set_yticks(ys); ax.set_yticklabels([names.get(g, g) for g, _, _ in groups], color=INK)
    ax.set_xlim(0, 2000); ax.set_xlabel("Cost range, cheapest to dearest listing (US dollars, without shipping, VAT or duty)")
    ax.set_title(f"Where the money goes: \\${total[0]:,.0f} to \\${total[1]:,.0f} in total")
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    fig.text(0.125, -0.04, "Prices as listed online on 27-28 November 2026; small parts are estimates (see shopping_list.xlsx).", fontsize=9, color=MUTED)
    fig.savefig(os.path.join(OUT, "research_cost_breakdown.png"), bbox_inches="tight", facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    fov(); cost()
