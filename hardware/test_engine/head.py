#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test engine: cylinder head, valves, followers, camshafts, cam carrier and cam drive.

    python3 head.py [--write | --check] [--cad]
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import housing as H  # noqa: E402
import cylinder  # noqa: E402
import valvetrain as V  # noqa: E402
from housing import ALUMINUM, CORE, tapped  # noqa: E402
from parts import STEEL, cylx, cylz  # noqa: E402
from report import Report  # noqa: E402

SIDES = {"intake": 1, "exhaust": -1}


def load() -> dict:
    p = H.load()
    with open(os.path.join(HERE, "head.toml"), "rb") as f:
        p["hd"] = tomllib.load(f)
    c, B = p["cyl"]["chamber"], p["eng"]["geometry"]["bore"]
    p["roof"] = al = math.radians(c["roof_angle_deg"])
    p["fire"] = p["h"]["deck"] + c["gasket"]                      # the head's gasket face above the crank's axis
    p["seat"] = {n: (c[f"{n}_center"][1], (B / 2 - abs(c[f"{n}_center"][1])) * math.tan(al)) for n in SIDES}
    p["vx"] = {n: c[f"{n}_center"][0] for n in SIDES}
    return p


def put(p, s, side, x=0.0):
    """From a valve's own frame (x along the engine, y = u outward, z = w up the stem) to the head's."""
    y, z = p["seat"][side]
    s = s.rotate((0, 0, 0), (1, 0, 0), -math.degrees(p["roof"]))
    if SIDES[side] < 0:
        s = s.rotate((0, 0, 0), (0, 0, 1), 180)
    return s.translate((x, y, z))


def at(p, side, u, w):
    """(y, z) in the head's frame of a point in a valve's frame."""
    y, z = p["seat"][side]
    a, s = p["roof"], SIDES[side]
    return y + s * (u * math.cos(a) + w * math.sin(a)), z - u * math.sin(a) + w * math.cos(a)


def bar(a, b, d):
    import cadquery as cq
    a, b = cq.Vector(*a), cq.Vector(*b)
    return cq.Workplane(cq.Plane(origin=a, normal=b - a)).circle(d / 2).extrude((b - a).Length)


def box(x0, x1, y0, y1, z0, z1):
    import cadquery as cq
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def D(p, n):
    return p["eng"]["valves"][f"{n}_diameter"]


def whole(s, least):
    import cadquery as cq
    return cq.Workplane(obj=cq.Compound.makeCompound([x for x in s.solids().vals() if x.Volume() > least]))


# ---------------------------------------------------------------- head

def chamber(p):
    import cadquery as cq
    c, B, a = p["cyl"]["chamber"], p["eng"]["geometry"]["bore"], p["roof"]
    s = cq.Workplane("YZ").workplane(offset=-B).polyline([(-B / 2, 0), (B / 2, 0), (0, B / 2 * math.tan(a))]).close().extrude(2 * B)
    k = math.tan(math.radians(c["end_angle_deg"]))
    cone = cq.Workplane("XY").workplane(offset=c["end_height"]).circle(B / 2).workplane(offset=20 * k).circle(B / 2 - 20).loft().union(cylz(B, -2, c["end_height"]))
    return s.intersect(cylz(B, -1, 60)).intersect(cone).union(cylz(B, -2, 0.0))


def port(p, n, x, d, w0=0.0):
    """Up the valve's axis for 30, a ball at the bend, then out through the side ; the bend is where fea.py has it."""
    import cadquery as cq
    s = SIDES[n]
    y, z = at(p, n, 0, 30.0)
    t = math.radians(p["hd"]["ports"][f"{n}_deg"])
    e = (s * 110.0 - y) / (s * math.cos(t))
    return put(p, cylz(d, w0, 30.0), n, x).union(cq.Workplane("XY").sphere(d / 2).translate((x, y, z))).union(bar((x, y, z), (x, y + s * e * math.cos(t), z + e * math.sin(t)), d))


def port_bore(p, n):
    return D(p, n) * math.sqrt(p["cyl"]["cam"]["port_area_ratio"])


def injector_axis(p, d):
    q = p["hd"]["injector"]
    a = math.radians(q["angle_deg"])
    return (0.0, q["tip"][0] + d * math.cos(a), q["tip"][1] + d * math.sin(a))


def water(p, passages=True):
    """All coolant space of the head as one solid."""
    import cadquery as cq
    F, W, B, a = p["fea"]["head"], p["hd"]["water"], p["eng"]["geometry"]["bore"], p["roof"]
    half, low = F["jacket_half_width"], F["deck"] / math.cos(a)

    def under(rise):
        e = (B / 2 - half) * math.tan(a) + rise
        return cq.Workplane("YZ").workplane(offset=-50).polyline([(-half, -60), (half, -60), (half, e), (0, e + half * math.tan(a)), (-half, e)]).close().extrude(100)
    j = under(low + F["jacket_height"]).cut(under(low)).intersect(box(-60, 60, -60, 60, F["deck_outer"], 90))
    for n in SIDES:
        for s in (1, -1):
            j = j.cut(port(p, n, s * p["vx"][n], port_bore(p, n) + 2 * F["port_wall"], -8.0))
    px, py = p["cyl"]["chamber"]["plug_center"]
    j = j.cut(cylz(2 * F["plug_boss_radius"], -5, 90, px, py)).cut(cylz(p["hd"]["head"]["plug_socket"] + 7, p["hd"]["head"]["plug_seat"] - 4, 90, px, py))
    for sx in (1, -1):
        for sy in (1, -1):
            j = j.cut(cylz(2 * F["bolt_boss_radius"], -5, 90, sx * F["bolt"][0], sy * F["bolt"][1]))
    q = p["hd"]["injector"]
    j = j.cut(bar(injector_axis(p, -4), injector_axis(p, q["tip_length"]), q["tip_bore"] + 6)).cut(bar(injector_axis(p, q["tip_length"] - 3), injector_axis(p, 60), q["body_bore"] + 6))
    X, y0, y1 = W["divider"]
    t = W["divider_wall"]
    j = j.cut(box(-X, X, y0, y1, -5, 90).cut(box(-X + t, X - t, y0 + t, y1 - t, -5, 90)))
    b0, b1 = W["baffle"]
    j = j.cut(box(-60, -X + 0.5, b0, b1, -5, 90).cut(bar((-40.0, b0 - 1, 39.5), (-40.0, b1 + 1, 39.5), W["vent"])))        # with a bleed hole at the top
    j = whole(j, 1000.0)                                          # drop slivers between the port walls
    if not passages:
        return j
    c = F["passage_diameter"]
    zp = lambda y: (B / 2 - abs(y)) * math.tan(a) + F["passage_above_deck"] / math.cos(a)
    j = j.union(bar((0, F["passage_to"], zp(F["passage_to"])), (0, F["passage_from"], zp(F["passage_from"])), c))
    y0, y1 = F["intake_passage"]
    j = j.union(bar((0, y0, zp(y0)), (0, y1, zp(y1)), c))
    yc, (x0, x1) = F["cross_passage_y"], F["cross_passage_x"]
    L = p["hd"]["head"]["half_length"]
    for s in (1, -1):
        j = j.union(bar((s * x0, yc, zp(yc)), (s * x1, yc, zp(yc)), c))
        j = j.union(cylz(W["outlet"], W["outlet_z"] - 14, W["outlet_z"], s * W["riser_x"], W["outlet_y"]))
        j = j.union(bar((s * (W["riser_x"] - 4), W["outlet_y"], W["outlet_z"]), (s * (L + 1), W["outlet_y"], W["outlet_z"]), W["outlet"]))
        j = j.union(cylz(W["vent"], 38.0, W["outlet_z"], s * 40.0, W["outlet_y"]))
    for yi, zi, d in (W["inlet"], W["outer_outlet"]):
        j = j.union(bar((-L - 1, yi, zi), (-44.0, yi, zi), d))
    return whole(j, 1000.0)


FLANGE = {"intake": [(46.0, 65.0), (-46.0, 65.0), (46.0, 36.0), (-46.0, 36.0)], "exhaust": [(42.0, 65.0), (-42.0, 65.0), (42.0, 32.0), (-42.0, 32.0)]}

FLANGE_TOP = 76.0                                                 # the intake flange's face reaches up to here


def head_blank(p):
    import cadquery as cq
    q = p["hd"]["head"]
    L, W, T = q["half_length"], q["half_width"], q["half_width_top"]
    z0, z1 = q["shoulder"]
    e = [(-W, 0), (W, 0), (W, z0), (T, z0 + (T - W) * 0.7), (T, z1), (-T, z1), (-T, z0 + (T - W) * 0.7), (-W, z0)]
    return cq.Workplane("YZ").workplane(offset=-L).polyline(e).close().extrude(2 * L)


def seat_cone(p, n):
    """45 degree seat from the port's edge to the valve head's diameter, valve's own frame."""
    import cadquery as cq
    R, r = D(p, n) / 2 + 0.2, port_bore(p, n) / 2
    return cq.Workplane("XZ").polyline([(0, -4), (R, -4), (R, 0), (r, R - r), (0, R - r)]).close().revolve(360, (0, 0, 0), (0, 1, 0))


def bosses(p):
    """Metal round the lash adjusters where they come near the outside."""
    a, u = p["hd"]["adjuster"], p["hd"]["follower"]["pivot"][0]
    s = None
    for n in SIDES:
        for sx in (1, -1):
            b = put(p, cylz(a["diameter"] + 8, a["bottom"] - 4, a["bottom"] + 18, 0, u), n, sx * p["vx"][n])
            s = b if s is None else s.union(b)
        s = s.union(oil_feed(p, n, 18.0, 18.0, 0.0))               # and round the oil bore, which runs just inside the skin
    W = p["hd"]["head"]["half_width"]
    return s.cut(box(-60, 60, W, W + 20, 20, FLANGE_TOP))          # flat for the intake flange's gasket


def oil_feed(p, n, thread=8.8, bore=5.0, out=1.0):
    """Bore from the front face to the lash adjusters, with its G1/8 thread."""
    L = p["hd"]["head"]["half_length"]
    y, z = at(p, n, p["hd"]["follower"]["pivot"][0], 95.0)
    end = 30.0 if bore < 10 else -p["vx"][n]
    return bar((-L - out, y, z), (end, y, z), bore).union(bar((-L - out, y, z), (-L + 11, y, z), thread))


def water_threads(p, tip=0.0):
    """Tap drill, or tip mm wider, of the water's pipe threads: G1/2 in and out at the front, G1/4 for the inner space at both ends."""
    W, L = p["hd"]["water"], p["hd"]["head"]["half_length"]
    out = [bar((-L - 1, y, z), (-L + 13, y, z), 18.6 + tip) for y, z, _ in (W["inlet"], W["outer_outlet"])]
    return out + [bar((s * (L + 1), W["outlet_y"], W["outlet_z"]), (s * (L - 13), W["outlet_y"], W["outlet_z"]), 11.8 + tip) for s in (1, -1)]


def head(p, seats_done=False):
    """seats_done: valve seats filled and machined, as head_fea.py needs them; the drawing shows the grooves for the coating."""
    import cadquery as cq
    h = p["hd"]
    q, g, sp, ad, st = h["head"], h["guide"], h["spring"], h["adjuster"], h["seat"]
    L, z1 = q["half_length"], q["shoulder"][1]
    s = head_blank(p).union(bosses(p)).cut(chamber(p)).cut(water(p))
    s = s.cut(box(-q["cavity_half_length"], q["cavity_half_length"], -q["cavity_half_width"], q["cavity_half_width"], q["cavity_floor"], z1 + 1).edges("|Z").fillet(6.0))
    for n, side in SIDES.items():
        for sx in (1, -1):
            x = sx * p["vx"][n]
            s = s.cut(port(p, n, x, port_bore(p, n)))
            R = D(p, n) / 2 + st["clad_over"]
            if seats_done:
                s = s.cut(put(p, seat_cone(p, n), n, x))
            else:
                s = s.cut(put(p, cq.Workplane("XZ").polyline([(0, -4), (R, -4), (R, 0), (R - st["clad_depth"], st["clad_depth"]), (0, st["clad_depth"])]).close().revolve(360, (0, 0, 0), (0, 1, 0)), n, x))
            s = s.cut(put(p, cylz(g["outside"], 30, 80), n, x)).cut(put(p, cylz(sp["pocket"], sp["seat_w"], 130), n, x))
            s = s.cut(put(p, cylz(ad["diameter"], ad["bottom"], 130, 0, h["follower"]["pivot"][0]), n, x))
            y0, y1 = sorted((side * 56.0, side * 92.0))
            s = s.cut(box(x - 9.5, x + 9.5, y0, y1, z1 - 8.0, z1 + 1))                       # room for the follower
        s = s.cut(oil_feed(p, n))
        for x, z in FLANGE[n]:
            s = s.cut(tapped(CORE["M8"], (x, side * (q["half_width"] + 1), z), (0, -side, 0), 15.0))
    px, py = p["cyl"]["chamber"]["plug_center"]
    s = s.cut(cylz(p["cyl"]["chamber"]["plug_thread"] - 1.2, 0, 60, px, py)).cut(cylz(q["plug_socket"], q["plug_seat"], 100, px, py)).cut(cylz(q["plug_tube"], 60.0, 100, px, py))
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = sx * p["h"]["studs"][0], sy * p["h"]["studs"][1]
            s = s.cut(cylz(p["h"]["block"]["stud_hole"], -1, 200, x, y)).cut(cylz(q["washer"] + 1, q["cavity_floor"], 200, x, y))
        s = s.cut(tapped(18.6, (L + 1, sx * 32.0, q["cavity_floor"] + 9.8), (-1, 0, 0), 12.0))                # oil drain, G1/2
    i = h["injector"]
    s = s.cut(bar(injector_axis(p, -6), injector_axis(p, i["tip_length"] + 1), i["tip_bore"])).cut(bar(injector_axis(p, i["tip_length"]), injector_axis(p, 80), i["body_bore"]))
    for sx in (1, -1):
        s = s.cut(tapped(CORE["M6"], (sx * 19.0, q["half_width"] + 1, 13.0), (0, -1, 0), 15.0))               # injector clamp
    for x, y in p["h"]["block"]["dowels"]:
        s = s.cut(cylz(8.0, -1, 12.0, x, y))
    for t in water_threads(p):
        s = s.cut(t)
    for x, y, b in carrier_bolts(p):
        s = s.cut(tapped(CORE[b], (x, y, z1), (0, 0, -1), 20.0 if b == "M8" else 16.0))
    return cq.Workplane(obj=s.val().fix())


def carrier_bolts(p):
    k = p["hd"]["carrier"]
    a, b, c = k["bolt_x"]
    q = [(sx * x, sy * k["bolt_y"], "M8") for sy in (1, -1) for x, sx in ((a, 1), (b, 1), (b, -1))]
    return q + [(sx * c, sy * 28.0, "M6") for sx in (1, -1) for sy in (1, -1)]


# ---------------------------------------------------------------- valves, springs, followers

def valve(p, n):
    """Own frame, closed."""
    import cadquery as cq
    v, R = p["hd"]["valve"], D(p, n) / 2
    r, T = v["stem"] / 2, v["length"]
    m, f, k = v["margin"], v["seat_width"] + 0.8, v["tulip"]
    fr = R - f * math.sin(math.radians(45))
    # underside: from the seat's inner edge at 12 degrees, then a fillet into the stem
    z0 = m + f * math.cos(math.radians(45))
    t = math.radians(12)
    xf = r + k * (1 - math.sin(t))
    zf = z0 + (fr - xf) * math.tan(t)
    mid = (r + k * (1 - math.sin(math.radians(51))), zf + k * math.cos(t) - k * math.cos(math.radians(51)))
    s = (cq.Workplane("XZ").moveTo(0, 0).lineTo(R, 0).lineTo(R, m).lineTo(fr, z0).lineTo(xf, zf).threePointArc(mid, (r, zf + k * math.cos(t)))
         .lineTo(r, T - 0.6).lineTo(r - 0.6, T).lineTo(0, T).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    gz = T - v["groove"]
    s = s.cut(cylz(20, gz - 1.0, gz + 1.0).cut(cylz(2 * r - 1.2, gz - 2, gz + 2)))
    if n == "exhaust":
        s = s.cut(cylz(v["sodium_bore"], 9.0, T - 18.0))
    return s


def spring_body(p, lift=0.0):
    s = p["hd"]["spring"]
    z = s["seat_w"] + s["washer"]
    return cylz(s["mean"] + s["wire"], z, z + s["installed"] - lift).cut(cylz(s["mean"] - s["wire"], 0, 200))


def retainer(p):
    import cadquery as cq
    s, v = p["hd"]["spring"], p["hd"]["valve"]
    z = s["seat_w"] + s["washer"] + s["installed"]                # its underside, on the spring
    t = cylz(28.0, z, z + 2.4).union(cylz(18.0, z - 2.0, z + 3.4))
    cone = cq.Workplane("XY").workplane(offset=z - 3).circle(4.3).workplane(offset=8.0).circle(5.4).loft()
    return t.cut(cone)


def keepers(p):
    """Both halves, drawn as one ring."""
    import cadquery as cq
    s, v = p["hd"]["spring"], p["hd"]["valve"]
    z = s["seat_w"] + s["washer"] + s["installed"]
    cone = cq.Workplane("XY").workplane(offset=z - 2).circle(4.3 + 1.1 / 8).workplane(offset=5.4).circle(4.3 + 1.1 * 6.4 / 8).loft()
    return cone.cut(cylz(v["stem"], 0, 200)).union(cylz(v["stem"] + 1, v["length"] - v["groove"] - 0.9, v["length"] - v["groove"] + 0.9).cut(cylz(v["stem"] - 1.0, 0, 200)))


def spring_seat(p):
    s, g = p["hd"]["spring"], p["hd"]["guide"]
    return cylz(30.4, s["seat_w"], s["seat_w"] + s["washer"]).union(cylz(s["mean"] - s["wire"] - 0.4, s["seat_w"], s["seat_w"] + 4.0)).cut(cylz(g["outside"] + 0.6, 0, 200))


def guide(p):
    g, v = p["hd"]["guide"], p["hd"]["valve"]
    s = cylz(g["outside"], g["bottom"], g["top"]).faces("<Z").edges().chamfer(1.5, 1.0).faces(">Z").edges().chamfer(0.8)
    return s.cut(cylz(v["stem"] + g["clearance"], 0, 200))


def follower(p, lift=0.0):
    """Body without roller, valve's frame."""
    import cadquery as cq
    h = p["hd"]
    f, T = h["follower"], h["valve"]["length"]
    pu, pw = f["pivot"]
    ru, rw, R, W = f["roller_u"], f["roller_w"], f["roller_radius"], f["width"]
    side = [(-5.0, T + 1.2), (-5.0, T + 6.0), (3.0, rw + 5.0), (ru, rw + 6.2), (pu - 7, pw + 6.0), (pu + 3.5, pw + 6.0), (pu + 6.0, pw + 3.0), (pu + 6.0, pw - 0.5), (pu - 6.5, pw - 0.5), (ru + 5, rw - 5.8), (ru - 5, rw - 5.8), (4.0, T + 1.2)]
    s = cq.Workplane("YZ").workplane(offset=-W / 2).polyline(side).close().extrude(W)
    pad = cylx(2 * f["pad_radius"], -W / 2, W / 2, 0, T + f["pad_radius"]).intersect(box(-20, 20, -4.5, 4.5, T - 1, T + 5))
    s = s.union(pad)
    s = s.cut(box(-f["roller_width"] / 2 - 0.3, f["roller_width"] / 2 + 0.3, ru - R - 0.8, ru + R + 0.8, rw - 40, rw + 40)).cut(cylx(6.0, -20, 20, ru, rw))
    s = s.cut(cq.Workplane("XY").sphere(4.0).translate((0, pu, pw))).cut(cylz(8.0, pw - 20, pw, 0, pu))
    s = s.cut(cylz(1.6, pw, pw + 20, 0, pu))
    return turned(p, s, lift)


def roller(p, lift=0.0):
    f = p["hd"]["follower"]
    s = cylx(2 * f["roller_radius"], -f["roller_width"] / 2, f["roller_width"] / 2, f["roller_u"], f["roller_w"])
    return turned(p, s, lift)


def turned(p, s, lift):
    if not lift:
        return s
    f = p["hd"]["follower"]
    a = float(V.follower(p["hd"], lift)[0])
    u, w = f["pivot"]
    return s.rotate((0, u, w), (1, u, w), math.degrees(a))


def adjuster(p):
    import cadquery as cq
    a, (u, w) = p["hd"]["adjuster"], p["hd"]["follower"]["pivot"]
    return cylz(a["diameter"], a["bottom"], a["top"], 0, u).union(cylz(6.0, a["top"], w, 0, u)).union(cq.Workplane("XY").sphere(3.98).translate((0, u, w)))


# ---------------------------------------------------------------- camshafts, carrier, covers

def cam_z(p, n):
    y, z = V.cams_at(p)[n]
    return y, z - p["fire"]


def lobe(p, n, x):
    """Around the cam's axis, full lift pointing up."""
    import cadquery as cq
    w = p["hd"]["camshaft"]["lobe_width"]
    a, r = V.polar(V.profile(p, n), 2.0)
    # the table's angle is positive toward the side that opens the valve; both camshafts turn the same way
    pts = [(-R * math.sin(math.radians(t)), R * math.cos(math.radians(t))) for t, R in zip(a[:-1], r[:-1])]
    return cq.Workplane("YZ").workplane(offset=x - w / 2).spline(pts, periodic=True).close().extrude(w)


def camshaft(p, n):
    """Around its own axis, lobes pointing up, x as installed."""
    h = p["hd"]
    k, c, L = h["camshaft"], h["carrier"], h["head"]["half_length"]
    s = cylx(k["core"], -L, L)
    for x0, x1 in ((-L + 0.075, -c["end_block"]), (-c["center_half"], c["center_half"]), (c["end_block"], L - 0.075)):
        s = s.union(cylx(k["journal"], x0, x1).edges().chamfer(0.5))
    for sx in (1, -1):
        s = s.union(lobe(p, n, sx * p["vx"][n]))
    s = s.union(cylx(k["nose"], k["hub_seat_from"], -L + 1)).union(cylx(k["hub_seat"], k["end"], k["hub_seat_from"]).faces("<X").edges().chamfer(1.0))
    s = s.cut(cylx(k["oil_bore"], -L + 8, L + 1)).cut(cylx(10.2, k["end"] - 1, k["end"] + 28))
    for x in (-52.0, 0.0, 52.0):
        s = s.cut(cylz(3.0, 0, 40, x, 0))
    return s.cut(box(k["end"] + 2, k["end"] + 24, -4, 4, k["hub_seat"] / 2 - 4, 40))


def carrier(p):
    h = p["hd"]
    q, k, c = h["head"], h["camshaft"], h["carrier"]
    L, W, z0, z1, t = q["half_length"], q["half_width_top"], q["shoulder"][1], c["top"], c["wall"]
    s = box(-L, L, -W, W, z0, z1).edges("|Z").fillet(6.0).cut(box(-L + t, L - t, -c["side_inner"], c["side_inner"], z0 - 1, z1 + 1).edges("|Z").fillet(6.0))
    for n, sd in SIDES.items():
        y, z = cam_z(p, n)
        R = k["journal"] / 2 + c["housing_wall"]
        y0, y1 = sorted((sd * c["block_inner"], sd * (W - 1)))
        for x0, x1 in ((-L + 1, -c["end_block"]), (c["end_block"], L - 1)):
            s = s.union(box(x0, x1, y0, y1, z0, z + R))
        a, b = sorted((sd * 63.0, sd * (W - 1)))
        s = s.union(box(-c["center_half"], c["center_half"], a, b, z0, z)).union(cylx(2 * R, -c["center_half"], c["center_half"], y, z).union(box(-c["center_half"], c["center_half"], *sorted((y, sd * (W - 1))), z - 10, z + R)))
    s = s.intersect(box(-L, L, -W, W, z0, z1).edges("|Z").fillet(6.0))
    for n, sd in SIDES.items():
        y, z = cam_z(p, n)
        s = s.cut(cylx(k["journal"], -100, 100, y, z))
        for sx in (1, -1):
            for a, b in plate_bolts(p, n):
                s = s.cut(tapped(CORE["M6"], (sx * L, a, b), (-sx, 0, 0), 14.0))
        # adjusters and followers stand up into the carrier
        for sx in (1, -1):
            x = sx * p["vx"][n]
            a, b = sorted((sd * 50.0, sd * 93.0))
            s = s.cut(box(x - 9.5, x + 9.5, a, b, z0 - 1, z0 + 16))
    for x, y in ((sx * F, sy * G) for sx in (1, -1) for sy in (1, -1) for F, G in [p["h"]["studs"]]):       # stud tops
        s = s.cut(cylz(27.0, z0 - 1, z0 + 4, x, y))
    for x, y, b in carrier_bolts(p):
        s = s.cut(cylz(9.0 if b == "M8" else 6.6, 0, 200, x, y))
        if b == "M8":
            s = s.cut(cylz(c["head_bore"][0], z1 - c["head_bore"][1], z1 + 1, x, y))
    for x, y in lid_bolts(p):
        s = s.cut(tapped(CORE["M6"], (x, y, z1), (0, 0, -1), 14.0))
    return s


def plate_bolts(p, n):
    y, z = cam_z(p, n)
    r = 27.0
    return [(y + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))) for a in (35, 145, 215, 325)]


def lid_bolts(p):
    q = p["hd"]["head"]
    y = q["half_width_top"] - 6.5
    return [(sx * x, sy * y) for x in p["hd"]["carrier"]["lid_bolt_x"] for sx in (1, -1) for sy in (1, -1)] + [(sx * (q["half_length"] - 4.0), sy * 10.0) for sx in (1, -1) for sy in (1, -1)]


def lid(p):
    q, c = p["hd"]["head"], p["hd"]["carrier"]
    L, W, z = q["half_length"], q["half_width_top"], c["top"]
    s = box(-L, L, -W, W, z, z + 10).edges("|Z").fillet(6.0)
    px, py = p["cyl"]["chamber"]["plug_center"]
    s = s.cut(cylz(q["plug_tube"] + 0.2, 0, 300, px, py)).cut(cylz(q["plug_tube"] + 4.6, z + 3, z + 6.6, px, py).cut(cylz(q["plug_tube"], 0, 300, px, py)))
    for x, y in lid_bolts(p) + [(x, y) for x, y, b in carrier_bolts(p) if b == "M6"]:
        s = s.cut(cylz(6.6, 0, 300, x, y))
    return s.cut(cylz(24.1, 0, 300, 30, 50)).cut(cylz(24.1, 0, 300, 30, -50))            # oil filler and breather, G3/4


def end_plate(p, n, front=True):
    """Holds a camshaft lengthwise; the front one carries the oil seal, the rear one feeds oil. Around the cam's axis."""
    import cadquery as cq
    L, k = p["hd"]["head"]["half_length"], p["hd"]["camshaft"]
    sd = SIDES[n]
    x0, x1 = (-L - 10, -L) if front else (L, L + 12)
    s = cylx(66.0, x0, x1).intersect(cq.Workplane("XY").box(400, 55.0, 56.0))
    y, z = cam_z(p, n)
    for a, b in plate_bolts(p, n):
        s = s.cut(cylx(6.6, -100, 100, a - y, b - z))
    if front:
        return s.cut(cylx(42.0, x0 - 1, x0 + 7)).cut(cylx(k["nose"] + 4, -100, 0))
    return s.cut(cylx(k["oil_bore"], x0 - 1, x0 + 4)).cut(cylx(8.8, x1 - 9, x1 + 1)).cut(cylx(4.0, 0, 200))


def plug_tube(p):
    q, c = p["hd"]["head"], p["hd"]["carrier"]
    x, y = p["cyl"]["chamber"]["plug_center"]
    return cylz(q["plug_tube"], 60.0, c["top"] + 14.0, x, y).cut(cylz(q["plug_tube"] - 4, 0, 300, x, y))


# ---------------------------------------------------------------- cam drive

def toothed(p, teeth, x0, x1, bore):
    """Pulley ring; the tooth form is bought with the belt, drawn here as a plain round groove."""
    import cadquery as cq
    d = p["hd"]["cam_drive"]
    r = d["pitch"] * teeth / 2 / math.pi
    s = cylx(2 * r - 1.37, x0, x1)
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        s = s.cut(cylx(5.2, x0 - 1, x1 + 1, (r - 1.2) * math.sin(a), (r - 1.2) * math.cos(a)))
    return s.cut(cylx(bore, x0 - 1, x1 + 1)) if bore else s


def crank_pulley(p):
    """Replaces the front sleeve: seal seat and belt pulley in one piece. In place on the crank's axis."""
    d, k, f = p["hd"]["cam_drive"], p["crank"], p["h"]["front_cover"]
    e = k["pin_length"] / 2 + k["web"] + k["main_length"] + k["nose_length"]
    x1 = p["h"]["gears"]["face"][0]
    a, b = d["plane"] - d["pulley_width"] / 2, d["plane"] + d["pulley_width"] / 2
    s = toothed(p, d["crank_teeth"], a, b, 0).union(cylx(f["seal"][0], b, x1)).union(cylx(70.0, b - 1.0, b + 1.5)).union(cylx(70.0, a - 2.0, a))
    return s.cut(cylx(k["nose_diameter"], -e - 1.0, 0)).cut(cylx(17.0, -300, 0)).cut(cylx(32.0, -300, -e - 13.0))


def cam_pulley(p):
    d = p["hd"]["cam_drive"]
    a, b = d["plane"] - d["pulley_width"] / 2, d["plane"] + d["pulley_width"] / 2
    s = toothed(p, d["cam_teeth"], a, b, 0).cut(cylx(98.0, a - 1, a + 14)).cut(cylx(98.0, b - 4, b + 1)).cut(cylx(56.0, -300, 0))
    import cadquery as cq
    r, g = 38.0, d["adjust_deg"]
    for i in range(6):                                            # curved slots
        for j in range(-6, 7):
            t = math.radians(60 * i + j * g / 6)
            s = s.cut(cylx(6.6, -300, 0, r * math.sin(t), r * math.cos(t)))
    return s


def cam_hub(p):
    d, k = p["hd"]["cam_drive"], p["hd"]["camshaft"]
    a = d["plane"] - d["pulley_width"] / 2 + 14                   # the pulley's web starts here
    b = d["plane"] + d["pulley_width"] / 2 - 4
    s = cylx(96.0, b, b + 8.0).union(cylx(56.0, a, b)).union(cylx(40.0, k["end"] - 1.0, k["hub_seat_from"]))
    s = s.cut(cylx(k["hub_seat"], k["end"], 0)).cut(cylx(k["nose"] + 1, k["hub_seat_from"], 0)).cut(cylx(13.0, -300, 0))
    for i in range(6):
        t = math.radians(60 * i)
        s = s.cut(cylx(CORE["M6"], -300, 0, 38 * math.sin(t), 38 * math.cos(t)))
    return s.cut(box(k["end"], k["hub_seat_from"], -4, 4, 0, k["hub_seat"] / 2 + 3.3))


BRACKET_BOLTS = [(sy * 35.0, z) for sy in (1, -1) for z in (145.0, 195.0)]       # y, z above the crank, in the block's front face


def tensioner_bracket(p):
    """Bolts to the front of the cylinder block and carries the tensioner in the belt's plane. In the engine's frame."""
    b, d = V.belt(p), p["hd"]["cam_drive"]
    y, z = b["tensioner"]
    X = -p["h"]["block"]["size"][0] / 2
    s = box(X - 14, X, -48, 62, 132, 208).edges("|X").fillet(10.0)
    s = s.union(cylx(44.0, d["plane"] + 14, X - 13, y, z)).cut(cylx(CORE["M10"], -300, d["plane"] + 14 + 26, y, z))
    for a, c in BRACKET_BOLTS:
        s = s.cut(cylx(9.0, -300, 0, a, c)).cut(cylx(15.0, -300, X - 6, a, c))
    return s


PARTS = {"cylinder_head": head, "head_water": water, "valve_intake": lambda p: valve(p, "intake"), "valve_exhaust": lambda p: valve(p, "exhaust"), "valve_guide": guide, "spring_retainer": retainer, "spring_seat": spring_seat,
         "follower": follower, "camshaft_intake": lambda p: camshaft(p, "intake"), "camshaft_exhaust": lambda p: camshaft(p, "exhaust"), "cam_carrier": carrier, "cam_lid": lid, "plug_tube": plug_tube,
         "cam_plate_front": lambda p: end_plate(p, "intake"), "cam_plate_rear": lambda p: end_plate(p, "intake", False), "crank_pulley": crank_pulley, "cam_pulley": cam_pulley, "cam_hub": cam_hub, "tensioner_bracket": tensioner_bracket}


# ---------------------------------------------------------------- checks

def water_flow(p) -> dict:
    """Flow and pressure drop with the passages at the speed fea.py assumes. Water and glycol at 98 C."""
    F, W = p["fea"]["head"], p["hd"]["water"]
    d, v, rho, mu, cp = F["passage_diameter"] / 1e3, W["speed"], 1015.0, 0.7e-3, 3700.0
    x0, x1 = F["cross_passage_x"]
    longest = max(abs(F["passage_from"] - F["passage_to"]), F["intake_passage"][1] - F["intake_passage"][0], x1 - x0) / 1e3
    Re = rho * v * d / mu
    f = 0.25 / math.log10(0.02e-3 / d / 3.7 + 5.74 / Re ** 0.9) ** 2          # printed skin, 20 um rough
    drop = (1.5 + f * longest / d) * rho * v * v / 2
    q = 4 * math.pi / 4 * d * d * v
    out = outer_flow(p)
    past = 2 * math.pi / 4 * (W["vent"] / 1e3) ** 2 * math.sqrt(2 * drop / rho / 2.5)
    return dict(litres=(q + past) * 6e4, drop=drop / 1e3, rise=W["heat_kw"] * 1e3 / ((q + past + W["outer_flow"] / 6e4) * rho * cp), outer=out, past=past / (q + past), Re=Re)


def outer_flow(p) -> dict:
    """Water's speed and film coefficient where the outer space's path is narrowest, from cuts through the drawn space."""
    import cadquery as cq
    W, rho, mu, k, Pr = p["hd"]["water"], 1015.0, 0.7e-3, 0.41, 6.3
    s = max(water(p, False).solids().vals(), key=lambda x: x.Volume())
    S = cq.Workplane(obj=s)
    out = {}
    for n, slab in (("front, beside the exhaust port", box(-60, -20, -18.05, -17.95, 0, 60)), ("under the exhaust ports", box(-0.05, 0.05, -60, -18, 0, 60)), ("rear", box(20, 60, -0.05, 0.05, 0, 60)), ("under the intake ports", box(-0.05, 0.05, 16, 60, 0, 60))):
        cut = [x for x in S.intersect(slab).solids().vals()]
        A = sum(x.Volume() for x in cut) / 0.1
        ax = 0 if "under" in n else 1
        rim = (sum(f.Area() for x in cut for f in x.Faces() if abs(f.normalAt().toTuple()[ax]) < 0.9)) / 0.1
        dh = 4 * A / rim / 1e3
        v = W["outer_flow"] / 6e4 / (A * 1e-6)
        Re = rho * v * dh / mu
        out[n] = dict(area=A, speed=v, film=0.023 * Re ** 0.8 * Pr ** 0.4 * k / dh)
    return out


def drive(p) -> dict:
    """Belt forces from the cams' torque and from the crank's uneven turning."""
    import numpy as np
    k, d = p["cyl"]["cam"], p["hd"]["cam_drive"]
    worst = 0.0
    deg = np.arange(0, 720, 1.0)
    for rpm in (800.0, 7000.0):
        T = np.zeros(720)
        for n in SIDES:
            q = V.profile(p, n)
            t = V.loads(p, n, rpm, q)["torque"] * 2
            mid = (k[f"{n}_open"] + k[f"{n}_close"]) / 2
            b = (deg - mid + 360) % 720 - 360
            T += np.interp(np.radians(b / 2), q["b"], t)
        worst = max(worst, float(np.abs(T).max()))
    J = sum(H.inertia(s.val()) * r for s, r in ((cam_pulley(p), ALUMINUM / STEEL), (cam_hub(p), 1.0), (camshaft(p, "intake"), 1.0)))
    g = p["eng"]["geometry"]
    acc = p["fea"]["load"]["peak_bar"] / 10 * math.pi / 4 * g["bore"] ** 2 * g["stroke"] / 2 * 0.75 / 1e3 / p["cyl"]["test_engine"]["flywheel_kgm2"] / 2
    cam = worst + 2 * J * acc
    b = V.belt(p)
    pull = cam / (b["rc"] / 1e3)
    return dict(b, cam_torque=worst, cam_total=cam, inertia=J, pull=pull, tight=d["pretension"] + pull, crank_torque=cam / 2)


def run(p) -> Report:
    import head_clash as K
    r = Report("Test engine: cylinder head, valves and cam drive")
    h, cy = p["hd"], p["cyl"]
    v, S = cy["valvetrain"], V.spring(p)
    q, f, k, W, d = h["head"], h["follower"], h["camshaft"], h["water"], h["cam_drive"]
    w = K.walls(p)
    ports = w.pop(("ports", "water"))
    pair, thin = min(w.items(), key=lambda x: x[1])
    r.limit("Head: metal between cooling passages and ports", ports, 1.5, "mm", "min", ".2f")
    r.limit("Head: thinnest metal anywhere else", thin, 2.0, "mm", "min", ".2f")
    r.limit("Moving parts that share space through a turn of the cams, rollers aside", sum(x for n, x in K.overlaps(p, 24) if n != "cam lobes and rollers"), 1.0, "mm³")
    fits = [K.lobe_fit(p, n) for n in SIDES]
    r.limit("Cam lobes: farthest off the roller's path", max(max(x) for x in fits), 0.02, "mm", "max", ".3f")
    r.limit("Cam drive against the engine: shared space", sum(x for _, x in K.drive_overlaps(p)), 1.0, "mm³")
    fl = water_flow(p)
    r.limit("Head's coolant: warms by", fl["rise"], W["rise_max_c"], "°C", "max", ".1f")
    r.limit("Head's coolant: pressure lost in the passages", fl["drop"], W["drop_max_kpa"], "kPa")
    r.limit("Head's coolant: slowest stretch of the outer space", min(x["speed"] for x in fl["outer"].values()), W["speed_min"], "m/s", "min", ".1f")
    st = p["eng"]["structure"]
    r.limit("Head: pressure under the stud washers", p["j"]["stud"]["clamp_kn"] * 1e3 / (math.pi / 4 * (q["washer"] ** 2 - p["h"]["block"]["stud_hole"] ** 2)), q["bearing_max"], "MPa")
    r.limit("Valve springs: rate against the one the design needs", abs(S["rate"] / v["spring_rate_n_mm"] - 1) * 100, 2.0, "%", "max", ".1f")
    r.limit("Valve springs: gap left before the coils touch, 1 mm of overtravel", S["open"] - S["solid"] - 1.0, h["spring"]["solid_gap_min"], "mm", "min", ".1f")
    r.limit("Valve springs: shear stress against half the wire's strength", S["tau_max"], h["spring"]["tensile"] / 2, "MPa")
    top = p["eng"]["target"]["speed_max_rpm"]
    r.limit("Valve springs: natural frequency over cam frequency", S["freq"] / (top / 120), h["spring"]["order_min"], "", "min", ".1f")
    P = {n: V.profile(p, n) for n in SIDES}
    for n in SIDES:
        L = V.loads(p, n, v["control_speed_rpm"], P[n])
        ok = L["need"] > 1
        r.limit(f"{n.capitalize()} valve: spring force over inertia at {v['control_speed_rpm']:,.0f} rpm", float((L["spring"][ok] / L["need"][ok]).min()), v["spring_margin_min"], "", "min", ".2f")
        r.limit(f"{n.capitalize()} valve train: mass at the valve", V.moving_mass(p, n), v[f"{n}_mass_g"], "g")
    c_ = p["cyl"]
    worst = min(cylinder.piston_gap(c_, "intake", -2 * d["adjust_deg"] - 15.0), cylinder.piston_gap(c_, "exhaust", 2 * d["adjust_deg"] + 15.0))
    r.limit("Valves to piston, slots at their end and the belt one tooth wrong", worst, 0.8, "mm", "min", ".1f")
    runs = [V.loads(p, n, s, P[n]) for n in SIDES for s in (800.0, top, v["control_speed_rpm"])]
    r.limit("Cam and roller: contact pressure", max(float(x["hertz"].max()) for x in runs), k["hertz_max"], "MPa")
    r.limit("Cam lobes: tightest hollow curve, for the grinding wheel", min(float(-x["radius"][x["radius"] < 0].max()) for x in P.values()), k["concave_radius_min"], "mm", "min", ".1f")
    r.limit("Follower: sliding on the valve's tip", max(float(x["pad"].max() - x["pad"].min()) for x in P.values()), 0.6, "mm", "max", ".2f")
    r.limit("Lash adjusters: load", max(float(x["pivot"].max()) for x in runs), f["pivot_load_max"], "N")
    D_ = drive(p)
    r.limit("Belt: strands off tangent to the pulleys", D_["off_tangent"], 0.001, "mm", "max", ".4f")
    r.limit("Belt: tension on the tight side", D_["tight"], d["belt_max"], "N")
    teeth = min(D_["wrap"][0] / 2 / math.pi * d["crank_teeth"], *(D_["wrap"][i] / 2 / math.pi * d["cam_teeth"] for i in (2, 3)))
    r.limit("Belt: fewest teeth in mesh on a pulley", teeth, d["wrap_teeth_min"], "", "min", ".1f")
    slip = d["crank_bolt_clamp"] * d["friction"] * 0.025
    r.limit("Crank pulley: grip of its bolt over the drive's torque", slip / D_["crank_torque"], d["slip_safety"], "", "min", ".1f")
    over = abs(d["plane"]) - (q["half_length"] + h["carrier"]["end_block"]) / 2
    M = (d["pretension"] + D_["tight"]) * over
    r.limit("Camshaft nose: bending stress from the belt, stress factor 2.5", 2.5 * M / (math.pi * k["nose"] ** 3 / 32), 250.0, "MPa")
    face = q["half_length"] - h["carrier"]["end_block"]
    span = 2 * (q["half_length"] + h["carrier"]["end_block"]) / 2
    r.limit("Front cam bearing: pressure from the belt", (d["pretension"] + D_["tight"]) * (over + span) / span / (face * k["journal"]), 5.0, "MPa", "max", ".1f")
    c = V.cams_at(p)
    g = lambda s, rho=ALUMINUM: f"{s.val().Volume() * rho:.2f}"
    r.table(["result", "value"], [
        ["Head, printed", f"{g(head(p))} kg"], ["Cam carrier, lid", f"{g(carrier(p), 2.8e-6)}, {g(lid(p))} kg"], ["Camshafts: intake, exhaust", f"{g(camshaft(p, 'intake'), STEEL)}, {g(camshaft(p, 'exhaust'), STEEL)} kg"],
        ["Valves: intake, exhaust without sodium", f"{V.valve_mass(p, 'intake'):.0f}, {V.valve_mass(p, 'exhaust'):.0f} g"],
        ["Camshafts from the crank's axis (y, z): intake, exhaust", f"({c['intake'][0]:.3f}, {c['intake'][1]:.3f}), ({c['exhaust'][0]:.3f}, {c['exhaust'][1]:.3f}) mm"],
        ["Cam lift: intake, exhaust", ", ".join(f"{V.polar(P[n])[1].max() - k['base_radius']:.2f}" for n in SIDES) + " mm"],
        ["Head's coolant", f"{W['outer_flow']:.0f} L/min through the outer space; {fl['litres']:.0f} L/min to the inner one, {fl['past'] * 100:.0f} % of it past the passages through the vents"],
        ["Largest torque of both camshafts together", f"{D_['cam_torque']:.0f} Nm, {D_['cam_total']:.0f} Nm with the crank's uneven turning"],
        ["Belt", f"{d['belt_teeth']} teeth of {d['pitch']:.0f} mm, {d['belt_width']:.0f} mm wide; tensioner's center at y {D_['tensioner'][0]:.1f}, z {D_['tensioner'][1]:.0f} mm"]])
    return r


def write_lobes(p) -> None:
    with open(os.path.join(HERE, "out", "cam_lobes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["degrees from the lobe's center; positive side opens the valve", "intake radius mm", "exhaust radius mm"])
        a, i = V.polar(V.profile(p, "intake")); e = V.polar(V.profile(p, "exhaust"))[1]
        for x, y, z in zip(a, i, e):
            w.writerow([f"{x:.0f}", f"{y:.4f}", f"{z:.4f}"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    p = load()
    code = run(p).finish("hardware/test_engine/head.py", "docs/test-engine-head.md", "write" if a.write else "check" if a.check else None)
    if a.cad:
        import cadquery as cq
        write_lobes(p)
        for n, fn in PARTS.items():
            s = fn(p)
            if not s.val().isValid() or len(s.solids().vals()) != 1:
                print(f"error: {n} is not one sound solid: {len(s.solids().vals())}"); code = 1
            cq.exporters.export(cq.Workplane(obj=s.val()), os.path.join(HERE, "out", f"{n}.step"))
    return code


if __name__ == "__main__":
    sys.modules["head"] = sys.modules["__main__"]                 # head_clash and valvetrain import this file by name
    sys.exit(main())
