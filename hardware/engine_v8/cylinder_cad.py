#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""CAD of the single-cylinder test engine, from cylinder.toml and engine.toml.

Layout solids with the real bore, chamber, valves, cam shapes, crank and balance
shafts, and the piston cooling gallery, water jacket and passages of fea.toml. Piston at 40 degrees after top dead center. Not manufacturing drawings.
Axes: x along the crank, y across it (intake side positive), z up, crank axis at 0.
"""
from __future__ import annotations

import math
import os
import tomllib

import cadquery as cq


def build(c: dict, out: str) -> dict:
    import cylinder as cy
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fea.toml"), "rb") as f:
        fea = tomllib.load(f)
    H, Q = fea["head"], fea["piston"]
    g, v, ch, k, te = c["engine"]["geometry"], c["engine"]["valves"], c["chamber"], c["cam"], c["test_engine"]
    B, r, L = g["bore"], g["stroke"] / 2, g["rod"]
    al = math.radians(ch["roof_angle_deg"])
    deck = r + L + g["compression_height"] + ch["squish"]
    fire = deck + ch["gasket"]
    crank_deg = 40.0

    def cylx(d, x0, x1, y=0.0, z=0.0):
        return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(d / 2).extrude(x1 - x0)

    def cylz(d, z0, z1, x=0.0, y=0.0):
        return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)

    P = {}
    # valves, each square to its side of the roof
    frames = []
    for n, side in (("intake", 1), ("exhaust", -1)):
        D, (cx, cyy) = v[f"{n}_diameter"], ch[f"{n}_center"]
        seat_z = fire + (B / 2 - abs(cyy)) * math.tan(al)
        for sx in (1, -1):
            frames.append((n, side, D, sx * cx, cyy, seat_z))

    def place(shape, side, x, y, z):                         # local +z becomes the valve axis, leaning outward
        return shape.rotate((0, 0, 0), (1, 0, 0), -side * ch["roof_angle_deg"]).translate((x, y, z))

    valves = cams = ports = port_walls = None
    for n, side, D, x, y, z in frames:
        head = cylz(D, 0, 3).union(cq.Workplane("XY").workplane(offset=3).circle(D / 2).workplane(offset=D * 0.28).circle(3).loft()).union(cylz(6, 3, 118))
        s = place(head.union(cylz(27, 104, 109)), side, x, y, z)
        valves = s if valves is None else valves.add(s)
        # port: up the valve axis, then out through the side of the head
        bore = D * math.sqrt(k["port_area_ratio"])
        by, bz = y + side * 30 * math.sin(al), z + 30 * math.cos(al)
        reach = 78 - abs(by)
        for d, wall in ((bore, False), (bore + 2 * H["port_wall"], True)):
            run = place(cylz(d, 6 if not wall else -8, 30), side, x, y, z)
            bend = place(cq.Workplane("XY").sphere(d / 2).translate((0, 0, 30)), side, x, y, z)
            tail = cq.Workplane("XZ").workplane(offset=-by).center(x, bz).circle(d / 2).extrude(-side * reach)
            tail = tail.rotate((x, by, bz), (x + 1, by, bz), side * 22)
            for q in (run, bend, tail):
                if wall:
                    port_walls = q if port_walls is None else port_walls.union(q)
                else:
                    ports = q if ports is None else ports.union(q)
        # cam lobe with this project's lift curve on a 30 mm base circle, turned at half crank speed
        o, zc = k[f"{n}_open"], k[f"{n}_close"]
        pts = []
        for i in range(120):
            a = i * 3.0
            crank = (360.0 + (a - 180.0) * 2)
            mid = (o + zc) / 2
            lift = cy.lift((crank - 360.0) * 2 / (zc - o)) * k[f"{n}_lift"]
            rad = 15.0 + lift
            t = math.radians(a - 180.0 + (mid - crank_deg - 360) / 2)
            pts.append((rad * math.sin(t), rad * math.cos(t)))
        cz = 109 + 2 + 15.0 + 9.0
        lobe = cq.Workplane("YZ").workplane(offset=-7).polyline(pts).close().extrude(14)
        s = place(lobe.translate((0, 0, cz)), side, x, y, z)
        cams = s if cams is None else cams.add(s)
    for n, side, D, x, y, z in frames[::2]:
        s = place(cylx(22, -62, 62).translate((0, 0, 135.0)), side, 0, y, z)
        cams = cams.add(s)
    P["valves"] = cq.Workplane(obj=cq.Compound.makeCompound(valves.vals()))
    P["camshafts"] = cq.Workplane(obj=cq.Compound.makeCompound(cams.vals()))

    # chamber roof, head and liner
    roof = (cq.Workplane("YZ").workplane(offset=-B).polyline([(-B / 2, fire), (B / 2, fire), (0, fire + B / 2 * math.tan(al))]).close().extrude(2 * B)
            .intersect(cylz(B, fire - 1, fire + 60)))
    slope = math.tan(math.radians(ch["end_angle_deg"]))
    cone = cq.Workplane("XY").workplane(offset=fire + ch["end_height"]).circle(B / 2).workplane(offset=20 * slope).circle(B / 2 - 20).loft().union(cylz(B, fire - 2, fire + ch["end_height"]))
    roof = roof.intersect(cone)
    head = cq.Workplane("XY").box(120, 156, 96, centered=(True, True, False)).translate((0, 0, fire)).cut(roof).cut(ports)
    plug = cylz(ch["plug_thread"], fire + 6, fire + 30, *ch["plug_center"]).union(cylz(20, fire + 30, fire + 120, *ch["plug_center"]))
    # water jacket: a layer that follows the roof, less the walls of what passes through it; same rules as fea.py
    half, low = H["jacket_half_width"], H["deck"] / math.cos(al)

    def under_roof(rise):
        edge = fire + (B / 2 - half) * math.tan(al) + rise
        return cq.Workplane("YZ").workplane(offset=-50).polyline([(-half, fire - 60), (half, fire - 60), (half, edge), (0, edge + half * math.tan(al)), (-half, edge)]).close().extrude(100)
    jacket_space = under_roof(low + H["jacket_height"]).cut(under_roof(low)).intersect(
        cq.Workplane("XY").box(200, 200, 90, centered=(True, True, False)).translate((0, 0, fire + H["deck_outer"])))
    jacket_space = jacket_space.cut(port_walls).cut(cylz(2 * H["plug_boss_radius"], fire - 5, fire + 90, *ch["plug_center"]))
    for sx in (1, -1):
        for sy in (1, -1):
            jacket_space = jacket_space.cut(cylz(2 * H["bolt_boss_radius"], fire - 5, fire + 90, sx * H["bolt"][0], sy * H["bolt"][1]))

    def drill(a, b, r0=0.0, r1=0.0):                                         # both given as (x, y), 5.5 mm above the flame face
        p, q = (cq.Vector(x, y, fire + (B / 2 - abs(y)) * math.tan(al) + H["passage_above_deck"] / math.cos(al)) for x, y in (a, b))
        p, q = p + cq.Vector(0, 0, r0), q + cq.Vector(0, 0, r1)
        return cq.Workplane(cq.Plane(origin=p, normal=q - p)).circle(H["passage_diameter"] / 2).extrude((q - p).Length)
    yc, (x0, x1) = H["cross_passage_y"], H["cross_passage_x"]
    xr = H["cross_passage_rise_from"]
    water = jacket_space
    for a, b, rise in (((0, H["passage_to"]), (0, H["passage_from"]), 0), ((0, H["intake_passage"][0]), (0, H["intake_passage"][1]), 0), ((x0, yc), (xr, yc), 0), ((-x0, yc), (-xr, yc), 0), ((xr, yc), (x1, yc), H["cross_passage_rise"]), ((-xr, yc), (-x1, yc), H["cross_passage_rise"])):
        water = water.union(drill(a, b, 0, rise))
    P["head"] = head.cut(plug).cut(water)
    P["head_water"] = water
    P["spark_plug"] = plug
    P["ports"] = ports.cut(roof)
    bottom = deck - 134.0                                      # clear of the counterweights; detail: ../test_engine
    P["liner"] = cylz(B + 2 * c["cooling"]["liner_wall_mm"], bottom, deck).cut(cylz(B, bottom - 1, deck + 1))
    jacket = cq.Workplane("XY").box(130, 156, deck - 118, centered=(True, True, False)).translate((0, 0, 118))
    P["cylinder_block"] = jacket.cut(cylz(B + 2 * c["cooling"]["liner_wall_mm"] + 14, 118, deck - 9)).cut(cylz(B + 2 * c["cooling"]["liner_wall_mm"], 100, deck + 1))

    # piston with bowl (valve pockets not drawn), rod, crank
    th = math.radians(crank_deg)
    pin_z = r * math.cos(th) + math.sqrt(L * L - (r * math.sin(th)) ** 2)
    top = pin_z + g["compression_height"]
    bowl_d = 2 * Q["bowl_radius"]
    depth = cy.chamber(c)["bowl"] * 1e3 / (math.pi / 4 * bowl_d ** 2)
    r0, r1, z0, z1 = Q["gallery"]
    belt, under = z0 - Q["belt_floor"], -(depth + Q["bowl_floor"])
    R0 = B / 2 - 0.05
    gallery = cylz(2 * r1, top + z0, top + z1).cut(cylz(2 * r0, top + z0 - 1, top + z1 + 1)).edges().fillet(Q["gallery_fillet"])
    pist = cylz(2 * R0, top + belt, top).cut(cylz(bowl_d, top - depth, top + 1)).cut(cylz(2 * (r0 - Q["belt_wall"]), top + belt - 1, top + under)).cut(gallery)
    for z, h in Q["grooves"]:
        pist = pist.cut(cylz(2 * R0 + 9, top + z - h, top + z).cut(cylz(2 * (R0 - Q["groove_depth"]), top + z - h, top + z)))
    skirt = cylz(2 * R0, top - Q["skirt_length"], top + belt).cut(cylz(2 * (R0 - Q["skirt_wall"]), top - 100, top + belt))
    pist = pist.union(skirt.intersect(cq.Workplane("XY").box(2 * Q["skirt_half_width"], 200, 400).translate((0, 0, top))))
    pin = cylx(c["piston"]["pin_diameter"], -30, 30, 0, pin_z)
    zb = pin_z - Q["boss_half_height"] + 4
    boss = cq.Workplane("XY").box(c["piston"]["small_end_width"] + 1 + 2 * (c["piston"]["boss_width"] + 3), 2 * Q["boss_half_width"], top + under - zb, centered=(True, True, False)).translate((0, 0, zb)).cut(cq.Workplane("XY").box(c["piston"]["small_end_width"] + 1, 60, 60).translate((0, 0, pin_z))).intersect(cylz(2 * R0, 0, 400))
    P["piston"] = pist.union(boss).union(pin)
    py, pz = r * math.sin(th), r * math.cos(th)
    d = cq.Vector(0, -py, pin_z - pz)
    rod = cq.Workplane(cq.Plane(origin=(0, py, pz), xDir=(1, 0, 0), normal=(d.x, d.y, d.z))).rect(15, 24).extrude(d.Length)
    rod = rod.union(cylx(78, -9.5, 9.5, py, pz)).union(cylx(36, -12, 12, 0, pin_z)).cut(cylx(g["pin_diameter"], -20, 20, py, pz)).cut(cylx(c["piston"]["pin_diameter"], -20, 20, 0, pin_z))
    P["rod"] = rod
    t, mw = g["web_thickness"] + 4, te["main_width"]
    crank = cylx(g["pin_diameter"], -11, 11, py, pz)
    for s in (1, -1):
        x0, x1 = sorted((s * 11, s * (11 + t)))
        web = cylx(86, x0, x1, py * 0.45, pz * 0.45).union(cylx(166, x0, x1).intersect(
            cq.Workplane("XY").box(400, 400, 84, centered=(True, True, False)).translate((0, 0, -90)).rotate((0, 0, 0), (1, 0, 0), -crank_deg)))
        x2, x3 = sorted((s * (11 + t), s * (11 + t + mw + (50 if s > 0 else 26))))
        crank = crank.union(web).union(cylx(te["main_diameter"], x2, x3))
    fly = cylx(400, 11 + t + mw + 24, 11 + t + mw + 70)      # detail: ../test_engine
    P["crank_and_flywheel"] = crank.union(fly)

    # balance shafts: half-round weights that cancel the piston's first and second harmonics
    sh, shafts = cy.shafts(c), None
    R = te["shaft_radius_mm"]
    for order, m, z, y in ((1, sh["w1"], -58, 122), (2, sh["w2"], 60, 112)):
        for s in (1, -1):
            rad = 44.0 if order == 1 else 38.0
            width = m * R / (7.85e-6 * 2 / 3 * rad ** 3)          # half disc: area times centroid is 2/3 r^3
            half = cylx(2 * rad, -width / 2, width / 2).intersect(cq.Workplane("XY").box(300, 200, 100, centered=(True, True, False)).translate((0, 0, -100)))
            half = half.rotate((0, 0, 0), (1, 0, 0), -s * order * crank_deg).union(cylx(24, -48, 48)).translate((0, s * y, z))
            shafts = half if shafts is None else shafts.add(half)
    P["balance_shafts"] = cq.Workplane(obj=cq.Compound.makeCompound(shafts.vals()))
    box = cq.Workplane("XY").box(150, 370, 270, centered=(True, True, False)).translate((0, 0, -152))
    case = box.cut(cq.Workplane("XY").box(100, 346, 246, centered=(True, True, False)).translate((0, 0, -140))).cut(cylx(te["main_diameter"] + 2, -100, 100)).cut(cylz(B + 9, 0, 200))
    P["crankcase"] = case.cut(cq.Workplane("XY").box(200, 400, 400, centered=(False, True, True)).translate((-250, 0, 0)))   # front wall removed to show the inside

    clash = 0.0
    for a, b in (("rod", "crankcase"), ("rod", "liner"), ("rod", "balance_shafts"), ("crank_and_flywheel", "balance_shafts"), ("crank_and_flywheel", "piston"), ("crank_and_flywheel", "crankcase"), ("piston", "valves"), ("balance_shafts", "crankcase"), ("camshafts", "head"), ("spark_plug", "valves"), ("spark_plug", "ports"), ("rod", "piston")):
        q = sum(s.Volume() for s in P[a].intersect(P[b]).vals()) / 1e3
        if q > 0.05:
            print(f"clash: {a} and {b} share {q:.1f} cm3")
            clash += q
    colors = dict(valves="#c9ccd2", camshafts="#8a5a9a", head="#9fb4c8", spark_plug="#e8e2d0", ports="#5a9bd4", head_water="#3f8fc4", liner="#b9bec6", cylinder_block="#a9b6c4", piston="#d0a24c", rod="#5c6470",
                  crank_and_flywheel="#7a7f88", balance_shafts="#c8553d", crankcase="#c5ccd4")
    asm = cq.Assembly(name="single_cylinder_test_engine")
    os.makedirs(out, exist_ok=True)
    for n, s in P.items():
        h = colors[n].lstrip("#")
        asm.add(s, name=n, color=cq.Color(*(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)), 0.4 if n in ("head", "cylinder_block", "crankcase") else 1))
    asm.export(os.path.join(out, "test_engine.step"))
    return dict(parts=P, colors=colors, clash=clash)
