#!/usr/bin/env python3
"""
Digital quad-tube NVG housing (GPNVG look) - parametric CadQuery model, v0.9 (digital quad, electronics in the pods, thin bridge plate)

Assembly axes: X = wearer's right, Y = forward, Z = up. Origin = midpoint between the pupils.
Pods are modelled "pod-local"; each optical channel is built along +Y ("s" = distance along its axis
from the point where the two tube axes cross, 5 mm behind the pupil); the outer channel is rotated
outwards by TOE.

Architecture (four working channels)
  pod body        one printed piece per pod (two tubes, web, rear flange, and on top the electronics deck: a tray for the
                  two Raspberry Pi Zero 2 W of that pod, closed by a lid)
  objective cap   plugs into each tube mouth: radial O-ring, window on a face-seal O-ring + circlip
  eyepiece module both eyepieces of a pod: three cut 24 x 41 mm achromats per channel; bolts to the rear flange
  core            carrier per channel: micro-OLED, its HDMI driver board, the camera board with an M12 lens;
                  slides in from the front on a key rib; one screw from below locks it = focus
  bridge          a thin plate across both decks, like the real goggle's: IPD slots, the mount block with the infrared
                  light in the middle, the light dimmer and the power lead at the ends

Video chain per channel: IMX462 camera -> CSI ribbon -> Pi Zero 2 W -> HDMI ribbon -> driver board -> micro-OLED.
The pictures are lined up in software (crop window per channel), so there are no aiming screws.

v0.9 moves the Pi boards from the bridge into a deck on each pod and restyles the objective ends after the real goggle;
optics, cores and seals are those of v0.6. Derived from v0.8 (archive/v0.8/quad_nvg.py), which is left untouched.

Run:  python3 quad_nvg.py [output_dir]            0.39" displays (default)
      NVG_DISPLAY=0.5 python3 quad_nvg.py out_0.5  0.5" displays (wider view, costs more)
"""
import json
import os
import sys
from math import acos, atan, cos, degrees, pi, radians, sin, sqrt, tan

import cadquery as cq
from cadquery import Vector as V

VERSION = "0.9"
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
    saddle_top=24.0, slot_x0=6.5, slot_x1=29.5,                 # top of the deck floor; pod-local x of the ribbon slot
    bell=0.0,                                                     # the objective end of each tube is this much fatter
    pi_l=65.0, pi_w=30.0, pi_hole_l=58.0, pi_hole_w=23.0,         # [V] Raspberry Pi Zero 2 W mechanical drawing
    **_D,
)
P.update(json.loads(os.environ.get("NVG_OVERRIDE", "{}")))      # used by the tolerance runs (tolerance.py)
TOE, HALF = P["toe_deg"], P["toe_deg"] / 2.0
RI = P["r_body"] - P["wall"]                       # tube bore radius (18.8)
BX, BY = sin(radians(HALF)), cos(radians(HALF))    # seam bisector direction
PX, PY = BY, -BX                                   # lateral direction in the rear plane


# electronics deck on each pod: inner side face (pod-local x), wall, room at the board ends for the camera ribbons, strip between the
# two boards for the HDMI plugs, height of the board posts, headroom above the boards, lid
DECK = dict(x0=-21.8, wall=2.5, end=3.5, strip=11.0, post=3.0, head=7.0, lid=2.0, corner=6.0, skirt_z=20.5, lip_z=7.0, lip_deg=24.0)
# bridge plate: thickness, depth, width and height of the mount block, infrared LED board radius
BRIDGE = dict(t=6.0, depth=40.0, block_w=26.0, block_h=12.5, led_r=8.0)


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
    cap_front = clip1 + 6.0                                         # deep hood in front of the window
    lock = cam0 - 1.0
    tslot0, tslot1 = lock - 6.8, lock + 5.3
    rib0, rib1 = plane + bulk + 6.0, spig0 - 0.5
    deck_y0 = (plane + (-DECK["x0"] - 4.5) * BX) / BY + 0.3          # rear face of the deck: just in front of the slanted rear flange
    deck_yA = deck_y0 + DECK["wall"] + 0.25                        # rear edge of the rear Pi board
    wire_s = deck_yA + P["pi_w"] + DECK["strip"] / 2               # ribbon slot and bridge screws: middle of the plug strip
    cap_screw = front - 2.7


CAM_HOLES = [(sx * P["cam_hole_x"] / 2, sz * P["cam_hole_z"] / 2) for sx in (-1, 1) for sz in (-1, 1)]
RG, RF, EAR_R = 17.8, 21.3, 23.2                   # rear seal groove / flange / screw circle radii
EAR_PTS = [(sx * (S.c + EAR_R * cos(radians(50))), sy * EAR_R * sin(radians(50))) for sx in (-1, 1) for sy in (-1, 1)]


SEALS = dict(   # O-ring glands: cross-section, gland depth -> squeeze
    objective_cap=dict(oring="34 x 2.0", cs=2.0, gland=RI - 17.2, kind="radial"),
    window=dict(oring="26 x 1.5", cs=1.5, gland=1.1, kind="face"),
    eyepiece_module=dict(oring="2.0 mm cord", cs=2.0, gland=1.5, kind="face"),
    focus_lock_screw=dict(oring="3 x 1.5", cs=1.5, gland=1.1, kind="under screw head"),
    cable_exit=dict(oring="silicone sealant around the ribbons", cs=0, gland=0, kind="sealant"),
    pod_cover=dict(oring="1 mm closed-cell foam gasket under each deck lid (the decks are vented at the side and rear: splash-proof from above only)", cs=1.0, gland=0.7, kind="face"),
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
    rf = rb + 0.8 + P["bell"]                                      # objective bell, same radius as the cap flange
    return [(0, 34), (rb, 34), (rb, f - 24.0), (rf, f - 16.0), (rf, f - 0.8), (rf - 0.8, f), (0, f)]


def body_cavity():
    """rear wall with an opening per channel (the OLED mast reaches through it), full bore in front"""
    opening = both(ycyl(P["r_open"], 20, S.front + 1))
    bore = both(ycyl(RI, 20, S.front + 1)).intersect(rear_half(S.plane + S.bulk, False))
    return fuse(opening, bore)


def cap_screw_dirs():
    return [V(sin(radians(a)), 0, -cos(radians(a))) for a in (-40, 40)]


def build_body():
    th = radians(TOE)
    rb, zt = P["r_body"], P["saddle_top"]
    tube = rev(tube_profile())
    web = prism([(0, 50), (50 * sin(th), 50 * cos(th)), ((S.front - 2) * sin(th), (S.front - 2) * cos(th)), (0, S.front - 2)], -9, 9)
    deck = deck_block().cut(place(ycyl(27.0, S.front - 0.5, S.front + 60.0), "out"))     # keep clear of the outer focus ring
    flange = stadium(S.plane, RF, 5.5)
    ears = cq.Workplane(rear_plane(S.plane)).pushPoints(EAR_PTS).circle(4.2).extrude(8.0).val()
    lock_boss = zcyl(5.2, -(rb + 2.5), -(rb - 1.0), 0, S.lock)
    env = fuse(tube, place(tube, "out"), web, deck, flange, ears, both(lock_boss)).cut(rear_half(S.plane, True))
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
    tools.append(cable_slot(10, zt + 0.1))                                     # cable exit: slot for four flat ribbons (sealed with silicone)
    return deck_features(cut(body, *tools))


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
    tools += [both(rev([(rc - 0.7, a), (rc + 1.0, a), (rc + 1.0, a + 1.0), (rc - 0.7, a + 1.0)])) for a in (S.rear + 2.0, S.rear + 4.2)]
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
    Rc, Rn, Rr, Rl = 25.4, 22.4, 24.4, 23.0                        # collar, neck, focus ring, lip (the real goggle's stepped objective)
    cap = rev([(15.0, sp), (18.65, sp), (18.65, sp + 1.5), (17.2, sp + 1.5), (17.2, sp + 4.1), (18.65, sp + 4.1), (18.65, g),
               (21.8, g), (21.8, f + 1.0), (Rc, f + 3.6), (Rc, f + 7.6), (Rn, f + 8.6), (Rn, f + 9.4), (Rr, f + 10.0), (Rr, f + 21.6),
               (Rn, f + 22.3), (Rn, f + 23.0), (Rl, f + 23.6), (Rl, cf - 1.2), (Rl - 1.2, cf), (19.5, cf), (rw, c1 + 0.6),
               (rw, c1), (rw + 0.7, c1), (rw + 0.7, w1), (rw, w1), (rw, w0),
               (14.6, w0), (14.6, w0 - 1.1), (13.0, w0 - 1.1), (13.0, w0), (12.4, w0), (12.4, w0 - 1.8), (14.0, w0 - 1.8),
               (19.6, w0 - 7.4), (19.6, f + 3.1), (15.0, f - 1.5)])
    tools = []
    for y0, y1, off in ((f + 10.6, f + 15.4, 0.0), (f + 16.2, f + 21.0, 15.0)):   # two rows of block teeth, the second row half a pitch on
        slot = box(-2.6, 2.6, y0, y1, Rr - 2.2, Rr + 2.0)
        tools += [slot.rotate(V(0, 0, 0), V(0, 1, 0), off + 30 * k) for k in range(12)]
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
    out["cap"] = (place(cap, ch), "tan")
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
    return box(P["slot_x0"] - grow, P["slot_x1"] + grow, S.wire_s - 2.2 - grow, S.wire_s + 2.2 + grow, z0, z1)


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
# electronics deck (pod-local)
# ----------------------------------------------------------------------------
def deck_dims():
    """the electronics deck on top of a pod (pod-local): a tray that is part of the pod body, with a lid"""
    x0, y0, w = DECK["x0"], S.deck_y0, DECK["wall"]
    xb0 = x0 + w + DECK["end"]                                 # where the Pi boards start
    x1 = xb0 + P["pi_l"] + DECK["end"] + w
    y1 = y0 + 2 * w + 0.5 + 2 * P["pi_w"] + DECK["strip"]
    zf = P["saddle_top"]                                       # top of the tray floor
    zb = zf + DECK["post"]                                     # underside of the Pi boards
    zi = zb + DECK["head"]                                     # underside of the lid
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, xb0=xb0, yA=S.deck_yA, zf=zf, zb=zb, zi=zi, ztop=zi + DECK["lid"],
                boss_x=(x0 + w + 4.0, x1 - w - 4.0))


def deck_outline(inset=0.0, z=0.0):
    """plan outline of the deck: a rectangle with rounded corners"""
    d, r = deck_dims(), DECK["corner"]
    return cq.Workplane("XY").workplane(offset=z).center((d["x0"] + d["x1"]) / 2, (d["y0"] + d["y1"]) / 2)         .rect(d["x1"] - d["x0"] - 2 * r, d["y1"] - d["y0"] - 2 * r).offset2D(r - inset)


def deck_prism(inset, z0, z1, taper=0.0):
    """straight prism from z0 to z1, or (taper in degrees) one that narrows downwards from z1 to z0"""
    if taper:
        return deck_outline(inset, z1).extrude(z0 - z1, taper=taper).val()
    return deck_outline(inset, z0).extrude(z1 - z0).val()


def pi_layout():
    """two Pi Zero 2 W per pod, long side across the pod, HDMI sockets facing each other across a strip.
    Returns (x origin, y origin, direction): a board point (u along the 65 mm side, w along the 30 mm side,
    sockets at w = 30) sits at x = xo + d*u, y = yo + d*w."""
    d = deck_dims()
    return [(d["xb0"], d["yA"], 1), (d["xb0"] + P["pi_l"], d["yA"] + 2 * P["pi_w"] + DECK["strip"], -1)]


def pi_box(lay, u0, u1, w0, w1, z0, z1):
    xo, yo, s = lay[:3]
    xs, ys = sorted((xo + s * u0, xo + s * u1)), sorted((yo + s * w0, yo + s * w1))
    return box(xs[0], xs[1], ys[0], ys[1], z0, z1)


def pi_holes(lay):
    """the two holes on the edge away from the sockets first, then the two beside the sockets"""
    xo, yo, s = lay[:3]
    ou, ow = (P["pi_l"] - P["pi_hole_l"]) / 2, (P["pi_w"] - P["pi_hole_w"]) / 2
    return [(xo + s * u, yo + s * w) for w in (ow, P["pi_w"] - ow) for u in (ou, P["pi_l"] - ou)]


def lid_screw_pts():
    """the lid is held by the outer two screws of each Pi board: its standoffs clamp the boards"""
    return [p for lay in pi_layout() for p in pi_holes(lay)[:2]]


def bridge_boss_pts():
    return [(x, S.wire_s) for x in deck_dims()["boss_x"]]


def deck_block():
    """added to the pod body before the bores are cut: tray, skirt down to the tube centre line, pad under the ribbon slot"""
    d = deck_dims()
    zs = DECK["skirt_z"]
    shell = fuse(deck_prism(0, zs, d["zi"]), deck_prism(0, DECK["lip_z"], zs, DECK["lip_deg"]))       # tray, and below it a lip that leans in towards the tubes
    shell = shell.cut(deck_prism(2.4, DECK["lip_z"] - 1.0, zs, DECK["lip_deg"]))                      # the lip is a 2.4 mm wall, hollow behind
    pad = box(P["slot_x0"] - 3.0, P["slot_x1"] + 3.0, S.wire_s - 6.0, S.wire_s + 6.0, 8.0, 21.0)
    return fuse(shell, pad)


def deck_features(body):
    """bay, posts, bosses and vents, cut into / added to the pod body"""
    d = deck_dims()
    zf, zb, zi, ztop, w = d["zf"], d["zb"], d["zi"], d["ztop"], DECK["wall"]
    body = cut(body, deck_prism(w, zf, zi + 1.0))
    posts, holes = [], []
    for lay in pi_layout():
        for hx, hy in pi_holes(lay):
            posts.append(zcyl(2.75, zf - 0.1, zb, hx, hy))
            holes.append(zcyl(P["m25_pilot"] / 2, zf - 1.3, zb + 0.1, hx, hy))
    for x, y in bridge_boss_pts():                                                  # the bridge plate screws into these
        posts.append(zcyl(4.2, zf - 0.1, ztop, x, y))
        holes.append(zcyl(P["m3_insert"] / 2, ztop - P["m3_insert_depth"], ztop + 0.1, x, y))
    body = cut(fuse(body, *posts), *holes)
    vents = [box(d["x1"] - w - 0.1, d["x1"] + 0.1, y - 1.1, y + 1.1, zi - 6.0, zi - 1.2) for y in [d["y0"] + 12.0 + 6.0 * k for k in range(10)]]   # outer side
    vents += [box(x - 1.1, x + 1.1, d["y0"] - 0.1, d["y0"] + w + 0.1, zi - 6.0, zi - 1.2) for x in [d["x0"] + 16.0 + 6.0 * k for k in range(9)]]    # rear
    return cut(body, *vents)


def build_lid():
    d = deck_dims()
    zb, zi, ztop = d["zb"], d["zi"], d["ztop"]
    lid = deck_outline(0, zi).extrude(DECK["lid"]).faces(">Z").chamfer(1.3).val()
    stand = [zcyl(2.6, zb + 1.45, zi + 0.1, x, y) for x, y in lid_screw_pts()]
    lid = fuse(lid, *stand)
    tools = [fuse(zcyl(P["m25_clear"] / 2, zb, ztop + 1, x, y), cq.Solid.makeCone(1.4, 2.6, 1.3, V(x, y, ztop - 1.25), V(0, 0, 1))) for x, y in lid_screw_pts()]
    tools += [zcyl(4.6, zi - 1, ztop + 1, x, y) for x, y in bridge_boss_pts()]
    tools.append(zcyl(2.5, zi - 1, ztop + 1, 18.0, S.wire_s + 10.0))                # 5 V lead from the bridge plate
    for y in (d["y0"] + 6.0, d["y1"] - 6.0):                                        # panel lines on the two strips the bridge leaves uncovered
        tools.append(box(d["x0"] + 12.0, d["x1"] - 12.0, y - 0.5, y + 0.5, ztop - 0.6, ztop + 1))
    return cut(lid, *tools)


def deck_assembly():
    """what sits in the deck of one pod (pod-local)"""
    d = deck_dims()
    zb, ztop = d["zb"], d["ztop"]
    ex, scr = {}, []
    lidp = set(lid_screw_pts())
    for i, lay in enumerate(pi_layout()):
        hp, z = pi_holes(lay), zb
        ex[f"pi_zero{i}"] = (cut(pi_box(lay, 0, P["pi_l"], 0, P["pi_w"], z, z + 1.4), *[zcyl(1.4, z - 1, z + 3, hx, hy) for hx, hy in hp]), "pcb")
        ex[f"pi_parts{i}"] = (fuse(pi_box(lay, 22, 34, 9, 21, z + 1.4, z + 2.8), pi_box(lay, 6.8, 18.0, 22.5, 30.5, z + 1.4, z + 4.7),
                                   pi_box(lay, 61.0, 65.5, 6.5, 23.5, z + 1.4, z + 2.7)), "chip")
        ex[f"pi_hdmi_plug{i}"] = (pi_box(lay, 5.4, 19.4, 30.5, 40.5, z + 0.2, z + 6.2), "blackwire")
        for p in hp:
            scr.append(orient(screw(2.5, 12, "csk"), (p[0], p[1], ztop), (0, 0, -1)) if p in lidp else orient(screw(2.5, 5), (p[0], p[1], z + 1.4), (0, 0, -1)))
    ex["deck_screws"] = (compound(*scr), "steel")
    return ex


# ----------------------------------------------------------------------------
# bridge plate (assembly frame)
# ----------------------------------------------------------------------------
def bridge_dims():
    d = deck_dims()
    z0 = d["ztop"]
    hw = P["ipd_max"] / 2 + d["boss_x"][1] + 14.5
    return dict(z0=z0, z1=z0 + BRIDGE["t"], yc=S.wire_s, hd=BRIDGE["depth"] / 2, hw=hw, zb1=z0 + BRIDGE["t"] + BRIDGE["block_h"])


def build_bridge(ipd):
    b = bridge_dims()
    z0, z1, yc, hd, hw, zt = b["z0"], b["z1"], b["yc"], b["hd"], b["hw"], b["zb1"]
    plate = cq.Workplane("XY").polyline([(-hw + 9, -hd), (hw - 9, -hd), (hw, -hd + 9), (hw, hd - 9), (hw - 9, hd), (-hw + 9, hd), (-hw, hd - 9), (-hw, -hd + 9)]).close() \
        .extrude(BRIDGE["t"]).faces(">Z").chamfer(1.4).faces("<Z").chamfer(0.8).val().translate(V(0, yc, z0))
    bw, yb0, yb1 = BRIDGE["block_w"] / 2, yc - hd - 9.0, yc + hd + 3.5
    block = cq.Workplane("XY").box(2 * bw, yb1 - yb0, zt - z1 + 1.0).edges("|Z").chamfer(3.5).faces(">Z").chamfer(3.0).val().translate(V(0, (yb0 + yb1) / 2, (z1 - 1.0 + zt) / 2))
    cheeks = [box(sgn * bw - 2.0, sgn * bw + 2.0, yc + 6.5, yc + hd - 1.0, z1 - 0.5, zt - 4.0) for sgn in (-1, 1)]     # ribs on the block sides
    tongue = cq.Workplane("XY").box(2 * bw, 10.0, BRIDGE["t"]).edges("|Z and <Y").chamfer(2.5).val().translate(V(0, yc - hd - 4.5, z0 + BRIDGE["t"] / 2))
    ze, re = z0 + 7.0, 6.5
    ends = [xcyl(re, *sorted((sgn * (hw - 11.0), sgn * (hw + 1.5))), yc, ze) for sgn in (-1, 1)]                       # dimmer (right) and power lead (left)
    lug = cq.Workplane("XZ").polyline([(-6.0, 0), (6.0, 0), (2.6, 9.0), (-2.6, 9.0)]).close().extrude(3.0).edges("|Y").fillet(1.0).val()
    lug = lug.cut(cq.Solid.makeCylinder(2.0, 5.0, V(0, 1.0, 5.0), V(0, -1, 0)))
    lugs = [lug.translate(V(sgn * (hw - 34.0), yc - hd + 5.0, z1 - 0.2)) for sgn in (-1, 1)]
    nose = cq.Workplane("XY").box(2 * bw, 9.0, zt - z0).edges("|Z and >Y").chamfer(3.5).faces(">Z").edges(">Y").chamfer(3.0).val().translate(V(0, yb1 - 4.5, (z0 + zt) / 2))
    body = fuse(plate, block, nose, tongue, *cheeks, *ends, *lugs)                               # the nose carries the infrared light, in front of the plate

    tools = []
    a, c, r = P["ipd_min"] / 2, P["ipd_max"] / 2, P["m3_clear"] / 2
    for sgn in (-1, 1):
        for px in deck_dims()["boss_x"]:                                                          # IPD slots, counterbored for the screw heads
            x0, x1 = sorted((sgn * (a + px), sgn * (c + px)))
            tools += [box(x0, x1, yc - r, yc + r, z0 - 1, z1 + 1), zcyl(r, z0 - 1, z1 + 1, x0, yc), zcyl(r, z0 - 1, z1 + 1, x1, yc)]
            tools += [box(x0, x1, yc - 3.2, yc + 3.2, z1 - 3.2, zt + 2), zcyl(3.2, z1 - 3.2, zt + 2, x0, yc), zcyl(3.2, z1 - 3.2, zt + 2, x1, yc)]
        for k in range(4):                                                                        # slanted ribs between the slots
            g = box(-1.1, 1.1, -11.0, 11.0, z1 - 0.9, z1 + 1).rotate(V(0, 0, 0), V(0, 0, 1), -sgn * 24)
            tools.append(g.translate(V(sgn * (38.0 + 8.5 * k), yc, 0)))
        tools += [xcyl(4.0, *sorted((sgn * (hw - 9.0), sgn * (hw + 1.6))), yc, ze)]               # pocket for the dimmer / the lead
    tools += [box(*sorted((sgn * 29.0, sgn * 71.0)), yc - 16.0, yc + 16.0, z0 - 1, z0 + 3.2) for sgn in (-1, 1)]   # weight pockets under the wings
    tools.append(box(-hw + 9.0, hw - 9.0, yc + 7.5, yc + 12.5, z0 - 1, z0 + 2.6))                 # wiring groove on the underside
    zl = z0 + 9.3
    tools += [ycyl(BRIDGE["led_r"] + 0.2, yb1 - 1.7, yb1 + 0.1, 0, zl), ycyl(2.0, yc - 6.0, yb1, 0, zl)]  # IR LED recess + its wires
    tools.append(box(-bw + 2.5, bw - 2.5, yc - hd + 4.0, yc - 5.0, z0 - 1, zt - 3.0))             # room for the LED driver, open below
    tools += [zcyl(P["m3_insert"] / 2, zt - 5.7, zt + 0.1, x, yb0 + 7.0) for x in (-7.0, 7.0)]    # mount shoe inserts
    bridge = cut(body, *tools)

    ex = {}
    ex["bridge"] = (bridge, "plate")
    ex["ir_led"] = (ycyl(BRIDGE["led_r"], yb1 - 1.65, yb1 - 0.15, 0, zl), "metal")
    knob = xcyl(5.6, hw + 1.9, hw + 11.0, yc, ze)
    flats = [box(hw + 3.0, hw + 12.0, -0.9, 0.9, 5.0, 7.0).rotate(V(0, 0, 0), V(1, 0, 0), 30 * k) for k in range(12)]
    ex["ir_dimmer_knob"] = (fuse(cut(knob, *[f.translate(V(0, yc, ze)) for f in flats]), xcyl(3.0, hw - 4.0, hw + 1.9, yc, ze)), "brass")
    ex["power_gland"] = (xcyl(5.6, -(hw + 9.0), -(hw + 1.9), yc, ze).cut(xcyl(2.2, -(hw + 10.0), -(hw + 1.0), yc, ze)), "black")
    ys = yb0 + 7.0
    base = cq.Workplane("XY").box(2 * bw - 3.0, 22.0, 2.5).edges("|Z").chamfer(1.5).val().translate(V(0, ys + 4.0, zt + 1.25))
    wedge = cq.Workplane("XZ").polyline([(-11.5, 0), (11.5, 0), (8.0, 9.5), (-8.0, 9.5)]).close().extrude(-16.0).edges("|Y").chamfer(0.8).val().translate(V(0, ys - 4.0, zt + 2.5))
    shoe = fuse(base, wedge)
    ex["mount_shoe_PLACEHOLDER"] = (cut(shoe, *[zcyl(P["m3_clear"] / 2, zt - 1, zt + 4, x, ys) for x in (-7.0, 7.0)], *[zcyl(3.0, zt + 2.5, zt + 14, x, ys) for x in (-7.0, 7.0)]), "shoe")
    ex["mount_screws_PLACEHOLDER"] = (compound(*[orient(screw(3.0, 6), (x, ys, zt + 2.5), (0, 0, -1)) for x in (-7.0, 7.0)]), "steel")
    scr = [orient(screw(3.0, 8), (sgn * (ipd / 2 + px), yc, z1 - 3.2), (0, 0, -1)) for sgn in (-1, 1) for px in deck_dims()["boss_x"]]
    ex["bridge_screws"] = (compound(*scr), "steel")
    return ex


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
    lid, dk = build_lid(), deck_assembly()
    pod = dict(body=body, module=module, core=core, fixed=fixed, podf=podf, lid=lid, deck=dk)
    parts = []                                           # (name, shape, material)
    for sign, tag in ((1, "R"), (-1, "L")):
        A = lambda s: to_asm(s, sign, ipd)
        parts += [(f"pod_body_{tag}", A(body), "tan"), (f"eyepiece_module_{tag}", A(module), "tan"), (f"pod_cover_{tag}", A(lid), "tan")]
        for k, (s, m) in dk.items():
            parts.append((f"{k}_{tag}", A(s), m))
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
    lid, dk = pod["lid"], pod["deck"]
    printed = dict(pod_body=body, eyepiece_module=module, objective_cap=build_cap(), core=core["core"][0],
                   bridge=br["bridge"][0], pod_cover=lid, **{f"lens_ring_{i + 1}": r for i, r in enumerate(rings)})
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
    # 6) electronics deck and bridge plate
    box_parts = {k: s for k, (s, m) in dk.items()}
    for k, s in box_parts.items():
        if k != "deck_screws":                          # the screws cut their own thread in the posts
            chk(f"{k}~body", s, body)
        chk(f"{k}~pod_cover", s, lid, tol=0.3 if k == "deck_screws" else 0.0)
    chk("pod_cover~body", lid, body)
    pk = [k for k in box_parts if k.startswith(("pi_zero", "pi_parts", "pi_hdmi"))]
    for i, a in enumerate(pk):
        for b in pk[i + 1:]:
            if a[-1] != b[-1]:
                chk(f"{a}~{b}", box_parts[a], box_parts[b])
    for k in ("ir_led", "ir_dimmer_knob", "power_gland"):
        chk(f"{k}~bridge", br[k][0], br["bridge"][0], tol=0.5 if k == "ir_led" else 0.0)
    for ch in ("in", "out"):
        chk(f"{ch}.cap~pod_cover", fixed[ch]["cap"][0], lid)
    # 7) IPD range
    full = fuse(body, module, fixed["in"]["cap"][0], fixed["out"]["cap"][0], lid)
    for test_ipd in (P["ipd_min"], P["ipd"], P["ipd_max"]):
        r, l = to_asm(full, 1, test_ipd), to_asm(full, -1, test_ipd)
        for nm in ("bridge", "ir_dimmer_knob", "power_gland"):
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
    c["HDMI plugs to the deck (walls, floor, posts, the other board)"] = min(
        [gap(s, body) for k, s in box_parts.items() if k.startswith("pi_hdmi")] + [gap(box_parts["pi_hdmi_plug0"], box_parts["pi_zero1"]), gap(box_parts["pi_hdmi_plug1"], box_parts["pi_zero0"])])
    c["Pi parts and plugs to the deck lid"] = min(gap(s, lid) for k, s in box_parts.items() if k.startswith(("pi_parts", "pi_hdmi")))
    c["deck to the objective caps"] = min(gap(fixed[ch]["cap"][0], fuse(body.intersect(deck_prism(-0.01, DECK["lip_z"] - 1, 60)).cut(both(ycyl(P["r_body"] + 0.9, 0, 400))), lid)) for ch in ("in", "out"))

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


COLORS = dict(plate=(0.78, 0.69, 0.52), brass=(0.75, 0.6, 0.25), hull=(0.13, 0.13, 0.14), tan=(0.74, 0.64, 0.47), tan2=(0.70, 0.60, 0.43), black=(0.08, 0.08, 0.09), glass=(0.65, 0.85, 0.95), oled=(0.15, 0.25, 0.7),
              pcb=(0.1, 0.45, 0.2), cam=(0.15, 0.15, 0.17), lensmetal=(0.1, 0.1, 0.11), white=(0.9, 0.9, 0.85), beige=(0.8, 0.75, 0.6),
              window=(0.45, 0.55, 0.8), metal=(0.3, 0.3, 0.32), shoe=(0.2, 0.2, 0.22), core=(0.2, 0.2, 0.22), chip=(0.07, 0.07, 0.08),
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
    stl = {
        "pod_body_R": rear_down(body), "pod_body_L": rear_down(body).mirror("YZ"),
        "eyepiece_module_R": rear_down(module).rotate(V(0, 0, 0), V(1, 0, 0), 180), "eyepiece_module_L": rear_down(module).rotate(V(0, 0, 0), V(1, 0, 0), 180).mirror("YZ"),
        "objective_cap_x4": up(build_cap()).rotate(V(0, 0, 0), V(1, 0, 0), 180),
        "core_x4": core["core"][0].rotate(V(0, 0, 0), V(0, 1, 0), 90),
        **{nm: up(sol) for nm, sol in zip(("lens_spacer_1_x4", "lens_spacer_2_x4", "lens_retainer_x4"),
                                          sorted(pod["fixed"]["in"]["lens_rings"][0].Solids(), key=lambda so: so.Center().y))},
        "bridge": br["bridge"][0].rotate(V(0, 0, 0), V(1, 0, 0), 180), "pod_cover_R": pod["lid"].rotate(V(0, 0, 0), V(1, 0, 0), 180),
        "pod_cover_L": pod["lid"].rotate(V(0, 0, 0), V(1, 0, 0), 180).mirror("YZ"),
    }
    for name, s in stl.items():
        s.exportStl(os.path.join(out, "stl", name + ".stl"), 0.02, 0.1)

    qty = dict(pod_body=2, eyepiece_module=2, objective_cap=4, core=4, bridge=1, pod_cover=2)
    shp = dict(pod_body=body, eyepiece_module=module, objective_cap=build_cap(), core=core["core"][0],
               bridge=br["bridge"][0], pod_cover=pod["lid"])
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
