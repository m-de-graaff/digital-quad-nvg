"""Runs inside Blender (started by render.py): blender -b --python render_blender.py -- <mesh_dir> <output_dir> [preview]"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
mesh_dir, out_dir = args[:2]
PREVIEW = len(args) > 2 and args[2] == "preview"
VIEWS_WANTED = args[3].split(",") if len(args) > 3 else None
scene_info = json.load(open(os.path.join(mesh_dir, "scene.json")))
SCALE = 0.01                                           # model millimetres -> scene units

# material name -> (colour, roughness, metallic, kind)
LOOK = dict(
    tan=((0.33, 0.245, 0.14), 0.6, 0.0, "plastic"), tan2=((0.33, 0.245, 0.14), 0.6, 0.0, "plastic"), plate=((0.36, 0.27, 0.16), 0.52, 0.0, "plastic"),
    hull=((0.03, 0.03, 0.032), 0.5, 0.0, "plastic"), black=((0.012, 0.012, 0.013), 0.42, 0.0, "plain"), shoe=((0.05, 0.05, 0.055), 0.4, 1.0, "metal"),
    window=((0.004, 0.008, 0.07), 0.03, 0.0, "lens"), glass=((0.75, 0.9, 1.0), 0.02, 0.0, "glass"), steel=((0.22, 0.22, 0.23), 0.3, 1.0, "metal"),
    metal=((0.75, 0.72, 0.62), 0.3, 1.0, "metal"), brass=((0.78, 0.57, 0.22), 0.32, 1.0, "metal"), oring=((0.01, 0.01, 0.01), 0.6, 0.0, "plain"),
    blackwire=((0.02, 0.02, 0.02), 0.5, 0.0, "plain"))


def make_material(name, rgb):
    col, rough, metal, kind = LOOK.get(name, (rgb, 0.55, 0.0, "plain"))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if kind in ("plastic", "metal", "plain"):
        bevel = nt.nodes.new("ShaderNodeBevel")                       # rounds every sharp edge a little, as a real moulded or printed part has
        bevel.inputs["Radius"].default_value = 0.45 * SCALE
        bevel.samples = 6
        nt.links.new(bevel.outputs["Normal"], bsdf.inputs["Normal"])
    if kind == "plastic":
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")               # darker in the grooves and corners
        ao.inputs["Distance"].default_value = 5.0 * SCALE
        ao.samples = 8
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 9.0
        noise.inputs["Detail"].default_value = 6.0
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.86, 1.08
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
        crev = nt.nodes.new("ShaderNodeMapRange")
        crev.inputs["From Min"].default_value, crev.inputs["From Max"].default_value = 0.25, 1.0
        crev.inputs["To Min"].default_value, crev.inputs["To Max"].default_value = 0.45, 1.0
        nt.links.new(ao.outputs["AO"], crev.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(ramp.outputs["Result"], mul.inputs[0])
        nt.links.new(crev.outputs["Result"], mul.inputs[1])
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 1.0
        mix.inputs["Color1"].default_value = (*col, 1.0)
        nt.links.new(mul.outputs["Value"], mix.inputs["Color2"])
        nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        rr = nt.nodes.new("ShaderNodeMapRange")
        rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = rough - 0.08, rough + 0.1
        fine = nt.nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 60.0
        nt.links.new(fine.outputs["Fac"], rr.inputs["Value"])
        nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    if kind == "lens":                                                # coated objective glass
        for nm, v in (("Coat Weight", 1.0), ("Coat Roughness", 0.02), ("Specular IOR Level", 1.0)):
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = v
        if "Coat Tint" in bsdf.inputs:
            bsdf.inputs["Coat Tint"].default_value = (0.55, 0.45, 1.0, 1.0)
    if kind == "glass":
        for nm in ("Transmission Weight", "Transmission"):
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = 0.9
                break
    return mat


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
objs = []
for mat_name, rgb in scene_info["colors"].items():
    bpy.ops.wm.stl_import(filepath=os.path.join(mesh_dir, mat_name + ".stl"), global_scale=SCALE)
    ob = bpy.context.selected_objects[0]
    ob.name = mat_name
    ob.data.materials.append(make_material(mat_name, rgb))
    bpy.context.view_layer.objects.active = ob
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(32))
    except Exception:
        bpy.ops.object.shade_smooth()
    objs.append(ob)

pts = [ob.matrix_world @ Vector(c) for ob in objs for c in ob.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
centre, size = (lo + hi) / 2, (hi - lo).length

# dark studio: a floor that only catches a soft shadow and a faint reflection
bpy.ops.mesh.primitive_plane_add(size=size * 60, location=(centre.x, centre.y, lo.z - 0.002))
floor = bpy.context.object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
fb = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
fb.inputs["Base Color"].default_value = (0.012, 0.013, 0.016, 1.0)
fb.inputs["Roughness"].default_value = 0.42
floor.data.materials.append(fm)

world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.034, 0.045, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
bpy.context.scene.world = world


def area(name, loc, power, sz, colour=(1, 1, 1)):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.size, light.color = power, sz, colour
    ob = bpy.data.objects.new(name, light)
    ob.location = centre + Vector(loc) * size
    bpy.context.collection.objects.link(ob)
    ob.rotation_euler = (centre - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


# key (warm, high, camera side), fill (cool, low, other side), rim (behind, lifts the outline off the dark background), top
RIG = [((0.75, 1.0, 1.25), 300, 1.6, (1.0, 0.96, 0.9)), ((-1.3, 0.7, 0.35), 55, 2.6, (0.8, 0.88, 1.0)),
       ((-0.6, -1.4, 0.9), 420, 1.2, (0.9, 0.95, 1.0)), ((0.0, 0.0, 1.8), 60, 2.5, (1, 1, 1))]
LIGHTS = dict(front=RIG, rear=[((-x, -y, z), p, s, c) for (x, y, z), p, s, c in RIG])

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 32 if PREVIEW else 160
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = (960, 600) if PREVIEW else (1920, 1200)
sc.render.image_settings.file_format = "PNG"
try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 90
cam_data.dof.use_dof = True
cam_data.dof.aperture_fstop = 11.0
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam

# name -> (direction from the model towards the camera, lights, distance in model diagonals)
VIEWS = dict(front=((0.55, 1.0, 0.38), "front", 2.5), rear=((-0.6, -1.0, 0.45), "rear", 2.5),
             top=((0.0, 0.02, 1.0), "front", 2.5), low=((0.12, 1.0, 0.24), "front", 2.5))
lights = []
for name, (direction, rig, dist) in VIEWS.items():
    if VIEWS_WANTED and name not in VIEWS_WANTED:
        continue
    for ob in lights:
        bpy.data.objects.remove(ob)
    lights = [area(f"{name}{i}", *spec) for i, spec in enumerate(LIGHTS[rig])]
    cam.location = centre + Vector(direction).normalized() * size * dist
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.dof.focus_distance = (cam.location - centre).length - 0.25 * size
    sc.render.filepath = os.path.join(out_dir, f"render_{name}.png")
    bpy.ops.render.render(write_still=True)
