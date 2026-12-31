#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test engine: head studs, nuts, washers, head gasket and lid gasket.

    python3 joint.py [--write | --check] [--cad]

Forces while running come from head_fea.py, which holds the head on these studs.
"""
from __future__ import annotations

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import head as M  # noqa: E402
from parts import cylz  # noqa: E402
from report import Report  # noqa: E402

STEEL = 7.85e-6


def thread(p) -> dict:
    s = p["j"]["stud"]
    d, P = s["thread"], s["pitch"]
    d2, d3 = d - 0.64952 * P, d - 1.22687 * P
    return dict(pitch_d=d2, root_d=d3, area=math.pi / 4 * ((d2 + d3) / 2) ** 2, root=math.pi / 4 * d3 ** 2)


def heights(p) -> dict:
    """z above the crank's axis."""
    j, h = p["j"], p["h"]
    joint_z = h["case"]["top"]
    seat = p["fire"] + p["hd"]["head"]["cavity_floor"]
    under = seat + j["washer"]["thickness"]
    top = under + j["nut"]["height"] + j["stud"]["beyond_nut"]
    bottom = joint_z - (h["case"]["stud_depth"] - 4)
    return dict(joint=joint_z, seat=seat, under=under, top=top, bottom=bottom, length=top - bottom, free=under - joint_z)


def stiffness(p) -> dict:
    """N/mm of one stud between nut and crankcase; N/mm3 of the gasket's ring on liner and block."""
    s, H, t, j = p["j"]["stud"], heights(p), thread(p), p["j"]
    E, d = s["E"], s["thread"]
    upper = s["upper_thread"] - s["beyond_nut"] - j["nut"]["height"]
    lower = s["lower_thread"] - (H["joint"] - H["bottom"])
    shank = H["free"] - upper - lower
    c = shank / (E * math.pi / 4 * s["shank"] ** 2) + (upper + lower + 0.9 * d) / (E * t["root"])       # 0.9 d: the threads inside nut and iron give too
    return dict(stud=1 / c, ring_mm3=1 / (1 / j["block"]["seat_stiffness"] + 1 / j["gasket"]["stiffness"]))


def growth(p) -> dict:
    """mm by which a stud grows more than the block beside it. The head's own growth is in head_fea.py."""
    H, T, s, b = heights(p), p["j"]["temperature"], p["j"]["stud"], p["j"]["block"]
    f = lambda ts, tb: s["alpha"] * (ts - 20) * H["free"] - b["alpha"] * (tb - 20) * (p["h"]["deck"] - H["joint"])
    return dict(running=f(T["stud"], T["block"]), warming=f(T["stud_warming"], T["block_warming"]))


# ---------------------------------------------------------------- solids

def stud(p):
    """Lower end at z = 0."""
    s, H = p["j"]["stud"], heights(p)
    L, d = H["length"], s["thread"]
    q = cylz(d, 0, s["lower_thread"]).union(cylz(s["shank"], 0, L)).union(cylz(d, L - s["upper_thread"], L))
    return q.faces("<Z or >Z").edges().chamfer(0.9)


def nut(p):
    import cadquery as cq
    n = p["j"]["nut"]
    hx = lambda a: cq.Workplane("XY").polygon(6, n["flats"] / math.cos(math.pi / 6)).extrude(n["height"]).rotate((0, 0, 0), (0, 0, 1), a)
    return hx(0).union(hx(30)).union(cylz(n["flange"], 0, n["flange_height"])).cut(cylz(thread(p)["pitch_d"] - 0.3, -1, 50))


def washer(p):
    w = p["j"]["washer"]
    g = w["ring_groove"]
    return cylz(p["hd"]["head"]["washer"], 0, w["thickness"]).faces(">Z").edges("%CIRCLE").chamfer(0.6).cut(cylz(w["inside"], -1, 50)).cut(cylz(g[0], g[1], g[1] + g[2]))


def gasket(p):
    """Clamped, on the block's deck: z = 0 to 1; its outer part is thinner."""
    import cadquery as cq
    g, b = p["j"]["gasket"], p["h"]["block"]
    s = cq.Workplane("XY").box(b["size"][0] - 2, b["size"][1] - 2, g["body_thickness"], centered=(True, True, False)).edges("|Z").fillet(11.0)
    s = s.union(cylz(2 * g["ring_to"], 0, g["ring_thickness"])).cut(cylz(g["bore"], -1, 5))
    for sx in (1, -1):
        for sy in (1, -1):
            s = s.cut(cylz(g["stud_hole"], -1, 5, sx * p["h"]["studs"][0], sy * p["h"]["studs"][1]))
    for x, y in b["dowels"]:
        s = s.cut(cylz(g["dowel_hole"], -1, 5, x, y))
    # a tab that shows which way round it goes: front, exhaust side
    return s.union(M.box(-b["size"][0] / 2 - 5, -b["size"][0] / 2 + 4, -62, -48, 0, g["body_thickness"]))


def lid_gasket(p):
    q, c, g = p["hd"]["head"], p["hd"]["carrier"], p["j"]["lid_gasket"]
    L, W, t = q["half_length"], q["half_width_top"], g["thickness"]
    s = M.box(-L, L, -W, W, 0, t).edges("|Z").fillet(6.0).cut(M.box(-L + g["land"], L - g["land"], -c["side_inner"], c["side_inner"], -1, 5).edges("|Z").fillet(4.0))
    M6 = [(x, y) for x, y, b in M.carrier_bolts(p) if b == "M6"]
    for x, y in M6 + M.lid_bolts(p):
        s = s.union(cylz(14.0, 0, t, x, y).intersect(M.box(-L, L, -W, W, 0, t))).cut(cylz(7.0, -1, 5, x, y))
        if abs(x) > L - 6:                                        # too near the edge for a closed hole: the gasket seals on its inner side
            s = s.cut(M.box(*sorted((x, math.copysign(L + 1, x))), y - 3.5, y + 3.5, -1, 5))
    return s


PARTS = {"head_stud": stud, "head_nut": nut, "head_washer": washer, "head_gasket": gasket, "lid_gasket": lid_gasket}


# ---------------------------------------------------------------- checks

def stress(p, force: float, twist: float) -> float:
    """von Mises stress in the thread; twist: share of the tightening torque still in the stud."""
    t = thread(p)
    d = (t["pitch_d"] + t["root_d"]) / 2
    return math.hypot(force / t["area"], math.sqrt(3) * twist * torque(p)["thread"] / (math.pi * d ** 3 / 16))


def torque(p) -> dict:
    s, t, F = p["j"]["stud"], thread(p), p["j"]["stud"]["clamp_kn"] * 1e3
    a = F * t["pitch_d"] / 2 * (s["pitch"] / math.pi / t["pitch_d"] + s["friction"] / math.cos(math.pi / 6))
    return dict(thread=a, total=a + F * s["friction"] * (p["j"]["nut"]["flange"] + p["j"]["washer"]["inside"]) / 4)


def run(p) -> Report:
    j, H, t, K = p["j"], heights(p), thread(p), stiffness(p)
    s, n, w, g, R = j["stud"], j["nut"], j["washer"], j["gasket"], j["running"]
    F = p["j"]["stud"]["clamp_kn"] * 1e3
    gas = p["fea"]["load"]["peak_bar"] / 10 * math.pi / 4 * g["bore"] ** 2
    top = R["warming_kn"] * 1e3 * (1 + s["scatter"])
    r = Report("Test engine: head studs and gaskets")
    low = F * (1 - s["scatter"]) - s["settle_mm"] * K["stud"]
    r.limit("Studs, weakest after settling: clamp over the gas load", 4 * low / gas, 2.5, "", "min", ".2f")
    r.limit("Stud: stress while tightening, of its yield", 100 * stress(p, F * (1 + s["scatter"]), 1.0) / s["yield"], 92, "%")
    r.limit("Stud: stress warming up after a cold start, of its yield", 100 * stress(p, top, 0.5) / s["yield"], 92, "%")
    amp = R["gas_share_kn"] * 1e3 / 2 / t["area"]
    r.limit("Stud: fatigue safety, thread rolled after heat treatment", 0.85 * (150 / s["thread"] + 45) / amp, 2.0, "", "min", ".1f")
    r.limit("Nut: thread shear", top / (math.pi * t["pitch_d"] * (n["height"] - 2) * 0.75), n["shear_yield"] / 1.5, "MPa")
    r.limit("Crankcase: thread shear at the highest stud force", top / (math.pi * 10.2 * (H["joint"] - H["bottom"]) * 0.75), 0.6 * p["h"]["case"]["yield"], "MPa")
    area = lambda a, b: math.pi / 4 * (a * a - b * b)
    r.limit("Washer on the head: pressure at the highest stud force", top / area(p["hd"]["head"]["washer"], p["h"]["block"]["stud_hole"]), p["hd"]["head"]["bearing_max"], "MPa")
    B, li, b, c = p["eng"]["geometry"]["bore"], p["liner"], p["h"]["block"], p["h"]["case"]
    r.limit("Block: pressure under the liner's flange, all studs at their highest", 4 * top / area(li["flange_diameter"], B + 2 * li["wall"] + 0.2), c["yield"], "MPa")
    r.limit("Block: shear through the ledge, all studs at their highest", 4 * top / (math.pi * b["jacket"] * b["ledge"]), 0.58 * c["yield"] / 1.5, "MPa")
    room = p["fire"] + p["hd"]["carrier"]["stud_room"] - H["top"]
    r.limit("Stud's top to the cam carrier", room, 3.0, "mm", "min", ".1f")
    gap = g["ring_thickness"] + j["block"]["liner_above_deck"][0] - g["body_thickness"] - R["rim_down_mm"]
    shank_to = H["top"] - s["upper_thread"] - H["seat"]
    r.limit("O-ring in the sleeve: stays on the stud's smooth shank by", shank_to - w["ring_groove"][1] - w["ring_groove"][2], 0.2, "mm", "min", ".1f")
    r.limit("Gap at the head's rim: the ring round the bore carries all the force", gap, 0.02, "mm", "min", ".3f")
    r.limit("Gasket's bore to the cylinder's", (g["bore"] - B) / 2, 0.4, "mm", "min", ".1f")
    T = torque(p)
    r.table(["stud", "value"], [["length, and free length under the nut", f"{H['length']:.1f} mm, {H['free']:.1f} mm"], ["clamping force and stretch", f"{F / 1e3:.0f} kN, {F / K['stud']:.3f} mm"],
                                ["stiffness", f"{K['stud'] / 1e3:.0f} kN/mm"], ["torque to expect at that stretch", f"{T['total'] / 1e3:.0f} Nm"],
                                ["force running, and the highest while warming up", f"{R['running_kn']:.0f} kN, {R['warming_kn']:.0f} kN"], ["what each firing adds", f"{R['gas_share_kn']:.1f} kN"]])
    r.table(["part", "mass, g"], [[k.replace("_", " "), f"{fn(p).val().Volume() * (STEEL if k != 'lid_gasket' else 6.5e-6) * 1e6:.0f}"] for k, fn in PARTS.items()])
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    p = M.load()
    code = run(p).finish("hardware/test_engine/joint.py", "docs/test-engine-joint.md", "write" if a.write else "check" if a.check else None)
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
