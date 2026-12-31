#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test engine: crankcase, main bearing caps, cylinder block, covers, sump and the balance shafts' gears.

    python3 housing.py [--write | --check] [--cad]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts  # noqa: E402
from parts import STEEL, cylx, cylz  # noqa: E402
from report import Report  # noqa: E402

ALUMINUM = 2.7e-6


def load() -> dict:
    p = parts.load()
    with open(os.path.join(HERE, "housing.toml"), "rb") as f:
        p["h"] = tomllib.load(f)
    with open(os.path.join(HERE, "joint.toml"), "rb") as f:
        p["j"] = tomllib.load(f)
    with open(os.path.join(HERE, "fluids.toml"), "rb") as f:
        p["fl"] = tomllib.load(f)
    g = p["eng"]["geometry"]
    p["h"]["deck"] = g["stroke"] / 2 + g["rod"] + g["compression_height"] + p["cyl"]["chamber"]["squish"]
    p["h"]["studs"] = p["fea"]["head"]["bolt"]
    p["h"]["train"] = train(p["h"])
    return p


# ---------------------------------------------------------------- gear train

def meet(a, ra, b, rb, side):
    """Point at distance ra from a and rb from b; side +1 is left of the way from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    u = (ra * ra - rb * rb + d * d) / 2 / d
    v = math.sqrt(ra * ra - u * u)
    return (a[0] + (u * dx - side * v * dy) / d, a[1] + (u * dy + side * v * dx) / d)


def train(h) -> dict:
    """Centers (y, z), teeth, speed ratio (+: as the crank) and tooth phase of every gear with the piston at the top.

    phase: angle of a tooth's center, counterclockwise in the y-z plane, which is clockwise seen from the front."""
    G, S = h["gears"], h["shafts"]
    R = lambda n: G["module"] * n / 2
    rc, r1, r2, ir, il = (R(G[k]) for k in ("crank", "first", "second", "idler_right", "idler_left"))
    c, fr = (0.0, 0.0), (-S["first"][0], S["first"][1])
    i1 = meet(c, rc + ir, fr, ir + r1, -1)                          # above the line from the crank to the shaft
    dy = -S["second_y"] - i1[0]
    z2 = i1[1] + math.sqrt((ir + r2) ** 2 - dy * dy)
    sr, sl, fl = (-S["second_y"], z2), (S["second_y"], z2), (S["first"][0], S["first"][1])
    i3 = meet(fl, r1 + il, sl, r2 + il, -1)                         # the outer of the two solutions
    i2 = meet(c, rc + il, i3, 2 * il, 1)
    g = {"crank": (c, G["crank"]), "idler_right": (i1, G["idler_right"]), "first_right": (fr, G["first"]), "second_right": (sr, G["second"]),
         "idler_left_1": (i2, G["idler_left"]), "idler_left_2": (i3, G["idler_left"]), "first_left": (fl, G["first"]), "second_left": (sl, G["second"])}
    chain = [("crank", "idler_right"), ("idler_right", "first_right"), ("idler_right", "second_right"),
             ("crank", "idler_left_1"), ("idler_left_1", "idler_left_2"), ("idler_left_2", "first_left"), ("idler_left_2", "second_left")]
    out = {"crank": dict(at=c, teeth=G["crank"], ratio=1.0, phase=math.pi / 2)}
    for a, b in chain:
        A, (at, n) = out[a], g[b]
        al = math.atan2(at[1] - A["at"][1], at[0] - A["at"][0])
        da = (A["phase"] - al) * A["teeth"] / (2 * math.pi)          # a tooth's place on the driver, in pitches past the line of centers
        ph = al + math.pi + (0.5 - da) * 2 * math.pi / n             # the driven gear shows a gap there
        out[b] = dict(at=at, teeth=n, ratio=-A["ratio"] * A["teeth"] / n, phase=ph)
    out["chain"] = chain
    return out


def key_angle(t, name) -> float:
    """Degrees from the keyway's center to the nearest tooth center, clockwise seen from the front. Every keyway points up at top dead center."""
    pitch = 360 / t[name]["teeth"]
    return (math.degrees(t[name]["phase"]) - 90 + pitch / 2) % pitch - pitch / 2


# root fillet a hob leaves: height above the root circle and how much wider the tooth is than at the base circle, in modules
ROOT = ((0.0, 0.40), (0.05, 0.30), (0.15, 0.175), (0.30, 0.08), (0.43, 0.033))


def outline(n, G, phase=0.0, backlash=None, steps=16):
    """Points of a full involute gear, no profile shift. The root is close to what a hob leaves."""
    m, al = G["module"], math.radians(G["pressure_angle"])
    r, ra, rf = m * n / 2, m * n / 2 + m, m * n / 2 - 1.25 * m
    rb = r * math.cos(al)
    inv = math.tan(al) - al
    half = math.pi / 2 / n - (G["backlash"] if backlash is None else backlash) / 4 / r      # half tooth angle at the pitch circle; each gear gives half the backlash
    flank = []
    r0 = max(rb, rf)
    for i in range(steps + 1):
        q = r0 + (ra - r0) * i / steps
        a = math.acos(min(rb / q, 1.0))
        flank.append((q, half + inv - (math.tan(a) - a)))
    pts = []
    for k in range(n):
        c = phase + 2 * math.pi * k / n
        w = [(rf + z * m, flank[0][1] + e * m / rf) for z, e in ROOT if rf + z * m < r0 - 0.02] + flank
        pts += [(q * math.cos(c - a), q * math.sin(c - a)) for q, a in w] + [(q * math.cos(c + a), q * math.sin(c + a)) for q, a in reversed(w)]
    return pts


def gear(p, name):
    """Solid around its own axis, tooth phase as at top dead center."""
    import cadquery as cq
    h, k = p["h"], p["crank"]
    G, t = h["gears"], h["train"][name]
    x0, x1 = G["face"]
    s = cq.Workplane("YZ").workplane(offset=x0).polyline(outline(t["teeth"], G, t["phase"], steps=6)).close().extrude(x1 - x0)
    if name.startswith("idler"):
        s = s.union(cylx(48.0, x0 - 2.0, x1 + 1.0)).cut(cylx(G["idler_bore"], x0 - 5, x1 + 5))
        return s
    bore, kw, kt = (k["nose_diameter"], k["nose_key"][0], 3.8) if name == "crank" else (p["shafts"]["drive_diameter"], 6.0, 2.8)
    return s.cut(cylx(bore, x0 - 1, x1 + 1)).cut(cq.Workplane("XY").box(40, kw, 20, centered=(True, True, False)).translate(((x0 + x1) / 2, 0, bore / 2 + kt - 20)))


# ---------------------------------------------------------------- castings and plates

def tapped(core, start, direction, depth):
    import cadquery as cq
    return cq.Workplane(cq.Plane(origin=start, normal=direction, xDir=(0, 1, 0) if abs(direction[1]) < 0.9 else (1, 0, 0))).circle(core / 2).extrude(depth)


def front_bolts(h):
    """[(y, z, size)] around the front cover."""
    c, f = h["case"], h["front_cover"]
    ys, zt, zb = c["half_width"] - f["rim_side"] / 2, c["top"] - f["rim_top"] / 2, c["bottom"] + f["rim_bottom"] / 2
    q = [(s * ys, z, "M8") for s in (1, -1) for z in (zt, 45.0, -20.0, -80.0)] + [(s * y, zt, "M8") for s in (1, -1) for y in (35.0, 120.0)]
    return q + [(s * y, zb, "M6") for s in (1, -1) for y in (76.0, 122.0, 168.0)]


def sump_bolts(h):
    y1 = (h["case"]["half_width"] + h["case"]["inner_width"]) / 2
    return [(sx * 56.0, sy * y) for sx in (1, -1) for sy in (1, -1) for y in (85.0, 155.0, y1)] + [(0.0, y1), (0.0, -y1)]


def housing_bolts(h, which):
    """Bolt places on a rear bearing housing, from its axis; +y is away from the engine's middle."""
    r = h["rear_housing"][f"{which}_bolt_circle"] / 2
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in (0, 60, -60, 120, -120)]


CORE = {"M5": 4.2, "M6": 5.0, "M8": 6.8, "M10": 8.5, "M12": 10.2, "M11x1.25": 9.8, "M14x1.5": 12.5}


def case(p):
    import cadquery as cq
    h = p["h"]
    c, t, bf, rh = h["case"], h["train"], h["bearing_fit"], h["rear_housing"]
    X, W, top, bot = c["half_length"], c["half_width"], c["top"], c["bottom"]
    s = cq.Workplane("XY").box(2 * X, 2 * W, top - bot, centered=(True, True, False)).translate((0, 0, bot)).edges("|X").fillet(10.0)
    s = s.cut(cq.Workplane("XY").box(2 * c["inner"], 2 * c["inner_width"], top - c["roof"] - bot + 1, centered=(True, True, False)).translate((0, 0, bot - 1)).edges("|X and >Z").fillet(12.0))
    for w in ("first", "second"):                                   # inward bosses for the bearings' lips
        for sd in ("left", "right"):
            y, z = t[f"{w}_{sd}"]["at"]
            d = rh[f"{w}_body"] + 12 if w == "first" else rh[f"{w}_body"] + 10
            b = cylx(d, c["boss_inner"], c["inner"] + 1, y, z).union(cylx(bf[f"{w}_outer"] + 16, -c["inner"] - 1, -c["boss_inner"], y, z))
            s = s.union(b.intersect(cq.Workplane("XY").box(200, 2 * c["inner_width"] + 2, 2 * (top - c["roof"]) + 2)).cut(cylx(2 * p["crank"]["counterweight_radius"] + 8, -60, 60)))
    s = s.cut(cylz(c["spigot"], top - h["block"]["spigot_length"] - 6, top + 1))
    s = s.cut(cq.Workplane("XY").box(200, c["slot"], -bot + 1, centered=(True, True, False)).translate((0, 0, bot - 1)))
    s = s.cut(cylx(c["main_housing"], -100, 100))
    for w in ("first", "second"):
        q = p[f"shaft_{w}"]
        x_in, x_out = q["span"] / 2 - q["bearing_width"] / 2, q["span"] / 2 + q["bearing_width"] / 2
        for sd, sg in (("left", 1), ("right", -1)):
            y, z = t[f"{w}_{sd}"]["at"]
            s = s.cut(cylx(bf[f"{w}_lip"], -100, 0, y, z)).cut(cylx(bf[f"{w}_outer"], -100, -x_in, y, z)).cut(cylx(bf[f"{w}_outer"] + 3.0, -x_out - 2.3, -x_out - 0.1, y, z))
            s = s.cut(cylx(rh[f"{w}_body"], 0, 100, y, z))
            for a, b in housing_bolts(h, w):
                s = s.cut(tapped(CORE["M6"], (X, y + sg * a, z + b), (-1, 0, 0), 14.0))
    for n in ("idler_right", "idler_left_1", "idler_left_2"):       # spindle registers
        y, z = t[n]["at"]
        s = s.cut(cylx(h["gears"]["idler_shaft"], -X - 1, -X + 10, y, z)).cut(tapped(CORE["M10"], (-X + 9, y, z), (1, 0, 0), 20.0))
    for sx in (1, -1):
        for sy in (1, -1):
            s = s.cut(tapped(CORE[h["cap"]["bolt"]], (sx * 56.0, sy * h["cap"]["bolt_y"], -1), (0, 0, 1), h["cap"]["bolt_thread"] + 7))
            s = s.cut(tapped(CORE[h["block"]["stud"]], (sx * h["studs"][0], sy * h["studs"][1], top + 1), (0, 0, -1), c["stud_depth"] + 1))
            for z in (80.0, 5.0, -95.0):
                s = s.cut(tapped(CORE["M12"], (sx * 56.0, sy * (W + 1), z), (0, -sy, 0), 16.0))
        a, b = cq.Vector(sx * 56.0, *c["oil_port"]), cq.Vector(sx * 56.0, *c["oil_to"])
        d = (b - a).normalized()
        s = s.cut(cq.Workplane(cq.Plane(origin=a - d * 6, normal=d, xDir=(1, 0, 0))).circle(c["oil_drill"] / 2).extrude((b - a).Length + 6))
        s = s.cut(cylz(11.8, top - 13, top + 1, sx * 56.0, c["oil_port"][0]))
    for y, z, b in front_bolts(h):
        s = s.cut(tapped(CORE[b], (-X, y, z), (1, 0, 0), 14.0 if b == "M8" else 10.0))
    for x, y in sump_bolts(h):
        s = s.cut(tapped(CORE["M8"], (x, y, bot), (0, 0, 1), 14.0))
    for y, z in rear_bolts(h):
        s = s.cut(tapped(CORE["M5"], (X, y, z), (-1, 0, 0), 12.0))
    j = p["fl"]["jet"]                                              # piston cooling jet, from inside
    s = s.cut(cylz(j["shank"] + 0.5, top - c["roof"] - 1, top + 1, *j["at"])).cut(cylz(3.0, top - c["roof"] - 1, top - c["roof"] + 5, *j["pin"]))
    return s.cut(cylz(24.1, top - 20, top + 1, 0, -130.0))          # breather, G3/4


def rear_bolts(h):
    return [(s * y, z) for y, z in h["rear_cover"]["bolts"] for s in (1, -1)] + [(0.0, 80.0)]


def cap(p, which="front"):
    """Main bearing cap, joint face at z = 0; both are the same but for the thrust rebates of the rear one."""
    import cadquery as cq
    c, q = p["h"]["case"], p["h"]["cap"]
    w = c["half_length"] - c["inner"]
    s = cq.Workplane("XY").box(w, c["slot"], q["height"], centered=(True, True, False)).translate((0, 0, -q["height"])).edges("|X and <Z").chamfer(14.0, 24.0)
    s = s.cut(cylx(c["main_housing"], -100, 100))
    for sy in (1, -1):
        s = s.cut(cylz(14.5, -100, 1, 0, sy * q["bolt_y"])).cut(cylz(26.0, -100, -q["height"] + 16.0, 0, sy * q["bolt_y"]))
    return s


def block(p):
    """Cylinder block, joint to the crankcase at its real height."""
    import cadquery as cq
    h, li, B = p["h"], p["liner"], p["eng"]["geometry"]["bore"]
    b, c, deck = h["block"], h["case"], h["deck"]
    od = B + 2 * li["wall"]
    s = cq.Workplane("XY").box(*b["size"], deck - c["top"], centered=(True, True, False)).translate((0, 0, c["top"])).edges("|Z").fillet(12.0)
    s = s.union(cylz(c["spigot"], c["top"] - b["spigot_length"], c["top"] + 1))
    seat = deck - li["flange_height"]
    s = s.cut(cylz(li["flange_diameter"] + 0.1, seat, deck + 1)).cut(cylz(od + 0.2, 0, deck)).cut(cylz(li["seal_land"], 0, b["jacket_from"] + 1)).cut(cylz(b["jacket"], b["jacket_from"], seat - b["ledge"]))
    for sx in (1, -1):
        for sy in (1, -1):
            s = s.cut(cylz(b["stud_hole"], 0, 400, sx * h["studs"][0], sy * h["studs"][1]))
    y = b["size"][1] / 2
    for sy, z in ((-1, b["jacket_from"] + 12.0), (1, seat - b["ledge"] - 11.0)):       # coolant in low, out high: G1/2
        s = s.cut(tapped(18.6, (0, sy * (y + 1), z), (0, -sy, 0), y - b["jacket"] / 2 + 6))
    for x, yy in b["dowels"]:
        s = s.cut(cylz(8.0, deck - 12.0, deck + 1, x, yy))
    for y, z in ((35.0, 145.0), (-35.0, 145.0), (35.0, 195.0), (-35.0, 195.0)):            # belt tensioner's bracket (head.py)
        s = s.cut(tapped(CORE["M8"], (-b["size"][0] / 2, y, z), (1, 0, 0), 14.0))
    return s


def rear_housing(p, which):
    """Around the shaft's axis; +y is away from the engine's middle."""
    import cadquery as cq
    h, q = p["h"], p[f"shaft_{which}"]
    r, X = h["rear_housing"], h["case"]["half_length"]
    x_out = q["span"] / 2 + q["bearing_width"] / 2
    s = cylx(r[f"{which}_body"], h["case"]["boss_inner"], X + 1).union(cylx(r[f"{which}_flange"], X, X + r["flange_thickness"]))
    if which == "first":
        cut = h["shafts"]["first"][0] - r["flat_y"]
        s = s.cut(cq.Workplane("XY").box(50, 100, 300).translate((X + 25, -cut - 50, 0)))
    od = h["bearing_fit"][f"{which}_outer"]
    s = s.cut(cylx(od, 0, x_out + 0.1)).cut(cylx(od - 8, 0, X - 4)).cut(cylx(od + 3, x_out - q["bearing_width"] - 2.2, x_out - q["bearing_width"]))
    s = s.cut(cylx(r[f"{which}_body"] + 1, X - 9.4, X - 5.8).cut(cylx(r[f"{which}_body"] - 4.4, X - 10, X - 5)))       # O-ring
    for y, z in housing_bolts(h, which):
        s = s.cut(cylx(6.6, 0, 200, y, z))
    return s


def front_cover(p):
    import cadquery as cq
    c, f = p["h"]["case"], p["h"]["front_cover"]
    X, W = -c["half_length"], c["half_width"]
    s = cq.Workplane("XY").box(X - f["end"], 2 * W, c["top"] - c["bottom"], centered=(False, True, False)).translate((f["end"], 0, c["bottom"])).edges("|X").fillet(10.0)
    z0, z1, y = c["bottom"] + f["rim_bottom"], c["top"] - f["rim_top"], W - f["rim_side"]
    s = s.cut(cq.Workplane("XY").box(100, 2 * y, z1 - z0, centered=(False, True, False)).translate((f["end"] + f["floor"], 0, z0)).edges("|X").fillet(12.0))
    s = s.cut(cylx(f["seal"][1], f["end"] - 1, f["end"] + f["seal"][2])).cut(cylx(f["seal"][0] + 5, -200, 0))
    for yb, z, b in front_bolts(p["h"]):
        s = s.cut(cylx(9.0 if b == "M8" else 6.6, -200, 0, yb, z))
    from fluids import gear_jets
    g = p["fl"]["gear_oil"]                                         # oil for the gears: drillings in the floor, one jet at each mesh
    rod = lambda a, b, d: (lambda A, B: cq.Workplane(cq.Plane(origin=A, normal=B - A)).circle(d / 2).extrude((B - A).Length))(cq.Vector(*a), cq.Vector(*b))
    for a, b in g["lines"]:
        k = 2.0 / math.dist(a, b)
        s = s.cut(rod((g["x"], a[0] - k * (b[0] - a[0]), a[1] - k * (b[1] - a[1])), (g["x"], *b), g["hole"]))
    for y, z in g["feeds"]:
        s = s.cut(cylx(8.8, f["end"] - 1, f["end"] + 11, y, z))
    face = p["h"]["gears"]["face"][0]
    for m in gear_jets(p):
        s = s.cut(rod((g["x"], *m["start"]), (face, *m["to"]), g["jet"]))
    return s


def rear_cover(p):
    import cadquery as cq
    c, r = p["h"]["case"], p["h"]["rear_cover"]
    x0, x1 = c["half_length"], c["half_length"] + r["thickness"]
    low = cq.Workplane("XY").box(x1 - x0, 2 * r["half_width"], -c["bottom"], centered=(False, True, False)).translate((x0, 0, c["bottom"]))
    up = cq.Workplane("XY").box(x1 - x0, 2 * r["upper_half_width"], r["upper"] + 1, centered=(False, True, False)).translate((x0, 0, -1))
    s = low.union(up).union(cylx(2 * r["radius"], x0, x1))
    s = s.cut(cylx(r["seal"][1], x1 - r["seal"][2], x1 + 1)).cut(cylx(r["seal"][0] + 6, 0, 200))
    for y, z in rear_bolts(p["h"]):
        s = s.cut(cylx(5.5, 0, 200, y, z)).cut(cylx(9.5, x1 - 5.5, 200, y, z))
    return s


def sump(p):
    import cadquery as cq
    c, q = p["h"]["case"], p["h"]["sump"]
    top = c["bottom"]
    s = cq.Workplane("XY").box(2 * q["half_length"], 2 * c["half_width"], q["depth"], centered=(True, True, False)).translate((0, 0, top - q["depth"])).edges("|Z").fillet(10.0)
    s = s.cut(cq.Workplane("XY").box(2 * c["inner"], 2 * c["inner_width"], q["depth"], centered=(True, True, False)).translate((0, 0, top - q["depth"] + q["wall"])).edges("|Z").fillet(8.0))
    for x, y in sump_bolts(p["h"]):
        s = s.cut(cylz(9.0, -400, 0, x, y)).cut(cylz(15.0, -400, top - 20.0, x, y))
    u = p["fl"]["sump_ports"]
    s = s.cut(tapped(30.3, (u["scavenge"][0], c["half_width"] + 1, u["scavenge"][1]), (0, -1, 0), 40.0))       # oil out, G1
    for x, z in u["returns"]:                                       # oil back from the head, G1/2
        s = s.cut(tapped(18.6, (x, -c["half_width"] - 1, z), (0, 1, 0), 40.0))
    return s


def spindle(p):
    """Idler spindle, on its own axis, in place along x."""
    h, d = p["h"], p["h"]["gears"]["idler_shaft"]
    X, (x0, x1) = -h["case"]["half_length"], h["gears"]["face"]
    s = cylx(d, x0 - 1.9, X + 9.8).union(cylx(d + 6, x1 + 1.0, X))
    return s.faces("<X or >X").edges().chamfer(0.5).cut(cylx(10.5, -200, 0))


def spacer(p, which):
    q = p[f"shaft_{which}"]
    x = q["span"] / 2 + q["bearing_width"] / 2
    return cylx(q["bearing_bore"] + 5, p["h"]["gears"]["face"][1], -x).cut(cylx(p["shafts"]["drive_diameter"] + 0.1, -200, 0))


def washer(p):
    t = p["h"]["thrust"]
    s = cylx(t["outside"], 0, t["thickness"]).cut(cylx(t["inside"], -1, 10))
    import cadquery as cq
    return s.intersect(cq.Workplane("XY").box(50, 200, 100, centered=(True, True, False)))


PARTS = {"crankcase": case, "main_cap": cap, "cylinder_block": block, "front_cover": front_cover, "rear_cover": rear_cover, "sump": sump,
         "rear_housing_first": lambda p: rear_housing(p, "first"), "rear_housing_second": lambda p: rear_housing(p, "second"),
         "idler_spindle": spindle, "spacer_first": lambda p: spacer(p, "first"), "spacer_second": lambda p: spacer(p, "second"), "thrust_washer": washer,
         **{f"gear_{n}": (lambda n: lambda p: gear(p, n))(n) for n in ("crank", "idler_right", "idler_left_1", "first_right", "first_left", "second_right", "second_left")}}


# ---------------------------------------------------------------- checks

def inertia(v) -> float:
    """About the x axis through the origin, kg m2, as steel."""
    c = v.Center()
    return (parts._inertia(v)[0] + v.Volume() * STEEL * (c.y ** 2 + c.z ** 2)) * 1e-6


def overlaps(p) -> list:
    """Volumes, mm3, that parts share anywhere in a turn. [(name, volume)]"""
    import cadquery as cq
    h, g, k = p["h"], p["eng"]["geometry"], p["crank"]
    C, B, L = case(p), block(p), parts.liner(p).translate((0, 0, h["deck"]))
    caps = cap(p).translate((56, 0, 0)).union(cap(p).translate((-56, 0, 0)))
    a, w, R = k["pin_length"] / 2, k["web"], k["counterweight_radius"]
    spun = cylx(2 * R, a, a + w).union(cylx(2 * R, -a - w, -a)).union(cylx(2 * (g["stroke"] / 2 + g["pin_diameter"] / 2), -a, a))
    vol = lambda s, t: sum(x.Volume() for x in s.intersect(t).solids().vals())
    out = [("cranks' swing and crankcase", vol(spun, C)), ("cranks' swing and caps", vol(spun, caps)), ("cranks' swing and liner", vol(spun, L)), ("cranks' swing and block", vol(spun, B)),
           ("block and crankcase", vol(B, C)), ("caps and crankcase", vol(caps, C)), ("liner and block", vol(L, B))]
    swings = []
    for n in ("first", "second"):
        q, wd = p[f"shaft_{n}"], parts.shaft_width(p, f"shaft_{n}")
        for sd in ("left", "right"):
            y, z = h["train"][f"{n}_{sd}"]["at"]
            swings.append(cylx(2 * q["radius"], -wd / 2, wd / 2, y, z).union(cylx(q["body"], -40, 40, y, z)))
        rh = rear_housing(p, n)
        out.append((f"{n} rear housing and crankcase", vol(rh.translate((0, *h["train"][f"{n}_left"]["at"])), C)))
        out.append((f"{n} rear housing and rear cover", vol(rh.translate((0, *h["train"][f"{n}_left"]["at"])), rear_cover(p))))
    sw = swings[0]
    for s in swings[1:]:
        sw = sw.add(s)
    sw = cq.Workplane(obj=cq.Compound.makeCompound(sw.vals()))
    out += [("balance weights' swing and crankcase", vol(sw, C)), ("balance weights' and cranks' swing", vol(sw, spun)), ("balance weights' swing and sump", vol(sw, sump(p)))]
    rod, r = parts.rod(p), g["stroke"] / 2
    worst = {"liner": 0.0, "block": 0.0, "crankcase": 0.0, "balance weights": 0.0, "sump": 0.0}
    S = sump(p)
    for d in range(0, 360, 15):
        t = math.radians(d)
        s = rod.rotate((0, 0, 0), (1, 0, 0), math.degrees(-math.asin(r * math.sin(t) / g["rod"]))).translate((0, -r * math.sin(t), r * math.cos(t)))
        for n, o in (("liner", L), ("block", B), ("crankcase", C), ("balance weights", sw), ("sump", S)):
            worst[n] = max(worst[n], vol(s, o))
    out += [(f"rod and {n}", v) for n, v in worst.items()]
    # gear train against the walls and the front cover
    gears = [gear(p, n).translate((0, *t["at"])) for n, t in h["train"].items() if n != "chain"]
    F = front_cover(p)
    out.append(("gears and front cover", sum(vol(x, F) for x in gears)))
    out.append(("gears and crankcase", sum(vol(x, C) for x in gears)))
    return out


def run(p) -> Report:
    r = Report("Test engine: crankcase, block and gears")
    h, g, st = p["h"], p["eng"]["geometry"], p["eng"]["structure"]
    c, q, b, G, t = h["case"], h["cap"], h["block"], h["gears"], h["train"]
    peak = p["fea"]["load"]["peak_bar"] / 10
    gas = peak * math.pi / 4 * g["bore"] ** 2
    main = gas * q["load_share"]
    width = c["half_length"] - c["inner"]
    # main bearing caps
    r.limit("Main bearing caps: bolt clamp over the gas load", 2 * q["bolt_clamp"] / main, 2.5, "", "min", ".1f")
    depth = q["height"] - c["main_housing"] / 2
    s = main * 2 * q["bolt_y"] / 8 / (width * depth ** 2 / 6)
    r.limit("Main bearing caps: fatigue safety in bending", 1 / (s / 2 / c["fatigue"] + s / 2 / c["tensile"]), 2.0, "", "min", ".1f")
    shear = q["bolt_clamp"] / (math.pi * 13.0 * q["bolt_thread"] * 0.75)
    r.limit("Main bearing bolts: thread shear in the iron", shear, 0.6 * c["yield"], "MPa")
    web = min(q["bolt_y"] - 7 - c["main_housing"] / 2, h["shafts"]["first"][0] - h["rear_housing"]["first_body"] / 2 - c["slot"] / 2)
    r.limit("Crankcase: thinnest iron between main bearing, bolts and shaft bores", web, 7.0, "mm", "min", ".1f")
    # rear wall between the cap's slot and the side: carries the gas load up to the head's studs
    net = 2 * width * (c["half_width"] - c["slot"] / 2 - h["rear_housing"]["first_body"])
    s = main / net * 3.0
    r.limit("Crankcase wall: fatigue safety, stress factor 3", 1 / (s / 2 / c["fatigue"] + s / 2 / c["tensile"]), 3.0, "", "min", ".1f")
    # studs through head and block into the crankcase
    clamp = 4 * p["j"]["stud"]["clamp_kn"] * 1e3
    r.limit("Head studs: clamp over the gas load", clamp / gas, st["clamp_ratio_min"], "", "min", ".2f")
    r.limit("Head studs: thread shear in the iron", clamp / 4 / (math.pi * 10.2 * (c["stud_depth"] - 4) * 0.75), 0.6 * c["yield"], "MPa")
    od = g["bore"] + 2 * p["liner"]["wall"]
    seat = math.pi / 4 * (p["liner"]["flange_diameter"] ** 2 - (od + 0.2) ** 2)
    r.limit("Block: pressure under the liner's flange", clamp / seat, c["yield"], "MPa")
    ledge = clamp / (math.pi * b["jacket"] * b["ledge"])
    r.limit("Block: shear through the ledge that holds the liner", ledge, 0.58 * c["yield"] / 1.5, "MPa")
    r.limit("Liner and piston: skirt left inside the liner at bottom dead center",
            (g["rod"] - g["stroke"] / 2 + g["compression_height"] - p["fea"]["piston"]["skirt_length"]) - (h["deck"] - p["liner"]["length"]), 2.0, "mm", "min", ".1f")
    k = p["crank"]
    flt = k["main_length"] - width - 2 * h["thrust"]["thickness"]
    r.limit("Rear main: end float, smallest", flt, 0.10, "mm", "min", ".2f"); r.limit("Rear main: end float, largest", flt, 0.20, "mm", "max", ".2f")
    # gear train
    tooth = lambda n: G["module"] * t[n]["teeth"] / 2
    err = max(abs(math.dist(t[a]["at"], t[d]["at"]) - tooth(a) - tooth(d)) for a, d in t["chain"])
    r.limit("Gears: center distances off nominal", err, 0.001, "mm", "max", ".4f")
    names = [n for n in t if n != "chain"]
    met = {frozenset(x) for x in t["chain"]}
    gap = min(math.dist(t[a]["at"], t[d]["at"]) - tooth(a) - tooth(d) - 2 * G["module"] for i, a in enumerate(names) for d in names[i + 1:] if frozenset((a, d)) not in met)
    r.limit("Gears that must not touch: smallest gap", gap, 3.0, "mm", "min", ".1f")
    signs = [t["first_right"]["ratio"], t["first_left"]["ratio"], t["second_right"]["ratio"], t["second_left"]["ratio"]]
    r.limit("Balance shafts: speed error against crank and twice crank", max(abs(abs(signs[0]) - 1), abs(abs(signs[1]) - 1), abs(abs(signs[2]) - 2), abs(abs(signs[3]) - 2), abs(signs[0] + signs[1]), abs(signs[2] + signs[3])), 1e-9, "", "max", ".0f")
    J1 = inertia(parts.shaft(p, "shaft_first").val()) + inertia(gear(p, "first_left").val())
    J2 = inertia(parts.shaft(p, "shaft_second").val()) + inertia(gear(p, "second_left").val())
    Ji = inertia(gear(p, "idler_left_1").val())
    acc = gas * g["stroke"] / 2 * 0.75 / 1e3 / p["cyl"]["test_engine"]["flywheel_kgm2"]
    ri = G["crank"] / G["idler_left"]
    T = (J1 + 4 * J2 + 2 * ri ** 2 * Ji) * acc + 3 * G["drag_nm"]
    F = T * G["dynamic_factor"] / (tooth("crank") / 1e3)
    face = G["face"][1] - G["face"][0]
    r.limit("Gears: bending at the tooth's root", F / face / G["module"] / 0.32, G["bending_limit"], "MPa")
    al = math.radians(G["pressure_angle"])
    d1, u = G["module"] * G["idler_left"], G["crank"] / G["idler_left"]
    r.limit("Gears: contact pressure", 189.8 * math.sqrt(F / face / d1 * (u + 1) / u * 2 / (math.cos(al) ** 2 * math.tan(al))), G["contact_limit"], "MPa")
    n = p["eng"]["target"]["speed_max_rpm"]
    r.limit("Gears: speed at the pitch circle", n * math.pi / 30 * tooth("crank") / 1e3, 35.0, "m/s")
    ni = n * ri
    r.limit("Idlers: bearing speed", ni, G["idler_speed"], "rpm")
    pair = G["idler_rating"] * 2 ** 0.7
    r.limit("Idlers: bearing life at 7,000 engine rpm", (pair / (2 * F * G["idler_mean_load"])) ** 3 * 1e6 / ni / 60, p["shafts"]["life_hours_min"], "h", "min")
    r.limit("Parts that share space, anywhere in a turn", sum(v for _, v in overlaps(p)), 1.0, "mm³")
    M = lambda s, rho: s.val().Volume() * rho
    r.table(["part", "mass, kg"], [["crankcase", f"{M(case(p), c['density']):.1f}"], ["main bearing cap, each", f"{M(cap(p), c['density']):.2f}"], ["cylinder block", f"{M(block(p), c['density']):.1f}"],
                                   ["front cover", f"{M(front_cover(p), ALUMINUM):.1f}"], ["rear cover", f"{M(rear_cover(p), ALUMINUM):.2f}"], ["sump", f"{M(sump(p), ALUMINUM):.1f}"]])
    label = {"crank": "crank", "idler_right": "idler, right", "first_right": "first-order shaft, right", "second_right": "second-order shaft, right", "idler_left_1": "first idler, left", "idler_left_2": "second idler, left",
             "first_left": "first-order shaft, left", "second_left": "second-order shaft, left"}
    r.table(["gear (sides seen from the front)", "teeth", "y, mm", "z, mm", "turns per crank turn", "tooth from keyway"],
            [[label[n], str(t[n]["teeth"]), f"{t[n]['at'][0]:.3f}", f"{t[n]['at'][1]:.3f}", f"{t[n]['ratio']:+.3f}", "" if "idler" in n else f"{key_angle(t, n):+.2f}°"] for n in names])
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    p = load()
    code = run(p).finish("hardware/test_engine/housing.py", "docs/test-engine.md", "write" if a.write else "check" if a.check else None)
    for n, v in overlaps(p):
        if v > 0.5:
            print(f"error: {n} share {v:.0f} mm3"); code = 1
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
