"""Runs inside Blender (started by render.py): blender -b --python render_blender.py -- <mesh_dir> <output_dir>"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

mesh_dir, out_dir = sys.argv[sys.argv.index("--") + 1:][:2]
scene_info = json.load(open(os.path.join(mesh_dir, "scene.json")))
SCALE = 0.01                                           # model millimetres -> scene units

# material name -> (roughness, metallic, transmission, colour override)
LOOK = dict(hull=(0.5, 0.0, 0.0, (0.03, 0.03, 0.032)), tan=(0.6, 0.0, 0.0, (0.36, 0.27, 0.15)), tan2=(0.6, 0.0, 0.0, (0.33, 0.245, 0.135)), black=(0.45, 0.0, 0.0, (0.012, 0.012, 0.013)),
            window=(0.03, 0.0, 0.0, (0.02, 0.045, 0.16)), glass=(0.02, 0.0, 0.9, (0.75, 0.9, 1.0)), steel=(0.32, 1.0, 0.0, (0.55, 0.55, 0.57)),
            metal=(0.3, 1.0, 0.0, (0.75, 0.72, 0.62)), oring=(0.6, 0.0, 0.0, (0.01, 0.01, 0.01)), blackwire=(0.5, 0.0, 0.0, (0.02, 0.02, 0.02)))

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
objs = []
for mat_name, rgb in scene_info["colors"].items():
    path = os.path.join(mesh_dir, mat_name + ".stl")
    bpy.ops.wm.stl_import(filepath=path, global_scale=SCALE)
    ob = bpy.context.selected_objects[0]
    ob.name = mat_name
    rough, metal, trans, col = LOOK.get(mat_name, (0.55, 0.0, 0.0, None))
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*(col or rgb), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    for nm in ("Transmission Weight", "Transmission"):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = trans
            break
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception:
        bpy.ops.object.shade_smooth()
    objs.append(ob)

pts = [ob.matrix_world @ Vector(c) for ob in objs for c in ob.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
centre, size = (lo + hi) / 2, (hi - lo).length

# backdrop: floor that curves up behind nothing in particular; a large plane is enough with soft light
bpy.ops.mesh.primitive_plane_add(size=size * 40, location=(centre.x, centre.y, lo.z - 0.002))
floor = bpy.context.object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
fb.inputs["Base Color"].default_value = (0.2, 0.21, 0.22, 1.0)
fb.inputs["Roughness"].default_value = 0.85
floor.data.materials.append(fm)

world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.19, 0.2, 0.22, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
bpy.context.scene.world = world


def area(name, loc, power, sz, colour=(1, 1, 1)):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.size, light.color = power, sz, colour
    ob = bpy.data.objects.new(name, light)
    ob.location = centre + Vector(loc) * size
    bpy.context.collection.objects.link(ob)
    ob.rotation_euler = (centre - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


LIGHTS = dict(front=[((0.9, 1.2, 1.3), 520, 2.2, (1.0, 0.97, 0.92)), ((-1.4, 0.5, 0.5), 150, 3.0, (0.85, 0.92, 1.0)), ((0.2, -1.3, 1.0), 300, 2.0, (1, 1, 1))],
              rear=[((-0.9, -1.2, 1.3), 520, 2.2, (1.0, 0.97, 0.92)), ((1.4, -0.5, 0.5), 150, 3.0, (0.85, 0.92, 1.0)), ((-0.2, 1.3, 1.0), 300, 2.0, (1, 1, 1))])

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.image_settings.file_format = "PNG"
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 85
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam

# name -> (direction from the model towards the camera, lights, distance in model diagonals)
VIEWS = dict(front=((0.62, 1.0, 0.42), "front", 2.6), rear=((-0.62, -1.0, 0.42), "rear", 2.6),
             top=((0.0, 0.02, 1.0), "front", 2.6), side=((1.0, 0.12, 0.12), "front", 2.6))
lights = []
for name, (direction, rig, dist) in VIEWS.items():
    for ob in lights:
        bpy.data.objects.remove(ob)
    lights = [area(f"{name}{i}", *spec) for i, spec in enumerate(LIGHTS[rig])]
    cam.location = centre + Vector(direction).normalized() * size * dist
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out_dir, f"render_{name}.png")
    bpy.ops.render.render(write_still=True)
