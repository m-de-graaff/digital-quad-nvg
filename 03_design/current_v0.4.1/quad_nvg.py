#!/usr/bin/env python3
"""
Digital quad-tube NVG housing (GPNVG-style) - parametric CadQuery model, v0.3 (sealed design)

Assembly axes: X = wearer's right, Y = forward, Z = up. Origin = midpoint between the pupils.
Pods are modelled "pod-local" (pupil at the origin); each optical channel is built along +Y
("s" = distance from the pupil along its axis); the outer channel is rotated outwards by TOE.

Architecture
  pod body        one printed piece per pod (two tubes, web, bridge saddle, rear flange)
  objective cap   plugs into each tube mouth: radial O-ring, window on a face-seal O-ring + circlip
  eyepiece module both eyepiece lenses of a pod; bolts to the flat rear flange over a cord O-ring
  core            electronics carrier per channel (OLED, driver board, camera); slides in from the
                  front on a key rib; a single sealed screw from below locks it = focus adjustment
  bridge          IPD slots, sealed junction pocket with the power socket

Run:  python3 quad_nvg.py [output_dir]
"""
import json
import os
import sys
from math import acos, atan, cos, degrees, pi, radians, sin, sqrt, tan

import cadquery as cq
from cadquery import Vector as V

VERSION = "0.4.1"

# [V] = from a published drawing / listing, [A] = assumption (measure the part you receive)
P = dict(
    ipd=64.0, ipd_min=56.0, ipd_max=74.0,
    toe_deg=24.0,            # angle between inner and outer channel. The real goggle uses 27-30 deg with 40 deg tubes; a 0.5" panel
                             # gives 31.7 deg per channel, and 24 deg keeps enough overlap to hide the seam (see final_optics.py)
    conv_back=5.0,           # the channel axes cross this far behind the pupil (towards the eye's centre of rotation), see gaze.py
    eye_relief=22.0,         # [V] listed exit pupil distance of the 0.39" OLED optic kit
    # eyepiece: three cemented achromats 20 mm dia x 50 mm FL per channel, crown side towards the eye.
    # [V] catalogue prescription (Edmund Optics 49-945 family): R 36.92 / -25.65 / -77.89, CT 4.8 + 2.0, edge 4.78. Ray-traced in final_optics.py
    ep_dia=20.0, ep_n=3, ep_fd=50.0, ep_ct=6.8, ep_gap=0.5, ep_R1=36.92, ep_R3=77.89, ep_ring_ri=8.9,
    ep_efl=18.96, ep_bfl=10.7, ep_half_h=15.85, ep_half_v=11.74, ep_clear=18.5,
    oled_w=17.8, oled_h=15.2, oled_t=3.0,                         # [V] 0.5" OLED outline 17.8 x 15.2 from seller listings; thickness [A]
    oled_aw=10.14, oled_ah=7.64,                                  # [V] 0.5" 1024 x 768 active area
    drv_w=28.0, drv_pcb=1.6, drv_comp=4.0,                        # [V] 28 x 28 board / [A] thickness
    cam_w=19.0, cam_len=18.0,                                     # [V] RunCam Night Eagle 3 body
    lens_len=24.0, lens_dia=17.0,                                 # envelope for an 8 mm M12 lens
    win_dia=30.0, win_t=2.5,
    wall=2.2, r_cup=16.0, r_body=21.0, r_open=14.8,
    fit=0.2,
    m3_clear=3.4, m3_insert=4.0, m3_insert_depth=5.7, m25_pilot=2.1, m25_clear=2.8,
    saddle_top=27.0, saddle_x=8.0, beam_thk=6.5, pwr_conn_dia=12.2, aim_range_deg=2.5,
)
TOE, HALF = P["toe_deg"], P["toe_deg"] / 2.0
RI = P["r_body"] - P["wall"]                       # tube bore radius (18.8)
BX, BY = sin(radians(HALF)), cos(radians(HALF))    # seam bisector direction
PX, PY = BY, -BX                                   # lateral direction in the rear plane


def sag(R, r):
    return R - sqrt(R * R - r * r)


class S:
    ep0 = P["eye_relief"] + P["conv_back"]                          # stations are measured from the point where the axes cross
    rear = ep0 - 2.0
    pitch = P["ep_ct"] + P["ep_gap"]
    lens_s = [ep0, ep0 + pitch, ep0 + 2 * pitch]                    # front vertex of each achromat
    ep_last = lens_s[-1] + P["ep_ct"]                               # last glass vertex
    lip = ep0 + sag(P["ep_R1"], P["ep_clear"] / 2) - 0.03           # seat of the first lens
    ring_a = P["ep_ct"] - sag(P["ep_R3"], P["ep_ring_ri"]) + 0.01   # where a spacer ring starts behind a lens vertex
    ring_b = sag(P["ep_R1"], P["ep_ring_ri"]) - 0.02                # where it ends in front of the next lens
    ep_end = ep_last - P["ep_ct"] + ring_a + 1.6                    # end of the lens retainer
    oled = ep_last + P["ep_bfl"]                                    # OLED active face (nominal focus)
    plane = ep0 + 26.0                                                  # rear flange plane (distance along the bisector)
    bulk = 5.0                                                      # rear wall thickness of the pod body
    c = plane * tan(radians(HALF))
    foc_neg, foc_pos = 2.0, 3.5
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
    rib0, rib1 = 66.0, spig0 - 0.5
    saddle_s = (56.0, 94.0)
    saddle_screw_s = (64.0, 86.0)
    wire_s = 75.0
    cap_screw = front - 2.7


AIM_PTS = [(0.0, 14.2), (-13.8, -5.0), (13.8, -5.0)]               # aiming screws (x, z) around the camera
RG, RF, EAR_R = 17.8, 21.3, 23.2                   # rear seal groove / flange / screw circle radii
EAR_PTS = [(sx * (S.c + EAR_R * cos(radians(50))), sy * EAR_R * sin(radians(50))) for sx in (-1, 1) for sy in (-1, 1)]

SEALS = dict(   # O-ring glands: cross-section, gland depth -> squeeze
    objective_cap=dict(oring="34 x 2.0", cs=2.0, gland=RI - 17.2, kind="radial"),
    window=dict(oring="26 x 1.5", cs=1.5, gland=1.1, kind="face"),
    eyepiece_module=dict(oring="2.0 mm cord, ~157 mm", cs=2.0, gland=1.5, kind="face"),
    focus_lock_screw=dict(oring="3 x 1.5", cs=1.5, gland=1.1, kind="under screw head"),
    bridge_cover=dict(oring="1.5 mm cord, ~106 mm", cs=1.5, gland=1.1, kind="face"),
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


def rear_plane(d):
    return cq.Plane(origin=(d * BX, d * BY, 0), xDir=(PX, PY, 0), normal=(BX, BY, 0))


def rear_pt(d, u, v):
    return V(d * BX + u * PX, d * BY + u * PY, -v)


def rear_half(d, behind):
    return cq.Workplane(rear_plane(d)).rect(600, 600).extrude(-300 if behind else 300).val()


def stadium(d, radius, h):
    return cq.Workplane(rear_plane(d)).slot2D(2 * S.c + 2 * radius, 2 * radius).extrude(h).val()


def stadium_ring(d, r_mid, width, h):
    return cq.Workplane(rear_plane(d)).slot2D(2 * S.c + 2 * (r_mid + width / 2), 2 * (r_mid + width / 2)) \
        .slot2D(2 * S.c + 2 * (r_mid - width / 2), 2 * (r_mid - width / 2)).extrude(h).val()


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


def body_cavity():
    """rear wall with an opening per channel (the OLED mast reaches through it), full bore in front"""
    opening = both(ycyl(P["r_open"], 20, S.front + 1))
    bore = both(ycyl(RI, 20, S.front + 1)).intersect(rear_half(S.plane + S.bulk, False))
    return fuse(opening, bore)


def cap_screw_dirs():
    return [V(sin(radians(a)), 0, -cos(radians(a))) for a in (-40, 40)]


def build_body():
    th = radians(TOE)
    rb, zt, sx = P["r_body"], P["saddle_top"], P["saddle_x"]
    tube = rev(tube_profile())
    web = prism([(0, 50), (50 * sin(th), 50 * cos(th)), ((S.front - 2) * sin(th), (S.front - 2) * cos(th)), (0, S.front - 2)], -9, 9)
    sl = S.saddle_s[1] - S.saddle_s[0]
    saddle = cq.Workplane("XY").box(20, sl, 17).edges(">Z").chamfer(2.0).edges("|Z").chamfer(2.0).val().translate(V(sx, sum(S.saddle_s) / 2, zt - 8.5))
    ramp = cq.Workplane("YZ").polyline([(S.saddle_s[0] - 13, 17.5), (S.saddle_s[0] + 0.5, zt - 2.0), (S.saddle_s[0] + 0.5, 10), (S.saddle_s[0] - 13, 10)]).close() \
        .extrude(16).val().translate(V(sx - 8, 0, 0))
    flange = stadium(S.plane, RF, 5.5)
    ears = cq.Workplane(rear_plane(S.plane)).pushPoints(EAR_PTS).circle(4.2).extrude(8.0).val()
    lock_boss = zcyl(5.2, -(rb + 2.5), -(rb - 1.0), 0, S.lock)
    env = fuse(tube, place(tube, "out"), web, saddle, ramp, flange, ears, both(lock_boss)).cut(rear_half(S.plane, True))
    body = env.cut(body_cavity())
    rib = box(-1.5, 1.5, S.rib0, S.rib1, -(RI + 0.5), -(RI - 1.6))            # key rib on the tube floor
    body = fuse(body, both(rib))

    tools = [stadium_ring(S.plane - 0.01, RG, 2.6, 1.51)]                      # rear seal groove
    for u, v in EAR_PTS:
        p = rear_pt(S.plane - 0.01, u, v)
        tools.append(cq.Solid.makeCylinder(P["m3_insert"] / 2, P["m3_insert_depth"], p, V(BX, BY, 0)))
    ch_tools = []
    for d in cap_screw_dirs():                                                 # objective-cap screws (wet side of the O-ring)
        ch_tools += [cq.Solid.makeCylinder(P["m25_clear"] / 2, 9, V(d.x * 17, S.cap_screw, d.z * 17), d),
                     cq.Solid.makeCylinder(2.5, 6, V(d.x * (rb + 0.8 - 1.6), S.cap_screw, d.z * (rb + 0.8 - 1.6)), d)]
    ch_tools += [zcyl(P["m3_clear"] / 2, -30, -15, 0, S.lock), zcyl(3.3, -30, -(rb + 2.5) + 2.4, 0, S.lock)]   # focus lock
    for t in ch_tools:
        tools += [t, place(t, "out")]
    for s in S.saddle_screw_s:
        tools.append(zcyl(P["m3_insert"] / 2, zt - P["m3_insert_depth"], zt + 0.1, sx, s))
    tools.append(zcyl(3.0, 10, zt + 0.1, sx, S.wire_s))                        # cable exit (potted)
    return cut(body, *tools)


# ----------------------------------------------------------------------------
# eyepiece module, objective cap
# ----------------------------------------------------------------------------
def build_eyepiece_module():
    rc = P["r_cup"]
    face = S.plane - 0.1
    cup = rev([(0, S.rear), (rc - 1.2, S.rear), (rc, S.rear + 1.2), (rc, 30.0), (20.3, 42.0), (20.3, 70), (0, 70)])
    flange = stadium(face, RF, -4.0)
    ears = cq.Workplane(rear_plane(face)).pushPoints(EAR_PTS).circle(4.2).extrude(-4.0).val()
    outer = fuse(both(cup).cut(rear_half(face, False)), flange, ears)
    ca, rl = P["ep_clear"] / 2, P["ep_dia"] / 2 + P["fit"]
    bore = rev([(0, S.rear - 1), (ca + 1.2, S.rear - 1), (ca, S.rear + 1.0), (ca, S.lip), (rl, S.lip), (rl, S.ep_end + 0.1),
                (P["r_open"], S.ep_end + 0.1), (P["r_open"], 75), (0, 75)])
    tools = [both(bore)]
    b = V(BX, BY, 0)
    for u, v in EAR_PTS:
        p = rear_pt(face - 4.0, u, v)
        tools += [cq.Solid.makeCylinder(P["m3_clear"] / 2, 6, p - b, b), cq.Solid.makeCone(3.2, 1.6, 1.6, p - b * 0.01, b)]
    return cut(outer, *tools)


def achromat_solid(s0):
    r = P["ep_dia"] / 2
    lens = ycyl(r, s0, s0 + P["ep_ct"])
    ball = lambda R, y: cq.Solid.makeSphere(R, V(0, y, 0), V(0, 0, 1), -90, 90, 360)       # full sphere (the default is a hemisphere)
    lens = lens.intersect(ball(P["ep_R1"], s0 + P["ep_R1"]))
    return lens.intersect(ball(P["ep_R3"], s0 + P["ep_ct"] - P["ep_R3"]))


def lens_rings():
    """spacer rings between the achromats and the retainer behind the last one (channel-local, uncut)"""
    ro, ri = P["ep_dia"] / 2 + 0.1, P["ep_ring_ri"]
    ring = lambda a, b: ycyl(ro, a, b).cut(ycyl(ri, a - 1, b + 1))
    out = [ring(S.lens_s[i] + S.ring_a, S.lens_s[i + 1] + S.ring_b) for i in range(P["ep_n"] - 1)]
    out.append(ring(S.ep_last - P["ep_ct"] + S.ring_a, S.ep_end))
    return out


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


def seam_halfspace(ch, gap=0.15):
    b = box(-200, -gap, -50, 300, -100, 100) if ch == "in" else box(gap, 200, -50, 300, -100, 100)
    return b.rotate(V(0, 0, 0), V(0, 0, 1), -HALF)


def core_assembly():
    """everything that rides on one core"""
    hw, so, c0, cf = P["cam_w"] / 2, S.oled, S.cam0, S.camf
    pcb = P["drv_pcb"] / 2
    d0 = S.drv0
    out = {}
    out["core"] = (build_core(), "core")
    out["cam_mount"] = (build_cam_mount(), "core")
    # --- camera (RunCam Night Eagle 3 micro) and 8 mm M12 lens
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
    """parts per channel that do not move with the core"""
    out = {}
    rb = P["r_body"]
    hs = seam_halfspace(ch)
    out["eyepiece"] = (compound(*[place(achromat_solid(s0), ch).intersect(hs) for s0 in S.lens_s]), "glass")
    out["lens_rings"] = (compound(*[place(r, ch).intersect(hs) for r in lens_rings()]), "black")
    cap = build_cap()
    out["cap"] = (place(cap, ch), "black")
    out["window"] = (place(ycyl(P["win_dia"] / 2, S.win0 + 0.05, S.win0 + 0.05 + P["win_t"]), ch), "window")
    out["o_cap"] = (place(torus(RI - 0.8, S.spig0 + 2.8, 0.8), ch), "oring")
    out["o_window"] = (place(torus(13.8, S.win0 - 0.52, 0.57), ch), "oring")
    clip = cut(rev([(15.05, S.win1 + 0.1), (15.75, S.win1 + 0.1), (15.75, S.win1 + 1.3), (13.9, S.win1 + 1.3), (13.9, S.win1 + 0.1)]), box(-1.5, 1.5, 0, 300, 10, 30))
    out["circlip"] = (place(clip, ch), "steel")
    lock = fuse(orient(screw(3.0, 8), (0, S.lock, -(rb + 2.5) + 2.4 - 1.1), (0, 0, 1)))
    out["lock_screw"] = (place(lock, ch), "steel")
    out["o_lock"] = (place(cq.Workplane("XY").circle(3.2).circle(1.6).extrude(1.1).val().translate(V(0, S.lock, -(rb + 2.5) + 2.4 - 1.1)), ch), "oring")
    for i, d in enumerate(cap_screw_dirs()):
        r0 = rb + 0.8 - 1.6
        out[f"cap_screw{i}"] = (place(orient(screw(2.5, 6), (d.x * r0, S.cap_screw, d.z * r0), (-d.x, 0, -d.z)), ch), "steel")
    return out


def pod_fixed():
    """parts per pod: seal, screws, potting, harness (pod-local)"""
    out = {}
    out["o_rear"] = (stadium_ring(S.plane - 0.1, RG, 2.2, 1.6), "oring")
    b = V(BX, BY, 0)
    scr = [orient(screw(3.0, 9, "csk"), rear_pt(S.plane - 4.1, u, v).toTuple(), b.toTuple()) for u, v in EAR_PTS]
    out["rear_screws"] = (compound(*scr), "steel")
    sx, zt = P["saddle_x"], P["saddle_top"]
    out["potting"] = (zcyl(3.0, 18.6, zt, sx, S.wire_s), "epoxy")
    # harness: from the potted exit to the two inline sockets (red +5 V, black ground)
    hole = (sx, S.wire_s)
    hx, hy, zp = hole[0], hole[1], zt - 3.0
    k0 = S.drv0 + 7.0                                               # rear end of the inline sockets
    out["h_in_5v"] = (wire([(hx + 0.85, hy, zp), (hx + 0.85, hy, 20.5), (hx + 0.75, hy - 0.1, 17.4), (6.6, 72.4, 15.4), (1.0, 69.0, 16.6),
                            (-4.5, 65.0, 15.4), (-8.3, k0 - 4.8, 12.4), (-8.4, k0 - 2.8, 10.8), (-8.0, k0, 10.4)]), "red")
    out["h_in_gnd"] = (wire([(hx - 0.85, hy, zp), (hx - 0.85, hy, 20.5), (hx - 0.95, hy - 0.1, 17.4), (5.0, 72.9, 15.0), (-0.2, 69.9, 16.3),
                             (-5.6, 65.8, 14.6), (-9.5, k0 - 4.2, 11.4), (-9.6, k0 - 2.4, 9.8), (-9.4, k0, 9.2)]), "blackwire")
    o = lambda s, lat, z: (*axis_pt("out", s, lat), z)
    out["h_out_5v"] = (wire([(hx, hy + 0.85, zp), (hx, hy + 0.85, 20.5), (hx + 0.1, hy + 0.7, 17.2), (9.6, 72.0, 13.6), (12.6, 66.5, 9.6),
                             (15.2, 62.6, 7.5), o(k0 - 5.0, -12.5, 9.0), o(k0 - 4.5, -9.6, 10.4), o(k0 - 2.6, -8.1, 10.5), o(k0, -8.0, 10.4)]), "red")
    out["h_out_gnd"] = (wire([(hx, hy - 0.85, zp), (hx, hy - 0.85, 20.5), (hx + 0.1, hy - 0.95, 17.2), (9.2, 70.6, 13.0), (11.8, 65.4, 8.8),
                              (14.2, 61.2, 6.6), o(k0 - 6.2, -13.2, 8.0), o(k0 - 5.8, -10.6, 9.2), o(k0 - 3.4, -9.5, 9.3), o(k0, -9.4, 9.2)]), "blackwire")
    out["sock_in"] = (box(-11.2, -6.2, k0, k0 + 6.0, 8.0, 11.5), "beige")
    out["sock_out"] = (place(box(-11.2, -6.2, k0, k0 + 6.0, 8.0, 11.5), "out"), "beige")
    return out


# ----------------------------------------------------------------------------
# bridge
# ----------------------------------------------------------------------------
def build_bridge(ipd):
    zt, bt, sx = P["saddle_top"], P["beam_thk"], P["saddle_x"]
    y0, y1 = S.saddle_s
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
        for y in S.saddle_screw_s:
            x0, x1 = sorted((sgn * a, sgn * b))
            for r, z0 in ((P["m3_clear"] / 2, zt - 1), (3.3, zt + bt - 3.0)):
                tools += [box(x0, x1, y - r, y + r, z0, zt + bt + 1), zcyl(r, z0, zt + bt + 1, x0, y), zcyl(r, z0, zt + bt + 1, x1, y)]
        x0, x1 = sorted((sgn * 11.0, sgn * 21.0))
        tools.append(xcyl(1.8, x0, x1, S.wire_s + 0.4, zt + 4.0))                       # wire tunnel through the pocket wall (potted)
        x0, x1 = sorted((sgn * 19.5, sgn * (b + 2.5)))
        tools.append(box(x0, x1, S.wire_s - 2, S.wire_s + 2.6, zt - 0.1, zt + 5.8))     # wire groove under the wing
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
        for y in S.saddle_screw_s:
            scr.append(orient(screw(3.0, 8), (sgn * (ipd / 2 + sx), y, zt + bt - 3.0), (0, 0, -1)))
    scr += [orient(screw(2.5, 8), (x, y, zt - 2.1), (0, 0, 1)) for x, y in cover_pts]
    scr += [orient(screw(3.0, 6), (x, 63.5, ztop + 2.5), (0, 0, -1)) for x in (-8.5, 8.5)]
    ex["bridge_screws"] = (compound(*scr), "steel")
    # junction: buffer capacitor, wires to both pods (red +5 V, black ground), potted tunnels
    ex["capacitor"] = (xcyl(3.15, -5.5, 5.5, 72.0, zt + 9.0), "capblue")
    pot, wr, wb = [], [], []
    for sgn in (-1, 1):
        xs = sgn * (ipd / 2 + sx)
        pot.append(xcyl(1.8, *sorted((sgn * 11.5, sgn * 19.0)), S.wire_s + 0.4, zt + 4.0))
        for col, dy, lst, xo in (("red", 0.7, wr, 0.7), ("blackwire", -0.7, wb, -0.7)):
            px = xs + (xo * 0.85 if sgn > 0 else -xo * 0.85)
            py = S.wire_s if col else 0
            pts = [(sgn * 2.5, 80.5 + dy, zt + 9.5), (sgn * 6.5, 77.5 + dy, zt + 6.0), (sgn * 11.0, S.wire_s + 0.4 + dy * 0.6, zt + 4.0),
                   (sgn * 20.0, S.wire_s + 0.4 + dy * 0.6, zt + 4.0), (sgn * 25.0, S.wire_s + 0.3 + dy, zt + 2.6),
                   (xs - sgn * 5.0, S.wire_s + dy, zt + 2.2), (px - sgn * 1.2, S.wire_s, zt + 1.9), (px, S.wire_s, zt - 0.3), (px, S.wire_s, zt - 2.5)]
            lst.append(wire(pts))
    ex["junction_potting"] = (compound(*pot), "epoxy")
    ex["w_bridge_5v"] = (compound(*wr), "red")
    ex["w_bridge_gnd"] = (compound(*wb), "blackwire")
    return ex


# ----------------------------------------------------------------------------
# assembly
# ----------------------------------------------------------------------------
def to_asm(shape, sign, ipd):
    if sign < 0:
        shape = shape.mirror("YZ")
    return shape.translate(V(sign * ipd / 2, 0, 0))


def build_all(ipd=None, focus=0.0):
    ipd = ipd or P["ipd"]
    body, module = build_body(), build_eyepiece_module()
    core = {k: (s.translate(V(0, focus, 0)), m) for k, (s, m) in core_assembly().items()}
    fixed = {ch: channel_fixed(ch) for ch in ("in", "out")}
    podf = pod_fixed()
    pod = dict(body=body, module=module, core=core, fixed=fixed, podf=podf)
    parts = []                                           # (name, shape, material)
    for sign, tag in ((1, "R"), (-1, "L")):
        A = lambda s: to_asm(s, sign, ipd)
        parts += [(f"pod_body_{tag}", A(body), "tan"), (f"eyepiece_module_{tag}", A(module), "black")]
        for k, (s, m) in podf.items():
            parts.append((f"{k}_{tag}", A(s), m))
        for ch in ("in", "out"):
            for k, (s, m) in fixed[ch].items():
                parts.append((f"{k}_{tag}_{ch}", A(s), m))
            for k, (s, m) in core.items():
                parts.append((f"{k}_{tag}_{ch}", A(place(s, ch)), m))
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


FASTENERS = ("keeper", "aim_screw", "cam_screw", "lock_screw", "cap_screw", "rear_screws", "nut")
SOFT = ("o_", "potting", "fpc")


def rigid_core(core, focus=0.0):
    """rigid parts riding on the core, as one list (wires and flex excluded)"""
    keep = ("core", "cam_mount", "camera", "cam_pcb", "cam_plug", "lens", "drv_pcb", "drv_zif", "drv_chips", "oled", "plug", "lens_env")
    return {k: core[k][0].translate(V(0, focus, 0)) for k in keep}


def leak_test(pod, drop=None):
    """Fuse everything that forms the hull of one pod (with seals) and test whether the inside is
    connected to the outside. Returns True if sealed. `drop` removes one seal (negative control)."""
    rb = P["r_body"]
    rl = P["ep_dia"] / 2 + P["fit"]
    hull = [pod["body"], pod["module"], both(ycyl(rl + 0.01, S.lip - 0.01, S.lip + 4.0))]          # lenses bonded into their seats
    seals = dict(rear=stadium_ring(S.plane - 0.15, RG, 2.7, 1.7), potting=zcyl(3.05, 12.0, P["saddle_top"], P["saddle_x"], S.wire_s))
    for ch in ("in", "out"):
        hull += [pod["fixed"][ch]["cap"][0], place(ycyl(P["win_dia"] / 2, S.win0 + 0.05, S.win0 + 2.5), ch)]
        seals[f"cap_{ch}"] = place(rev([(17.1, S.spig0 + 1.4), (RI + 0.1, S.spig0 + 1.4), (RI + 0.1, S.spig0 + 4.2), (17.1, S.spig0 + 4.2)]), ch)
        seals[f"window_{ch}"] = place(rev([(12.9, S.win0 - 1.2), (14.7, S.win0 - 1.2), (14.7, S.win0 + 0.1), (12.9, S.win0 + 0.1)]), ch)
        z0 = -(rb + 2.5) + 2.4
        seals[f"lock_{ch}"] = place(fuse(zcyl(1.45, z0 - 3, -14, 0, S.lock), zcyl(3.35, z0 - 1.2, z0 + 0.05, 0, S.lock)), ch)
    for k, s in seals.items():
        if drop is None or not k.startswith(drop):
            hull.append(s)
    solid = fuse(*hull)
    bb = solid.BoundingBox()
    outer = box(bb.xmin - 10, bb.xmax + 10, bb.ymin - 10, bb.ymax + 10, bb.zmin - 10, bb.zmax + 10)
    voids = outer.cut(solid).Solids()
    p_out = V(bb.xmin - 5, bb.ymin - 5, bb.zmin - 5)
    inside_pts = [V(*axis_pt("in", 70.0), 12.0), V(*axis_pt("out", 70.0), 12.0)]
    for v in voids:
        if v.isInside(p_out):
            return not any(v.isInside(p) for p in inside_pts), len(voids)
    return False, len(voids)


def run_checks(pod, br):
    body, module, core, fixed, podf = pod["body"], pod["module"], pod["core"], pod["fixed"], pod["podf"]
    rep = dict(valid={}, clash_mm3={}, clearance_mm={}, insertion={}, seals={}, leak_test={})
    printed = dict(pod_body=body, eyepiece_module=module, objective_cap=build_cap(), core=core["core"][0], camera_mount=core["cam_mount"][0],
                   bridge=br["bridge"][0], bridge_cover=br["bridge_cover"][0])
    for n, s in printed.items():
        rep["valid"][n] = bool(s.isValid())

    housing = {ch: [("body", body), ("eyepiece_module", module), ("cap", fixed[ch]["cap"][0]), ("window", fixed[ch]["window"][0]),
                    ("eyepiece_lens", fixed[ch]["eyepiece"][0]), ("lens_rings", fixed[ch]["lens_rings"][0])] for ch in ("in", "out")}
    worst = 0.0
    # 1) rigid parts on the core vs housing and vs the neighbouring core, over the focus range
    for foc in (-S.foc_neg, 0.0, S.foc_pos):
        rc = {ch: {k: place(s, ch) for k, s in rigid_core(core, foc).items()} for ch in ("in", "out")}
        for ch in ("in", "out"):
            for k, s in rc[ch].items():
                for hn, h in housing[ch]:
                    v = clash(s, h); worst = max(worst, v)
                    if v: rep["clash_mm3"][f"{ch}.{k}~{hn} @focus{foc:+.1f}"] = v
        for k, s in rc["in"].items():
            for k2, s2 in rc["out"].items():
                v = clash(s, s2); worst = max(worst, v)
                if v: rep["clash_mm3"][f"in.{k}~out.{k2} @focus{foc:+.1f}"] = v
    # 2) wires and flex (nominal focus) vs housing and vs rigid parts
    rc = {ch: {k: place(s, ch) for k, s in rigid_core(core).items()} for ch in ("in", "out")}
    wires = {}
    for ch in ("in", "out"):
        for k, (s, m) in core.items():
            if k.startswith("w_") or k == "fpc":
                wires[f"{ch}.{k}"] = (place(s, ch), ch)
    for k, (s, m) in podf.items():
        if k.startswith("h_"):
            wires[k] = (s, None)
    own_ok = {"w_video": ("cam_plug", "drv_pcb"), "w_cam_gnd": ("cam_plug", "drv_pcb"), "w_cam_5v": ("cam_plug", "drv_pcb"),
              "w_pig_5v": ("drv_pcb", "plug"), "w_pig_gnd": ("drv_pcb", "plug"), "fpc": ("oled", "drv_zif", "core")}
    for wn, (w, ch) in wires.items():
        v = clash(w, body); worst = max(worst, v)
        if v: rep["clash_mm3"][f"{wn}~body"] = v
        for c2 in ("in", "out"):
            for k, s in rc[c2].items():
                if k == "lens_env":
                    continue
                if ch == c2 and k in own_ok.get(wn.split(".")[-1], ()):
                    continue
                v = clash(w, s); worst = max(worst, v)
                if v: rep["clash_mm3"][f"{wn}~{c2}.{k}"] = v
    for ch in ("in", "out"):
        fast = [(k, place(core[k][0], ch)) for k in core if k.startswith(("aim_screw", "cam_screw", "keeper", "nut"))] + \
               [(k, fixed[ch][k][0]) for k in fixed[ch] if k.startswith(("lock_screw", "cap_screw", "circlip"))]
        for k, f in fast:
            v = clash(f, body); worst = max(worst, v)
            if v: rep["clash_mm3"][f"{ch}.{k}~body"] = v
    v = clash(podf["rear_screws"][0], module); worst = max(worst, v)
    if v > 0.5: rep["clash_mm3"]["rear_screws~module"] = v
    for ch in ("in", "out"):
        for a, b in (("eyepiece", "lens_rings"),):
            v = clash(fixed[ch][a][0], fixed[ch][b][0]); worst = max(worst, v)
            if v: rep["clash_mm3"][f"{ch}.{a}~{b}"] = v
        for a in ("eyepiece", "lens_rings"):
            for hn, h in (("module", module), ("body", body)):
                v = clash(fixed[ch][a][0], h); worst = max(worst, v)
                if v: rep["clash_mm3"][f"{ch}.{a}~{hn}"] = v
    for a in ("eyepiece", "lens_rings"):
        for b in ("eyepiece", "lens_rings"):
            v = clash(fixed["in"][a][0], fixed["out"][b][0]); worst = max(worst, v)
            if v: rep["clash_mm3"][f"in.{a}~out.{b}"] = v
    for a, (sa, ma) in fixed["in"].items():
        for b2, (sb, mb) in fixed["out"].items():
            if a.startswith("o_") or b2.startswith("o_") or (a, b2) in (("eyepiece", "eyepiece"), ("lens_rings", "lens_rings"), ("eyepiece", "lens_rings"), ("lens_rings", "eyepiece")):
                continue
            v = clash(sa, sb); worst = max(worst, v)
            if v: rep["clash_mm3"][f"in.{a}~out.{b2}"] = v
    v = clash(body, module); worst = max(worst, v)
    if v: rep["clash_mm3"]["body~module"] = v
    # fasteners of the camera unit: clearance holes everywhere except the threads in the frame, so any other overlap is a real clash
    cf = {k: core[k][0] for k in core if k.startswith(("aim_screw", "cam_screw"))}
    for k, f in cf.items():
        for other in ("cam_mount", "camera", "cam_pcb", "drv_pcb") + (("core",) if k.startswith("cam_screw") else ()):
            v = clash(f, core[other][0]); worst = max(worst, v)
            if v: rep["clash_mm3"][f"{k}~{other}"] = v
        for k2, f2 in cf.items():
            if k2 > k:
                v = clash(f, f2); worst = max(worst, v)
                if v: rep["clash_mm3"][f"{k}~{k2}"] = v
    for ch in ("in", "out"):                                   # the camera with its collar is a rigid unit; it must not hit the core
        for a in ("camera", "cam_mount"):
            v = clash(core[a][0], core["core"][0]); worst = max(worst, v)
            if v: rep["clash_mm3"][f"{a}~core"] = v
    rep["clash_mm3"]["worst"] = worst

    # 3) clearances (mm)
    cl = rep["clearance_mm"]
    rcn = {k: s for k, s in rigid_core(core, -S.foc_neg).items()}
    rcp = {k: s for k, s in rigid_core(core, S.foc_pos).items()}
    cap, win = build_cap(), ycyl(P["win_dia"] / 2, S.win0 + 0.05, S.win0 + 2.55)
    cl["lens envelope to window, core fully forward"] = gap(rcp["lens_env"], win)
    cl["camera mount to objective-cap spigot, core fully forward"] = gap(rcp["cam_mount"], cap)
    cl["camera mount and aiming screws to tube bore"] = min([gap(core["cam_mount"][0], body)] + [gap(core[f"aim_screw{i}"][0], body) for i in range(3)])
    cl["camera body to the frame it tilts in"] = gap(core["camera"][0], core["core"][0])
    cl["camera collar to core (room to tilt)"] = gap(core["cam_mount"][0], core["core"][0])
    cl["eyepiece glass to module (lens 1 seat excluded)"] = gap(fixed["in"]["eyepiece"][0].intersect(box(-50, 50, S.lens_s[1], 100, -50, 50)), module)
    # aiming range: camera + collar + lens tilted about the centre of the pad plane
    piv = V(0, (S.bh1 + S.mount0) / 2, 0)
    unit = fuse(core["camera"][0], core["cam_mount"][0], core["lens"][0], core["cam_pcb"][0], core["cam_plug"][0])
    capn = build_cap()
    worst_aim = 99.0
    for axis in (V(0, 0, 1), V(1, 0, 0)):
        for ang in (-P["aim_range_deg"], P["aim_range_deg"]):
            u = unit.rotate(piv, piv + axis, ang)
            worst_aim = min(worst_aim, gap(u, core["core"][0]), gap(u, body), gap(u, capn), gap(u, core["drv_pcb"][0]))
    cl[f"camera unit tilted +/-{P['aim_range_deg']} deg (yaw and pitch) to everything around it"] = round(worst_aim, 2)
    cl["board keeper screw to tube bore"] = gap(core["keeper"][0], body)
    cl["core to objective cap, core fully forward"] = gap(rcp["core"], cap)
    cl["OLED mast to eyepiece module, core fully back"] = gap(rcn["core"], module)
    cl["OLED mast to lens retainer, core fully back"] = gap(rcn["core"], fixed["in"]["lens_rings"][0])
    cl["OLED mast to body, core fully back"] = gap(rcn["oled"], body)
    cl["driver board to tube bore"] = gap(rigid_core(core)["drv_pcb"], body)
    cl["driver components keep-out (4 mm) to core"] = gap(core["drv_keepout"][0], core["core"][0].cut(box(-3, 3, S.drv0 - 6, S.drv1 + 6, -20, 20)))
    cl["camera plug to driver board"] = gap(core["cam_plug"][0], core["drv_pcb"][0])
    cl["inline connector to tube bore"] = gap(fuse(core["plug"][0], podf["sock_in"][0]), body)
    cl["inner core to outer core (rigid parts, core fully back)"] = min(
        gap(place(a, "in"), place(b, "out")) for a in (rcn["core"], rcn["oled"]) for b in (rcn["core"], rcn["oled"]))
    wmin = 99.0
    for wn, (w, ch) in wires.items():
        wmin = min(wmin, gap(w, body))
    cl["closest wire to the tube wall"] = round(wmin, 2)

    # 4) insertion: does a fully dressed core slide in from the front past everything?
    for ch, other in (("in", "out"), ("out", "in")):
        d = V(*axis_pt(ch, 1.0), 0)
        dressed = [place(s, ch) for k, s in rigid_core(core).items() if k != "lens_env"] + \
                  [place(core[k][0], ch) for k in core if k.startswith("w_") or k == "fpc"]
        seated = [s for k, s in rc[other].items() if k != "lens_env"]
        hit = 0.0
        for t in range(3, 100, 6):
            for s in dressed:
                st = s.translate(d * t)
                hit += max(0.0, clash(st, body))
                if t < 40:
                    hit += sum(max(0.0, clash(st, o)) for o in seated)
        rep["insertion"][f"{ch} core slides in from the front (other core already fitted)"] = "ok" if hit < 0.01 else f"BLOCKED ({hit:.1f} mm3)"
    hit = sum(max(0.0, clash(build_cap().translate(V(0, t, 0)), body)) for t in range(2, 14, 2))
    rep["insertion"]["objective cap plugs in"] = "ok" if hit < 0.01 else f"BLOCKED ({hit:.1f} mm3)"

    # 5) seals
    for k, v in SEALS.items():
        rep["seals"][k] = dict(oring=v["oring"], type=v["kind"], squeeze_pct=round(100 * (v["cs"] - v["gland"]) / v["cs"]))
    sealed, nv = leak_test(pod)
    rep["leak_test"]["all seals fitted"] = "sealed" if sealed else "LEAKS"
    for drop in ("cap", "window", "rear", "lock", "potting"):
        s2, _ = leak_test(pod, drop)
        rep["leak_test"][f"control: without {drop} seal"] = "leaks (expected)" if not s2 else "STILL SEALED - test not sensitive"

    # 6) IPD range
    full = fuse(body, module, fixed["in"]["cap"][0], fixed["out"]["cap"][0])
    for test_ipd in (P["ipd_min"], P["ipd"], P["ipd_max"]):
        r, l = to_asm(full, 1, test_ipd), to_asm(full, -1, test_ipd)
        rep["clash_mm3"][f"bridge~pods@ipd{test_ipd:.0f}"] = clash(br["bridge"][0], r) + clash(br["bridge"][0], l) + clash(br["bridge_cover"][0], r) + clash(br["bridge_cover"][0], l)
        rep["clearance_mm"][f"left pod to right pod @ IPD {test_ipd:.0f}"] = gap(r, l)
    return rep


def optics_report():
    hh, hv = P["ep_half_h"], P["ep_half_v"]            # true half field at the panel edges (ray-traced, includes distortion)
    return dict(channel_hfov_deg=round(2 * hh, 1), channel_vfov_deg=round(2 * hv, 1), total_hfov_deg=round(2 * (TOE + hh), 1),
                channel_overlap_deg=round(2 * hh - TOE, 1),
                eyepiece_flats_from_centre_mm=[round((s0 + sag(P["ep_R1"], P["ep_dia"] / 2)) * sin(radians(HALF)) - 0.15, 1) for s0 in S.lens_s],
                focus_travel_mm=[-S.foc_neg, S.foc_pos], dioptres_per_mm=round(1000 / P["ep_efl"] ** 2, 2),
                magnification_8mm_lens=round(8.0 / (P["ep_efl"] * 4.17 / P["oled_aw"]), 3))


COLORS = dict(tan=(0.74, 0.64, 0.47), tan2=(0.70, 0.60, 0.43), black=(0.08, 0.08, 0.09), glass=(0.65, 0.85, 0.95), oled=(0.15, 0.25, 0.7),
              pcb=(0.1, 0.45, 0.2), cam=(0.15, 0.15, 0.17), lensmetal=(0.1, 0.1, 0.11), white=(0.9, 0.9, 0.85), beige=(0.8, 0.75, 0.6),
              window=(0.45, 0.55, 0.8), metal=(0.3, 0.3, 0.32), shoe=(0.35, 0.35, 0.38), core=(0.2, 0.2, 0.22), chip=(0.07, 0.07, 0.08),
              gold=(0.85, 0.68, 0.2), steel=(0.6, 0.6, 0.62), oring=(0.03, 0.03, 0.03), epoxy=(0.3, 0.22, 0.1), fpc=(0.85, 0.5, 0.1),
              red=(0.8, 0.08, 0.08), blackwire=(0.05, 0.05, 0.05), yellow=(0.9, 0.8, 0.1), capblue=(0.1, 0.15, 0.45))


def export(out, pod, br, parts, rep):
    os.makedirs(os.path.join(out, "stl"), exist_ok=True)
    asm = cq.Assembly(name="digital_quad_nvg")
    for name, s, m in parts:
        if m == "hidden":
            continue
        asm.add(s, name=name, color=cq.Color(*COLORS[m]))
    asm.save(os.path.join(out, f"digital_quad_nvg_v{VERSION}.step"))

    body, module, core = pod["body"], pod["module"], pod["core"]
    b = V(BX, BY, 0)
    rear_down = lambda s: s.rotate(V(0, 0, 0), V(0, 0, 1), HALF).rotate(V(0, 0, 0), V(1, 0, 0), 90)     # flange plane onto the bed
    up = lambda s: s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    flip = lambda s: s.rotate(V(0, 0, 0), V(0, 1, 0), 180)
    stl = {
        "pod_body_R": rear_down(body), "pod_body_L": rear_down(body).mirror("YZ"),
        "eyepiece_module_R": rear_down(module).rotate(V(0, 0, 0), V(1, 0, 0), 180), "eyepiece_module_L": rear_down(module).rotate(V(0, 0, 0), V(1, 0, 0), 180).mirror("YZ"),
        "objective_cap_x4": up(build_cap()).rotate(V(0, 0, 0), V(1, 0, 0), 180),
        "core_x4": core["core"][0].translate(V(0, 0, 0)).rotate(V(0, 0, 0), V(0, 1, 0), 90),
        "camera_mount_x4": core["cam_mount"][0].rotate(V(0, 0, 0), V(1, 0, 0), 90),
        **{nm: up(sol) for nm, sol in zip(("lens_spacer_1_x4", "lens_spacer_2_x4", "lens_retainer_x4"),
                                          sorted(pod["fixed"]["in"]["lens_rings"][0].Solids(), key=lambda so: so.Center().y))},
        "bridge": flip(br["bridge"][0]), "bridge_cover": br["bridge_cover"][0],
    }
    for name, s in stl.items():
        s.exportStl(os.path.join(out, "stl", name + ".stl"), 0.02, 0.1)

    qty = dict(pod_body=2, eyepiece_module=2, objective_cap=4, core=4, camera_mount=4, bridge=1, bridge_cover=1)
    shp = dict(pod_body=body, eyepiece_module=module, objective_cap=build_cap(), core=core["core"][0], camera_mount=core["cam_mount"][0],
               bridge=br["bridge"][0], bridge_cover=br["bridge_cover"][0])
    rep["volume_cm3"] = {k: round(vol(v) / 1000, 2) for k, v in shp.items()}
    solid = sum(vol(shp[k]) * q for k, q in qty.items()) / 1000
    hardware = dict(cameras=4 * 9, m12_lenses=4 * 6, oled_and_driver=4 * 8, eyepiece_achromats=12 * 6.0, windows=4 * 2.2,
                    screws_nuts_inserts_orings=30, wiring_connectors_gx12=38, potting=6, metal_mount_shoe=15)
    rep["mass_g"] = dict(printed_if_solid=round(solid * 1.24), printed_typical_infill=round(solid * 1.24 * 0.72),
                         hardware_estimate=hardware, total_estimate=round(solid * 1.24 * 0.72 + sum(hardware.values())))
    vis = [s for n, s, m in parts if m != "hidden" and "PLACEHOLDER" not in n]
    bb = cq.Compound.makeCompound(vis).BoundingBox()
    rep["overall_mm"] = dict(width_x=round(bb.xlen, 1), depth_y=round(bb.ylen, 1), height_z_without_shoe=round(bb.zlen, 1),
                             pod_length=round(S.cap_front - S.rear, 1), tube_dia=2 * P["r_body"])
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
