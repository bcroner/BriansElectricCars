# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test engine's head: metal left between its hollows, and clashes of the moving parts through a turn of the cams."""
from __future__ import annotations

import math

import valvetrain as V
from head import (cam_hub, cam_pulley, crank_pulley, end_plate, tensioner_bracket, FLANGE, SIDES, adjuster, bar, box, cam_z, camshaft, carrier, chamber, follower, guide, head, injector_axis, keepers, lid, plug_tube, port, port_bore, put,
                  retainer, roller, spring_body, spring_seat, valve, water, water_threads, oil_feed)
from housing import CORE, tapped
from parts import cylx, cylz


def spaces(p) -> dict:
    """What is hollow in the head, as separate solids."""
    import cadquery as cq
    h, q, st = p["hd"], p["hd"]["head"], p["h"]["studs"]
    px, py = p["cyl"]["chamber"]["plug_center"]
    i = h["injector"]
    T = {"chamber": [chamber(p)], "studs": [], "nuts": [], "ports": [], "spring pockets": [], "adjusters": [], "flange bolts": [],
         "plug": [cylz(p["cyl"]["chamber"]["plug_thread"], 0, q["plug_seat"], px, py), cylz(q["plug_socket"], q["plug_seat"], 90, px, py)],
         "injector": [bar(injector_axis(p, 0), injector_axis(p, i["tip_length"]), i["tip_bore"]), bar(injector_axis(p, i["tip_length"]), injector_axis(p, 70), i["body_bore"])],
         "oil space": [box(-q["cavity_half_length"], q["cavity_half_length"], -q["cavity_half_width"], q["cavity_half_width"], q["cavity_floor"], q["shoulder"][1])], "water": [water(p)], "water threads": water_threads(p, 2.4), "oil feeds": [oil_feed(p, n, 9.8, out=0.0) for n in SIDES], "dowels": [cylz(8.0, 0, 12.0, x, y) for x, y in p["h"]["block"]["dowels"]]}
    for n, s in SIDES.items():
        for sx in (1, -1):
            x = sx * p["vx"][n]
            T["ports"].append(port(p, n, x, port_bore(p, n)))
            T["spring pockets"].append(put(p, cylz(h["spring"]["pocket"], h["spring"]["seat_w"], 100), n, x))
            T["adjusters"].append(put(p, cylz(h["adjuster"]["diameter"], h["adjuster"]["bottom"], h["adjuster"]["top"], 0, h["follower"]["pivot"][0]), n, x))
        T["flange bolts"] += [tapped(CORE["M8"], (a, s * (q["half_width"] + 1), b), (0, -s, 0), 15.0) for a, b in FLANGE[n]]
    for a in (1, -1):
        for b in (1, -1):
            T["studs"].append(cylz(p["h"]["block"]["stud_hole"], 0, q["cavity_floor"], a * st[0], b * st[1]))
            T["nuts"].append(cylz(q["washer"] + 1, q["cavity_floor"], q["shoulder"][1], a * st[0], b * st[1]))
    return {k: cq.Compound.makeCompound([x.val() for x in v]) for k, v in T.items()}


JOINED = {frozenset(x) for x in (("oil feeds", "adjusters"), ("water", "water threads"), ("chamber", "ports"), ("chamber", "plug"), ("chamber", "injector"), ("spring pockets", "oil space"), ("nuts", "oil space"), ("nuts", "studs"), ("studs", "oil space"), ("plug", "oil space"))}


def walls(p) -> dict:
    import cadquery as cq
    from head import bosses, head_blank
    T = spaces(p)
    k = list(T)
    out = {(a, b): T[a].distance(T[b]) for i, a in enumerate(k) for b in k[i + 1:] if frozenset((a, b)) not in JOINED}
    # to the outside: what closed hollows leave of the head's outer skin, top face aside
    top = p["hd"]["head"]["shoulder"][1]
    skin = cq.Compound.makeCompound([f for f in head_blank(p).union(bosses(p)).faces().vals() if f.Center().z < top - 0.5])
    side = cq.Compound.makeCompound([f for f in skin.Faces() if f.BoundingBox().xmax > -p["hd"]["head"]["half_length"] + 0.5])     # the oil feeds open at the front
    out[("oil feeds", "outside")] = T["oil feeds"].distance(side)
    for n in ("adjusters", "spring pockets", "oil space", "nuts"):
        out[(n, "outside")] = T[n].distance(skin)
    return out


def vol(a, b) -> float:
    return sum(x.Volume() for x in a.intersect(b).solids().vals())


def cam_angle(p, n, b, q=None) -> float:
    """How far to turn a camshaft drawn with its lobes up, about +x, so that it is b past full lift."""
    h = p["hd"]
    q = q or V.profile(p, n)
    top = q["outline"][len(q["b"]) // 2]                          # the lobe's center in the valve's plane at full lift
    u, w = top / math.hypot(*top)
    y, z = SIDES[n] * (u * math.cos(p["roof"]) + w * math.sin(p["roof"])), -u * math.sin(p["roof"]) + w * math.cos(p["roof"])
    return math.atan2(z, y) - math.pi / 2 + b                     # both camshafts turn as the crank does, from y toward z


def overlaps(p, steps=48) -> list:
    """Largest shared volume, mm3, of each pair of parts, in the head's frame."""
    h = p["hd"]
    G, C, U, I = head(p), carrier(p), lid(p), plug_tube(p)
    out = {}

    def add(name, v):
        out[name] = max(out.get(name, 0.0), v)
    add("carrier and head", vol(C, G)); add("plug tube and carrier", vol(I, C)); add("plug tube and lid", vol(I, U))
    add("guides and spring seats", vol(guide(p), spring_seat(p)))
    for n in SIDES:
        y, z = cam_z(p, n)
        shaft, q, x = camshaft(p, n), V.profile(p, n), p["vx"][n]
        for sx in (1, -1):                                        # the lobes' whole sweep
            w = h["camshaft"]["lobe_width"] / 2
            disc = cylx(2 * V.polar(q)[1].max(), sx * x - w, sx * x + w, y, z)
            for m, o in (("head", G), ("carrier", C), ("lid", U), ("plug tube", I)):
                add(f"cam lobes and {m}", vol(disc, o))
        now = shaft.translate((0, y, z))
        add("camshafts and carrier", vol(now, C)); add("camshafts and plug tube", vol(now, I)); add("adjusters and carrier", vol(put(p, adjuster(p), n, x), C))
        N = len(q["b"])
        for j in range(0, N, N // steps):
            k = float(q["y"][j])
            if k <= 0 and j:
                continue
            f, r, v = follower(p, k), roller(p, k), valve(p, n).translate((0, 0, -k))
            t, e, s = retainer(p).translate((0, 0, -k)), keepers(p).translate((0, 0, -k)), spring_body(p, k)
            F = put(p, f.union(r), n, x)
            add("followers and head", vol(F, G)); add("followers and carrier", vol(F, C)); add("followers and retainers", vol(f.union(r), t.union(e))); add("followers and valves", vol(f, v))
            add("followers and adjusters", vol(f, adjuster(p)))
            add("retainers and keepers", vol(t, e)); add("valves and keepers", vol(v, e)); add("springs and guides", vol(s, guide(p))); add("springs and spring seats", vol(s, spring_seat(p)))
            add("springs and retainers", vol(s, t)); add("retainers and guides", vol(t.union(e), guide(p))); add("retainers and head", vol(put(p, t, n, x), G)); add("springs and head", vol(put(p, s, n, x), G))
            add("valves and guides", vol(v, guide(p)))
            c = shaft.rotate((0, 0, 0), (1, 0, 0), math.degrees(cam_angle(p, n, float(q["b"][j]), q))).translate((0, y, z))
            add("cam lobes and rollers", vol(c, put(p, r, n, x))); add("cam lobes and follower bodies", vol(c, put(p, f, n, x))); add("cam lobes and retainers", vol(c, put(p, t, n, x)))
    return sorted(out.items(), key=lambda q: -q[1])


def drive_overlaps(p) -> list:
    """The cam drive against the engine's standing parts, in the engine's frame."""
    import housing as H
    f = p["fire"]
    stand = {"front cover": H.front_cover(p), "crankcase": H.case(p), "block": H.block(p), "head": head(p).translate((0, 0, f)), "carrier": carrier(p).translate((0, 0, f)), "lid": lid(p).translate((0, 0, f))}
    B, K = tensioner_bracket(p), crank_pulley(p)
    move = {"tensioner bracket": B, "crank pulley": K}
    for n, (y, z) in V.cams_at(p).items():
        move[f"{n} cam pulley"] = cam_pulley(p).union(cam_hub(p)).translate((0, y, z))
        stand[f"{n} end plate"] = end_plate(p, n).translate((0, y, z))
    out = [(f"{a} and {b}", vol(x, y)) for a, x in move.items() for b, y in stand.items()]
    k = list(move)
    return out + [(f"{a} and {b}", vol(move[a], move[b])) for i, a in enumerate(k) for b in k[i + 1:]]


def lobe_fit(p, n, steps=24) -> tuple[float, float]:
    """Deepest overlap and widest gap, mm, between lobe outline and roller while the valve is open."""
    from shapely.geometry import Point, Polygon
    q = V.profile(p, n)
    a, r = V.polar(q)
    import numpy as np
    t = np.radians(a[:-1])
    lobe = Polygon(np.stack([-r[:-1] * np.sin(t), r[:-1] * np.cos(t)], 1))
    R = p["hd"]["follower"]["roller_radius"]
    cy, cz = cam_z(p, n)
    from head import at
    deep = gap = 0.0
    N = len(q["b"])
    for j in range(0, N, N // (steps * 4)):
        if q["y"][j] <= 0.01:
            continue
        y, z = at(p, n, float(q["ru"][j]), float(q["rw"][j]))
        g = cam_angle(p, n, float(q["b"][j]), q)
        dy, dz = y - cy, z - cz
        c = Point(dy * math.cos(g) + dz * math.sin(g), -dy * math.sin(g) + dz * math.cos(g))
        d = lobe.exterior.distance(c) - R
        deep, gap = max(deep, -d), max(gap, d)
    return deep, gap
