#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test engine: oil and water circuits, piston cooling jet, gear oil drillings, oil manifold.

    python3 fluids.py [--write | --check] [--cad]
"""
from __future__ import annotations

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import head as M  # noqa: E402
import housing as H  # noqa: E402
import parts  # noqa: E402
from parts import cylx, cylz  # noqa: E402
from report import Report  # noqa: E402

LMIN = 6e4                                                        # m3/s to L/min


# ---------------------------------------------------------------- oil

def viscosity(o, t: float) -> float:
    """Pa s, Walther's law through the values at 40 and 100 C."""
    w = lambda mu: math.log10(math.log10(mu / o["density"] * 1e6 + 0.7))
    a, b = w(o["visc_40"]), w(o["visc_100"])
    x = lambda c: math.log10(c + 273.15)
    y = a + (b - a) * (x(t) - x(40)) / (x(100) - x(40))
    return (10 ** 10 ** y - 0.7) * o["density"] / 1e6


def orifice(o, d: float, kpa: float) -> float:
    """L/min through a hole of d mm."""
    return o["discharge"] * math.pi / 4 * (d / 1e3) ** 2 * math.sqrt(2e3 * kpa / o["density"]) * LMIN


def bearing(o, D, L, clearance, rpm, kpa, grooved: bool) -> dict:
    """Flow, heat and warming of a bearing fed at kpa: side flow of the loaded film plus what the feed pressure pushes through."""
    c, r, l, N, U = clearance / 2e3, D / 2e3, L / 1e3, rpm / 60, math.pi * D / 1e3 * rpm / 60
    t = o["in_c"] + 20
    for _ in range(60):
        mu = viscosity(o, t) * o["shear_factor"]
        film = o["side_flow"] * r * c * N * l
        if grooved:                                               # groove over the upper half: half of a full ring's flow, eccentricity 0.6
            a = (l - 0.004) / 2
            push = 0.5 * 2 * math.pi * 2 * r * c ** 3 * kpa * 1e3 * (1 + 1.5 * 0.36) / (12 * mu * a)
        else:                                                     # one hole, 5 mm
            push = 0.675 * kpa * 1e3 * (1.6 * c) ** 3 / mu * (0.005 / l + 0.4) ** 1.75
        q = film + push
        heat = mu * U ** 2 * math.pi * 2 * r * l / c * 1.15       # Petroff, a little more for the load
        rise = heat / (o["density"] * o["heat_capacity"] * q)
        t += 0.5 * (o["in_c"] + 0.75 * rise - t)
    return dict(flow=q * LMIN, heat=heat, rise=rise)


def crank_way(p) -> dict:
    """Pressure, kPa, that the spinning oil in the crank's drilling costs up to its point nearest the axis, and gives back at the pin."""
    q, g = p["crank"], p["eng"]["geometry"]
    r, Dm, Dp = g["stroke"] / 2, p["cyl"]["test_engine"]["main_diameter"], g["pin_diameter"]
    o = math.radians(q["oil_exit_deg"])
    a, b = (Dm / 2 * math.sin(o), -Dm / 2 * math.cos(o)), (-Dp / 2 * math.sin(o), r + Dp / 2 * math.cos(o))
    near = abs(a[0] * b[1] - a[1] * b[0]) / math.dist(a, b)
    w = p["load"]["overspeed_rpm"] * math.pi / 30
    k = 0.5 * p["fl"]["oil"]["density"] * w * w * 1e-6 / 1e3
    return dict(cost=k * (Dm ** 2 / 4 - near ** 2), gain=k * (b[0] ** 2 + b[1] ** 2 - Dm ** 2 / 4), near=near)


def meshes(p) -> list:
    """Every pair of gears: where the teeth meet (y, z), and the way they move there."""
    t, G = p["h"]["train"], p["h"]["gears"]
    out = []
    for a, b in t["chain"]:
        A, B = t[a], t[b]
        d = math.dist(A["at"], B["at"])
        u = ((B["at"][0] - A["at"][0]) / d, (B["at"][1] - A["at"][1]) / d)
        ra, s = A["teeth"] * G["module"] / 2, math.copysign(1, A["ratio"])
        out.append(dict(name=(a, b), at=(A["at"][0] + ra * u[0], A["at"][1] + ra * u[1]), way=(-u[1] * s, u[0] * s)))
    return out


def gear_jets(p) -> list:
    """Each mesh with the drilling that feeds it: where the jet leaves that drilling, its target and its angle."""
    g, face = p["fl"]["gear_oil"], p["h"]["gears"]["face"][0]
    out = []
    for m in meshes(p):
        to = tuple(m["at"][i] - g["ahead"] * m["way"][i] for i in (0, 1))
        best = None
        for k, (a, b) in enumerate(g["lines"]):
            L = math.dist(a, b)
            s = min(max(((to[0] - a[0]) * (b[0] - a[0]) + (to[1] - a[1]) * (b[1] - a[1])) / L, 0), L - 1.0)
            q = (a[0] + s * (b[0] - a[0]) / L, a[1] + s * (b[1] - a[1]) / L)
            if best is None or math.dist(q, to) < best["off"]:
                best = dict(line=k, start=q, off=math.dist(q, to))
        out.append({**m, "to": to, **best, "angle": math.degrees(math.atan2(best["off"], face - g["x"]))})
    return out


def oil(p, loose: bool = True) -> dict:
    """Every user of oil at overspeed: flow in L/min, and heat in W."""
    f = p["fl"]
    o, j = f["oil"], f["jet"]
    n, te, g = p["load"]["overspeed_rpm"], p["cyl"]["test_engine"], p["eng"]["geometry"]
    k = 1 if loose else 0
    P = o["pressure"]
    main = bearing(o, te["main_diameter"], te["main_width"], o["steel_clearances"][0][k], n, P, True)
    way = crank_way(p)
    rod = bearing(o, g["pin_diameter"], o["rod_shell_width"], o["steel_clearances"][1][k], n, P + way["gain"], False)
    cs = p["hd"]["camshaft"]
    cam = bearing(o, cs["journal"], 18.0, cs["clearance"][k], n / 2, P, False)
    A = lambda d: math.pi / 4 * (d / 1e3) ** 2
    q = orifice(o, j["nozzle"], P)                                # then with what the arm's bores cost
    for _ in range(20):
        lost = sum(0.5 * o["density"] * (q / LMIN / A(d)) ** 2 * (0.04 * L / d + K) for d, L, K in ((j["bore"][0], j["at"][1] - j["step_y"], 1.3), (j["bore"][1], j["step_y"] - j["aim"][1], 0.6))) / 1e3
        q = 0.5 * q + 0.5 * orifice(o, j["nozzle"], max(P - lost, 1))
    jet = dict(flow=q, lost=lost, speed=math.sqrt(2e3 * (P - lost) / o["density"]) * 0.97)
    users = {"front main and big end": main["flow"] + rod["flow"], "rear main": main["flow"], "piston jet": q, "gears, left": 0.0, "gears, right": 0.0, "camshafts": 6 * cam["flow"], "lash adjusters and rollers": 4 * o["adjuster_l_min"]}
    for m in gear_jets(p):
        users["gears, left" if m["at"][0] > 0 else "gears, right"] += orifice(o, f["gear_oil"]["jet"], P)
    total = sum(users.values())
    ph = f["piston_heat_kw"]
    heat = (2 * main["heat"] + rod["heat"] + 6 * cam["heat"]) / 1e3 + ph["gallery"] + ph["underside"] + o["other_heat_kw"]
    gallery = ph["gallery"] * 1e3 / (o["density"] * o["heat_capacity"] * q * j["catch"] / LMIN)
    return dict(users=users, total=total, main=main, rod=rod, cam=cam, way=way, jet=jet, heat=heat, gallery_rise=gallery, pump=total * o["wear_margin"], scavenge=total * o["scavenge_ratio"], tank=total * o["wear_margin"] / 60 * o["dwell_s"],
                head=users["camshafts"] + users["lash adjusters and rollers"])


# ---------------------------------------------------------------- water

def water(p) -> dict:
    w, h = p["fl"]["water"], p["hd"]["water"]
    fl = M.water_flow(p)
    A = lambda d: math.pi / 4 * (d / 1e3) ** 2
    head = lambda q, d: 0.5 * w["density"] * (q / LMIN / A(d)) ** 2 / 1e3       # speed head, kPa

    def hose(q, d, m):
        v = q / LMIN / A(d)
        Re = w["density"] * v * d / 1e3 / w["viscosity"]
        return head(q, d) * (0.316 / Re ** 0.25 * m * 1e3 / d + 1.0)
    outer, inner = h["outer_flow"], fl["litres"] + 0.0
    q_in = outer + inner
    slow = max(x["speed"] for x in fl["outer"].values())
    path = 0.5 * w["density"] * slow ** 2 * w["outer_path_k"] / 1e3
    ret_in = hose(inner / 2, *w["inner_hose"]) + 1.5 * head(inner / 2, h["outlet"])
    ret_out = hose(outer, *w["hose"]) + 1.5 * head(outer, w["port"])
    # the passages start under the exhaust ports and in between: half of the outer path lies before them
    inner_abs = w["header_abs"] + ret_in
    outer_abs = inner_abs + fl["drop"]                            # middle of the outer space
    throttle = outer_abs - path / 2 - ret_out - w["header_abs"]
    inlet_abs = outer_abs + path / 2 + 1.5 * head(q_in, w["port"])
    pump = inlet_abs + hose(q_in, *w["hose"]) - w["header_abs"]
    kv = lambda q, kpa: q * 0.06 * math.sqrt(w["density"] / 1e3 / (kpa / 100))
    # block: a ring round the liner, from low at one side to high at the other
    b, li = p["h"]["block"], p["liner"]
    od = p["eng"]["geometry"]["bore"] + 2 * li["wall"]
    top = p["h"]["deck"] - li["flange_height"] - b["ledge"]
    tall, gap = top - b["jacket_from"], (b["jacket"] - od) / 2
    v = w["block_flow"] / LMIN / (2 * tall * gap * 1e-6)
    Dh = 2 * gap / 1e3
    Re = w["density"] * v * Dh / w["viscosity"]
    film = 0.41 / Dh * 0.023 * Re ** 0.8 * 6.3 ** 0.4
    area = math.pi * od * tall * 1e-6
    c, wt = p["hd"]["head_fea"], w["block_in_c"] + 2
    flux = w["liner_heat_kw"] * 1e3 / area * w["liner_peak"]
    lo, hi = wt, 260.0
    for _ in range(60):
        t = (lo + hi) / 2
        lo, hi = (t, hi) if film * (t - wt) + c["boiling_factor"] * max(t - w["boiling_c"], 0) ** 3 < flux else (lo, t)
    inside = t + flux * (od / p["eng"]["geometry"]["bore"]) * li["wall"] / 1e3 / w["iron_conductivity"]
    block_drop = 3.0 * head(w["block_flow"], w["port"]) + 2 * hose(w["block_flow"], *w["hose"])
    rise = lambda kw, q: kw * 1e3 / (w["density"] * w["heat_capacity"] * q / LMIN)
    return dict(head_in=q_in, outer=outer, inner=inner, throttle=throttle, throttle_kv=kv(outer, throttle), pump=pump, inner_abs=inner_abs, inlet_abs=inlet_abs, port_speed=q_in / LMIN / A(w["port"]), head_rise=rise(h["heat_kw"], q_in),
                block_speed=v, block_film=film, liner_wet=t, liner_inside=inside, flux=flux / 1e6, block_pump=block_drop, block_rise=rise(w["liner_heat_kw"], w["block_flow"]), area=area)


# ---------------------------------------------------------------- solids

def jet(p):
    """Piston cooling jet, in place in the engine."""
    import cadquery as cq
    j, top = p["fl"]["jet"], p["h"]["case"]["top"]
    (x, y), (_, yt), w = j["at"], j["aim"], j["arm_x"]
    under = top - p["h"]["case"]["roof"]
    yr = y + 10.0
    prof = [(yt - 4, j["tip_bottom"]), (yt + 6, j["tip_bottom"]), (yt + 14, j["root_bottom"]), (yr, j["root_bottom"]), (yr, j["shoulder"][1]), (y - 10, j["shoulder"][1]), (y - 20, j["arm_top"]), (yt - 4, j["arm_top"])]
    s = cq.Workplane("YZ").workplane(offset=x - w / 2).polyline(prof).close().extrude(w).edges("|Z and <Y").fillet(3.5)
    s = s.union(cylz(20.0, j["root_bottom"], j["shoulder"][1], x, y)).union(cylz(j["shoulder"][0], j["shoulder"][1], under, x, y)).union(cylz(j["shank"], under - 1, j["shank_top"], x, y)).union(cylz(8.0, j["tip_bottom"] + 1, j["nozzle_top"], x, yt))
    z = j["bore_z"]
    s = s.cut(M.bar((x, yr + 1, z), (x, j["step_y"], z), j["bore"][0])).cut(M.bar((x, j["step_y"] + 1, z), (x, yt - 0.5, z), j["bore"][1]))
    s = s.cut(cylz(5.0, z, j["shank_top"] + 1, x, y)).cut(cylz(8.8, j["shank_top"] - 11, j["shank_top"] + 1, x, y)).cut(cylz(j["nozzle"], z, j["nozzle_top"] + 1, x, yt))
    s = s.cut(cylz(3.0, under - 5, under + 1, *j["pin"]))
    return s


def manifold(p):
    """Along z; outlets on +y (G1/4) and +x (G1/8)."""
    m = p["fl"]["manifold"]
    a, b, L = m["size"]
    s = M.box(-a / 2, a / 2, -b / 2, b / 2, 0, L).edges("|Z").chamfer(2.0).cut(cylz(m["gallery"], -1, L + 1)).cut(cylz(18.6, -1, 14)).cut(cylz(18.6, L - 14, L + 1))
    for i in range(5):                                            # mains 2, jet, gears 2
        z = 39.0 + i * m["pitch"]
        s = s.cut(M.bar((0, 0, z), (0, b / 2 + 1, z), 7.0)).cut(M.bar((0, b / 2 - 12, z), (0, b / 2 + 1, z), 11.8))
    for i in range(4):                                            # camshafts 2, adjusters 2
        z = 53.0 + i * m["pitch"]
        s = s.cut(M.bar((0, 0, z), (a / 2 + 1, 0, z), 5.0)).cut(M.bar((a / 2 - 10, 0, z), (a / 2 + 1, 0, z), 8.8))
    for z in (25.0, L - 25.0):                                    # to the stand
        s = s.cut(M.bar((-13.0, -30, z), (-13.0, 30, z), 6.6))
    return s


PARTS = {"piston_jet": jet, "oil_manifold": manifold}


def clashes(p) -> list:
    """Shared volume, or gap, between the jet and everything near it."""
    k, g, j = p["crank"], p["eng"]["geometry"], p["fl"]["jet"]
    J = jet(p).val()
    a = k["pin_length"] / 2
    spun = cylx(2 * k["counterweight_radius"], a, a + k["web"])
    second = p["h"]["train"]["second_left"]["at"]
    wd = parts.shaft_width(p, "shaft_second")
    weight = cylx(2 * p["shaft_second"]["radius"], -wd / 2, wd / 2, *second).union(cylx(p["shaft_second"]["body"], -40, 40, *second))
    low = parts.piston(p).translate((0, 0, g["rod"] - g["stroke"] / 2))
    R = g["stroke"] / 2 + p["rod"]["half_width_max"]               # the big end sweeps this circle; the shank stays inside the bore
    rod = cylx(2 * R, -p["rod"]["width_big"] / 2, p["rod"]["width_big"] / 2).union(M.box(-p["rod"]["width_small"] / 2, p["rod"]["width_small"] / 2, -46, 46, 0, 200))
    ln = parts.liner(p).translate((0, 0, p["h"]["deck"]))
    return [(n, J.distance(s.val())) for n, s in (("counterweights' swing", spun), ("balance shaft", weight), ("piston at the bottom", low), ("rod's swing", rod), ("liner", ln), ("block", H.block(p)))]


def frequency(p) -> float:
    """Hz: the arm as a cantilever that tapers to its tip, by Rayleigh's method."""
    j = p["fl"]["jet"]
    L, b, n = j["at"][1] - 10 - j["aim"][1] + 4, j["arm_x"], 400

    def deep(s):                                                  # s from the root
        y = j["at"][1] - 10 - s
        lo = j["root_bottom"] if y > j["aim"][1] + 14 else j["tip_bottom"] if y < j["aim"][1] + 6 else j["root_bottom"] + (j["aim"][1] + 14 - y) / 8 * (j["tip_bottom"] - j["root_bottom"])
        hi = j["shoulder"][1] + (y - (j["at"][1] - 10)) / 10 * (j["shoulder"][1] - j["arm_top"]) if s < 10 else j["arm_top"]
        return hi - lo
    U = T = 0.0
    for i in range(n):
        s = (i + 0.5) / n * L
        h, d = deep(s), j["bore"][0]
        I = min(b * h ** 3, h * b ** 3) / 12 - math.pi / 64 * d ** 4      # the way it bends more easily
        A = b * h - math.pi / 4 * d * d
        phi, curv = 1 - math.cos(math.pi * s / 2 / L), (math.pi / 2 / L) ** 2 * math.cos(math.pi * s / 2 / L)
        U += 206000 * I * curv ** 2 * L / n; T += (A * 7.85e-9 + math.pi / 4 * d * d * 0.8e-9) * phi ** 2 * L / n
    return math.sqrt(U / T) / 2 / math.pi


# ---------------------------------------------------------------- checks

def cover_walls(p) -> dict:
    """Thinnest metal between the front cover's oil drillings and its other holes and faces."""
    g, f, h = p["fl"]["gear_oil"], p["h"]["front_cover"], p["h"]
    x, r = g["x"], g["hole"] / 2
    seg = [M.bar((x, *a), (x, *b), g["hole"]).val() for a, b in g["lines"]]
    seat = cylx(f["seal"][1], f["end"], f["end"] + f["seal"][2]).val()
    out = {"seal": min(s.distance(seat) for s in seg), "faces": min(x - r - f["end"], f["end"] + f["floor"] - x - r)}
    B = [(cylx(9.0 if b == "M8" else 6.6, -200, 0, y, z).val(), y, z) for y, z, b in H.front_bolts(h)]
    out["bolts"] = min(s.distance(b) for s in seg for b, *_ in B)
    feeds = [cylx(9.8, f["end"], f["end"] + 11, *q).val() for q in g["feeds"]]
    out["feeds"] = min(s.distance(b) for s in feeds for b, *_ in B)
    return out


def run(p) -> Report:
    f = p["fl"]
    o, w, j, g = f["oil"], f["water"], f["jet"], f["gear_oil"]
    r = Report("Test engine: oil and water circuits")
    q, t, W = oil(p), oil(p, loose=False), water(p)
    r.limit("Main bearings: oil warms by, tightest clearance", t["main"]["rise"], o["bearing_rise_max"], "K")
    r.limit("Big end: oil warms by, tightest clearance", t["rod"]["rise"], o["bearing_rise_max"], "K")
    r.limit("Oil pressure left where the crank's drilling comes nearest the axis, at the pressure that stops the engine", o["pressure_min"] - q["way"]["cost"], 50, "kPa", "min")
    r.limit("Piston gallery: oil warms by", q["gallery_rise"], o["gallery_rise_max"], "K")
    e = p["eng"]["geometry"]
    lam = e["stroke"] / 2 / e["rod"]
    fastest = 6500 * math.pi / 30 * e["stroke"] / 2e3 * math.sqrt(1 + lam ** 2)
    r.limit("Piston jet: speed over the piston's fastest, at 6,500 rpm", q["jet"]["speed"] / fastest, 1.0, "", "min", ".2f")
    inlet = math.hypot(j["aim"][0] - 19.0, j["aim"][1] - 28.0)
    r.limit("Piston jet: off the gallery's inlet hole", inlet, 0.2, "mm", "max", ".2f")
    gaps = dict(clashes(p))
    r.limit("Piston jet: gap to moving parts", min(gaps[k] for k in ("counterweights' swing", "balance shaft", "piston at the bottom", "rod's swing")), 1.5, "mm", "min", ".1f")
    r.limit("Piston jet: gap to liner and block", min(gaps["liner"], gaps["block"]), 0.9, "mm", "min", ".1f")
    n4 = 4 * p["load"]["overspeed_rpm"] / 60
    r.limit("Piston jet: natural frequency over four times the crank's speed", frequency(p) / n4, 1.5, "", "min", ".1f")
    J = gear_jets(p)
    r.limit("Gear jets: steepest angle", max(m["angle"] for m in J), g["angle_max"], "°", "max", ".0f")
    c = cover_walls(p)
    r.limit("Front cover: thinnest metal round the oil drillings", min(c.values()), 1.8, "mm", "min", ".1f")
    A = lambda d: math.pi / 4 * (d / 1e3) ** 2
    speed = max(q["pump"] / LMIN / A(f["manifold"]["gallery"]), q["users"]["gears, left"] / LMIN / A(g["hole"]), q["users"]["front main and big end"] / LMIN / A(p["h"]["case"]["oil_drill"]), q["jet"]["flow"] / LMIN / A(8.0))
    r.limit("Oil: fastest in a pressure line", speed, o["pressure_speed_max"], "m/s", "max", ".1f")
    r.limit("Oil: speed in the scavenge port", q["scavenge"] / LMIN / A(o["scavenge_bore"]), o["suction_speed_max"], "m/s", "max", ".1f")
    drain = 0.5 * 2 * A(15.0) * math.sqrt(2 * 9.81 * o["drain_depth"]) * LMIN        # two holes
    r.limit("Head's drains: what they carry over what comes in", drain / q["head"], 2.0, "", "min", ".1f")
    r.limit("Water: speed in the head's inlet", W["port_speed"], w["port_speed_max"], "m/s", "max", ".1f")
    r.limit("Water: lowest pressure in the head, absolute", W["inner_abs"], w["abs_min"], "kPa", "min")
    r.limit("Water: highest pressure in the head, absolute", W["inlet_abs"], w["abs_max"], "kPa")
    r.limit("Water: throttle after the outer space has to take", W["throttle"], 15, "kPa", "min")
    r.limit("Liner: hottest inside surface", W["liner_inside"], w["liner_inside_max"], "°C")
    r.limit("Block: heat into the water, hottest zone", W["flux"], w["steam_limit"], "MW/m²", "max", ".2f")
    names = {"front main and big end": "G1/4, crankcase top, front", "rear main": "G1/4, crankcase top, rear", "piston jet": "G1/8, on the jet", "gears, left": "G1/8, front cover, left", "gears, right": "G1/8, front cover, right", "camshafts": "2 x G1/8, rear end plates", "lash adjusters and rollers": "2 x G1/8, head's front"}
    r.table(["oil goes to", "enters at", f"L/min at {o['pressure'] / 100:.0f} bar, tight and loose clearances"], [[k, names[k], f"{t['users'][k]:.1f} to {v:.1f}"] for k, v in q["users"].items()] + [["**all**", "manifold", f"**{t['total']:.0f} to {q['total']:.0f}**"]])
    r.table(["the stand must give", "value"], [
        ["oil pressure pump", f"{q['pump']:.0f} L/min at {o['pressure'] / 100:.0f} bar, driven by its own motor"], ["scavenge pump", f"{q['scavenge']:.0f} L/min of oil and air"], ["oil tank", f"{q['tank']:.0f} L of oil in it, as much air above"], ["oil cooler and heater", f"{q['heat']:.0f} kW out of the oil; keeps it at {o['in_c']:.0f} °C"],
        ["head's water pump", f"{W['head_in']:.0f} L/min against {W['pump']:.0f} kPa"], ["block's water pump", f"{w['block_flow']:.0f} L/min against {W['block_pump']:.0f} kPa"], ["water, each circuit", f"{w['head_in_c']:.0f} °C into the head, {w['block_in_c']:.0f} °C into the block; coolers for 15 kW each; {w['header_abs'] / 100:.1f} bar absolute at the return header"]])
    r.table(["also computed", "value"], [
        ["piston jet", f"{q['jet']['flow']:.1f} L/min, {q['jet']['speed']:.0f} m/s; its arm costs {q['jet']['lost']:.0f} kPa"], ["crank's drilling", f"takes {q['way']['cost']:.0f} kPa to pass {q['way']['near']:.0f} mm from the axis, gives {q['way']['gain']:.0f} kPa at the pin"], ["bearings' heat: each main, big end", f"{q['main']['heat'] / 1e3:.1f} kW, {q['rod']['heat'] / 1e3:.1f} kW"],
        ["throttle after the head's outer space", f"{W['throttle']:.0f} kPa at {W['outer']:.0f} L/min: Kv {W['throttle_kv']:.1f}"], ["water warms by, in head and block", f"{W['head_rise']:.1f} and {W['block_rise']:.1f} K"], ["water round the liner", f"{W['block_speed']:.2f} m/s; liner {W['liner_wet']:.0f} °C outside in its hottest zone, {W['liner_inside']:.0f} °C inside"]])
    r.table(["gear jet", "leaves the drilling at y, z", "aims at y, z on the gears' front face", "angle"], [[f"{a.replace('_', ' ')} to {b.replace('_', ' ')}", f"{m['start'][0]:.1f}, {m['start'][1]:.1f}", f"{m['to'][0]:.1f}, {m['to'][1]:.1f}", f"{m['angle']:.0f}°"] for m in J for a, b in [m["name"]]])
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    p = M.load()
    code = run(p).finish("hardware/test_engine/fluids.py", "docs/test-engine-fluids.md", "write" if a.write else "check" if a.check else None)
    if a.cad:
        import cadquery as cq
        for n, fn in PARTS.items():
            s = fn(p)
            if not s.val().isValid() or len(s.solids().vals()) != 1:
                print(f"error: {n} is not one sound solid: {len(s.solids().vals())}"); code = 1
            cq.exporters.export(cq.Workplane(obj=s.val()), os.path.join(HERE, "out", f"{n}.step"))
    return code


if __name__ == "__main__":
    sys.exit(main())
