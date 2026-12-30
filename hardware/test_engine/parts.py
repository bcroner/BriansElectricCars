#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Detailed solids and strength checks for the single-cylinder test engine's moving parts and liner.

    python3 parts.py [--write | --check] [--cad]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("common", "engine_v8"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import cylinder  # noqa: E402
from report import Report  # noqa: E402

STEEL, IRON = 7.85e-6, 7.25e-6         # kg/mm3


def load() -> dict:
    with open(os.path.join(HERE, "parts.toml"), "rb") as f:
        p = tomllib.load(f)
    p["cyl"] = cylinder.load()
    p["eng"] = p["cyl"]["engine"]
    with open(os.path.join(HERE, "..", "engine_v8", "fea.toml"), "rb") as f:
        p["fea"] = tomllib.load(f)
    return p


# ---------------------------------------------------------------- solids (x along the crank, z up the cylinder)

def cylx(d, x0, x1, y=0.0, z=0.0):
    import cadquery as cq
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(d / 2).extrude(x1 - x0)


def cylz(d, z0, z1, x=0.0, y=0.0):
    import cadquery as cq
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def fillet_ring(D, x, sx, R, z=0.0):
    """Concave fillet of radius R where a journal of diameter D meets a face at x; the journal runs toward sx."""
    import cadquery as cq
    a = D / 2
    k = R * (1 - math.sqrt(0.5))
    prof = cq.Workplane("XZ").moveTo(x - sx * 0.2, a - 0.5).lineTo(x + sx * R, a - 0.5).lineTo(x + sx * R, a).threePointArc((x + sx * k, a + k), (x, a + R)).lineTo(x - sx * 0.2, a + R).close()
    return prof.revolve(360, (0, 0, 0), (1, 0, 0)).translate((0, 0, z))


def pin(p):
    d, q = p["cyl"]["piston"]["pin_diameter"], p["pin"]
    s = cylx(d, -q["length"] / 2, q["length"] / 2).faces("<X or >X").edges().fillet(0.8)
    return s.cut(cylx(q["bore"], -100, 100))


def liner(p):
    q, B = p["liner"], p["eng"]["geometry"]["bore"]
    od = B + 2 * q["wall"]
    s = cylz(od, -q["length"], 0).union(cylz(q["flange_diameter"], -q["flange_height"], 0))
    s = s.union(cylz(q["seal_land"], -q["length"] + 8, -q["seal_grooves"][0][0] + 6))
    for z, w in q["seal_grooves"]:
        s = s.cut(cylz(q["seal_land"] + 9, -z - w, -z).cut(cylz(q["seal_land"] - 2 * q["seal_groove_depth"], -z - w, -z)))
    s = s.cut(cylz(B, -q["length"] - 1, 1))
    import cadquery as cq
    lead = cq.Workplane("XY").workplane(offset=-q["length"] - 0.01).circle(B / 2 + 2).workplane(offset=4).circle(B / 2).loft()
    return s.cut(lead)


def rod(p):
    """Origin at the big end's center, small end up z."""
    import cadquery as cq
    q, g = p["rod"], p["eng"]["geometry"]
    L, dp = g["rod"], p["cyl"]["piston"]["pin_diameter"]
    house = g["pin_diameter"] + 2 * q["shell"]
    big_r, cap_r = house / 2 + q["ring"], house / 2 + q["cap"]
    w = q["width_big"]
    z0, z1 = house / 2 + 4.0, L - q["small_od"] / 2 + 3.0
    shank = (cq.Workplane("XY").workplane(offset=z0).rect(q["width_shank"], q["depth_bottom"]).workplane(offset=z1 - z0).rect(q["width_shank"], q["depth_top"]).loft())
    # H-section: pockets milled from the front and the back (along y), leaving the web and the two side flanges
    big = cylx(2 * big_r, -w / 2, w / 2)
    below = cq.Workplane("XY").box(200, 200, 200, centered=(True, True, False)).translate((0, 0, -200))
    big = big.union(cylx(2 * cap_r, -w / 2, w / 2).intersect(below)).intersect(cq.Workplane("XY").box(200, 2 * q["half_width_max"], 200))
    shoulder = cq.Workplane("XY").box(w, 2 * q["half_width_max"], 40.0).edges("|X and >Z").fillet(12.0)
    s = shank.union(big).union(shoulder.intersect(cylx(2 * q["half_width_max"] + 6, -w, w)))
    # blend between shoulder and shank
    yb, zb = q["half_width_max"] - 6.0, 17.0
    blend = cq.Workplane("YZ").workplane(offset=-q["width_shank"] / 2).polyline([(-yb, zb), (yb, zb), (q["depth_bottom"] / 2 - 0.5, zb + 26), (-q["depth_bottom"] / 2 + 0.5, zb + 26)]).close().extrude(q["width_shank"])
    s = s.union(blend).union(cylx(q["small_od"], -q["width_small"] / 2, q["width_small"] / 2, 0, L))
    s = s.edges(cq.selectors.BoxSelector((-30, -q["depth_bottom"] / 2 - 1.5, zb + 25), (30, q["depth_bottom"] / 2 + 1.5, zb + 27))).edges("|X").fillet(15.0)
    # pockets along x, both sides: leave a web in the middle and flanges at the edges in y
    depth = (q["width_shank"] - q["web"]) / 2
    z2, z3 = house / 2 + 11.0, L - q["small_od"] / 2 - 7.0
    a, b = q["depth_bottom"] / 2 - q["flange"], q["depth_top"] / 2 - q["flange"]
    for sx in (1, -1):
        pocket = cq.Workplane("YZ").workplane(offset=sx * q["web"] / 2).polyline([(-a, z2), (a, z2), (b, z3), (-b, z3)]).close().extrude(sx * (depth + 10)).edges("|X").fillet(3.0)
        s = s.cut(pocket)
    s = s.cut(cylx(house, -50, 50)).cut(cylx(dp + 2 * q["bush"], -50, 50, 0, L))
    for sy in (1, -1):
        s = s.cut(cylz(q["bolt_hole"], -40, 60, 0, sy * q["bolt_x"])).cut(cylz(14.0, -60, -18.0, 0, sy * q["bolt_x"]))
    for a in (45, -45):                                               # splash holes, clear of the most stressed top
        s = s.cut(cylz(3.0, 0, 40).rotate((0, 0, 0), (1, 0, 0), a).translate((0, 0, L)))
    return s


def rod_halves(p):
    import cadquery as cq
    s = rod(p)
    lower = cq.Workplane("XY").box(200, 200, 200, centered=(True, True, False)).translate((0, 0, -200))
    return s.cut(lower), s.intersect(lower)


def piston(p):
    """Origin at the pin's center."""
    import cadquery as cq
    Q, g, c = p["fea"]["piston"], p["eng"]["geometry"], p["cyl"]
    top = g["compression_height"]
    R = (g["bore"] - p["piston"]["cold_skirt_clearance"]) / 2
    Rt = (g["bore"] - p["piston"]["cold_crown_clearance"]) / 2
    depth = cylinder.chamber(c)["bowl"] * 1e3 / (math.pi * Q["bowl_radius"] ** 2)
    r0, r1, z0, z1 = Q["gallery"]
    belt, under = z0 - Q["belt_floor"], -(depth + Q["bowl_floor"])
    gallery = cylz(2 * r1, top + z0, top + z1).cut(cylz(2 * r0, top + z0 - 1, top + z1 + 1)).edges().fillet(Q["gallery_fillet"])
    bowl = cylz(2 * Q["bowl_radius"], top - depth, top + 5).faces("<Z").edges().fillet(Q["bowl_fillet"])
    s = cylz(2 * Rt, top + belt, top).cut(bowl).cut(cylz(2 * (r0 - Q["belt_wall"]), top + belt - 1, top + under)).cut(gallery)
    for z, h in Q["grooves"]:
        s = s.cut(cylz(2 * R + 9, top + z - h, top + z).cut(cylz(2 * (g["bore"] / 2 - 0.05 - Q["groove_depth"]), top + z - h, top + z)))
    skirt = cylz(2 * R, top - Q["skirt_length"], top + belt).cut(cylz(2 * (R - Q["skirt_wall"]), top - 100, top + belt))
    s = s.union(skirt.intersect(cq.Workplane("XY").box(2 * Q["skirt_half_width"], 200, 400)))
    half, zb = c["piston"]["small_end_width"] / 2 + 0.5, -Q["boss_half_height"] + 4
    boss = cq.Workplane("XY").box(2 * (half + c["piston"]["boss_width"] + 3), 2 * Q["boss_half_width"], top + under - zb + 0.5, centered=(True, True, False)).translate((0, 0, zb))
    boss = boss.cut(cq.Workplane("XY").box(2 * half, 90, 200).translate((0, 0, top + under - 100))).intersect(cylz(2 * R, -100, 100))
    d = c["piston"]["pin_diameter"]
    s = s.union(boss).cut(gallery).cut(cylx(d, -60, 60))
    for sx in (1, -1):                                                # circlip grooves
        x = sx * (p["pin"]["length"] / 2 + 0.15)
        s = s.cut(cylx(d + 2.0, min(x, x + sx * 1.3), max(x, x + sx * 1.3)))
    for y in (1, -1):                                                 # oil in and out of the gallery
        s = s.cut(cylz(6.0, top + belt - 1, top + z0 + 2, 19.0 * y, 28.0 * y))
    return s


def crank(p, counterweight: float | None = None):
    """Throw up z. counterweight: half angle in degrees; solved by balance() when omitted."""
    import cadquery as cq
    q, g = p["crank"], p["eng"]["geometry"]
    r, t = g["stroke"] / 2, q["web"]
    a = q["pin_length"] / 2
    if counterweight is None:
        counterweight = balance(p)
    Dm, Dp = p["cyl"]["test_engine"]["main_diameter"], g["pin_diameter"]
    s = cylx(Dp, -a, a, 0, r)
    R = q["counterweight_radius"]
    for sx in (1, -1):
        x0, x1 = sorted((sx * a, sx * (a + t)))
        web = cylx(q["web_width"], x0, x1, 0, 4.0)
        cheek = cylx(Dp + 26, x0, x1, 0, r - 1.0)
        hull = cq.Workplane("YZ").workplane(offset=x0).polyline([(-q["web_width"] / 2, 0), (q["web_width"] / 2, 0), ((Dp + 26) / 2, r - 1), (-(Dp + 26) / 2, r - 1)]).close().extrude(t)
        h = math.radians(counterweight)
        fan = cq.Workplane("YZ").workplane(offset=x0).moveTo(0, 0).lineTo(-R * math.sin(h), -R * math.cos(h)).threePointArc((0, -R), (R * math.sin(h), -R * math.cos(h))).close().extrude(t)
        hub = cylx(Dm + 12, x0, x1)
        s = s.union(web).union(cheek).union(hull).union(fan).union(hub)
    x = a + t
    s = s.union(cylx(q["thrust_diameter"], -x - 0.8, x + 0.8))                     # thrust faces
    s = s.union(cylx(Dm, -x - q["main_length"], x + q["main_length"]))
    e = x + q["main_length"]
    F = q["fillet"]
    for sx in (1, -1):
        s = s.union(fillet_ring(Dp, sx * a, -sx, F, r)).union(fillet_ring(Dm, sx * (x + 0.8), sx, F))
    s = s.union(fillet_ring(Dm, e, -1, F)).union(fillet_ring(q["nose_diameter"], -e, -1, F))
    s = s.union(cylx(q["flange_diameter"], e, e + q["flange"])).union(cylx(q["spigot"], e, e + q["flange"] + 5))
    s = s.union(cylx(q["nose_diameter"], -e - q["nose_length"], -e))
    for i in range(q["flange_bolts"]):
        b = 2 * math.pi * (i + 0.5) / q["flange_bolts"]
        s = s.cut(cylx(10.8, e - 1, e + q["flange"] + 1, q["flange_bolt_circle"] / 2 * math.cos(b), q["flange_bolt_circle"] / 2 * math.sin(b)))
    kw, kd, kl = q["nose_key"]
    s = s.cut(cq.Workplane("XY").box(kl, kw, 20).translate((-e - 1.5 - kl / 2, 0, q["nose_diameter"] / 2 - kd + 10)))
    s = s.cut(cylx(14.0, -e - q["nose_length"] - 1, -e - q["nose_length"] + 34))      # M16 center thread, core
    # oil: straight drilling from the front main, through the web, to the pin
    o = math.radians(q["oil_exit_deg"])                               # ahead of the throw, away from the firing load
    p0 = cq.Vector(-(x + q["main_length"] / 2), (Dm / 2 + 1) * math.sin(o), -(Dm / 2 + 1) * math.cos(o))
    p1 = cq.Vector(0, -(Dp / 2 + 1) * math.sin(o), r + (Dp / 2 + 1) * math.cos(o))
    way = cq.Workplane(cq.Plane(origin=p0, normal=p1 - p0)).circle(q["oil_hole"] / 2).extrude((p1 - p0).Length)
    return s.cut(way)


_cache: dict = {}


def balance(p) -> float:
    """Counterweight half angle that balances the crank with the rod's rotating share on the pin."""
    if "angle" in _cache:
        return _cache["angle"]
    s = p["eng"]["structure"]
    rotating = s["rod_kg"] * (1 - s["rod_small_end_share"]) * p["eng"]["geometry"]["stroke"] / 2

    def off(a):
        v = crank(p, a).val()
        return v.Volume() * STEEL * v.Center().z + rotating
    lo, hi = 20.0, 89.0
    if off(hi) > 0:
        raise ValueError(f"the counterweight can't balance the crank: {off(hi):.1f} kg mm left")
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if off(mid) > 0 else (lo, mid)
    _cache["angle"], _cache["left"] = round(hi, 1), off(round(hi, 1))
    return _cache["angle"]


def shaft(p, which: str, width: float | None = None):
    """Balance shaft, weight down. width: of the weight; solved when omitted."""
    import cadquery as cq
    q, k = p[which], p["shafts"]
    width = width or shaft_width(p, which)
    e = q["span"] / 2 + q["bearing_width"] / 2
    dl = k["drive_end"] - e
    s = cylx(q["bearing_bore"], -e, e).union(cylx(q["body"], -q["span"] / 2 + q["bearing_width"] / 2, q["span"] / 2 - q["bearing_width"] / 2))
    half = cylx(2 * q["radius"], -width / 2, width / 2).intersect(cq.Workplane("XY").box(300, 200, 100, centered=(True, True, False)).translate((0, 0, -100)))
    s = s.union(half).union(cylx(k["drive_diameter"], e, e + dl))
    s = s.cut(cylx(5.0, e + dl - 18, e + dl + 1)).cut(cylx(5.0, -e - 1, -e + 18))   # M6 threads, core
    key = cq.Workplane("XY").box(k["key_length"], 6, 10).translate((k["drive_end"] - 6.5, 0, k["drive_diameter"] / 2 - 3.5 + 5))
    return s.cut(key)


def shaft_moment(p, which: str) -> float:
    """Mass times radius each shaft must have, kg mm."""
    w = cylinder.shafts(p["cyl"])
    return w["w1" if which == "shaft_first" else "w2"] * p["cyl"]["test_engine"]["shaft_radius_mm"]


def shaft_width(p, which: str) -> float:
    if which in _cache:
        return _cache[which]
    want, q = shaft_moment(p, which), p[which]
    lo, hi = 2.0, q["span"] - q["bearing_width"] - 6

    def have(w):
        v = shaft(p, which, w).val()
        return -v.Volume() * STEEL * v.Center().z
    if have(hi) < want:
        raise ValueError(f"{which}: not enough room for the weight")
    for _ in range(12):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if have(mid) < want else (lo, mid)
    _cache[which] = round(hi, 1)
    return _cache[which]


def flywheel(p):
    q, k = p["flywheel"], p["crank"]
    s = cylx(q["diameter"], 0, q["width"]).edges().chamfer(1.5)
    s = s.cut(cylx(q["bore"], -1, q["width"] + 1)).cut(cylx(150.0, k["flange"], q["width"] + 1))
    for i in range(k["flange_bolts"]):
        b = 2 * math.pi * (i + 0.5) / k["flange_bolts"]
        s = s.cut(cylx(12.5, -1, 60, k["flange_bolt_circle"] / 2 * math.cos(b), k["flange_bolt_circle"] / 2 * math.sin(b)))
    for i in range(8):                                                # coupling to the dynamometer shaft
        b = 2 * math.pi * i / 8
        s = s.cut(cylx(10.2, q["width"] - 24, q["width"] + 1, 100 * math.cos(b), 100 * math.sin(b)))
    return s


# ---------------------------------------------------------------- checks

def run(p: dict) -> Report:
    r = Report("Test engine: moving parts and liner")
    g, st, c = p["eng"]["geometry"], p["eng"]["structure"], p["cyl"]
    A = math.pi / 4 * g["bore"] ** 2
    peak = p["fea"]["load"]["peak_bar"]
    gas = peak / 10 * A
    w = p["load"]["overspeed_rpm"] * math.pi / 30
    rad, lam = g["stroke"] / 2, g["stroke"] / 2 / g["rod"]
    pi_, ro, ck, li, fw = p["pin"], p["rod"], p["crank"], p["liner"], p["flywheel"]
    m = dict(pin=pin(p).val().Volume() * STEEL, piston=piston(p).val().Volume() * STEEL, rod=rod(p).val().Volume() * STEEL)
    recip = m["pin"] + m["piston"] + 0.03
    # pin: small end pushes over its width, bosses carry over theirs
    d, b = c["piston"]["pin_diameter"], c["piston"]["small_end_width"]
    boss = min(c["piston"]["boss_width"], pi_["length"] / 2 - b / 2 - 0.5)
    M = gas / 2 * (b / 2 + 0.5 + boss / 2) - gas / 2 * b / 4
    W = math.pi * (d ** 4 - pi_["bore"] ** 4) / 32 / d
    r.limit(f"Piston pin: bending stress at {peak:.0f} bar", M / W, pi_["stress_max"], "MPa")
    r.limit("Piston, pin and rings: mass, as the engine model assumes", recip, st["piston_assembly_kg"] + 0.005, "kg", "max", ".3f")
    r.limit("Rod: mass with shells and bolts, as the engine model assumes", m["rod"] + 0.075, st["rod_kg"] + 0.02, "kg", "max", ".3f")
    # rod
    small = st["rod_kg"] * st["rod_small_end_share"]
    pull = (recip + small) * rad / 1e3 * w ** 2 * (1 + lam)
    area = lambda D: 2 * ro["flange"] * ro["width_shank"] + (D - 2 * ro["flange"]) * ro["web"]
    a0 = area(ro["depth_top"])
    push = gas / a0
    amp, mean = (push + pull / a0) / 2, abs(pull / a0 - push) / 2
    r.limit("Rod shank: compression, safety against yield", ro["yield"] / push, 1.8, "", "min", ".2f")
    r.limit("Rod shank: fatigue safety", 1 / (amp / (ro["fatigue"] / 1.4) + mean / 1100), 1.5, "", "min", ".2f")
    D = (ro["depth_top"] + ro["depth_bottom"]) / 2
    Iw = 2 * ro["flange"] * ro["width_shank"] ** 3 / 12 + (D - 2 * ro["flange"]) * ro["web"] ** 3 / 12
    r.limit("Rod: buckling sideways, safety", 4 * math.pi ** 2 * ro["modulus"] * Iw / g["rod"] ** 2 / gas, 5.0, "", "min", ".1f")
    cap = 0.5 * st["rod_kg"] * (1 - st["rod_small_end_share"])
    part = pull + (st["rod_kg"] * (1 - st["rod_small_end_share"]) - cap) * rad / 1e3 * w ** 2
    r.limit("Rod bolts: clamping over the force that opens the cap", 2 * ro["bolt_clamp"] / part, 1.5, "", "min", ".2f")
    r.limit("Rod: metal outside each bolt hole", ro["half_width_max"] - ro["bolt_x"] - ro["bolt_hole"] / 2, 1.3, "mm", "min", ".1f")
    r.limit("Rod: metal between bolt hole and bearing housing", ro["bolt_x"] - ro["bolt_hole"] / 2 - g["pin_diameter"] / 2 - ro["shell"], 1.5, "mm", "min", ".1f")
    r.limit("Rod: half width at the big end, to pass through the bore", ro["half_width_max"], g["bore"] / 2 - 1, "mm", "max", ".1f")
    # cap: a curved beam between the bolts, carrying the inertia load spread over the pin
    Mc = part * 2 * ro["bolt_x"] / 16
    r.limit("Rod cap: fatigue safety in bending", 1 / (Mc / (ro["width_big"] * ro["cap"] ** 2 / 6) / 2 * (1 / (ro["fatigue"] / 1.4) + 1 / 1100)), 1.5, "", "min", ".2f")
    eye = (ro["small_od"] - c["piston"]["pin_diameter"] - 2 * ro["bush"]) / 2
    up = recip * rad / 1e3 * w ** 2 * (1 + lam)
    Me = up * (c["piston"]["pin_diameter"] / 2 + ro["bush"] + eye / 2) * 0.10      # ring under a load spread as a cosine
    se = up / 2 / ro["width_small"] / eye + Me / (ro["width_small"] * eye ** 2 / 6)
    r.limit("Rod small end: fatigue safety", 1 / (se / 2 * (1 / (ro["fatigue"] / 1.4) + 1 / 1100)), 1.5, "", "min", ".2f")
    flat = min(ck["pin_length"] - 2 * ck["fillet"] - g["pin_bearing_width"], ck["main_length"] - 0.8 - 2 * ck["fillet"] - c["test_engine"]["main_width"])
    r.limit("Crank: straight journal beyond each bearing's width", flat, 0.5, "mm", "min", ".1f")
    # crank: simply supported on its two mains
    mid = ck["pin_length"] / 2 + ck["web"] + ck["main_length"] / 2
    arm = mid - ck["pin_length"] / 2 - ck["web"] / 2
    nominal = gas / 2 * arm / (ck["web_width"] * ck["web"] ** 2 / 6) * ck["stress_factor"]
    inertia = pull / gas
    hi, lo_ = nominal, -nominal * inertia
    r.limit("Crank: fatigue safety at the pin fillet", 1 / ((hi - lo_) / 2 / ck["fatigue"] + (hi + lo_) / 2 / ck["tensile"]), 1.3, "", "min", ".2f")
    r.limit("Crank: bearing pressure, big end", gas / g["pin_diameter"] / g["pin_bearing_width"], st["bearing_limit_mpa"], "MPa")
    te = c["test_engine"]
    r.limit("Crank: bearing pressure, mains", gas / 2 / te["main_diameter"] / te["main_width"], st["bearing_limit_mpa"], "MPa")
    ang = balance(p)
    r.limit("Crank: unbalance left with the rod on the pin", abs(_cache["left"]) * 1e3, 1000.0, "g mm")
    turn = gas * rad * 0.75 / 1e3                                     # largest gas torque, near 35 degrees and 75 % of peak pressure
    grip = ck["flange_bolts"] * ck["flange_bolt_clamp"] * 0.15 * ck["flange_bolt_circle"] / 2 / 1e3
    r.limit("Crank flange: friction grip over the largest gas torque", grip / turn, 1.2, "", "min", ".2f")
    # clearance of the counterweight to the piston skirt at bottom dead center
    skirt = g["rod"] - rad + g["compression_height"] - p["fea"]["piston"]["skirt_length"]
    r.limit("Counterweight to piston skirt, bottom dead center", skirt - ck["counterweight_radius"], 3.0, "mm", "min", ".1f")
    # the counterweights' widest swing under the liner: nearest metal is the liner's bore edge over the web's outer face
    xo, bo = ck["pin_length"] / 2 + ck["web"], g["bore"] / 2 + 2
    under = g["stroke"] / 2 + g["rod"] + g["compression_height"] + c["chamber"]["squish"] - li["length"]
    r.limit("Counterweight to the liner's lower end", under - math.sqrt(ck["counterweight_radius"] ** 2 - bo ** 2 + xo ** 2), 5.0, "mm", "min", ".1f")
    # liner
    hoop = peak / 10 * g["bore"] / 2 / li["wall"]
    r.limit("Liner: fatigue safety under gas pressure", 1 / (hoop / 2 / li["fatigue"] + hoop / 2 / li["tensile"]), 1.5, "", "min", ".2f")
    # shafts
    rows = []
    for which, mult, label in (("shaft_first", 1, "First-order shaft"), ("shaft_second", 2, "Second-order shaft")):
        q = p[which]
        n = p["eng"]["target"]["speed_max_rpm"] * mult
        F = shaft_moment(p, which) / 1e3 * (n * math.pi / 30) ** 2
        life = (q["bearing_rating"] / (F / 2)) ** (10 / 3) * 1e6 / n / 60
        r.limit(f"{label}: bearing life at 7,000 engine rpm", life, p["shafts"]["life_hours_min"], "h", "min")
        r.limit(f"{label}: bearing speed", n, q["bearing_speed"], "rpm")
        width = shaft_width(p, which)
        s = F / 2 * (q["span"] / 2 - width / 4) / (math.pi / 32 * q["body"] ** 3)
        r.limit(f"{label}: bending stress, times 2 for the shoulder", 2 * s, p["shafts"]["yield"] / 2, "MPa")
        rows.append([label, f"{shaft_moment(p, which) * 1e3:,.0f}", f"{width:.1f}", f"{F / 1e3:.1f}"])
    # flywheel: solid disc with a hole, stress at the bore
    fly = flywheel(p).val()
    J = sum(_inertia(fly)) * 1e-6
    r.limit("Flywheel: inertia", J, 0.95 * te["flywheel_kgm2"], "kg m²", "min", ".2f")
    wo = fw["burst_factor"] * w
    b_, a_ = fw["diameter"] / 2e3, fw["bore"] / 2e3
    s = 3.3 / 4 * 7850 * wo ** 2 * (b_ ** 2 + 0.7 / 3.3 * a_ ** 2) / 1e6
    r.limit("Flywheel: stress at the bore, 25 % over top speed", s * 1.5, fw["yield"], "MPa")
    r.table(["part", "mass, kg"], [["piston", f"{m['piston']:.3f}"], ["piston pin", f"{m['pin']:.3f}"], ["rod, with cap, without shells and bolts", f"{m['rod']:.3f}"],
                                   ["crankshaft", f"{crank(p).val().Volume() * STEEL:.1f}"], ["liner", f"{liner(p).val().Volume() * IRON:.2f}"], ["flywheel", f"{fly.Volume() * STEEL:.1f}"]])
    r.table(["balance shaft", "mass times radius, g mm", "weight width, mm", "force at 7,000 engine rpm, kN"], rows)
    r.table(["also solved", "value"], [["crank counterweight, half angle", f"{ang:.1f}°"]])
    return r


def _inertia(v) -> list:
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    q = GProp_GProps()
    BRepGProp.VolumeProperties_s(v.wrapped, q)
    return [q.MatrixOfInertia().Value(1, 1) * STEEL]


PARTS = {"piston": piston, "piston_pin": pin, "liner": liner, "rod": rod, "crankshaft": crank,
         "balance_shaft_first": lambda p: shaft(p, "shaft_first"), "balance_shaft_second": lambda p: shaft(p, "shaft_second"), "flywheel": flywheel}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    p = load()
    code = run(p).finish("hardware/test_engine/parts.py", "docs/test-engine.md", "write" if a.write else "check" if a.check else None)
    if a.cad:
        import cadquery as cq
        os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
        for n, fn in PARTS.items():
            v = fn(p).val()
            if not v.isValid() or len(fn(p).solids().vals()) != 1:
                print(f"error: {n} is not one sound solid"); code = 1
            cq.exporters.export(cq.Workplane(obj=v), os.path.join(HERE, "out", f"{n}.step"))
    return code


if __name__ == "__main__":
    sys.exit(main())
