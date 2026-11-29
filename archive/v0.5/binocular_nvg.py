#!/usr/bin/env python3
"""
Digital NVG housing (GPNVG look) - parametric CadQuery model, v0.5 (binocular first)

Assembly axes: X = wearer's right, Y = forward, Z = up. Origin = midpoint between the eyes.
Pods are modelled "pod-local"; each channel is built along +Y ("s" = distance along its axis from
the point where the two tube axes cross, 5 mm behind the pupil); the outer tube is rotated
outwards by TOE.

Architecture
  pod body        one printed piece per pod: inner tube (working channel), outer tube (empty shell
                  for now), web, bridge saddle. The rear wall carries the bought ocular.
  ocular          GY-NP18 18x eyepiece, bought assembled; screws into the rear wall (M33 x 0.75)
  objective cap   plugs into each tube mouth: radial O-ring, window on a face-seal O-ring + circlip
  core            electronics carrier (OLED, driver board, camera); slides in from the front on a
                  key rib; one screw from below locks it = coarse focus (the ocular does the fine focus)
  bridge          IPD slots, junction pocket with the power socket

Derived from the v0.4.1 model (archive/v0.4.1/03_design/v0.4.1/quad_nvg.py), which is left untouched.

Run:  python3 binocular_nvg.py [output_dir]
"""

import json
import os
import sys
from math import acos, atan, cos, degrees, pi, radians, sin, sqrt, tan

import cadquery as cq
from cadquery import Vector as V

VERSION = "0.5"

# [V] = from a seller listing / maker page, [A] = assumption (measure the part you receive)
P = dict(
    ipd=64.0, ipd_min=56.0, ipd_max=74.0,
    toe_deg=24.0,            # angle between inner and outer tube (kept from v0.4.1 so a later quad eyepiece fits the same pods)
    conv_back=5.0,           # the tube axes cross this far behind the pupil
    eye_relief=28.1,         # [V] GY-NP18 listing: "exit pupil distance 28.1 / 38.2 mm"; [A] that the shorter one is the eye relief
    # ocular GY-NP18 [V]: 18x, for 0.37-0.4" OLED, dia 38 x 25 long, thread M33 x 0.75, flange back focus 6.8, first lens 24, 56 g
    oc_dia=38.0, oc_len=25.0, oc_thread=33.0, oc_pitch=0.75, oc_bfl=6.8, oc_lens=24.0, oc_mag=18.0, oc_mass=56.0,
    oc_thread_len=4.0,                                            # [A] length of the male thread in front of the flange
    oled_w=13.0, oled_h=11.5, oled_t=2.5,                         # [A] 0.39" module outline and thickness: not in the listing
    oled_aw=7.9, oled_ah=5.9,                                     # 0.39" diagonal at 4:3
    drv_w=28.0, drv_pcb=1.6, drv_comp=4.0,                        # [A] AV driver board, taken over from the 0.5" board
    cam_w=19.0, cam_len=20.0,                                     # [V] Caddx Ratel 2: 19 x 19 x 20
    cam_sensor_w=7.2, cam_f=12.0,                                 # [A] 1/1.8" sensor image width in 4:3; lens chosen for about 1x
    lens_len=24.0, lens_dia=17.0,                                 # envelope for an M12 lens
    win_dia=30.0, win_t=2.5,
    wall=2.2, r_body=21.0, r_open=16.1,                           # r_open: bore the M33 x 0.75 thread cuts into (minor dia 32.2)
    fit=0.2,
    m3_clear=3.4, m3_insert=4.0, m3_insert_depth=5.7, m25_pilot=2.1, m25_clear=2.8,
    saddle_top=27.0, saddle_x=8.0, beam_thk=6.5, pwr_conn_dia=12.2, aim_range_deg=2.5,
)
TOE, HALF = P["toe_deg"], P["toe_deg"] / 2.0
RI = P["r_body"] - P["wall"]                       # tube bore radius (18.8)
EP_EFL = 250.0 / P["oc_mag"]                       # 13.9 mm


class S:
    ep0 = P["eye_relief"] + P["conv_back"]                          # eye-side face of the ocular
    rear = ep0 + P["oc_len"]                                        # ocular flange = rear face of the pod body
    bulk = 5.0                                                      # rear wall thickness
    oc_grub = rear + 2.3                                            # M3 grub screw that locks the ocular thread
    oled = rear + P["oc_bfl"]                                       # OLED active face (nominal focus)
    foc_neg, foc_pos = 1.5, 2.5                                     # core travel; covers an error in the 6.8 mm back focus
    spine0 = oled + 8.0
    drv0 = oled + 9.0
    drv1 = drv0 + P["drv_w"] + 0.2
    cam0 = drv1 + 10.8
    camf = cam0 + P["cam_len"]
    front = camf + 6.0
    spig0 = front - 10.0
    lens_front = camf + P["lens_len"]
    win0 = lens_front + foc_pos + 1.1
    win1 = win0 + P["win_t"] + 0.1
    clip1 = win1 + 1.4
    cap_front = clip1 + 2.4
    lock = cam0 - 1.0
    tslot0, tslot1 = lock - 6.8, lock + 5.3
    bh0, bh1 = cam0 - 2.5, cam0 + 1.5                               # frame on the core that carries the aiming screws
    mount0, mount1 = cam0 + 4.5, cam0 + 12.5                        # camera collar (3 mm soft pads between the two)
    cam_screw = cam0 + 9.0                                          # [A] M2 side holes of the camera
    rib0, rib1 = oled + 6.9, spig0 - 0.5
    saddle_s = (rear + 8.0, rear + 46.0)
    saddle_screw_s = (rear + 16.0, rear + 38.0)
    wire_s = rear + 27.0
    cap_screw = front - 2.7


AIM_PTS = [(0.0, 14.2), (-13.8, -5.0), (13.8, -5.0)]               # aiming screws (x, z) around the camera
SEALS = dict(   # O-ring glands: cross-section, gland depth -> squeeze. Rain and splash only; nothing is potted in the pods
    objective_cap=dict(oring="34 x 2.0", cs=2.0, gland=RI - 17.2, kind="radial"),
    window=dict(oring="26 x 1.5", cs=1.5, gland=1.1, kind="face"),
    focus_lock_screw=dict(oring="3 x 1.5", cs=1.5, gland=1.1, kind="under screw head"),
    bridge_cover=dict(oring="1.5 mm cord, ~106 mm", cs=1.5, gland=1.1, kind="face"),
    ocular=dict(oring="PTFE tape on the M33 thread", cs=0, gland=0, kind="thread"),
    cable_exit=dict(oring="rubber grommet, 6 mm hole", cs=0, gland=0, kind="grommet"),
)

# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def ycyl(r, s0, s1, x=0.0, z=0.0):
    return cq.Solid.makeCylinder(r, s1 - s0, V(x, s0, z), V(0, 1, 0))


def zcyl(r, z0, z1, x, y):
    return cq.Solid.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))


def xcyl(r, x0, x1, y, z):
    return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def rev(pts):
    return cq.Workplane("XY").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()


def torus(R, s, r):
    return cq.Workplane("XY").moveTo(R, s).circle(r).revolve(360, (0, 0, 0), (0, 1, 0)).val()


def prism(pts, z0, z1):
    return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).val().translate(V(0, 0, z0))


def fuse(*shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.fuse(s)
    try:
        return out.clean()
    except Exception:
        return out


def cut(a, *tools):
    out = a.cut(*tools)
    try:
        return out.clean()
    except Exception:
        return out


def compound(*shapes):
    return cq.Compound.makeCompound(list(shapes))


def place(shape, ch):
    return shape if ch == "in" else shape.rotate(V(0, 0, 0), V(0, 0, 1), -TOE)


def both(shape):
    return fuse(shape, place(shape, "out"))


def axis_pt(ch, s, lat=0.0):
    a = 0.0 if ch == "in" else radians(TOE)
    return s * sin(a) + lat * cos(a), s * cos(a) - lat * sin(a)


def orient(shape, pos, direction):
    """move a shape built along +Z so that +Z points along `direction`, origin at `pos`."""
    d = V(*direction).normalized()
    ax = V(0, 0, 1).cross(d)
    ang = degrees(acos(max(-1.0, min(1.0, d.z))))
    if ax.Length > 1e-9:
        shape = shape.rotate(V(0, 0, 0), ax, ang)
    elif d.z < 0:
        shape = shape.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    return shape.translate(V(*pos))


def screw(d, length, head="shcs"):
    """head at the origin, shank along +Z."""
    dk, k = {2.0: (3.8, 1.5), 2.5: (4.5, 2.5), 3.0: (5.5, 3.0)}[d]
    if head == "csk":
        hd = cq.Solid.makeCone(d + 3.0, d, 1.65, V(0, 0, 0), V(0, 0, 1)) if False else cq.Solid.makeCone((d * 2) / 2, d / 2, d / 2, V(0, 0, 0), V(0, 0, 1))
        hexs = cq.Workplane("XY").polygon(6, d * 0.75).extrude(d * 0.4).val()
        return fuse(hd, zcyl(d / 2 - 0.05, 0, length, 0, 0)).cut(hexs)
    hd = zcyl(dk / 2, -k, 0, 0, 0)
    hexs = cq.Workplane("XY").polygon(6, d * 0.95).extrude(k * 0.6).val().translate(V(0, 0, -k))
    return fuse(hd, zcyl(d / 2 - 0.05, 0, length, 0, 0)).cut(hexs)


def catmull(pts, n=8):
    pts = [V(*p) for p in pts]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for j in range(n):
            t = j / n
            out.append((p1 * 2 + (p2 - p0) * t + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * t * t + (p1 * 3 - p0 - p2 * 3 + p3) * t ** 3) * 0.5)
    return out + [pts[-1]]


def wire(pts, r=0.55):
    pts = [V(*p) for p in pts]
    e = cq.Edge.makeSpline(pts)
    return cq.Solid.sweep(cq.Wire.makeCircle(r, pts[0], e.tangentAt(0)), [], cq.Wire.assembleEdges([e]), makeSolid=True, isFrenet=True)


def ribbon(pts_xs, z0, z1, t=0.12):
    pts = [(p.x, p.y) for p in catmull([(x, s, 0) for x, s in pts_xs], 6)]
    return cq.Workplane("XY").polyline(pts).offset2D(t).extrude(z1 - z0).val().translate(V(0, 0, z0))


# ----------------------------------------------------------------------------
# pod body (one piece)
# ----------------------------------------------------------------------------
def tube_profile():
    rb, f = P["r_body"], S.front
    return [(0, 34), (rb, 34), (rb, f - 8.0), (rb + 0.8, f - 7.2), (rb + 0.8, f - 0.6), (rb + 0.2, f), (0, f)]


def behind(y):
    """everything behind the plane y (the rear face is square to the inner tube)"""
    return box(-300, 300, -300, y, -300, 300)


def body_cavity():
    inner = fuse(ycyl(P["r_open"], 20, S.front + 1), ycyl(RI, S.rear + S.bulk, S.front + 1))    # thread bore + tube bore
    outer = place(ycyl(RI, 20, S.front + 1), "out").cut(behind(S.rear + S.bulk))                 # empty outer tube, closed at the rear
    return fuse(inner, outer)


def cap_screw_dirs():
    return [V(sin(radians(a)), 0, -cos(radians(a))) for a in (-40, 40)]


def build_body():
    th = radians(TOE)
    rb, zt, sx = P["r_body"], P["saddle_top"], P["saddle_x"]
    tube = rev(tube_profile())
    web = prism([(0, 50), (50 * sin(th), 50 * cos(th)), ((S.front - 2) * sin(th), (S.front - 2) * cos(th)), (0, S.front - 2)], -9, 9)
    sl = S.saddle_s[1] - S.saddle_s[0]
    saddle = cq.Workplane("XY").box(20, sl, 17).edges(">Z").chamfer(2.0).edges("|Z").chamfer(2.0).val().translate(V(sx, sum(S.saddle_s) / 2, zt - 8.5))
    lock_boss = zcyl(5.2, -(rb + 2.5), -(rb - 1.0), 0, S.lock)
    oc_boss = box(-4.5, 4.5, S.rear, S.rear + S.bulk, -(rb + 3.0), -(rb - 1.0))               # meat for the ocular grub screw
    env = fuse(tube, place(tube, "out"), web, saddle, lock_boss, oc_boss).cut(behind(S.rear))
    body = env.cut(body_cavity())
    rib = box(-1.5, 1.5, S.rib0, S.rib1, -(RI + 0.5), -(RI - 1.6))            # key rib on the floor of the inner tube
    body = fuse(body, rib)

    tools = []
    for d in cap_screw_dirs():                                                 # objective-cap screws (wet side of the O-ring)
        for t in (cq.Solid.makeCylinder(P["m25_clear"] / 2, 9, V(d.x * 17, S.cap_screw, d.z * 17), d),
                  cq.Solid.makeCylinder(2.5, 6, V(d.x * (rb + 0.8 - 1.6), S.cap_screw, d.z * (rb + 0.8 - 1.6)), d)):
            tools += [t, place(t, "out")]
    tools += [zcyl(P["m3_clear"] / 2, -30, -15, 0, S.lock), zcyl(3.3, -30, -(rb + 2.5) + 2.4, 0, S.lock)]   # focus lock (inner tube only)
    tools.append(zcyl(1.25, -(rb + 3.1), -15, 0, S.oc_grub))                   # M3 grub screw onto the ocular thread (cuts its own thread)
    for s in S.saddle_screw_s:
        tools.append(zcyl(P["m3_insert"] / 2, zt - P["m3_insert_depth"], zt + 0.1, sx, s))
    tools.append(zcyl(3.0, 10, zt + 0.1, sx, S.wire_s))                        # cable exit (grommet)
    return cut(body, *tools)


def ocular():
    """envelope of the bought GY-NP18: body, eye-lens recess, thread spigot (drawn at the thread's minor diameter)"""
    body = cut(ycyl(P["oc_dia"] / 2, S.ep0, S.rear), ycyl(P["oc_lens"] / 2, S.ep0 - 1, S.ep0 + 1.5))
    spigot = cut(ycyl(P["r_open"] - 0.1, S.rear - 0.5, S.rear + P["oc_thread_len"]), ycyl(13.5, S.rear, S.rear + P["oc_thread_len"] + 1))
    return fuse(body, spigot)



def build_cap():
    f, w0, w1, c1, cf, sp = S.front, S.win0, S.win1, S.clip1, S.cap_front, S.spig0
    rw = P["win_dia"] / 2 + 0.15
    g = f + 0.1                                                    # 0.1 mm joint gap, closed by the O-ring
    cap = rev([(15.0, sp), (18.65, sp), (18.65, sp + 1.5), (17.2, sp + 1.5), (17.2, sp + 4.1), (18.65, sp + 4.1), (18.65, g),
               (21.8, g), (21.8, f + 3.0), (19.6, f + 3.6), (19.6, f + 4.6), (20.4, f + 5.2), (20.4, f + 16.0), (19.0, f + 17.0),
               (19.0, cf - 0.8), (18.2, cf), (16.2, cf), (rw, cf - 1.2), (rw, c1), (rw + 0.7, c1), (rw + 0.7, w1), (rw, w1), (rw, w0),
               (14.6, w0), (14.6, w0 - 1.1), (13.0, w0 - 1.1), (13.0, w0), (12.4, w0), (12.4, w0 - 1.8), (15.0, w0 - 1.8)])
    groove = box(-0.6, 0.6, f + 6.0, f + 15.2, 19.8, 24.0)
    tools = [groove.rotate(V(0, 0, 0), V(0, 1, 0), 5 + 10 * k) for k in range(36)]
    for d in cap_screw_dirs():
        tools.append(cq.Solid.makeCylinder(P["m25_pilot"] / 2, 3.2, V(d.x * 15.6, S.cap_screw, d.z * 15.6), d))
    return cut(cap, *tools)


# ----------------------------------------------------------------------------
# core (electronics carrier) and camera strap
# ----------------------------------------------------------------------------
def core_env():
    e1 = S.spig0 - S.foc_pos - 0.5
    return rev([(0, S.oled - 4), (14.3, S.oled - 4), (14.3, S.spine0 - 0.4), (18.55, S.spine0 - 0.4), (18.55, e1),
                (14.6, e1), (14.6, S.camf + 1), (0, S.camf + 1)])


def build_core():
    so, hw = S.oled, P["cam_w"] / 2
    ow, oh = P["oled_w"] / 2 + 0.15, P["oled_h"] / 2 + 0.15
    aw, ah = P["oled_aw"] / 2 + 0.5, P["oled_ah"] / 2 + 0.5
    mw = ow + 1.1
    e1 = S.spig0 - S.foc_pos - 0.5
    parts = [
        box(-mw, mw, so - 1, so + 4, -9.8, oh + 1.6),                            # OLED mast (reaches through the rear wall)
        box(-4.5, 4.5, so - 1, S.drv0, -13.4, -9.8),                             # rear spine
        box(-8.0, 8.0, S.spine0, e1, -19.5, -12.5),                              # main spine
        box(-2.5, 2.5, S.drv0 - 2.5, S.drv0 + 1.5, -12.6, 14.3),                 # board posts
        box(-2.5, 2.5, S.drv1 - 1.5, S.drv1 + 2.5, -12.6, 14.3),
        ycyl(17.6, S.bh0, S.bh1).intersect(box(-30, 30, 0, 300, -13.0, 30)),     # frame around the camera for the aiming screws
        box(-8.0, 8.0, S.bh0, S.bh1, -19.5, -12.0),
    ]
    core = fuse(*parts).intersect(core_env())
    t = P["drv_pcb"] / 2 + 0.15
    tools = [
        box(-aw, aw, so - 1.1, so + 0.1, -ah, ah), box(-ow, mw + 1, so, so + 4.1, -oh, oh),   # OLED window + pocket (open to +x for the flex)
        box(-t, t, S.drv0 - 0.15, S.drv1 + 0.15, -14.3, 30),                                  # board slot
        box(-1.65, 1.65, 30, 200, -20.5, -16.9),                                              # key groove
        box(-1.65, 1.65, S.tslot0, S.tslot1, -17.0, -15.3), box(-2.85, 2.85, S.tslot0, S.tslot1, -15.4, -hw - 0.1),   # T-slot, M3 square nut
        zcyl(0.8, 8, 14.4, 0, S.drv1 + 1.3),                                                  # board keeper screw
        box(-hw - 1.0, hw + 1.0, S.bh0 - 0.1, S.bh1 + 0.1, -hw - 1.0, hw + 1.0),              # the camera passes through with room to tilt
    ]
    tools += [ycyl(0.8, S.bh0 - 0.1, S.bh1 + 0.1, x, z) for x, z in AIM_PTS]
    return cut(core, *tools)


def build_cam_mount():
    """collar screwed to the camera's side holes; three ears, three screws against soft pads aim the camera"""
    hw = P["cam_w"] / 2
    w = hw + 2.0
    collar = box(-w, w, S.mount0, S.mount1, -w, w).intersect(ycyl(14.4, S.mount0 - 1, S.mount1 + 1))
    ears = [ycyl(3.2, S.mount0, S.mount0 + 2.0, x, z) for x, z in AIM_PTS]
    ears.append(box(-3.2, 3.2, S.mount0, S.mount0 + 2.0, hw, AIM_PTS[0][1]))
    ears += [box(sx * hw, sx * AIM_PTS[2][0], S.mount0, S.mount0 + 2.0, AIM_PTS[2][1] - 3.2, AIM_PTS[2][1] + 3.2) if sx > 0 else
             box(sx * AIM_PTS[2][0], sx * hw, S.mount0, S.mount0 + 2.0, AIM_PTS[2][1] - 3.2, AIM_PTS[2][1] + 3.2) for sx in (-1, 1)]
    body = fuse(collar, *ears)
    tools = [box(-hw - 0.15, hw + 0.15, S.mount0 - 1, S.mount1 + 1, -hw - 0.15, hw + 0.15)]
    tools += [ycyl(1.15, S.mount0 - 1, S.mount0 + 3, x, z) for x, z in AIM_PTS]
    tools.append(xcyl(1.15, -w - 1, w + 1, S.cam_screw, 0))                                   # M2 screws into the camera's side holes
    return cut(body, *tools)


def core_assembly():
    """everything that rides on one core"""
    hw, so, c0, cf = P["cam_w"] / 2, S.oled, S.cam0, S.camf
    pcb = P["drv_pcb"] / 2
    d0 = S.drv0
    out = {}
    out["core"] = (build_core(), "core")
    out["cam_mount"] = (build_cam_mount(), "core")
    # --- camera (Caddx Ratel 2, 19 x 19 x 20) and M12 lens
    body = cq.Workplane("XZ").rect(2 * hw, 2 * hw).extrude(-P["cam_len"]).edges("|Y").fillet(1.2).val().translate(V(0, c0, 0))
    body = cut(fuse(body, ycyl(7.5, cf - 0.05, cf + 4.0)), ycyl(5.9, cf + 1.0, cf + 5),
               *[xcyl(1.0, sx * hw - 2.2, sx * hw + 2.2, S.cam_screw, 0) for sx in (-1, 1)])        # [A] M2 side holes, depth assumed
    out["camera"] = (body, "cam")
    out["cam_pcb"] = (box(-8.5, 8.5, c0 - 0.6, c0 + 0.05, -8.5, 8.5), "pcb")
    out["cam_plug"] = (box(-4.3, 4.3, c0 - 4.4, c0 - 0.6, -1.7, 1.7), "white")
    lens = fuse(ycyl(5.9, cf + 1.0, cf + 6.5), ycyl(8.4, cf + 4.1, cf + 6.6), ycyl(7.0, cf + 6.5, cf + 21.0), ycyl(7.6, cf + 10.5, cf + 16.0))
    lens = cut(lens, ycyl(5.4, cf + 20.2, cf + 22), *[box(-0.35, 0.35, cf + 10.8, cf + 15.7, 7.2, 8.5).rotate(V(0, 0, 0), V(0, 1, 0), 15 * k) for k in range(24)])
    out["lens"] = (lens, "lensmetal")
    out["lens_glass"] = (ycyl(5.4, cf + 19.6, cf + 20.2), "window")
    out["lens_env"] = (ycyl(P["lens_dia"] / 2, cf, cf + P["lens_len"]), "hidden")
    # --- OLED driver board (representative component layout)
    board = cq.Workplane("YZ").rect(P["drv_w"], P["drv_w"]).extrude(P["drv_pcb"]).edges("|X").fillet(1.0).val().translate(V(-pcb, d0 + 14.1, 0))
    out["drv_pcb"] = (board, "pcb")
    out["drv_zif"] = (box(pcb, pcb + 2.0, d0 + 5.0, d0 + 9.2, -7.5, 7.5), "beige")
    chips = fuse(box(pcb, pcb + 1.4, d0 + 12, d0 + 21, -5.0, 4.0), box(pcb, pcb + 1.0, d0 + 13, d0 + 18, 6.3, 11.3),
                 box(pcb, pcb + 3.0, d0 + 14, d0 + 18, -11.8, -7.8), box(pcb, pcb + 1.6, d0 + 20.5, d0 + 23.5, -11.5, -8.5),
                 box(-pcb - 0.9, -pcb, d0 + 9, d0 + 12, -3, 3), box(-pcb - 0.9, -pcb, d0 + 15, d0 + 17, 5, 9))
    out["drv_chips"] = (chips, "chip")
    out["drv_pads"] = (fuse(*[box(pcb, pcb + 0.12, d0 + 22.2, d0 + 24.2, z - 0.9, z + 0.9) for z in (6, 9, 12)]), "gold")
    out["drv_keepout"] = (fuse(box(pcb, pcb + P["drv_comp"], d0 + 1.5, d0 + 26.7, -11.5, 11.5), box(-pcb - 1.5, -pcb, d0 + 1.5, d0 + 26.7, -11.5, 11.5)), "hidden")
    out["keeper"] = (fuse(orient(screw(2.0, 4.5), (0, S.drv1 + 1.3, 14.9), (0, 0, -1)), zcyl(2.5, 14.3, 14.9, 0, S.drv1 + 1.3)), "steel")
    # --- OLED module and its flex
    out["oled"] = (box(-P["oled_w"] / 2, P["oled_w"] / 2, so, so + P["oled_t"], -P["oled_h"] / 2, P["oled_h"] / 2), "chip")
    out["oled_active"] = (box(-P["oled_aw"] / 2, P["oled_aw"] / 2, so - 0.08, so + 0.02, -P["oled_ah"] / 2, P["oled_ah"] / 2), "oled")
    out["fpc"] = (ribbon([(8.5, so + 1.5), (10.9, so + 1.5), (11.9, so + 2.6), (12.0, so + 5.0), (9.6, d0 - 1.2), (6.6, d0 + 1.6), (3.9, d0 + 3.2),
                          (2.0, d0 + 4.2), (1.8, d0 + 5.2), (1.8, d0 + 6.5)], -4.5, 4.5), "fpc")
    # --- wiring on the core: camera -> driver (video, ground, +5 V), power pigtail -> inline connector
    px = pcb + 0.6
    ps = d0 + 23.2
    out["w_video"] = (wire([(-1.25, c0 - 4.3, 0), (-1.25, c0 - 6.0, 0.6), (4.7, c0 - 6.9, 3.4), (5.0, d0 + 28.2, 5.2), (4.6, d0 + 25.9, 5.9), (px, ps, 6)]), "yellow")
    out["w_cam_gnd"] = (wire([(0, c0 - 4.3, 0), (0.4, c0 - 6.1, -0.8), (5.2, c0 - 6.7, 4.6), (5.4, d0 + 28.2, 8.0), (5.0, d0 + 25.9, 8.8), (px, ps, 9)]), "blackwire")
    out["w_cam_5v"] = (wire([(1.25, c0 - 4.3, 0), (1.8, c0 - 6.0, 1.4), (5.8, c0 - 6.6, 7.0), (5.9, d0 + 28.2, 11.0), (5.4, d0 + 25.9, 11.7), (px, ps, 12)]), "red")
    out["w_pig_5v"] = (wire([(px, ps, 12.5), (1.9, ps - 0.6, 15.3), (-2.0, d0 + 21.4, 16.2), (-6.8, d0 + 20.5, 13.4), (-8.0, d0 + 19.0, 10.4)]), "red")
    out["w_pig_gnd"] = (wire([(px, ps, 9.5), (2.5, ps - 1.6, 14.7), (-1.5, d0 + 20.2, 15.9), (-6.3, d0 + 19.7, 12.4), (-9.4, d0 + 19.0, 9.2)]), "blackwire")
    out["plug"] = (box(-11.2, -6.2, d0 + 13.0, d0 + 19.0, 8.0, 11.5), "white")
    # --- focus lock nut (rides in the T-slot at the lock screw position)
    out["nut"] = (box(-2.75, 2.75, S.lock - 2.75, S.lock + 2.75, -15.4, -13.6).cut(zcyl(1.3, -16, -13, 0, S.lock)), "steel")
    for i, (x, z) in enumerate(AIM_PTS):
        out[f"aim_screw{i}"] = (orient(screw(2.0, 10), (x, S.mount0 + 2.0, z), (0, -1, 0)), "steel")
        out[f"aim_pad{i}"] = (ycyl(2.6, S.bh1, S.mount0, x, z).cut(ycyl(1.1, S.bh1 - 1, S.mount0 + 1, x, z)), "oring")
    for sx in (-1, 1):
        out[f"cam_screw{sx}"] = (orient(screw(2.0, 4), (sx * (hw + 2.0), S.cam_screw, 0), (-sx, 0, 0)), "steel")
    return out


def channel_fixed(ch):
    """parts per tube that do not move with the core. The outer tube has only its cap for now."""
    out = {}
    rb = P["r_body"]
    cap = build_cap()
    out["cap"] = (place(cap, ch), "black")
    out["window"] = (place(ycyl(P["win_dia"] / 2, S.win0 + 0.05, S.win0 + 0.05 + P["win_t"]), ch), "window")
    out["o_cap"] = (place(torus(RI - 0.8, S.spig0 + 2.8, 0.8), ch), "oring")
    out["o_window"] = (place(torus(13.8, S.win0 - 0.52, 0.57), ch), "oring")
    clip = cut(rev([(15.05, S.win1 + 0.1), (15.75, S.win1 + 0.1), (15.75, S.win1 + 1.3), (13.9, S.win1 + 1.3), (13.9, S.win1 + 0.1)]), box(-1.5, 1.5, 0, 300, 10, 30))
    out["circlip"] = (place(clip, ch), "steel")
    for i, d in enumerate(cap_screw_dirs()):
        r0 = rb + 0.8 - 1.6
        out[f"cap_screw{i}"] = (place(orient(screw(2.5, 6), (d.x * r0, S.cap_screw, d.z * r0), (-d.x, 0, -d.z)), ch), "steel")
    if ch == "in":
        out["ocular"] = (ocular(), "metal")
        out["lock_screw"] = (orient(screw(3.0, 8), (0, S.lock, -(rb + 2.5) + 2.4 - 1.1), (0, 0, 1)), "steel")
        out["o_lock"] = (cq.Workplane("XY").circle(3.2).circle(1.6).extrude(1.1).val().translate(V(0, S.lock, -(rb + 2.5) + 2.4 - 1.1)), "oring")
        out["oc_grub"] = (zcyl(1.45, -(rb + 3.0), -(rb + 3.0) + 6.0, 0, S.oc_grub), "steel")
    return out


def pod_fixed():
    out = {}
    out["grommet"] = (zcyl(3.0, 18.6, P["saddle_top"], P["saddle_x"], S.wire_s), "oring")
    return out



# ----------------------------------------------------------------------------
# bridge
# ----------------------------------------------------------------------------
def build_bridge(ipd):
    SS, SCR, WS = (56.0, 94.0), (64.0, 86.0), 75.0      # drawn in the v0.4.1 frame, moved onto the saddle at the end
    zt, bt, sx = P["saddle_top"], P["beam_thk"], P["saddle_x"]
    y0, y1 = SS
    half_len = P["ipd_max"] / 2 + sx + 12
    beam = cq.Workplane("XY").box(2 * half_len, y1 - y0, bt).edges("|Z").chamfer(6).edges(">Z").chamfer(1.2).val().translate(V(0, (y0 + y1) / 2, zt + bt / 2))
    block = cq.Workplane("XY").box(36, 44, 23).edges("|Z").chamfer(3).edges(">Z").chamfer(1.5).val().translate(V(0, 74, zt + 11.5))
    slant = cq.Workplane("YZ").polyline([(82.5, zt + 23.5), (96.5, zt + 23.5), (96.5, zt + 9.5)]).close().extrude(44).val().translate(V(-22, 0, 0))
    gus = cq.Workplane("XZ").polyline([(17.5, zt + bt - 0.2), (17.5, zt + 17.0), (23.0, zt + 17.0), (half_len - 7.0, zt + bt + 1.2), (half_len - 7.0, zt + bt - 0.2)]) \
        .close().extrude(12).val().translate(V(0, 81, 0))
    body = fuse(beam, block, gus, gus.mirror("YZ")).cut(slant)
    tools = [box(-11.5, 11.5, 67, 87, zt - 0.1, zt + 14)]                              # junction pocket
    c, n = V(0, 89.5, zt + 16.5), V(0, 0.70711, 0.70711)
    tools += [cq.Solid.makeCylinder(P["pwr_conn_dia"] / 2, 30, c - n * 25, n), cq.Solid.makeCylinder(8.6, 16, c - n * 19, n)]
    a, b = P["ipd_min"] / 2 + sx, P["ipd_max"] / 2 + sx
    for sgn in (-1, 1):
        for y in SCR:
            x0, x1 = sorted((sgn * a, sgn * b))
            for r, z0 in ((P["m3_clear"] / 2, zt - 1), (3.3, zt + bt - 3.0)):
                tools += [box(x0, x1, y - r, y + r, z0, zt + bt + 1), zcyl(r, z0, zt + bt + 1, x0, y), zcyl(r, z0, zt + bt + 1, x1, y)]
        x0, x1 = sorted((sgn * 11.0, sgn * 21.0))
        tools.append(xcyl(1.8, x0, x1, WS + 0.4, zt + 4.0))                       # wire tunnel through the pocket wall (potted)
        x0, x1 = sorted((sgn * 19.5, sgn * (b + 2.5)))
        tools.append(box(x0, x1, WS - 2, WS + 2.6, zt - 0.1, zt + 5.8))     # wire groove under the wing
    ring = cq.Workplane("XY").rect(31.4, 28.4).extrude(1.1).edges("|Z").fillet(4.0).val().cut(
        cq.Workplane("XY").rect(27.4, 24.4).extrude(1.2).edges("|Z").fillet(2.0).val()).translate(V(0, 77, zt - 0.01))
    tools.append(ring)                                                                  # cover seal groove
    cover_pts = [(-14, 58.5), (14, 58.5), (-14, 93.4), (14, 93.4)]
    tools += [zcyl(P["m25_pilot"] / 2, zt - 0.1, zt + 8, x, y) for x, y in cover_pts]
    tools += [zcyl(P["m3_insert"] / 2, zt + 23 - 5.5, zt + 23.1, x, 63.5) for x in (-8.5, 8.5)]
    bridge = cut(body, *tools)

    cover = cq.Workplane("XY").box(36, 44, 2).edges("|Z").chamfer(3).val().translate(V(0, 74, zt - 1.1))
    cover = cut(cover, *[zcyl(P["m25_clear"] / 2, zt - 4, zt + 1, x, y) for x, y in cover_pts])

    ex = {}
    ex["bridge"] = (bridge, "tan2")
    ex["bridge_cover"] = (cover, "tan2")
    ex["o_cover"] = (cq.Workplane("XY").rect(31.0, 28.0).extrude(1.2).edges("|Z").fillet(3.8).val().cut(
        cq.Workplane("XY").rect(27.8, 24.8).extrude(1.3).edges("|Z").fillet(2.2).val()).translate(V(0, 77, zt - 0.1)), "oring")
    conn = (cq.Workplane("XY").polygon(6, 17.0).extrude(2.6).faces(">Z").workplane().circle(6.0).extrude(6.5)
            .faces(">Z").workplane().circle(4.4).cutBlind(-4.5).faces("<Z").workplane().circle(5.6).extrude(10.0).val()
            .rotate(V(0, 0, 0), V(1, 0, 0), -45).translate(c))
    ex["gx12_socket"] = (conn, "metal")
    ztop = zt + 23
    wedge = cq.Workplane("XY").polyline([(-8, 61), (8, 61), (11.5, 50), (-11.5, 50)]).close().extrude(11.5).edges(">Z").chamfer(1.2).val().translate(V(0, 0, ztop + 2.5))
    shoe = fuse(cq.Workplane("XY").box(24, 15, 2.5).edges("|Z").chamfer(1.5).val().translate(V(0, 58.5, ztop + 1.25)), wedge)
    ex["mount_shoe_PLACEHOLDER"] = (cut(shoe, *[zcyl(P["m3_clear"] / 2, ztop - 1, ztop + 4, x, 63.5) for x in (-8.5, 8.5)]), "shoe")
    scr = []
    for sgn in (-1, 1):
        for y in SCR:
            scr.append(orient(screw(3.0, 8), (sgn * (ipd / 2 + sx), y, zt + bt - 3.0), (0, 0, -1)))
    scr += [orient(screw(2.5, 8), (x, y, zt - 2.1), (0, 0, 1)) for x, y in cover_pts]
    scr += [orient(screw(3.0, 6), (x, 63.5, ztop + 2.5), (0, 0, -1)) for x in (-8.5, 8.5)]
    ex["bridge_screws"] = (compound(*scr), "steel")
    # junction: buffer capacitor, wires to both pods (red +5 V, black ground), potted tunnels
    ex["capacitor"] = (xcyl(3.15, -5.5, 5.5, 72.0, zt + 9.0), "capblue")
    pot, wr, wb = [], [], []
    for sgn in (-1, 1):
        xs = sgn * (ipd / 2 + sx)
        pot.append(xcyl(1.8, *sorted((sgn * 11.5, sgn * 19.0)), WS + 0.4, zt + 4.0))
        for col, dy, lst, xo in (("red", 0.7, wr, 0.7), ("blackwire", -0.7, wb, -0.7)):
            px = xs + (xo * 0.85 if sgn > 0 else -xo * 0.85)
            py = WS if col else 0
            pts = [(sgn * 2.5, 80.5 + dy, zt + 9.5), (sgn * 6.5, 77.5 + dy, zt + 6.0), (sgn * 11.0, WS + 0.4 + dy * 0.6, zt + 4.0),
                   (sgn * 20.0, WS + 0.4 + dy * 0.6, zt + 4.0), (sgn * 25.0, WS + 0.3 + dy, zt + 2.6),
                   (xs - sgn * 5.0, WS + dy, zt + 2.2), (px - sgn * 1.2, WS, zt + 1.9), (px, WS, zt - 0.3), (px, WS, zt - 2.5)]
            lst.append(wire(pts))
    ex["junction_potting"] = (compound(*pot), "epoxy")
    ex["w_bridge_5v"] = (compound(*wr), "red")
    ex["w_bridge_gnd"] = (compound(*wb), "blackwire")
    off = V(0, S.saddle_s[0] - SS[0], 0)
    return {k: (s.translate(off), m) for k, (s, m) in ex.items()}


# ----------------------------------------------------------------------------
# assembly
# ----------------------------------------------------------------------------
def to_asm(shape, sign, ipd):
    if sign < 0:
        shape = shape.mirror("YZ")
    return shape.translate(V(sign * ipd / 2, 0, 0))


def build_all(ipd=None, focus=0.0):
    ipd = ipd or P["ipd"]
    body = build_body()
    core = {k: (s.translate(V(0, focus, 0)), m) for k, (s, m) in core_assembly().items()}
    fixed = {ch: channel_fixed(ch) for ch in ("in", "out")}
    podf = pod_fixed()
    pod = dict(body=body, core=core, fixed=fixed, podf=podf)
    parts = []                                           # (name, shape, material)
    for sign, tag in ((1, "R"), (-1, "L")):
        A = lambda s: to_asm(s, sign, ipd)
        parts.append((f"pod_body_{tag}", A(body), "tan"))
        for k, (s, m) in podf.items():
            parts.append((f"{k}_{tag}", A(s), m))
        for ch in ("in", "out"):
            for k, (s, m) in fixed[ch].items():
                parts.append((f"{k}_{tag}_{ch}", A(s), m))
        for k, (s, m) in core.items():                   # working channel: inner tube only
            parts.append((f"{k}_{tag}_in", A(s), m))
    br = build_bridge(ipd)
    for k, (s, m) in br.items():
        parts.append((k, s, m))
    return pod, br, parts



# ----------------------------------------------------------------------------
# checks
# ----------------------------------------------------------------------------
def vol(s):
    try:
        return s.Volume()
    except Exception:
        return 0.0


def clash(a, b):
    try:
        return round(vol(a.intersect(b)), 2)
    except Exception:
        return -1.0


def gap(a, b):
    d = a.distance(b)
    if d < 1e-6:                                    # the distance solver sometimes returns 0 for spline sweeps: re-check face by face
        d = min(f.distance(b) for f in a.Faces())
    return round(d, 2)


MOVING = ("core", "cam_mount", "camera", "cam_pcb", "lens_env", "drv_pcb", "drv_keepout", "oled")       # rides on the core
TOUCHING = {frozenset(p) for p in (("camera", "lens_env"), ("camera", "cam_pcb"))}                       # drawn overlapping on purpose


def run_checks(pod, br):
    rep = {}
    body, core, fixed = pod["body"], pod["core"], pod["fixed"]
    printed = dict(pod_body=body, objective_cap=build_cap(), core=core["core"][0], camera_mount=core["cam_mount"][0],
                   bridge=br["bridge"][0], bridge_cover=br["bridge_cover"][0])
    rep["valid"] = {k: bool(v.isValid() and len(v.Solids()) == 1) for k, v in printed.items()}

    static = dict(pod_body=body, cap_in=fixed["in"]["cap"][0], cap_out=fixed["out"]["cap"][0], ocular=fixed["in"]["ocular"][0],
                  window_in=fixed["in"]["window"][0], lock_screw=fixed["in"]["lock_screw"][0])
    at = lambda f: {k: core[k][0].translate(V(0, f, 0)) for k in MOVING}
    back, fwd = at(-S.foc_neg), at(S.foc_pos)
    cl = {}
    for mov in (back, at(0.0), fwd):                                 # everything on the core against everything fixed, over the travel
        for mk, ms in mov.items():
            for sk, ss in static.items():
                if (mk, sk) == ("core", "lock_screw"):
                    continue                                         # the lock screw runs in the core's T-slot
                cl[f"{mk}~{sk}"] = max(cl.get(f"{mk}~{sk}", 0.0), clash(ms, ss))
    names = list(MOVING)
    for i, a in enumerate(names):                                    # parts on the core against each other
        for b in names[i + 1:]:
            if frozenset((a, b)) not in TOUCHING:
                cl[f"{a}~{b}"] = clash(core[a][0], core[b][0])
    sk = list(static)
    for i, a in enumerate(sk):                                       # fixed parts against each other
        for b in sk[i + 1:]:
            cl[f"{a}~{b}"] = clash(static[a], static[b])
    for ipd in (P["ipd_min"], P["ipd"], P["ipd_max"]):
        b2 = build_bridge(ipd)["bridge"][0]
        pods = compound(*[to_asm(s, sg, ipd) for sg in (1, -1) for s in (body, static["ocular"])])
        cl[f"bridge~pods@ipd{ipd:.0f}"] = clash(b2, pods)
    rep["clash_mm3"] = dict(worst=max(cl.values()), pairs_checked=len(cl), nonzero={k: v for k, v in cl.items() if v != 0})

    g = {}
    g["display mast to ocular thread, core fully back"] = gap(back["core"], static["ocular"])
    g["display mast to rear wall bore, core fully back"] = gap(back["core"].intersect(behind(S.rear + S.bulk + 0.01)), body) if S.oled - 1 - S.foc_neg < S.rear + S.bulk else None
    g["lens envelope to window, core fully forward"] = gap(fwd["lens_env"], static["window_in"])
    g["core to objective cap, core fully forward"] = gap(fwd["core"], static["cap_in"])
    g["camera mount to tube bore"] = gap(core["cam_mount"][0], body)
    g["driver board to tube bore"] = gap(core["drv_pcb"][0], body)
    for ipd in (P["ipd_min"], P["ipd"], P["ipd_max"]):
        g[f"left ocular to right ocular @ IPD {ipd:.0f}"] = round(ipd - P["oc_dia"], 1)
    rep["clearance_mm"] = g

    slide = "ok"
    for d in range(5, 100, 5):                                       # pull the dressed core out through the tube mouth
        mov = compound(*[core[k][0].translate(V(0, d, 0)) for k in MOVING])
        if clash(mov, body) > 0:
            slide = f"blocked at {d} mm"
            break
    rep["insertion"] = {"core slides in from the front": slide}
    rep["seals"] = {k: dict(seal=v["oring"], type=v["kind"], **({"squeeze_pct": round(100 * (v["cs"] - v["gland"]) / v["cs"])} if v["cs"] else {}))
                    for k, v in SEALS.items()}
    return rep


def optics_report():
    h = 2 * degrees(atan(P["oled_aw"] / 2 / EP_EFL))
    v = 2 * degrees(atan(P["oled_ah"] / 2 / EP_EFL))
    cam_h = 2 * degrees(atan(P["cam_sensor_w"] / 2 / P["cam_f"]))
    return dict(ocular_focal_length_mm=round(EP_EFL, 2), channel_hfov_deg=round(h, 1), channel_vfov_deg=round(v, 1),
                camera_hfov_deg_assumed_sensor=round(cam_h, 1), magnification_assumed_sensor=round(h / cam_h, 3),
                dioptres_per_mm_of_core_travel=round(1000 / EP_EFL ** 2, 2), core_travel_mm=[-S.foc_neg, S.foc_pos],
                arcmin_per_display_pixel=round(h * 60 / 1024, 2))



COLORS = dict(tan=(0.74, 0.64, 0.47), tan2=(0.70, 0.60, 0.43), black=(0.08, 0.08, 0.09), glass=(0.65, 0.85, 0.95), oled=(0.15, 0.25, 0.7),
              pcb=(0.1, 0.45, 0.2), cam=(0.15, 0.15, 0.17), lensmetal=(0.1, 0.1, 0.11), white=(0.9, 0.9, 0.85), beige=(0.8, 0.75, 0.6),
              window=(0.45, 0.55, 0.8), metal=(0.3, 0.3, 0.32), shoe=(0.35, 0.35, 0.38), core=(0.2, 0.2, 0.22), chip=(0.07, 0.07, 0.08),
              gold=(0.85, 0.68, 0.2), steel=(0.6, 0.6, 0.62), oring=(0.03, 0.03, 0.03), epoxy=(0.3, 0.22, 0.1), fpc=(0.85, 0.5, 0.1),
              red=(0.8, 0.08, 0.08), blackwire=(0.05, 0.05, 0.05), yellow=(0.9, 0.8, 0.1), capblue=(0.1, 0.15, 0.45))


def export(out, pod, br, parts, rep):
    os.makedirs(os.path.join(out, "stl"), exist_ok=True)
    asm = cq.Assembly(name="digital_nvg")
    for name, s, m in parts:
        if m == "hidden":
            continue
        asm.add(s, name=name, color=cq.Color(*COLORS[m]))
    asm.save(os.path.join(out, f"digital_nvg_v{VERSION}.step"))

    body, core = pod["body"], pod["core"]
    up = lambda s: s.rotate(V(0, 0, 0), V(1, 0, 0), 90)                 # +Y (forward) becomes +Z: rear face on the bed
    flip = lambda s: s.rotate(V(0, 0, 0), V(0, 1, 0), 180)
    stl = {
        "pod_body_R": up(body), "pod_body_L": up(body).mirror("YZ"),
        "objective_cap_x4": up(build_cap()).rotate(V(0, 0, 0), V(1, 0, 0), 180),
        "core_x2": core["core"][0].rotate(V(0, 0, 0), V(0, 1, 0), 90),
        "camera_mount_x2": core["cam_mount"][0].rotate(V(0, 0, 0), V(1, 0, 0), 90),
        "bridge": flip(br["bridge"][0]), "bridge_cover": br["bridge_cover"][0],
    }
    for name, s in stl.items():
        s.exportStl(os.path.join(out, "stl", name + ".stl"), 0.02, 0.1)

    qty = dict(pod_body=2, objective_cap=4, core=2, camera_mount=2, bridge=1, bridge_cover=1)
    shp = dict(pod_body=body, objective_cap=build_cap(), core=core["core"][0], camera_mount=core["cam_mount"][0],
               bridge=br["bridge"][0], bridge_cover=br["bridge_cover"][0])
    rep["volume_cm3"] = {k: round(vol(v) / 1000, 2) for k, v in shp.items()}
    solid = sum(vol(shp[k]) * q for k, q in qty.items()) / 1000
    hardware = dict(oculars=2 * P["oc_mass"], cameras=2 * 6, m12_lenses=2 * 6, oled_and_driver=2 * 8, windows=4 * 2.2,
                    screws_nuts_inserts_orings=22, wiring_connectors_gx12=34, metal_mount_shoe=15)
    rep["mass_g"] = dict(printed_if_solid=round(solid * 1.24), printed_typical_infill=round(solid * 1.24 * 0.72),
                         hardware_estimate=hardware, total_estimate=round(solid * 1.24 * 0.72 + sum(hardware.values())))
    vis = [s for n, s, m in parts if m != "hidden" and "PLACEHOLDER" not in n]
    bb = cq.Compound.makeCompound(vis).BoundingBox()
    rep["overall_mm"] = dict(width_x=round(bb.xlen, 1), depth_y=round(bb.ylen, 1), height_z_without_shoe=round(bb.zlen, 1),
                             length_ocular_to_cap=round(S.cap_front - S.ep0, 1), tube_dia=2 * P["r_body"])
    rep["optics"] = optics_report()
    rep["stations_mm"] = {k: round(v, 2) for k, v in vars(S).items() if isinstance(v, float)}
    rep["params"] = P
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(rep, f, indent=1)



def main(out, checks=True):
    pod, br, parts = build_all()
    rep = run_checks(pod, br) if checks else {}
    export(out, pod, br, parts, rep)
    return rep, parts, pod, br


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    rep = main(out)[0]
    print(json.dumps({k: v for k, v in rep.items() if k not in ("params", "stations_mm")}, indent=1))
