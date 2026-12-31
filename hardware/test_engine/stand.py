#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test engine: flywheel enclosure, belt guard, stand and encoder bracket.

    python3 stand.py [--write | --check] [--cad]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gas as G  # noqa: E402
import head as M  # noqa: E402
import housing as H  # noqa: E402
import parts  # noqa: E402
from head import bar, box  # noqa: E402
from parts import cylx, cylz  # noqa: E402
from report import Report  # noqa: E402

E, STEEL = 210000.0, 7.85e-6


def load() -> dict:
    p = G.load()
    with open(os.path.join(HERE, "stand.toml"), "rb") as f:
        p["s"] = tomllib.load(f)
    k = p["crank"]
    p["fly_x"] = k["pin_length"] / 2 + k["web"] + k["main_length"] + k["flange"]          # flywheel's front face
    return p


def tank_axis(p) -> tuple:
    y, z = G.tank_center(p)
    return y, z + p["fire"]


# ---------------------------------------------------------------- the flywheel's burst

def burst(p) -> dict:
    """Three equal pieces, at the design burst speed. SI units."""
    f, r = p["flywheel"], p["s"]["ring"]
    v = parts.flywheel(p).val()
    m, J = v.Volume() * STEEL, parts._inertia(v)
    J = sum(J) * 1e-6
    w = r["burst_over"] * r["trip_rpm"] * math.pi / 30
    b, a = f["diameter"] / 2e3, f["bore"] / 2e3
    c = 2 * math.sin(math.pi / 3) / (3 * math.pi / 3) * (b ** 3 - a ** 3) / (b ** 2 - a ** 2)          # middle of mass of a third, from the axis
    m1, v1 = m / 3, w * c
    total, moving = 0.5 * J * w * w, 3 * 0.5 * m1 * v1 * v1
    ri, t, L = r["inside"] / 2e3, r["wall"] / 1e3, (r["x"][1] - r["x"][0]) / 1e3
    used = min(L, f["width"] / 1e3 + t)                            # ring beside the pieces counts only this far
    ring = 7850 * math.pi * ((ri + t) ** 2 - ri ** 2) * used
    m2 = ring / 3
    e1 = 0.5 * m1 * v1 ** 2 * m2 / (m1 + m2)                       # lost in the blow itself
    e2 = 0.5 * m1 * v1 ** 2 * m1 / (m1 + m2)                       # left, taken up by stretching
    cw, cl = (x / 1e3 for x in r["contact"])
    shear = r["shear_share"] * r["shear_mpa"] * 1e6 * 2 * (cw + cl) * t * t
    stretch = r["flow_mpa"] * 1e6 * r["strain"] * ring / 7850 / 3
    return dict(mass=m, J=J, rpm=w * 30 / math.pi, piece=m1, speed=v1, total=total, moving=moving, ring=ring, full=ring * L / used, e1=e1, e2=e2, shear=shear, stretch=stretch, spin=(total - moving))


# ---------------------------------------------------------------- solids, engine's frame

def ring(p):
    r = p["s"]["ring"]
    return cylx(r["inside"] + 2 * r["wall"], *r["x"]).edges().chamfer(2.0).cut(cylx(r["inside"], -500, 500))


def rods(p) -> list:
    q = p["s"]["plates"]
    return [(q["rod_circle"] * math.cos(math.radians(a)), q["rod_circle"] * math.sin(math.radians(a))) for a in q["rod_deg"]]


def _outline(p, x0, x1):
    """Round plate on a leg, trimmed round the intake tank."""
    q, top = p["s"]["plates"], p["s"]["bed"]["top"]
    y, z = tank_axis(p)
    s = cylx(2 * q["radius"], x0, x1).union(box(x0, x1, -q["leg_half_width"], q["leg_half_width"], top, 0))
    s = s.cut(cylx(p["g"]["intake_tank"]["outside"] + 2 * q["tank_gap"], x0 - 1, x1 + 1, y, z))
    for a, b in rods(p):
        s = s.cut(cylx(q["rod"] + 1.0, x0 - 1, x1 + 1, a, b))
    return s


def _foot(p, x0, x1, ribs):
    """Foot plate with ribs; bolts on the bed's slots."""
    q, b = p["s"]["plates"], p["s"]["bed"]
    t, w, top = q["foot"][1], q["leg_half_width"], b["top"]
    s = box(x0, x1, -w, w, top, top + t)
    a, c = ribs
    import cadquery as cq
    for y in (-190.0, 0.0, 190.0):
        s = s.union(cq.Workplane("XZ").polyline([(a, top + t - 1), (c, top + t - 1), (a, top + t + 48)]).close().extrude(5, both=True).translate((0, y, 0)))
    for y in (-2, -1, 1, 2):
        s = s.cut(cylz(17.5, top - 1, top + t + 1, (x0 + x1) / 2 + (8 if c > a else -8), y * b["slot_pitch"]))
    return s


def front_plate(p):
    """Goes round the crankcase, block, head and engine brackets, which close the middle."""
    q, h, m = p["s"]["plates"], p["h"], p["s"]["mount"]
    x0, x1 = q["front"]
    c, W, f = h["case"], h["case"]["half_width"] + 3, p["fire"]
    s = _outline(p, x0, x1).union(_foot(p, x1 - 1, x1 + q["foot"][0], (x1 - 1, x1 + 50)))
    for y, z0, z1 in ((W, -173.0, c["top"] + 3), (c["half_width"] + m["plate"] + 6, m["upper_from"] - 3, m["top"] + 3), (h["block"]["size"][1] / 2 + 3, 0, f + 1), (106.0, f - 2, 400)):
        s = s.cut(box(x0 - 1, x1 + 0.5, -y, y, z0, z1))
    return s


def rear_plate(p):
    q = p["s"]["plates"]
    x0, x1 = q["rear"]
    s = _outline(p, x0, x1).union(_foot(p, x1 - 1, x1 + q["foot"][0], (x1 - 1, x1 + 50))).cut(cylx(q["hole"], x0 - 1, x1 + 1))
    for k in range(8):                                               # shaft guard
        a = math.radians(22.5 + 45 * k)
        s = s.cut(cylx(8.5, x0 - 1, x1 + 1, 150 * math.cos(a), 150 * math.sin(a)))
    return s


def tie_rods(p):
    q = p["s"]["plates"]
    s = None
    for y, z in rods(p):
        one = cylx(q["spacer"], q["front"][1], q["rear"][0], y, z).union(cylx(q["rod"], q["front"][0] - 14, q["rear"][1] + 14, y, z)).union(cylx(20, q["front"][0] - 10, q["front"][0], y, z)).union(cylx(20, q["rear"][1], q["rear"][1] + 10, y, z))
        s = one if s is None else s.union(one)
    return s


def mount(p, side=1):
    """Engine bracket; side 1 on the intake side."""
    import cadquery as cq
    m, c, b = p["s"]["mount"], p["h"]["case"], p["s"]["bed"]
    y0, top = c["half_width"], b["top"]
    y1, tb = y0 + m["plate"], m["base"][0]
    X = m["half_x"]
    s = box(-X, X, y0, y1, top, m["top"]).union(box(-m["upper_half_x"], m["upper_half_x"], y0, y1, m["upper_from"], m["top"])).union(box(-X, X, y0, m["base"][1], top, top + tb))
    zt, yt = m["rib_top"]
    for x in (m["rib_x"], -m["rib_x"]):
        s = s.union(cq.Workplane("YZ").polyline([(y1 - 1, top + tb - 1), (m["base"][1] - 12, top + tb - 1), (yt + 40, -230.0), (yt, zt), (y1 - 1, zt)]).close().extrude(m["rib"] / 2, both=True).translate((x, 0, 0)))
    w = m["window"]
    s = s.cut(box(-(m["rib_x"] - m["rib"] / 2), m["rib_x"] - m["rib"] / 2, y0 - 1, y1 + 1, *w))
    s = s.cut(box(-X - 10, X + 10, y0 - 1, y0 + m["relief"], top + tb, c["bottom"] + 1))
    for x in (56.0, -56.0):
        for z in (80.0, 5.0, -95.0):
            s = s.cut(bar((x, y0 - 1, z), (x, y1 + 1, z), 13.0)).cut(bar((x, y1, z), (x, y1 + 80, z), 25.0))
    for k in (2, 3):
        for x in (0.0,) if k == 2 else (-22.0, 22.0):
            s = s.cut(cylz(17.5, top - 1, top + tb + 1, x, k * b["slot_pitch"]))
    return s if side > 0 else s.mirror("XZ")


def _hull(circles, grow=0.0):
    """Convex outline round circles in the y-z plane, as points."""
    pts = [(y + (r + grow) * math.cos(math.radians(a)), z + (r + grow) * math.sin(math.radians(a))) for y, z, r in circles for a in range(0, 360, 6)]
    pts = sorted(set((round(a, 4), round(b, 4)) for a, b in pts))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def half(q):
        out = []
        for c in q:
            while len(out) > 1 and cross(out[-2], out[-1], c) <= 1e-9:
                out.pop()
            out.append(c)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def _prism(pts, x0, x1):
    import cadquery as cq
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))


def guard_circles(p) -> list:
    g, cams = p["s"]["guard"], M.V.cams_at(p)
    ty, tz = M.V.belt(p)["tensioner"]
    return [(0.0, 0.0, g["crank_r"]), (*cams["intake"], g["cam_r"]), (*cams["exhaust"], g["cam_r"]), (ty, tz, g["tension_r"])]


def guard_screws(p) -> list:
    """Hood to back plate, M5: on the lip, round the upper part."""
    cams, r = M.V.cams_at(p), p["s"]["guard"]["cam_r"] + 8
    out = [(cams["intake"][0] + r * math.cos(math.radians(a)), cams["intake"][1] + r * math.sin(math.radians(a))) for a in (-8, 40, 86)] + [(cams["exhaust"][0] + r * math.cos(math.radians(a)), cams["exhaust"][1] + r * math.sin(math.radians(a))) for a in (94, 140, 188)]
    c = _hull(guard_circles(p), 8.0)
    at = lambda z, sg: max((sg * (a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1])) for a, b in zip(c, c[1:] + c[:1]) if (a[1] - z) * (b[1] - z) < 0)) * sg
    return out + [(at(z, sg), z) for z in (140.0, 225.0) for sg in (1, -1)]


def guard_hood(p):
    g, c = p["s"]["guard"], guard_circles(p)
    t, x0, x1 = g["sheet"], g["front"], g["back"][0]
    s = _prism(_hull(c), x0, x1).cut(_prism(_hull(c, -t), x0 + t, x1 + 1))
    lip = _prism(_hull(c, g["lip"]), x1 - t, x1).cut(_prism(_hull(c, -t), x1 - t - 1, x1 + 1)).cut(box(-400, 400, -400, 400, -400, p["h"]["case"]["top"] + 6))
    s = s.union(lip).cut(box(x1 - 2.0, 0, -400, 400, -400, p["h"]["case"]["top"] + 4))        # its lower part ends at the front cover's face
    s = s.cut(cylx(g["nose_hole"], x0 - 1, x0 + t + 1))
    for y, z in guard_screws(p):
        s = s.cut(cylx(5.5, x1 - t - 1, x1 + 1, y, z))
    cams = M.V.cams_at(p)
    for n in cams:                                                   # air holes
        for k in range(12):
            a = math.radians(30 * k)
            s = s.cut(cylx(8.0, x0 - 1, x0 + t + 1, cams[n][0] + 35 * math.cos(a), cams[n][1] + 35 * math.sin(a)))
    return s


def guard_back(p):
    """Behind the pulleys: hung on the cam lid's front screws and two posts of the encoder bracket."""
    g, cams, f = p["s"]["guard"], M.V.cams_at(p), p["fire"]
    x0, x1 = g["back"]
    low = p["h"]["case"]["top"] + 3
    s = _prism(_hull(guard_circles(p), g["lip"]), x0, x1).cut(box(-400, 400, -400, 400, -400, low))
    s = s.union(box(x0, x1, -134, 134, low, low + 14))
    for n in cams:
        s = s.cut(cylx(g["hub_hole"], x0 - 1, x1 + 1, *cams[n]))
    a, b, c, d = g["bracket_window"]
    s = s.cut(box(x0 - 1, x1 + 1, a, b, c, d))
    zl = f + p["hd"]["carrier"]["top"] + 10
    s = s.union(box(x0, -52, -20, 20, zl, zl + 2)).cut(cylz(6.6, zl - 1, zl + 3, -61, 10)).cut(cylz(6.6, zl - 1, zl + 3, -61, -10))
    X = -108.0
    for y in (120.0, -120.0):
        s = s.union(box(X - 2, X, y - 13, y + 13, 98, low + 3)).union(box(X - 2, x1, y - 13, y + 13, low, low + 3)).cut(cylx(8.5, X - 3, X + 1, y, 111.0))
    for y, z in guard_screws(p):
        s = s.cut(cylx(6.9, x0 - 1, x1 + 1, y, z))
    return s


def encoder_bracket(p):
    """Four-armed plate; its posts screw onto studs in place of four of the front cover's screws."""
    e = p["s"]["encoder"]
    x0, x1 = e["x"]
    s = cylx(e["hub"], x0, x1)
    for y, z in e["posts"]:
        L, a = math.hypot(y, z), math.degrees(math.atan2(z, y))
        s = s.union(box(x0, x1, 0, L, -e["arm"] / 2, e["arm"] / 2).rotate((0, 0, 0), (1, 0, 0), a)).union(cylx(e["arm"], x0, x1, y, z))
    s = s.cut(cylx(e["bore"], x0 - 1, x1 + 1))
    for y, z in e["posts"]:
        s = s.cut(cylx(8.4, x0 - 1, x1 + 1, y, z)).cut(cylx(15.0, x0 - 1, x0 + 9, y, z))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        s = s.cut(cylx(4.2, x0 - 1, x0 + 12, 40 * math.cos(a), 40 * math.sin(a)))
    return s


def encoder_posts(p):
    e, s = p["s"]["encoder"], None
    for y, z in e["posts"]:
        a = cylx(e["post"], e["x"][1], -108.0 - (2.0 if z > 0 else 0.0), y, z)
        s = a if s is None else s.union(a)
    return s


def exhaust_at(p) -> dict:
    a = G.exhaust_tank_at(p)
    return dict(x=a["x"], y=a["y"], z=a["top"] - p["g"]["exhaust_tank"]["straight"] + p["fire"])


def exhaust_stand(p):
    """In the engine's frame. Ring on four legs; the tank's three feet bolt to the ring."""
    q, a, top = p["s"]["exhaust_stand"], exhaust_at(p), p["s"]["bed"]["top"]
    do, di, t = q["ring"]
    x, y, z = a["x"], a["y"], a["z"]
    s = cylz(do, z - t, z, x, y).cut(cylz(di, z - t - 1, z + 1, x, y))
    row = round(y / p["s"]["bed"]["slot_pitch"]) * p["s"]["bed"]["slot_pitch"]
    u = q["tube"] / 2
    for sx in (1, -1):
        for sy in (1, -1):
            cx, cy = x + sx * q["half"], row + sy * q["row"]
            s = s.union(box(cx - u, cx + u, cy - u, cy + u, top + q["base"], z - t).cut(box(cx - u + q["tube_wall"], cx + u - q["tube_wall"], cy - u + q["tube_wall"], cy + u - q["tube_wall"], top - 1, z - t)))
            s = s.union(box(min(cx - u, cx + sx * 95), max(cx + u, cx + sx * 95), cy - 45, cy + 45, top, top + q["base"]).cut(cylz(17.5, top - 1, top + 20, cx + sx * 62, cy)))
    for zz in (top + 160.0,):                                        # lower frame
        for sg in (1, -1):
            s = s.union(box(x - q["half"], x + q["half"], row + sg * q["row"] - 20, row + sg * q["row"] + 20, zz, zz + 40)).union(box(x + sg * q["half"] - 20, x + sg * q["half"] + 20, row - q["row"], row + q["row"], zz, zz + 40))
    for k in range(3):
        g = math.radians(90 + 120 * k)
        r, o = p["g"]["exhaust_tank"]["jacket_outside"] / 2 + 27, 17.0
        s = s.cut(cylz(10.2, z - t, z + 1, x + r * math.cos(g) - o * math.sin(g), y + r * math.sin(g) + o * math.cos(g)))
    s = s.cut(box(50, 400, -308, 0, z - t - 1, z + 1))            # clear of the enclosure
    return s.cut(box(x - 18, x + 18, y - 190, y - 159, z - t - 1, z + 1))                  # under the water connection


def saddle(p, x=None):
    """Under the intake tank."""
    q, top = p["s"]["saddle"], p["s"]["bed"]["top"]
    y, z = tank_axis(p)
    x = q["x"][0] if x is None else x
    R, w = p["g"]["intake_tank"]["outside"] / 2 + 3.0, q["width"] / 2
    a = math.radians(q["wrap_deg"])
    s = cylx(2 * (R + q["plate"]), x - w, x + w, y, z).cut(cylx(2 * R, x - w - 1, x + w + 1, y, z)).cut(box(x - w - 1, x + w + 1, y - 400, y + 400, z - R * math.cos(a), z + 400))
    c, k = q["column"] / 2, q["column_wall"]
    s = s.union(box(x - c, x + c, y - c, y + c, top + q["plate"], z - R - q["plate"] + 6).cut(box(x - c + k, x + c - k, y - c + k, y + c - k, top, z - R - q["plate"] - 2)).cut(cylx(2 * (R + 1), x - c - 1, x + c + 1, y, z)))
    b = p["s"]["bed"]["slot_pitch"]
    s = s.union(box(x - 60, x + 60, b - 35, 3 * b + 35, top, top + q["plate"]))
    for yy in (b, 3 * b):
        s = s.cut(box(x - 8.75, x + 8.75, yy - 14, yy + 14, top - 1, top + q["plate"] + 1))
    return s


def shaft_line(p):
    q, x = p["s"]["shaft"], p["fly_x"] + p["flywheel"]["width"]
    x1 = q["dyno"][0][0]
    return cylx(230.0, x, x + 14).union(cylx(q["outside"], x + 14, x1 - 30)).union(cylx(200.0, x + 40, x + 90)).union(cylx(200.0, x1 - 90, x1))


def shaft_guard(p):
    q, a = p["s"]["shaft"], p["s"]["plates"]["rear"][1]
    d, t = q["guard"]
    s = cylx(d, a, q["dyno"][0][0] - 6).union(cylx(330.0, a, a + 8)).cut(cylx(d - 2 * t, a - 1, 2000))
    for k in range(8):
        g = math.radians(22.5 + 45 * k)
        s = s.cut(cylx(8.5, a - 1, a + 9, 150 * math.cos(g), 150 * math.sin(g)))
    return s.cut(box(a - 1, a + 72, -400, 400, -450, -152))


def bed(p):
    b = p["s"]["bed"]
    s = box(b["x0"], b["x0"] + b["size"][0], b["y0"], b["y0"] + b["size"][1], b["top"] - b["size"][2], b["top"])
    y = math.ceil(b["y0"] / b["slot_pitch"] + 0.4) * b["slot_pitch"]
    while y < b["y0"] + b["size"][1] - 40:
        s = s.cut(box(b["x0"] - 1, b["x0"] + b["size"][0] + 1, y - 9, y + 9, b["top"] - 18, b["top"] + 1)).cut(box(b["x0"] - 1, b["x0"] + b["size"][0] + 1, y - 15, y + 15, b["top"] - 32, b["top"] - 16))
        y += b["slot_pitch"]
    return s


def dyno(p):
    a, b, c = p["s"]["shaft"]["dyno"]
    return box(*a, *b, *c)


PARTS = {"containment_ring": ring, "enclosure_front_plate": front_plate, "enclosure_rear_plate": rear_plate, "engine_mount": mount, "belt_guard_hood": guard_hood, "belt_guard_back": guard_back, "encoder_bracket": encoder_bracket, "exhaust_tank_stand": exhaust_stand,
         "intake_tank_saddle": saddle, "shaft_guard": shaft_guard}


def placed(p) -> dict:
    out = {k.replace("_", " "): fn(p) for k, fn in PARTS.items()}
    out["engine mount"], out["engine mount, exhaust side"] = mount(p), mount(p, -1)
    out["intake tank saddle, second"] = saddle(p, p["s"]["saddle"]["x"][1])
    out.update({"tie rods": tie_rods(p), "encoder posts": encoder_posts(p), "shaft": shaft_line(p), "dynamometer": dyno(p)})
    return out


def others(p) -> dict:
    """Engine, intake and exhaust, in the engine's frame."""
    f, k, h = p["fire"], p["crank"], p["h"]
    up = lambda s: s.translate((0, 0, f))
    out = {n: up(s) for n, s in list(G.engine_parts(p).items()) + list(G.placed(p).items())}
    cams = M.V.cams_at(p)
    out.update({"sump": H.sump(p), "rear cover": H.rear_cover(p), "flywheel": parts.flywheel(p).translate((p["fly_x"], 0, 0)), "crank pulley": M.crank_pulley(p), "tensioner bracket": M.tensioner_bracket(p)})
    ty, tz = M.V.belt(p)["tensioner"]
    d = p["hd"]["cam_drive"]
    out["tensioner"] = cylx(2 * d["tensioner_radius"], d["plane"] - 12, d["plane"] + 12, ty, tz)
    for n in cams:
        out[f"{n} cam hub"] = M.cam_hub(p).translate((0, *cams[n]))
    for w in ("first", "second"):
        for sd, sg in (("left", 1), ("right", -1)):
            y, z = h["train"][f"{w}_{sd}"]["at"]
            q = H.rear_housing(p, w)
            out[f"bearing housing, {w} {sd}"] = (q if sg > 0 else q.mirror("XZ")).translate((0, y, z))
    return out


MOVING = ("flywheel", "pulley", "belt", "hub", "tensioner", "shaft")
TOUCH = {frozenset(x) for x in (("containment ring", "tie rods"), ("enclosure front plate", "tie rods"), ("enclosure rear plate", "tie rods"), ("engine mount", "crankcase"), ("engine mount, exhaust side", "crankcase"), ("belt guard hood", "belt guard back"), ("belt guard hood", "front cover"),
                                ("belt guard back", "front cover"), ("belt guard back", "cam lid"), ("belt guard back", "encoder posts"), ("encoder posts", "encoder bracket"), ("encoder posts", "front cover"), ("exhaust tank stand", "exhaust tank"), ("shaft guard", "enclosure rear plate"), ("shaft", "flywheel"),
                                ("shaft", "dynamometer"), ("containment ring", "enclosure front plate"), ("containment ring", "enclosure rear plate"), ("shaft guard", "dynamometer"))}


def gaps(p) -> dict:
    P, O = placed(p), others(p)
    names, out, touch = list(P), {}, {}
    B = {n: s.val().BoundingBox() if s.solids().size() == 1 else __import__("cadquery").Compound.makeCompound(s.solids().vals()).BoundingBox() for n, s in list(P.items()) + list(O.items())}
    far = lambda a, b: max(a.xmin - b.xmax, b.xmin - a.xmax, a.ymin - b.ymax, b.ymin - a.ymax, a.zmin - b.zmax, b.zmin - a.zmax)
    import cadquery as cq
    val = lambda s: cq.Compound.makeCompound(s.solids().vals())
    for i, a in enumerate(names):
        for b, s in list(O.items()) + [(k, P[k]) for k in names[i + 1:]]:
            if frozenset((a, b)) in TOUCH:
                touch[(a, b)] = sum(x.Volume() for x in P[a].intersect(s).solids().vals())
            elif far(B[a], B[b]) < 30:
                out[(a, b)] = val(P[a]).distance(val(s))
    return dict(gap=out, touch=touch)


# ---------------------------------------------------------------- stiffness

def mount_hz(p) -> float:
    """Lowest frequency across the crank: engine as a rigid body on two brackets, each a plate with two ribs (a T), clamped to the bed."""
    import numpy as np
    m, b = p["s"]["mount"], p["s"]["bed"]
    y0, t, w = p["h"]["case"]["half_width"], m["plate"], 2 * m["half_x"]
    ribs, deep = 2 * m["rib"], 0.5 * (m["rib_top"][1] + 40 + m["base"][1] - 12) - y0 - t
    a1, a2 = w * t, ribs * deep
    c = (a1 * t / 2 + a2 * (t + deep / 2)) / (a1 + a2)
    I = w * t ** 3 / 12 + a1 * (c - t / 2) ** 2 + ribs * deep ** 3 / 12 + a2 * (t + deep / 2 - c) ** 2
    zt = -95.0                                                      # lowest screws: above them bracket and crankcase are one
    L = zt - b["top"] - m["base"][0]
    F = np.array([[L ** 3 / (3 * E * I) + 1.2 * L / (E / 2.6 * a2), 0, L * L / (2 * E * I)], [0, L / (E * (a1 + a2)), 0], [L * L / (2 * E * I), 0, L / (E * I)]])
    K = np.zeros((3, 3))
    for sg in (1, -1):                                              # tip moves with the body: y - turn * dz, z + turn * dy; slope = -turn
        dy, dz = sg * (y0 + c), zt - m["engine_middle"]
        T = np.array([[1, 0, -dz], [0, 1, dy], [0, 0, -1.0]])
        K += T.T @ np.linalg.inv(F) @ T
    M_ = np.diag([m["engine_kg"], m["engine_kg"], m["engine_kg"] * m["engine_radius"] ** 2])
    w2 = np.linalg.eigvals(np.linalg.inv(M_) @ K * 0.5 * 1e3)       # half the stiffness is lost in joints and bed: assumed
    return math.sqrt(min(w2.real)) / 2 / math.pi


def bracket_hz(p) -> float:
    """Encoder bracket: arms as beams from post to post, encoder in the middle."""
    e = p["s"]["encoder"]
    t, w = e["x"][1] - e["x"][0], e["arm"]
    k, m = 0.0, e["mass_kg"] + 2.7e-6 * math.pi / 4 * e["hub"] ** 2 * t
    for y, z in e["posts"]:
        L = math.hypot(y, z)
        k += 3 * 70000 * w * t ** 3 / 12 / L ** 3                   # hinged at the post, no slope in the middle
        m += 0.49 * 2.7e-6 * w * t * L
    return math.sqrt(k * 1e3 / m) / 2 / math.pi


def shaft_hz(p) -> dict:
    q, te = p["s"]["shaft"], p["cyl"]["test_engine"]
    J = te["flywheel_kgm2"]
    twist = math.sqrt(q["stiffness"] * (1 / J + 1 / q["dyno_inertia"])) / 2 / math.pi
    do, di = q["outside"], q["outside"] - 2 * q["wall"]
    I, m = math.pi / 64 * (do ** 4 - di ** 4), STEEL * math.pi / 4 * (do ** 2 - di ** 2)
    whirl = math.pi / 2 / q["length"] ** 2 * math.sqrt(E * I * 1e3 / m)
    return dict(twist=twist, whirl=whirl, wind=math.degrees(te["dyno_nm"] / q["stiffness"]))


# ---------------------------------------------------------------- checks

def run(p, full: bool = True) -> Report:
    s = p["s"]
    r, q, m, b, fw = s["ring"], s["plates"], s["mount"], s["bed"], p["flywheel"]
    R = Report("Test engine: flywheel enclosure, belt guard and stand")
    B = burst(p)
    R.limit("Ring against NASA's burst tests: energy it can stop over the flywheel's", B["ring"] * r["nasa_kj_kg"] * 1e3 / B["total"], 1.5, "", "min", ".2f")
    R.limit("Ring, first blow: energy to punch through over a piece's", B["shear"] / B["e1"], 1.5, "", "min", ".1f")
    R.limit("Ring, then stretching: energy it takes over what is left", B["stretch"] / B["e2"], 1.5, "", "min", ".1f")
    R.limit("Ring reaches past the flywheel, front", p["fly_x"] - r["x"][0], 15, "mm", "min")
    R.limit("Ring reaches past the flywheel, rear", r["x"][1] - p["fly_x"] - fw["width"], 23, "mm", "min")
    R.limit("Hole in the rear plate, against a flywheel that comes off whole", q["hole"], 0.7 * fw["diameter"], "mm")
    te = p["cyl"]["test_engine"]
    n0, up = p["eng"]["target"]["speed_max_rpm"], te["dyno_nm"] / (B["J"] + 0.05) * 30 / math.pi
    peak = r["trip_rpm"] + 2 * up * s["trip"]["reaction_s"]
    R.limit("Load lost at full torque: highest speed, share of the burst speed", peak / B["rpm"] * 100, 90, "%")
    hold = 2 * 4 * b["bolt_kn"] * 0.15
    R.limit("Enclosure's feet: grip over 10 g on flywheel and ring", hold * 1e3 / ((B["mass"] + B["full"]) * 98.1), 5.0, "", "min", ".1f")
    gas = p["fea"]["load"]["peak_bar"] / 10 * math.pi / 4 * p["eng"]["geometry"]["bore"] ** 2
    roll = gas * p["eng"]["geometry"]["stroke"] / 2 * 0.75
    R.limit("Engine brackets: grip of their 12 screws over the firing's twist", 12 * m["bolt_kn"] * 1e3 * 0.15 / (roll / p["h"]["case"]["half_width"]), 4.0, "", "min", ".1f")
    f = mount_hz(p)
    R.limit("Engine swaying on its brackets, over twice the crank's speed at 7,000 rpm", f / (2 * n0 / 60), 1.3, "", "min", ".1f")
    h = shaft_hz(p)
    R.limit("Shaft to the dynamometer: twisting frequency, share of the lowest firing order's at 1,500 rpm", h["twist"] / (1500 / 120) * 100, 71, "%")
    R.limit("Shaft: twist at full torque", h["wind"], 28, "°")
    R.limit("Shaft: bending frequency over its speed at the trip", h["whirl"] / (r["trip_rpm"] / 60), 3.0, "", "min", ".1f")
    R.limit("Bed on its air springs, share of the lowest firing order's frequency", b["air_spring_hz"] / (1500 / 120) * 100, 33, "%")
    R.limit("Encoder bracket: frequency over twice the crank's at 7,000 rpm", bracket_hz(p) / (2 * n0 / 60), 1.5, "", "min", ".1f")
    if full:
        D = gaps(p)
        mv = {k: v for k, v in D["gap"].items() if any(w in x for w in MOVING for x in k if x not in ("tensioner bracket", "shaft guard"))}
        st = {k: v for k, v in D["gap"].items() if k not in mv}
        a, c = min(mv, key=mv.get), min(st, key=st.get)
        R.limit(f"Closest to anything that turns ({a[0]}, {a[1]})", mv[a], 2.5, "mm", "min", ".1f")
        R.limit(f"Closest standing parts ({c[0]}, {c[1]})", st[c], 0.9, "mm", "min", ".1f")
        R.limit("Parts that touch: shared space", max(D["touch"].values()), 5.0, "mm³")
        R.gaps = D
    R.table(["burst that the ring is sized for", "value"], [["speed", f"{B['rpm']:,.0f} rpm: {r['burst_over']:.2f} times the overspeed trip"], ["energy in the flywheel", f"{B['total'] / 1e3:.0f} kJ, of which {B['moving'] / 1e3:.0f} kJ flies outward"],
                                                            ["pieces", f"3 of {B['piece']:.1f} kg at {B['speed']:.0f} m/s"], ["ring", f"{B['full']:.0f} kg; {B['ring']:.0f} kg of it counted"], ["energy at the trip itself", f"{B['total'] / r['burst_over'] ** 2 / 1e3:.0f} kJ"]])
    M_ = lambda v, d=STEEL: f"{sum(x.Volume() for x in v.solids().vals()) * d:.1f}"
    R.table(["part", "mass, kg"], [[n.replace("_", " "), M_(fn(p), 2.7e-6 if n == "encoder_bracket" else STEEL)] for n, fn in PARTS.items()])
    R.table(["also computed", "value"], [["twisting frequency of the shaft line", f"{h['twist']:.1f} Hz"], ["engine on its brackets", f"{f:.0f} Hz"], ["encoder bracket", f"{bracket_hz(p):.0f} Hz"], ["highest speed if the load is lost", f"{peak:,.0f} rpm"], ["crank above the bed, bed above the floor", f"{-b['top']:.0f} mm, about 700 mm"]])
    R.burst = B
    return R


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    p = load()
    code = run(p).finish("hardware/test_engine/stand.py", "docs/test-engine-stand.md", "write" if a.write else "check" if a.check else None)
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
