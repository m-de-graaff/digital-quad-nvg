#!/usr/bin/env python3
"""Renders of the v0.9 model with Blender (Cycles), run without opening Blender.
Run:  python3 render.py [output_dir [preview [views]]]   -> render_front.png, render_rear.png, render_top.png, render_low.png
Needs Blender 4 or newer; set BLENDER to blender.exe if it is not in the usual place.
Step 1 (this file, ordinary Python + CadQuery): build the model and write one mesh per material.
Step 2 (render_blender.py, inside Blender): materials, lights, cameras, render."""
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def find_blender():
    if os.environ.get("BLENDER"):
        return os.environ["BLENDER"]
    hits = sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe")) + glob.glob("/usr/bin/blender") + \
        glob.glob("/Applications/Blender.app/Contents/MacOS/Blender")
    if not hits:
        sys.exit("Blender not found: set the BLENDER environment variable to its executable")
    return hits[-1]


def export_meshes(folder):
    import cadquery as cq
    import quad_nvg as m
    pod, br, parts = m.build_all()
    by_mat = {}
    for name, shape, mat in parts:
        if mat == "hidden":
            continue
        by_mat.setdefault(mat, []).append(shape)
    for mat, shapes in by_mat.items():
        cq.Compound.makeCompound(shapes).exportStl(os.path.join(folder, mat + ".stl"), 0.03, 0.15)
    json.dump(dict(version=m.VERSION, colors={k: m.COLORS[k] for k in by_mat}), open(os.path.join(folder, "scene.json"), "w"))


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else HERE)
    tmp = tempfile.mkdtemp()
    export_meshes(tmp)
    subprocess.run([find_blender(), "-b", "--factory-startup", "--python", os.path.join(HERE, "render_blender.py"), "--", tmp, out] + sys.argv[2:], check=True)
