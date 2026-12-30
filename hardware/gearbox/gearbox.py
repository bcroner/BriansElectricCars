#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Open 8-speed hybrid gearbox: kinematics, torques, strength, packaging and acceleration.

    python3 gearbox.py [--write | --check] [--cad]

Speeds and torques are exact solutions of the planetary-set equations. Gear
and clutch sizing uses short forms of the usual contact, bending and plate-
clutch formulas; ISO 6336 calculations and tests have to follow.
"""
from __future__ import annotations

import argparse
import itertools
import math
import os
import sys
import tomllib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
from report import Report  # noqa: E402

G = 9.80665


def load() -> dict:
    with open(os.path.join(HERE, "gearbox.toml"), "rb") as f:
        return tomllib.load(f)


class Gearbox:
    def __init__(self, c: dict):
        self.c = c
        self.sh = sorted({s for g in c["set"] for s in g["shafts"]} | {"in", "out", "case"})
        self.ix = {s: i for i, s in enumerate(self.sh)}
        self.gears = []
        for combo in itertools.combinations(range(len(c["element"])), 3):
            g = self.gear(combo)
            if g:
                self.gears.append(g)
        self.gears.sort(key=lambda g: -g["ratio"])

    def gear(self, combo) -> dict | None:
        """Speeds of all shafts (input = 1) and torques of all sets and elements (input torque = 1)."""
        n, ix, sets, el = len(self.sh), self.ix, self.c["set"], self.c["element"]
        A, b = np.zeros((n, n)), np.zeros(n)
        for r, g in enumerate(sets):
            k = g["teeth"][2] / g["teeth"][0]
            for s, co in zip(g["shafts"], (1, -(1 + k), k)):
                A[r, ix[s]] += co
        r = len(sets)
        A[r, ix["case"]] = 1
        A[r + 1, ix["in"]] = 1; b[r + 1] = 1
        for j, e in enumerate(combo):
            p, q = el[e]["joins"]
            A[r + 2 + j, ix[p]] += 1; A[r + 2 + j, ix[q]] -= 1
        if abs(np.linalg.det(A)) < 1e-9:
            return None
        w = np.linalg.solve(A, b)
        if abs(w[ix["out"]]) < 1e-6:
            return None
        # torque balance of every shaft but the case
        rows = [s for s in self.sh if s != "case"]
        T, t0 = np.zeros((len(rows), len(rows))), np.zeros(len(rows))
        for g_i, g in enumerate(sets):
            k = g["teeth"][2] / g["teeth"][0]
            for s, co in zip(g["shafts"], (1, -(1 + k), k)):
                if s != "case":
                    T[rows.index(s), g_i] += co
        for j, e in enumerate(combo):
            p, q = el[e]["joins"]
            for s, co in ((p, 1), (q, -1)):
                if s != "case":
                    T[rows.index(s), len(sets) + j] += co
        T[rows.index("out"), -1] = 1
        t0[rows.index("in")] = -1
        t = np.linalg.solve(T, t0)
        loss = sum(self.c["design"]["mesh_loss"] * abs(t[i] * (w[ix[g["shafts"][0]]] - w[ix[g["shafts"][1]]])) for i, g in enumerate(sets))
        return dict(ratio=1 / w[ix["out"]], closed=combo, speed=dict(zip(self.sh, w)), sun=t[:len(sets)],
                    element=dict(zip(combo, t[len(sets):len(sets) + 3])), out=t[-1], efficiency=1 - loss)


def buildable(c: dict) -> bool:
    """Can the shafts, drums and shift elements nest around one axis without crossing?

    In a half section the parts form a graph (shafts joined by sets and by
    elements) that must be planar with input, output and case on the outside.
    """
    import networkx as nx
    g = nx.Graph()
    for s in c["set"]:
        for x in s["shafts"]:
            g.add_edge("set" + s["name"], x)
    for e in c["element"]:
        for x in e["joins"]:
            g.add_edge("element" + e["name"], x)
    for x in ("in", "out", "case"):
        g.add_edge("outside", x)
    return nx.check_planarity(g)[0]


def acceleration(c: dict, ratios: list[float], eff: list[float], mph: float = 60.0) -> float:
    v, d = c["vehicle"], c["design"]
    rt = v["tire_radius_mm"] / 1000
    u = t = 0.0
    dt = 0.002
    while u < mph * 0.44704:
        best = 0.0
        for i, e in zip(ratios, eff):
            total = i * v["final_drive"]
            rpm = u / rt * total * 30 / math.pi
            if rpm > d["input_speed_max_rpm"]:
                continue
            tq = min(d["input_torque_nm"], v["combined_power_kw"] * 1e3 / max(rpm * math.pi / 30, 1))
            best = max(best, tq * total * e * v["driveline_efficiency"] / rt)
        f = min(best, v["grip"] * v["mass_kg"] * G) * min(1.0, t / v["torque_build_s"])
        drag = 0.6 * v["cda_m2"] * u * u + 0.012 * v["mass_kg"] * G
        u += (f - drag) / (v["mass_kg"] * 1.04) * dt
        t += dt
    return t


def run(c: dict) -> Report:
    r = Report("Open 8-speed gearbox, first-order checks")
    gb, d, k, m, v, p = Gearbox(c), c["design"], c["clutch"], c["motor"], c["vehicle"], c["package"]
    gears = [g for g in gb.gears if g["ratio"] > 0]
    ratios = [g["ratio"] for g in gears]
    steps = [a / b for a, b in zip(ratios, ratios[1:])]
    r.limit("Forward gears", len(gears), 8, "", "min")
    r.limit("Smallest step between gears", min(steps), 1.15, "", "min", ".2f")
    r.limit("Largest step between gears", max(steps), 1.50, "", "max", ".2f")
    r.limit("Ratio spread", ratios[0] / ratios[-1], 5.8, "", "min", ".2f")
    r.limit("Layout can nest around one axis (1 = yes)", int(buildable(c)), 1, "", "min")
    r.limit("Lowest gear efficiency, teeth only", min(g["efficiency"] for g in gears) * 100, 97.5, "%", "min", ".1f")
    r.limit("Fastest shaft over input speed", max(abs(w) for g in gears for w in g["speed"].values()), 2.0, "", "max", ".2f")

    spin = max(abs(g["speed"][s["shafts"][0]] - g["speed"][s["shafts"][1]]) * s["teeth"][0] / s["teeth"][1] for g in gears for s in c["set"])
    r.limit("Fastest planet gear on its bearing", spin * d["input_speed_max_rpm"], d["planet_speed_max_rpm"], "rpm")

    # teeth can be assembled, and planets clear each other
    fits = all((s["teeth"][0] + s["teeth"][2]) % s["planets"] == 0 and s["teeth"][2] == s["teeth"][0] + 2 * s["teeth"][1]
               and (s["teeth"][0] + s["teeth"][1]) * math.sin(math.pi / s["planets"]) > s["teeth"][1] + 2.5 for s in c["set"])
    r.limit("All planetary sets can be assembled (1 = yes)", int(fits), 1, "", "min")
    contact = bend = 0.0
    for i, s in enumerate(c["set"]):
        sun = max(abs(g["sun"][i]) for g in gears) * d["input_torque_nm"]
        d1, d2 = s["teeth"][0] * d["module_mm"], s["teeth"][1] * d["module_mm"]
        ft = sun * 2000 / d1 / s["planets"] * d["planet_load_share"] * d["dynamic_factor"]
        contact = max(contact, 190 * 2.4 * math.sqrt(ft / d["face_width_mm"] * (1 / d1 + 1 / d2)))
        bend = max(bend, ft / (d["face_width_mm"] * d["module_mm"]) * (2.9 if s["teeth"][1] < 20 else 2.6))
    r.limit("Highest tooth contact stress", contact, d["contact_limit_mpa"], "MPa")
    r.limit("Highest tooth root stress", bend, d["bending_limit_mpa"], "MPa")

    ro, ri = k["outer_radius_mm"] / 1e3, k["inner_radius_mm"] / 1e3
    face = k["friction"] * k["pressure_mpa"] * 1e6 * 2 * math.pi / 3 * (ro ** 3 - ri ** 3)
    length, rows = 0.0, []
    for i, e in enumerate(c["element"]):
        worst = max(abs(g["element"].get(i, 0)) for g in gears) * d["input_torque_nm"]
        n = 2 * math.ceil(worst * k["torque_margin"] / face / 2)
        L = n * k["length_per_face_mm"] + k["piston_and_gaps_mm"]
        length += L
        rows.append([e["name"], " to ".join(e["joins"]).replace("case", "case (brake)"), f"{worst:,.0f} Nm", n, f"{L:.0f} mm"])
    length += len(c["set"]) * (d["face_width_mm"] + d["set_gap_mm"])
    r.limit("Length of sets and clutches", length, p["gearbox_length_mm"] - p["center_coupling_mm"], "mm")
    r.limit("Case radius", k["outer_radius_mm"] + k["case_wall_mm"], p["half_width_mm"], "mm")
    r.limit("Motor, damper and separating clutch length", m["active_length_mm"] + m["end_windings_mm"] + m["damper_and_clutch_mm"], p["bell_length_mm"], "mm")
    r.limit("Motor radius with its housing", m["stator_od_mm"] / 2 + 14, p["bell_radius_mm"], "mm")
    r.limit("Motor airgap shear at peak torque", m["torque_nm"] / (2 * math.pi / 4 * (m["rotor_diameter_mm"] / 1e3) ** 2 * m["active_length_mm"] / 1e3) / 1e3, m["shear_limit_kpa"], "kPa", "max", ".0f")
    r.limit("Gearbox module mass (PTIS)", sum(c["mass_kg"].values()), p["mass_max_kg"], "kg")

    rt = v["tire_radius_mm"] / 1000
    rpm = v["top_speed_mph"] * 0.44704 / rt * 30 / math.pi * v["final_drive"]
    top = next(i for i, x in enumerate(ratios) if x * rpm <= d["input_speed_max_rpm"])
    r.limit(f"Input speed at 196 mph in gear {top + 1}", ratios[top] * rpm, 6700, "rpm")
    r.limit("0 to 60 mph", acceleration(c, ratios, [g["efficiency"] for g in gears]), 3.1, "s", "max", ".2f")
    back = m["torque_nm"] * ratios[0] * v["final_drive"] * v["driveline_efficiency"] / rt
    r.limit("Steepest grade in reverse, on the motor alone", 100 * math.tan(math.asin(back / (v["gross_kg"] * G))), 25, "%", "min")
    double = [f"{i + 1} to {i + 2}" for i, (a, b) in enumerate(zip(gears, gears[1:])) if len(set(a["closed"]) - set(b["closed"])) > 1]

    names = [e["name"] for e in c["element"]]
    r.table(["gear", "ratio", "step to next"] + names + ["efficiency, teeth", "highest clutch torque"],
            [[i + 1, f"{g['ratio']:.3f}", f"{steps[i]:.2f}" if i < len(steps) else ""] + ["closed" if j in g["closed"] else "" for j in range(len(names))]
             + [f"{g['efficiency'] * 100:.1f} %", f"{max(abs(x) for x in g['element'].values()):.2f} x input"] for i, g in enumerate(gears)])
    r.table(["element", "joins", "highest torque", "friction faces", "length"], rows)
    r.table(["result", "value"], [["Shifts that change two elements at once", ", ".join(double) or "none"]])
    r.gears = gears
    return r


def cad(c: dict, out: str) -> None:
    """Planetary sets, clutch packs and motor in their space. Drums and shafts between them aren't drawn."""
    import cadquery as cq
    d, k, m = c["design"], c["clutch"], c["motor"]
    asm = cq.Assembly(name="open_gearbox")

    def ring(x, L, ro, ri=0.0):
        w = cq.Workplane("YZ").workplane(offset=x).circle(ro)
        return (w.circle(ri) if ri else w).extrude(L)
    x = 6 + m["damper_and_clutch_mm"]
    L = m["active_length_mm"]
    asm.add(ring(8, m["damper_and_clutch_mm"] - 10, 125, 40), name="separating_clutch_and_damper", color=cq.Color(.35, .36, .4))
    asm.add(ring(x + 25, L, m["stator_od_mm"] / 2, m["rotor_diameter_mm"] / 2 + 1), name="motor_stator", color=cq.Color(.75, .45, .15))
    asm.add(ring(x + 25, L, m["rotor_diameter_mm"] / 2, 95), name="motor_rotor", color=cq.Color(.6, .62, .66))
    x = 250.0
    f = run(c)
    faces = {row[0]: row[3] for row in f.extra[1][1]}
    order = [("e", "B1"), ("s", 1), ("e", "K2"), ("s", 0), ("e", "K1"), ("s", 2), ("e", "K4"), ("s", 3), ("e", "K3")]
    for kind, w in order:
        if kind == "e":
            L = faces[w] * k["length_per_face_mm"]
            asm.add(ring(x, L, k["outer_radius_mm"], k["inner_radius_mm"]), name=f"clutch_{w}", color=cq.Color(.7, .2, .15))
            x += L + k["piston_and_gaps_mm"]
        else:
            s, b, mod = c["set"][w], d["face_width_mm"], d["module_mm"]
            S, P, R = (t * mod / 2 for t in s["teeth"])
            asm.add(ring(x, b, S + mod, 22), name=f"sun_{s['name']}", color=cq.Color(.85, .7, .25))
            planet = [ring(x, b, P + mod * 0.9, P * 0.4).translate((0, (S + P) * math.cos(a), (S + P) * math.sin(a))).val()
                      for a in (2 * math.pi * i / s["planets"] for i in range(s["planets"]))]
            asm.add(cq.Workplane(obj=cq.Compound.makeCompound(planet)), name=f"planets_{s['name']}", color=cq.Color(.3, .5, .75))
            asm.add(ring(x, b, R + 9, R - mod), name=f"ring_{s['name']}", color=cq.Color(.55, .58, .62))
            x += b + d["set_gap_mm"]
    os.makedirs(out, exist_ok=True)
    asm.export(os.path.join(out, "open_gearbox.step"))
    print(f"sets and clutches end {x - 240:.0f} mm behind the bell-housing")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    c = load()
    if a.cad:
        cad(c, os.path.join(HERE, "out"))
    return run(c).finish("hardware/gearbox/gearbox.py", "docs/gearbox.md", "write" if a.write else "check" if a.check else None)


if __name__ == "__main__":
    sys.exit(main())
