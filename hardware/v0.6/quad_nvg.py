#!/usr/bin/env python3
"""
Digital quad-tube NVG housing (GPNVG look) - parametric CadQuery model, v0.6 (digital quad)

Assembly axes: X = wearer's right, Y = forward, Z = up. Origin = midpoint between the pupils.
Pods are modelled "pod-local"; each optical channel is built along +Y ("s" = distance along its axis
from the point where the two tube axes cross, 5 mm behind the pupil); the outer channel is rotated
outwards by TOE.

Architecture (four working channels)
  pod body        one printed piece per pod (two tubes, web, bridge saddle, rear flange)
  objective cap   plugs into each tube mouth: radial O-ring, window on a face-seal O-ring + circlip
  eyepiece module both eyepieces of a pod: three cut 24 x 41 mm achromats per channel; bolts to the rear flange
  core            carrier per channel: micro-OLED, its HDMI driver board, the camera board with an M12 lens;
                  slides in from the front on a key rib; one screw from below locks it = focus
  bridge          IPD slots and the electronics box: four Raspberry Pi Zero 2 W (one per channel), IR light

Video chain per channel: IMX462 camera -> CSI ribbon -> Pi Zero 2 W -> HDMI ribbon -> driver board -> micro-OLED.
The pictures are lined up in software (crop window per channel), so there are no aiming screws.

Derived from v0.4.1 (archive/v0.4.1/03_design/v0.4.1/quad_nvg.py), which is left untouched.

Run:  python3 quad_nvg.py [output_dir]            0.39" displays (default)
      NVG_DISPLAY=0.5 python3 quad_nvg.py out_0.5  0.5" displays (wider view, costs more)
"""
import json
import os
import sys
from math import acos, atan, cos, degrees, pi, radians, sin, sqrt, tan

import cadquery as cq
from cadquery import Vector as V

VERSION = "0.6"
DISPLAY = os.environ.get("NVG_DISPLAY", "0.39")
# per display: tube angle chosen for about 6-8 deg of overlap at the seam; panel sizes; true half field (eyepiece_v06.py)
_D = {
    "0.39": dict(toe_deg=21.0, oled_w=11.72, oled_h=8.41, oled_t=2.0, oled_aw=7.92, oled_ah=6.00, ep_half_h=13.60, ep_half_v=10.14),   # [V] seller table
    "0.5": dict(toe_deg=28.0, oled_w=17.8, oled_h=15.2, oled_t=3.0, oled_aw=10.14, oled_ah=7.64, ep_half_h=17.88, ep_half_v=13.08),    # [V] outline, [A] thickness
}[DISPLAY]

# [V] = from a published drawing / listing, [A] = assumption (measure the part you receive)
P = dict(
    ipd=64.0, ipd_min=56.0, ipd_max=74.0,
    conv_back=5.0,           # the channel axes cross this far behind the pupil
    eye_relief=22.0,         # design eye relief; the ray trace holds from 18 to 26 mm
    # eyepiece: three cemented achromats 24 mm dia x 41 mm FL per channel (AliExpress 1005008142795854, "24F41G"), crown towards the eye.
    # [A] no prescription is published: radii and thickness below are a catalogue 20 x 40 achromat scaled by 1.025 (eyepiece_v06.py)
    ep_dia=24.0, ep_n=3, ep_fd=41.0, ep_ct=10.25, ep_gap=0.5, ep_R1=28.32, ep_R3=175.53, ep_ring_ri=10.9,
    ep_efl=17.24, ep_bfl=3.5, ep_clear=22.5,
    drv_w=30.0, drv_l=31.0, drv_pcb=1.6, drv_comp=4.0, drv_z=8.0,  # [A] HDMI driver board, scaled from the seller's photo; lies flat above the axis
    cam_pcb_w=26.0, cam_pcb_h=26.0, cam_hole_x=22.0, cam_hole_z=22.0,   # [V] Kurokesu 462M-CSI-M12: 26 x 26 board, four M2 holes on a 22 mm square
    cam_len=7.1,                                                  # camera bulkhead + 3 mm standoffs + board
    lens_len=28.0, lens_dia=22.0,                                 # envelope for the M12 holder and an 8 mm (0.39") or 6 mm (0.5") lens
    win_dia=30.0, win_t=2.5,
    wall=2.2, r_cup=16.5, r_body=21.0, r_open=14.8,
    fit=0.2,
    m3_clear=3.4, m3_insert=4.0, m3_insert_depth=5.7, m25_pilot=2.1, m25_clear=2.8,
    saddle_top=27.0, saddle_x=8.0, beam_thk=6.5,
    pi_l=65.0, pi_w=30.0, pi_hole_l=58.0, pi_hole_w=23.0,         # [V] Raspberry Pi Zero 2 W mechanical drawing
    **_D,
)
P.update(json.loads(os.environ.get("NVG_OVERRIDE", "{}")))      # used by the tolerance runs (tolerance.py)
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
    ep_end = ep_last - P["ep_ct"] + ring_a + 0.8                    # end of the lens retainer
    oled = ep_last + P["ep_bfl"]                                    # OLED active face (nominal focus)
    plane = ep0 + 32.0                                              # rear flange plane (distance along the bisector)
    bulk = 5.0                                                      # rear wall thickness of the pod body
    c = plane * tan(radians(HALF))
    foc_neg, foc_pos = 1.0, 4.5                                     # the gap to the display depends on the real lenses (2.5 to 8 mm covered)
    wall_end = (plane + bulk) / cos(radians(HALF)) + 18.6 * tan(radians(HALF))    # where the slanted rear wall ends, seen along a tube
    spine0 = max(oled + 8.0, wall_end + 0.5)
    # the flat driver boards of the two tubes of a pod must not meet at the seam: start them where the tubes have separated enough
    drv0 = max(spine0 + 3.0, (P["drv_w"] / 2 * cos(radians(HALF)) + 0.5) / sin(radians(HALF)))
    drv1 = drv0 + P["drv_l"] + 0.2
    cam0 = drv1 + 18.0                                              # room for the HDMI plug in front of the board
    bh0, bh1 = cam0, cam0 + 2.5                                     # camera bulkhead on the core
    cam_pcb = bh1 + 3.0                                             # rear face of the camera board
    camf = cam0 + P["cam_len"]                                      # front face of the camera board
    front = camf + 15.5
    spig0 = front - 10.0
    lens_front = camf + P["lens_len"]
    win0 = lens_front + foc_pos + 1.1
    win1 = win0 + P["win_t"] + 0.1
    clip1 = win1 + 1.4
    cap_front = clip1 + 2.4
    lock = cam0 - 1.0
    tslot0, tslot1 = lock - 6.8, lock + 5.3
    rib0, rib1 = plane + bulk + 6.0, spig0 - 0.5
    saddle_s = (plane + 6.0, plane + 44.0)
    saddle_screw_s = (plane + 14.0, plane + 36.0)
    wire_s = plane + 25.0
    cap_screw = front - 2.7


CAM_HOLES = [(sx * P["cam_hole_x"] / 2, sz * P["cam_hole_z"] / 2) for sx in (-1, 1) for sz in (-1, 1)]
RG, RF, EAR_R = 17.8, 21.3, 23.2                   # rear seal groove / flange / screw circle radii
EAR_PTS = [(sx * (S.c + EAR_R * cos(radians(50))), sy * EAR_R * sin(radians(50))) for sx in (-1, 1) for sy in (-1, 1)]
BOXD = dict(hw=25.0, y0=52.0, y1=126.0, h=42.0, wall=4.0, roof=6.0)        # electronics box on the bridge (bridge frame)

SEALS = dict(   # O-ring glands: cross-section, gland depth -> squeeze
    objective_cap=dict(oring="34 x 2.0", cs=2.0, gland=RI - 17.2, kind="radial"),
    window=dict(oring="26 x 1.5", cs=1.5, gland=1.1, kind="face"),
    eyepiece_module=dict(oring="2.0 mm cord", cs=2.0, gland=1.5, kind="face"),
    focus_lock_screw=dict(oring="3 x 1.5", cs=1.5, gland=1.1, kind="under screw head"),
    cable_exit=dict(oring="silicone sealant around the ribbons", cs=0, gland=0, kind="sealant"),
    bridge_cover=dict(oring="1 mm closed-cell foam gasket (the box is vented: splash-proof from above only)", cs=1.0, gland=0.7, kind="face"),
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
    tools.append(cable_slot(10, zt + 0.1))                                     # cable exit: slot for four flat ribbons (sealed with silicone)
    return cut(body, *tools)


# ----------------------------------------------------------------------------
# eyepiece module, objective cap
# ----------------------------------------------------------------------------
def build_eyepiece_module():
    rc = P["r_cup"]
    face = S.plane - 0.1
    cup = rev([(0, S.rear), (rc - 1.2, S.rear), (rc, S.rear + 1.2), (rc, 30.0), (20.3, 42.0), (20.3, 90), (0, 90)])
    flange = stadium(face, RF, -4.0)
    ears = cq.Workplane(rear_plane(face)).pushPoints(EAR_PTS).circle(4.2).extrude(-4.0).val()
    outer = fuse(both(cup).cut(rear_half(face, False)), flange, ears)
    ca, rl = P["ep_clear"] / 2, P["ep_dia"] / 2 + P["fit"]
    bore = rev([(0, S.rear - 1), (ca + 1.2, S.rear - 1), (ca, S.rear + 1.0), (ca, S.lip), (rl, S.lip), (rl, S.ep_end + 0.1),
                (P["r_open"], S.ep_end + 0.1), (P["r_open"], 95), (0, 95)])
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
    so = S.oled
    ow, oh = P["oled_w"] / 2 + 0.15, P["oled_h"] / 2 + 0.15
    aw, ah = P["oled_aw"] / 2 + 0.5, P["oled_ah"] / 2 + 0.5
    mw = ow + 1.1
    e1 = S.spig0 - S.foc_pos - 0.5
    zb, t = P["drv_z"], P["drv_pcb"] / 2 + 0.15
    top = zb + 2.5
    parts = [
        box(-mw, mw, so - 0.6, so + 4, -9.8, oh - 1.4),                            # OLED mast (reaches through the rear wall); open above for the flex
        box(-4.5, 4.5, so + 0.5, S.drv0, -13.4, -9.8),                             # rear spine
        box(-8.0, 8.0, S.spine0, e1, -19.5, -12.5),                              # main spine
        box(-12.5, 12.5, S.drv0 - 2.5, S.drv0 + 1.5, -12.6, top),                # goalposts that hold the driver board by its ends
        box(-13.5, 13.5, S.drv1 - 1.5, S.drv1 + 2.5, -12.6, top),
        ycyl(17.6, S.bh0, S.bh1).intersect(box(-30, 30, 0, 300, -13.0, 30)),     # camera bulkhead
        box(-8.0, 8.0, S.bh0, S.bh1, -19.5, -12.0),
    ]
    core = fuse(*parts).intersect(core_env())
    tools = [
        box(-aw, aw, so - 0.7, so + 0.1, -ah, ah), box(-ow, ow, so, so + 4.1, -oh, oh + 4.0),  # OLED window + pocket (open upwards for the flex)
        box(-9.0, 9.0, S.drv0 - 2.6, S.drv1 + 2.6, -9.5, 30),                                 # passage between the posts (flex, HDMI plug, ribbons)
        box(-15.3, 15.3, S.drv0 - 0.15, S.drv1 + 0.15, zb - t, zb + t),                       # board slot
        box(-1.65, 1.65, 30, 200, -20.5, -16.9),                                              # key groove
        box(-1.65, 1.65, S.tslot0, S.tslot1, -17.0, -15.3), box(-2.85, 2.85, S.tslot0, S.tslot1, -15.4, -9.6),   # T-slot, M3 square nut
        box(-8.0, 8.0, S.bh0 - 0.1, S.bh1 + 0.1, -11.0, 8.0),                                 # window for the camera ribbon
        box(-13.4, 13.4, S.bh1 + 0.01, 300, -13.8, 0),                                        # relief in the spine under the camera board
    ]
    tools += [ycyl(0.8, S.bh0 - 0.1, S.bh1 + 0.1, x, z) for x, z in CAM_HOLES]                # M2 screws cut their own thread
    return cut(core, *tools)


def seam_halfspace(ch, gap=0.15):
    b = box(-200, -gap, -50, 300, -100, 100) if ch == "in" else box(gap, 200, -50, 300, -100, 100)
    return b.rotate(V(0, 0, 0), V(0, 0, 1), -HALF)


def flat_cable(pts_yz, width, t=0.12):
    """ribbon whose width runs along X; pts are (station, z)"""
    return cq.Workplane("YZ").polyline(pts_yz).offset2D(t).extrude(width).val().translate(V(-width / 2, 0, 0))


def core_assembly():
    """everything that rides on one core"""
    so, cp, cf = S.oled, S.cam_pcb, S.camf
    zb, d0 = P["drv_z"], S.drv0
    pt = P["drv_pcb"] / 2
    oh = P["oled_h"] / 2
    out = {}
    out["core"] = (build_core(), "core")
    # --- camera board (IMX462, 26 x 26 mm) with M12 holder and lens
    hw, hh = P["cam_pcb_w"] / 2, P["cam_pcb_h"] / 2
    out["cam_pcb"] = (box(-hw, hw, cp, cf, -hh, hh), "pcb")
    out["cam_conn"] = (box(-6.5, 6.5, cp - 2.6, cp, -11.5, -7.5), "beige")                     # ribbon connector on the back
    out["cam_holder"] = (box(-10.0, 10.0, cf, cf + 12.0, -10.0, 10.0), "cam")
    lens = fuse(ycyl(7.0, cf + 12.0, cf + 25.0), ycyl(8.6, cf + 14.0, cf + 20.0))
    out["lens"] = (cut(lens, ycyl(5.6, cf + 24.2, cf + 26)), "lensmetal")
    out["lens_glass"] = (ycyl(5.6, cf + 23.6, cf + 24.2), "window")
    out["lens_env"] = (ycyl(P["lens_dia"] / 2, cf + 12.0, cf + P["lens_len"]), "hidden")
    for i, (x, z) in enumerate(CAM_HOLES):
        out[f"cam_standoff{i}"] = (ycyl(2.2, S.bh1, cp, x, z).cut(ycyl(1.1, S.bh1 - 1, cp + 1, x, z)), "white")
        out[f"cam_screw{i}"] = (orient(screw(2.0, 7.0), (x, cf, z), (0, -1, 0)), "steel")
    # --- HDMI driver board, flat above the axis: display connector at the rear edge, micro-HDMI at the front edge
    out["drv_pcb"] = (box(-P["drv_w"] / 2, P["drv_w"] / 2, d0 + 0.1, d0 + 0.1 + P["drv_l"], zb - pt, zb + pt), "pcb")
    out["drv_zif"] = (box(-8.5, 8.5, d0 + 0.6, d0 + 4.6, zb + pt, zb + pt + 2.0), "beige")
    out["drv_hdmi"] = (box(-3.3, 3.3, S.drv1 - 7.6, S.drv1 - 0.1, zb + pt, zb + pt + 3.1), "metal")
    out["drv_chips"] = (fuse(box(-5, 5, d0 + 9, d0 + 19, zb + pt, zb + pt + 1.4), box(6.5, 11, d0 + 10, d0 + 16, zb + pt, zb + pt + 2.5)), "chip")
    ke = d0 + P["drv_l"] - 1.5
    out["drv_keepout"] = (fuse(box(-11.5, 11.5, d0 + 1.5, ke, zb + pt, zb + pt + P["drv_comp"]),
                               box(-11.5, 11.5, d0 + 1.5, ke, zb - pt - 1.5, zb - pt)), "hidden")
    out["hdmi_plug"] = (box(-6.0, 6.0, S.drv1 - 0.1, S.drv1 + 17.0, zb - 1.2, zb + 5.8), "blackwire")   # head of a flat HDMI ribbon
    # --- OLED module and its flex (leaves the panel upwards, folds forward into the connector)
    out["oled"] = (box(-P["oled_w"] / 2, P["oled_w"] / 2, so, so + P["oled_t"], -oh, oh), "chip")
    out["oled_active"] = (box(-P["oled_aw"] / 2, P["oled_aw"] / 2, so - 0.08, so + 0.02, -P["oled_ah"] / 2, P["oled_ah"] / 2), "oled")
    zc = zb + pt + 1.0
    zr = max(oh + 2.6, zc)
    out["fpc"] = (flat_cable([(so + P["oled_t"] + 0.5, oh - 1.2), (so + P["oled_t"] + 0.5, zr - 1.5), (so + P["oled_t"] + 2.0, zr),
                              (d0 - 0.5, zr), (d0 + 0.5, zc), (d0 + 2.0, zc)], 15.6), "fpc")
    # --- focus lock nut (rides in the T-slot at the lock screw position)
    out["nut"] = (box(-2.75, 2.75, S.lock - 2.75, S.lock + 2.75, -15.4, -13.6).cut(zcyl(1.3, -16, -13, 0, S.lock)), "steel")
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


def cable_slot(z0, z1, grow=0.0):
    sx = P["saddle_x"]
    return box(sx - 7.0 - grow, sx + 7.0 + grow, S.wire_s - 2.2 - grow, S.wire_s + 2.2 + grow, z0, z1)


def pod_fixed():
    """parts per pod: seal, screws, sealant at the cable exit (pod-local)"""
    out = {}
    out["o_rear"] = (stadium_ring(S.plane - 0.1, RG, 2.2, 1.6), "oring")
    b = V(BX, BY, 0)
    scr = [orient(screw(3.0, 9, "csk"), rear_pt(S.plane - 4.1, u, v).toTuple(), b.toTuple()) for u, v in EAR_PTS]
    out["rear_screws"] = (compound(*scr), "steel")
    out["potting"] = (cable_slot(18.6, P["saddle_top"]), "epoxy")          # sealant around the four ribbons (2 HDMI, 2 camera)
    return out


# ----------------------------------------------------------------------------
# bridge with the electronics box
# ----------------------------------------------------------------------------
def pi_positions():
    """bridge frame: four Pi Zero 2 W lying flat, stacked; HDMI and power sockets face +x"""
    zt = P["saddle_top"]
    x0, y0 = -20.0, BOXD["y0"] + BOXD["wall"] + 0.5
    return [(x0, y0, zt + 2.0 + 7.8 * i) for i in range(4)]


def build_bridge(ipd):
    SS, SCR, WS = (56.0, 94.0), (64.0, 86.0), 75.0      # drawn in its own frame, moved onto the saddles at the end
    zt, bt, sx = P["saddle_top"], P["beam_thk"], P["saddle_x"]
    hw, by0, by1, bh, bw, roof = (BOXD[k] for k in ("hw", "y0", "y1", "h", "wall", "roof"))
    y0, y1 = SS
    half_len = P["ipd_max"] / 2 + sx + 12
    beam = cq.Workplane("XY").box(2 * half_len, y1 - y0, bt).edges("|Z").chamfer(6).edges(">Z").chamfer(1.2).val().translate(V(0, (y0 + y1) / 2, zt + bt / 2))
    block = cq.Workplane("XY").box(2 * hw, by1 - by0, bh).edges("|Z").chamfer(3).edges(">Z").chamfer(1.5).val().translate(V(0, (by0 + by1) / 2, zt + bh / 2))
    gus = cq.Workplane("XZ").polyline([(hw - 0.5, zt + bt - 0.2), (hw - 0.5, zt + 19.0), (hw + 4.0, zt + 19.0), (half_len - 7.0, zt + bt + 1.2), (half_len - 7.0, zt + bt - 0.2)]) \
        .close().extrude(12).val().translate(V(0, 81, 0))
    body = fuse(beam, block, gus, gus.mirror("YZ"))
    tools = [box(-hw + bw, hw - bw, by0 + bw, by1 - bw, zt - 0.1, zt + bh - roof)]         # electronics pocket, open below
    a, b = P["ipd_min"] / 2 + sx, P["ipd_max"] / 2 + sx
    for sgn in (-1, 1):
        for y in SCR:
            x0, x1 = sorted((sgn * a, sgn * b))
            for r, z0 in ((P["m3_clear"] / 2, zt - 1), (3.3, zt + bt - 3.0)):
                tools += [box(x0, x1, y - r, y + r, z0, zt + bt + 1), zcyl(r, z0, zt + bt + 1, x0, y), zcyl(r, z0, zt + bt + 1, x1, y)]
        x0, x1 = sorted((sgn * (hw - bw - 0.5), sgn * (b + 8.0)))
        tools.append(box(x0, x1, WS - 7.5, WS + 7.5, zt - 0.1, zt + 4.5))              # ribbon channel under the wing, into the box
    tools.append(ycyl(3.5, by1 - bw - 0.5, by1 + 0.5, -17.0, zt + bh - roof - 4.5))        # power lead (grommet)
    tools += [ycyl(10.2, by1 - 1.6, by1 + 0.1, 8.0, zt + 19.0), ycyl(2.0, by1 - bw - 0.5, by1, 8.0, zt + 19.0)]   # IR LED recess + its wires
    cover_pts = [(sxx * (hw - 2.0), yy) for sxx in (-1, 1) for yy in (by0 + 2.0, by1 - 2.0)]
    tools += [zcyl(P["m25_pilot"] / 2, zt - 0.1, zt + 8, x, y) for x, y in cover_pts]
    tools += [zcyl(P["m3_insert"] / 2, zt + bh - 5.5, zt + bh + 0.1, x, 63.5) for x in (-8.5, 8.5)]
    px, py, _ = pi_positions()[0]
    pi_holes = [(px + P["pi_w"] / 2 + sxx * P["pi_hole_w"] / 2, py + P["pi_l"] / 2 + syy * P["pi_hole_l"] / 2) for sxx in (-1, 1) for syy in (-1, 1)]
    tools += [zcyl(P["m25_pilot"] / 2, zt + bh - roof - 0.1, zt + bh - 1.2, x, y) for x, y in pi_holes]   # the Pi stack hangs from the roof on M2.5 screws
    tools += [box(x - 1.1, x + 1.1, by0 - 0.1, by0 + bw + 0.1, zt + bh - roof - 10.0, zt + bh - roof - 2.0) for x in (-12, -6, 0, 6, 12)]   # warm air out, high on the rear wall
    bridge = cut(body, *tools)

    cover = cq.Workplane("XY").box(2 * hw, by1 - by0, 2).edges("|Z").chamfer(3).val().translate(V(0, (by0 + by1) / 2, zt - 1.1))
    cover = cut(cover, *[zcyl(P["m25_clear"] / 2, zt - 4, zt + 1, x, y) for x, y in cover_pts],
                *[box(x - 1.0, x + 1.0, by0 + 14.0, by0 + 44.0, zt - 4, zt + 1) for x in (-15, -9, -3, 3, 9, 15)])       # cool air in from below

    ex = {}
    ex["bridge"] = (bridge, "tan2")
    ex["bridge_cover"] = (cover, "tan2")
    for i, (x, y, z) in enumerate(pi_positions()):
        brd = cut(box(x, x + P["pi_w"], y, y + P["pi_l"], z, z + 1.4), *[zcyl(1.4, z - 1, z + 3, hx, hy) for hx, hy in pi_holes])
        ex[f"pi_zero{i}"] = (brd, "pcb")
        ex[f"pi_parts{i}"] = (fuse(box(x + 9, x + 21, y + 22, y + 34, z + 1.4, z + 2.8), box(x + P["pi_w"] - 7.5, x + P["pi_w"] + 0.5, y + 6.8, y + 18.0, z + 1.4, z + 4.7),
                                   box(x + 6.5, x + 23.5, y + P["pi_l"] - 4.0, y + P["pi_l"] + 0.5, z + 1.4, z + 2.7)), "chip")
        ex[f"pi_hdmi_plug{i}"] = (box(x + P["pi_w"] + 0.5, x + P["pi_w"] + 10.5, y + 5.4, y + 19.4, z + 0.2, z + 6.2), "blackwire")
    ex["pi_spacers"] = (compound(*[zcyl(2.5, zt + 2.0, zt + bh - roof, hx, hy).cut(zcyl(1.3, zt, zt + bh, hx, hy)) for hx, hy in pi_holes]), "white")
    ex["ir_led"] = (ycyl(10.0, by1 - 1.6, by1 - 0.1, 8.0, zt + 19.0), "metal")
    ex["power_grommet"] = (ycyl(3.5, by1 - bw, by1 + 1.0, -17.0, zt + bh - roof - 4.5).cut(ycyl(2.0, by1 - bw - 1, by1 + 2, -17.0, zt + bh - roof - 4.5)), "oring")
    ztop = zt + bh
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
    off = V(0, S.saddle_s[0] - SS[0], 0)
    return {k: (s.translate(off), m) for k, (s, m) in ex.items()}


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


RIGID = ("core", "cam_pcb", "cam_conn", "cam_holder", "lens", "lens_env", "drv_pcb", "drv_zif", "drv_hdmi", "drv_keepout", "hdmi_plug", "oled")
BY_DESIGN = {frozenset(p) for p in (("lens", "lens_env"), ("drv_keepout", "drv_zif"), ("drv_keepout", "drv_hdmi"), ("drv_hdmi", "hdmi_plug"))}


def rigid_core(core, focus=0.0):
    """rigid parts riding on the core (the flex is checked separately)"""
    return {k: core[k][0].translate(V(0, focus, 0)) for k in RIGID}


def leak_test(pod, drop=None):
    """Fuse everything that forms the hull of one pod (with seals) and test whether the inside is
    connected to the outside. Returns True if sealed. `drop` removes one seal (negative control)."""
    rb = P["r_body"]
    rl = P["ep_dia"] / 2 + P["fit"]
    hull = [pod["body"], pod["module"], both(ycyl(rl + 0.01, S.lip - 0.01, S.lip + 4.0))]          # lenses bonded into their seats
    seals = dict(rear=stadium_ring(S.plane - 0.15, RG, 2.7, 1.7), potting=cable_slot(12.0, P["saddle_top"], 0.05))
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
    inside_pts = [V(*axis_pt("in", S.drv0 + 15.0), 14.0), V(*axis_pt("out", S.drv0 + 15.0), 14.0)]
    for v in voids:
        if v.isInside(p_out):
            return not any(v.isInside(p) for p in inside_pts), len(voids)
    return False, len(voids)


def run_checks(pod, br):
    body, module, core, fixed, podf = pod["body"], pod["module"], pod["core"], pod["fixed"], pod["podf"]
    rep = dict(valid={}, clash_mm3={}, clearance_mm={}, insertion={}, seals={}, leak_test={})
    rings = sorted(fixed["in"]["lens_rings"][0].Solids(), key=lambda so: so.Center().y)
    printed = dict(pod_body=body, eyepiece_module=module, objective_cap=build_cap(), core=core["core"][0],
                   bridge=br["bridge"][0], bridge_cover=br["bridge_cover"][0], **{f"lens_ring_{i + 1}": r for i, r in enumerate(rings)})
    for n, s in printed.items():
        rep["valid"][n] = bool(s.isValid() and len(s.Solids()) == 1)

    cl, pairs = {}, [0]

    def chk(name, a, b, tol=0.0):
        pairs[0] += 1
        v = clash(a, b)
        if v > tol or v < 0:
            cl[name] = max(cl.get(name, 0.0), v) if v > 0 else v

    housing = {ch: [("body", body), ("eyepiece_module", module), ("cap", fixed[ch]["cap"][0]), ("window", fixed[ch]["window"][0]),
                    ("eyepiece_lens", fixed[ch]["eyepiece"][0]), ("lens_rings", fixed[ch]["lens_rings"][0])] for ch in ("in", "out")}
    # 1) everything on a core against the housing and against the neighbouring core, over the focus travel
    for foc in (-S.foc_neg, 0.0, S.foc_pos):
        rc = {ch: {k: place(s, ch) for k, s in rigid_core(core, foc).items()} for ch in ("in", "out")}
        for ch in ("in", "out"):
            for k, s in rc[ch].items():
                for hn, h in housing[ch]:
                    chk(f"{ch}.{k}~{hn}", s, h)
        for k, s in rc["in"].items():
            for k2, s2 in rc["out"].items():
                chk(f"in.{k}~out.{k2}", s, s2)
    # 2) parts on one core against each other
    names = list(RIGID)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if frozenset((a, b)) not in BY_DESIGN:
                chk(f"{a}~{b}", core[a][0], core[b][0])
    # 3) display flex against the housing and the rigid parts (it ends in the panel and in the connector)
    rc = {ch: {k: place(s, ch) for k, s in rigid_core(core).items()} for ch in ("in", "out")}
    for ch in ("in", "out"):
        f = place(core["fpc"][0], ch)
        for hn, h in housing[ch]:
            chk(f"{ch}.fpc~{hn}", f, h)
        for k, s in rc[ch].items():
            if k not in ("oled", "drv_zif", "drv_keepout", "core"):
                chk(f"{ch}.fpc~{k}", f, s)
    chk("fpc~core", core["fpc"][0], core["core"][0], tol=0.3)
    # 4) screws and nuts
    for ch in ("in", "out"):
        fast = [(k, place(core[k][0], ch)) for k in core if k.startswith(("cam_screw", "cam_standoff", "nut"))] + \
               [(k, fixed[ch][k][0]) for k in fixed[ch] if k.startswith(("lock_screw", "cap_screw", "circlip"))]
        for k, f in fast:
            chk(f"{ch}.{k}~body", f, body)
    for k in core:
        if k.startswith("cam_standoff"):
            for o in ("core", "cam_pcb", "cam_conn"):
                chk(f"{k}~{o}", core[k][0], core[o][0])
    chk("rear_screws~module", podf["rear_screws"][0], module, tol=0.5)
    # 5) eyepiece glass and rings
    for ch in ("in", "out"):
        chk(f"{ch}.eyepiece~lens_rings", fixed[ch]["eyepiece"][0], fixed[ch]["lens_rings"][0])
        for a in ("eyepiece", "lens_rings"):
            for hn, h in (("module", module), ("body", body)):
                chk(f"{ch}.{a}~{hn}", fixed[ch][a][0], h)
    for a in ("eyepiece", "lens_rings"):
        for b in ("eyepiece", "lens_rings"):
            chk(f"in.{a}~out.{b}", fixed["in"][a][0], fixed["out"][b][0])
    for a, (sa, ma) in fixed["in"].items():
        for b2, (sb, mb) in fixed["out"].items():
            if a.startswith("o_") or b2.startswith("o_") or {a, b2} <= {"eyepiece", "lens_rings"}:
                continue
            chk(f"in.{a}~out.{b2}", sa, sb)
    chk("body~module", body, module)
    # 6) electronics box
    box_parts = {k: s for k, (s, m) in br.items() if k.startswith(("pi_", "ir_led"))}
    for k, s in box_parts.items():
        chk(f"{k}~bridge", s, br["bridge"][0], tol=0.0 if not k.startswith(("pi_spacers", "ir_led")) else 0.5)
        chk(f"{k}~bridge_cover", s, br["bridge_cover"][0])
    pk = [k for k in box_parts if k.startswith(("pi_zero", "pi_parts", "pi_hdmi"))]
    for i, a in enumerate(pk):
        for b in pk[i + 1:]:
            if a[-1] != b[-1]:
                chk(f"{a}~{b}", box_parts[a], box_parts[b])
    # 7) IPD range
    full = fuse(body, module, fixed["in"]["cap"][0], fixed["out"]["cap"][0])
    for test_ipd in (P["ipd_min"], P["ipd"], P["ipd_max"]):
        r, l = to_asm(full, 1, test_ipd), to_asm(full, -1, test_ipd)
        for nm in ("bridge", "bridge_cover"):
            chk(f"{nm}~pods@ipd{test_ipd:.0f}", br[nm][0], r)
            chk(f"{nm}~pods@ipd{test_ipd:.0f}", br[nm][0], l)
        rep["clearance_mm"][f"left pod to right pod @ IPD {test_ipd:.0f}"] = gap(r, l)
    rep["clash_mm3"] = dict(worst=max([0.0] + [abs(v) for v in cl.values()]), pairs_checked=pairs[0], nonzero=cl)

    # clearances (mm)
    c = rep["clearance_mm"]
    rcn, rcp = rigid_core(core, -S.foc_neg), rigid_core(core, S.foc_pos)
    cap, win = build_cap(), ycyl(P["win_dia"] / 2, S.win0 + 0.05, S.win0 + 2.55)
    c["lens envelope to window, core fully forward"] = gap(rcp["lens_env"], win)
    c["lens envelope to objective cap"] = gap(rcp["lens_env"], cap)
    c["camera board to objective-cap spigot, core fully forward"] = gap(rcp["cam_pcb"], cap)
    c["camera board to tube bore"] = gap(core["cam_pcb"][0], body)
    c["camera board to main spine"] = gap(core["cam_pcb"][0], core["core"][0].intersect(box(-30, 30, S.bh1 + 0.5, 300, -30, 30)))
    c["core to objective cap, core fully forward"] = gap(rcp["core"], cap)
    c["OLED mast to eyepiece module, core fully back"] = gap(rcn["core"], module)
    c["OLED mast to lens retainer, core fully back"] = gap(rcn["core"], fixed["in"]["lens_rings"][0])
    c["OLED panel to last eyepiece lens, core fully back"] = gap(rcn["oled"], fixed["in"]["eyepiece"][0])
    c["OLED panel to body, core fully back"] = gap(rcn["oled"], body)
    c["driver board to tube bore"] = gap(core["drv_pcb"][0], body)
    c["driver parts keep-out to tube bore"] = gap(core["drv_keepout"][0], body)
    c["HDMI plug to camera bulkhead"] = round(S.bh0 - (S.drv1 + 17.0), 2)
    c["inner core to outer core (rigid parts, core fully back)"] = min(
        gap(place(a, "in"), place(b, "out")) for a in (rcn["core"], rcn["oled"]) for b in (rcn["core"], rcn["oled"]))
    c["Pi stack to electronics-box walls"] = min(gap(s, br["bridge"][0]) for k, s in box_parts.items() if k.startswith(("pi_zero", "pi_hdmi")))
    c["Pi stack to bridge cover"] = min(gap(s, br["bridge_cover"][0]) for k, s in box_parts.items() if k.startswith(("pi_zero", "pi_hdmi")))

    # insertion: does a dressed core slide in from the front past everything?
    for ch, other in (("in", "out"), ("out", "in")):
        d = V(*axis_pt(ch, 1.0), 0)
        dressed = [place(s, ch) for k, s in rigid_core(core).items() if k != "lens_env"] + [place(core["fpc"][0], ch)]
        seated = [s for k, s in rc[other].items() if k != "lens_env"]
        hit = 0.0
        for t in range(3, 120, 6):
            for s in dressed:
                st = s.translate(d * t)
                hit += max(0.0, clash(st, body))
                if t < 40:
                    hit += sum(max(0.0, clash(st, o)) for o in seated)
        rep["insertion"][f"{ch} core slides in from the front (other core already fitted)"] = "ok" if hit < 0.01 else f"BLOCKED ({hit:.1f} mm3)"
    hit = sum(max(0.0, clash(build_cap().translate(V(0, t, 0)), body)) for t in range(2, 14, 2))
    rep["insertion"]["objective cap plugs in"] = "ok" if hit < 0.01 else f"BLOCKED ({hit:.1f} mm3)"

    for k, v in SEALS.items():
        rep["seals"][k] = dict(seal=v["oring"], type=v["kind"], **({"squeeze_pct": round(100 * (v["cs"] - v["gland"]) / v["cs"])} if v["cs"] else {}))
    sealed, nv = leak_test(pod)
    rep["leak_test"]["all seals fitted"] = "sealed" if sealed else "LEAKS"
    for drop in ("cap", "window", "rear", "lock", "potting"):
        s2, _ = leak_test(pod, drop)
        rep["leak_test"][f"control: without {'cable-exit' if drop == 'potting' else drop} seal"] = "leaks (expected)" if not s2 else "STILL SEALED - test not sensitive"
    return rep


def optics_report():
    hh, hv = P["ep_half_h"], P["ep_half_v"]            # true half field at the panel edges (ray-traced with a stand-in prescription)
    f_cam = 8.0 if DISPLAY == "0.39" else 6.0
    px = 2.9e-3
    return dict(display=DISPLAY, channel_hfov_deg=round(2 * hh, 1), channel_vfov_deg=round(2 * hv, 1), total_hfov_deg=round(2 * (TOE + hh), 1),
                channel_overlap_deg=round(2 * hh - TOE, 1), tube_angle_deg=TOE,
                eyepiece_flats_from_centre_mm=[round((s0 + sag(P["ep_R1"], P["ep_dia"] / 2)) * sin(radians(HALF)) - 0.15, 1) for s0 in S.lens_s],
                focus_travel_mm=[-S.foc_neg, S.foc_pos], dioptres_per_mm=round(1000 / P["ep_efl"] ** 2, 2),
                arcmin_per_display_pixel=round(2 * hh * 60 / 1024, 2),
                camera_lens_mm=f_cam, sensor_crop_px_for_1x=[round(2 * f_cam * tan(radians(hh)) / px), round(2 * f_cam * tan(radians(hv)) / px)])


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
    rear_down = lambda s: s.rotate(V(0, 0, 0), V(0, 0, 1), HALF).rotate(V(0, 0, 0), V(1, 0, 0), 90)     # flange plane onto the bed
    up = lambda s: s.rotate(V(0, 0, 0), V(1, 0, 0), 90)
    flip = lambda s: s.rotate(V(0, 0, 0), V(0, 1, 0), 180)
    stl = {
        "pod_body_R": rear_down(body), "pod_body_L": rear_down(body).mirror("YZ"),
        "eyepiece_module_R": rear_down(module).rotate(V(0, 0, 0), V(1, 0, 0), 180), "eyepiece_module_L": rear_down(module).rotate(V(0, 0, 0), V(1, 0, 0), 180).mirror("YZ"),
        "objective_cap_x4": up(build_cap()).rotate(V(0, 0, 0), V(1, 0, 0), 180),
        "core_x4": core["core"][0].rotate(V(0, 0, 0), V(0, 1, 0), 90),
        **{nm: up(sol) for nm, sol in zip(("lens_spacer_1_x4", "lens_spacer_2_x4", "lens_retainer_x4"),
                                          sorted(pod["fixed"]["in"]["lens_rings"][0].Solids(), key=lambda so: so.Center().y))},
        "bridge": flip(br["bridge"][0]), "bridge_cover": br["bridge_cover"][0],
    }
    for name, s in stl.items():
        s.exportStl(os.path.join(out, "stl", name + ".stl"), 0.02, 0.1)

    qty = dict(pod_body=2, eyepiece_module=2, objective_cap=4, core=4, bridge=1, bridge_cover=1)
    shp = dict(pod_body=body, eyepiece_module=module, objective_cap=build_cap(), core=core["core"][0],
               bridge=br["bridge"][0], bridge_cover=br["bridge_cover"][0])
    rep["volume_cm3"] = {k: round(vol(v) / 1000, 2) for k, v in shp.items()}
    solid = sum(vol(shp[k]) * q for k, q in qty.items()) / 1000
    glass = sum(vol(pod["fixed"][ch]["eyepiece"][0]) for ch in ("in", "out")) * 2 / 1000 * 3.7         # cut lenses, dense crown + flint
    hardware = dict(eyepiece_glass=round(glass), camera_boards_with_holder=4 * 8, m12_lenses=4 * 12, oled_and_driver=4 * 9, pi_zero_2w=4 * 11,
                    ribbons=24, windows=4 * 2.2, screws_nuts_inserts_orings=34, ir_led_and_driver=10, metal_mount_shoe=15)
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
