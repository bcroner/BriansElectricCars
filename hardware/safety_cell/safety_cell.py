#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Open safety cell: first-order strength, stiffness and crash-energy checks.

    python3 safety_cell.py [--write | --check] [--cad]

Reads cell.toml. Builds a 3D beam-frame model with shear panels and checks:
  torsion     stiffness between the front and rear suspension towers
  roof crush  the largest platen load for which an elastic solution keeps every
              member within its plastic strength. By the static theorem this is
              a lower bound on collapse load (if joints and stability hold).
  crash       mean crush force of the rails (Abramowicz and Wierzbicki formula
              for square columns) against the energy to be absorbed
These are hand-calculation methods. They choose a starting design; they don't
show that it passes a crash test.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
from report import Report  # noqa: E402

G = 9.80665


class Section:
    """Thin rectangular tube, width b (local z), height h (local y), wall t.

    web=1 adds one flat web across the middle of the height, which halves the
    tall walls (so they buckle later) and adds sideways bending strength.
    """
    def __init__(self, mat: dict, b: float, h: float, t: float, web: int = 0):
        self.b, self.h, self.t, self.mat = b, h, t, mat
        self.A = 2 * t * (b + h - 2 * t)
        self.Iz = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12     # bending in the h direction
        self.Iy = (h * b ** 3 - (h - 2 * t) * (b - 2 * t) ** 3) / 12
        self.web = web
        if web:
            self.A += t * (b - 2 * t)
            self.Iy += t * (b - 2 * t) ** 3 / 12
        bm, hm = b - t, h - t
        self.J = 2 * t * (bm * hm) ** 2 / (bm + hm)
        fy, E = mat["yield"], mat["E"]
        # walls that buckle before yield count only in part (Winter effective width)
        lam = (max(b, h / (1 + web)) / t) * 1.052 / 2 * math.sqrt(fy / E)
        self.rho = 1.0 if lam <= 0.673 else (1 - 0.22 / lam) / lam
        f = fy * self.rho
        self.Np = f * self.A
        self.Mpz = f * (b * h ** 2 - (b - 2 * t) * (h - 2 * t) ** 2) / 4
        self.Mpy = f * (h * b ** 2 - (h - 2 * t) * (b - 2 * t) ** 2) / 4 + (f * t * (b - 2 * t) ** 2 / 4 if web else 0)

    def crush_force(self) -> float:
        """Mean folding force (N) of a square column of the same perimeter."""
        side = (self.b + self.h) / 2
        return 52.22 * (self.mat["flow"] * self.t ** 2 / 4) * (side / self.t) ** (1 / 3)

    def side_plastic_moment(self) -> float:
        return self.Mpy


class Frame:
    def __init__(self, c: dict):
        self.c, self.mats = c, c["material"]
        self.names, xyz = [], []
        for n, p in c["node"].items():
            self.names += [n, "~" + n]
            xyz += [p, [p[0], -p[1], p[2]]]
        self.X = np.array(xyz, float)
        self.ix = {n: i for i, n in enumerate(self.names)}
        self.el = []                                       # name, i, j, Section
        for name, (a, b, mat, w, h, t, *web) in c["member"].items():
            s = Section(self.mats[mat], w, h, t, *web)
            if b == "*":
                self.el.append((name, self.ix[a], self.ix["~" + a], s))
            else:
                self.el.append((name, self.ix[a], self.ix[b], s))
                self.el.append(("~" + name, self.ix["~" + a], self.ix["~" + b], s))
        self.bars = []                                     # i, j, EA of panel diagonals
        self.panel_mass = 0.0
        flip = lambda n: n[1:] if n.startswith("~") else "~" + n
        for name, (corners, t, mat) in c["panel"].items():
            m = self.mats[mat]
            both = [corners] if any(n.startswith("~") for n in corners) else [corners, [flip(n) for n in corners]]
            for cs in both:
                p = [self.ix[n] for n in cs]
                x = self.X[p]
                area = 0.5 * np.linalg.norm(np.cross(x[2] - x[0], x[3] - x[1]))
                for i, j in ((0, 2), (1, 3)):
                    d = np.linalg.norm(x[j] - x[i])
                    # diagonals with the panel's shear stiffness; 0.4 allows for buckling and holes
                    self.bars.append((p[i], p[j], 0.4 * (m["E"] / 2.6) * t * d ** 3 / (2 * area)))
                self.panel_mass += area * t * m["rho"] * 1e-9
        self.assemble()

    def assemble(self):
        n = len(self.names) * 6
        K = np.zeros((n, n))
        self.local = []
        for name, i, j, s in self.el:
            k, T = self.beam(i, j, s)
            d = np.r_[6 * i:6 * i + 6, 6 * j:6 * j + 6]
            K[np.ix_(d, d)] += T.T @ k @ T
            self.local.append((k, T, d))
        for i, j, EA in self.bars:
            v = self.X[j] - self.X[i]
            L = np.linalg.norm(v)
            u = v / L
            k = EA / L * np.outer(u, u)
            a, b = slice(6 * i, 6 * i + 3), slice(6 * j, 6 * j + 3)
            K[a, a] += k; K[b, b] += k; K[a, b] -= k; K[b, a] -= k
        self.K = K

    def beam(self, i, j, s):
        v = self.X[j] - self.X[i]
        L = np.linalg.norm(v)
        x = v / L
        up = np.array([0, 0, 1.0]) if abs(x[2]) < 0.8 else np.array([1.0, 0, 0])
        z = np.cross(x, up); z /= np.linalg.norm(z)
        y = np.cross(z, x)
        R = np.array([x, y, z])
        T = np.kron(np.eye(4), R)
        E, Gm = s.mat["E"], s.mat["E"] / 2.6
        k = np.zeros((12, 12))
        for a, b, val in ((0, 6, E * s.A / L), (3, 9, Gm * s.J / L)):
            k[a, a] = k[b, b] = val; k[a, b] = k[b, a] = -val
        for (v1, r1, v2, r2), I, sg in (((1, 5, 7, 11), s.Iz, 1), ((2, 4, 8, 10), s.Iy, -1)):
            c = E * I / L ** 3
            d = [v1, r1, v2, r2]
            k[np.ix_(d, d)] += c * np.array([[12, sg * 6 * L, -12, sg * 6 * L], [sg * 6 * L, 4 * L * L, -sg * 6 * L, 2 * L * L],
                                             [-12, -sg * 6 * L, 12, -sg * 6 * L], [sg * 6 * L, 2 * L * L, -sg * 6 * L, 4 * L * L]])
        return k, T

    def solve(self, loads: dict, fixed: dict) -> np.ndarray:
        n = self.K.shape[0]
        F = np.zeros(n)
        for name, f in loads.items():
            F[6 * self.ix[name]:6 * self.ix[name] + 3] += f
        held = [6 * self.ix[nm] + d for nm, dofs in fixed.items() for d in dofs]
        free = np.setdiff1d(np.arange(n), held)
        u = np.zeros(n)
        u[free] = np.linalg.solve(self.K[np.ix_(free, free)], F[free])
        return u

    def use(self, u: np.ndarray) -> list[tuple[float, str]]:
        """Plastic use of every member: axial (with column buckling) plus bending both ways."""
        out = []
        for (name, i, j, s), (k, T, d) in zip(self.el, self.local):
            f = k @ T @ u[d]
            L = np.linalg.norm(self.X[j] - self.X[i])
            n = abs(f[0]) / s.Np
            if f[0] > 0:                                   # compression: reduce for buckling, ends partly fixed
                lam = math.sqrt(s.Np / (math.pi ** 2 * s.mat["E"] * min(s.Iy, s.Iz) / (0.8 * L) ** 2))
                phi = 0.5 * (1 + 0.21 * (lam - 0.2) + lam * lam)
                chi = min(1.0, 1 / (phi + math.sqrt(max(phi * phi - lam * lam, 0))))
                n /= chi
            for e in (0, 6):
                out.append((n + abs(f[e + 5]) / s.Mpz + abs(f[e + 4]) / s.Mpy, name))
        return sorted(out, reverse=True)

    def member_mass(self) -> float:
        return sum(np.linalg.norm(self.X[j] - self.X[i]) * s.A * s.mat["rho"] * 1e-9 for _, i, j, s in self.el)


def run(c: dict) -> Report:
    r = Report("Open safety cell, first-order checks")
    f = Frame(c)
    tgt, mass = c["target"], c["mass"]

    # torsion: rear towers held, equal and opposite vertical loads at the front towers
    P = 1000.0
    hold = {"tower_rear": (0, 1, 2), "~tower_rear": (0, 2)}
    u = f.solve({"tower_front": [0, 0, P], "~tower_front": [0, 0, -P]}, {**hold, "rail_front": (1,)})
    span = 2 * c["node"]["tower_front"][1]
    dz = u[6 * f.ix["tower_front"] + 2] - u[6 * f.ix["~tower_front"] + 2]
    k = P * span / 1e6 / math.degrees(dz / span)
    r.limit("Torsional stiffness between suspension towers", k, tgt["torsion_knm_per_deg"], "kNm/deg", "min", ".1f")

    # roof crush: platen tipped 25 degrees outward and 5 degrees forward, on the front corner
    roll, pitch = math.radians(25), math.radians(5)
    n = np.array([math.sin(pitch), -math.sin(roll) * math.cos(pitch), -math.cos(roll) * math.cos(pitch)])
    W = mass["unloaded_kg"] * G
    base = {nm: (0, 1, 2, 3, 4, 5) for s in ("", "~") for nm in (s + "sill_front", s + "seat", s + "b_base", s + "sill_rear")}
    u = f.solve({"a_top": 0.6 * W * n, "b_top": 0.4 * W * n}, base)
    use = f.use(u)
    swr = 1 / use[0][0]
    travel = -float(u[6 * f.ix["a_top"]:6 * f.ix["a_top"] + 3] @ -n) * swr
    r.limit("Roof strength over unloaded weight, one side", swr, tgt["roof_strength_to_weight"], "", "min", ".1f")
    r.limit("Roof corner movement at that load, elastic", abs(travel), tgt["roof_travel_mm"], "mm")
    weakest = []
    for v, nm in use:
        if nm.lstrip("~") not in weakest:
            weakest.append(nm.lstrip("~"))

    # front crash
    fc = c["front_crash"]
    secs = {name: s for name, _, _, s in f.el}
    v = fc["speed_kmh"] / 3.6
    E = 0.5 * mass["test_kg"] * v * v / 1000
    stroke = fc["space_ahead_of_engine_mm"] - fc["solid_stack_mm"] + fc["engine_travel_mm"] + fc["fascia_mm"]
    rail = secs["front_rail_crush"].crush_force() / 1000
    force = 2 * rail + 2 * fc["upper_rail_share_kn"] + fc["engine_and_subframe_kn"]
    r.limit(f"Front: energy absorbed in {stroke:.0f} mm (need the 56 km/h crash energy)", force * stroke / 1000, E, "kJ", "min")
    r.limit("Front: average deceleration", v * v / (2 * stroke / 1000) / G, fc["mean_decel_max_g"], "g", "max", ".1f")
    back = secs["front_rail"]
    peak = 1.6 * rail
    r.limit("Front: rail behind the engine holds the front rail's peak", back.Np / 1000, peak, "kN", "min")
    # the 60 mm downward step to the dash bends the rear rail
    step = c["node"]["rail_mid"][2] - c["node"]["rail_dash"][2]
    r.limit("Front: bending in the rail's step at mean load", rail * step / 1000 / (back.Mpz / 1e6) + rail / (back.Np / 1000), 1.0, "of strength", "max", ".2f")

    # rear crash
    rc = c["rear_crash"]
    v = rc["speed_kmh"] / 3.6
    m1, m2 = rc["barrier_kg"], mass["test_kg"]
    E = 0.5 * m1 * m2 / (m1 + m2) * v * v / 1000 * (1 - rc["barrier_face_share"])
    rr = secs["rear_rail_crush"].crush_force() / 1000
    r.limit("Rear: energy absorbed ahead of the battery (need the 80 km/h crash energy)",
            (rc["loaded_rails"] * rr + rc["other_structure_kn"]) * rc["crush_mm"] / 1000, E, "kJ", "min")

    # side pole
    sp = c["side_pole"]
    v = sp["speed_kmh"] / 3.6
    E = 0.5 * mass["test_kg"] * v * v / 1000
    x0, x1 = c["node"]["sill_front"][0], c["node"]["b_base"][0]
    a, b, L = sp["pole_x"] - x0, x1 - sp["pole_x"], x1 - x0
    Mp = secs["sill_2"].side_plastic_moment() / 1e6
    sill = 2 * Mp * L / (a * b) * 1000                     # three plastic hinges, clamped ends
    cross = secs["seat_cross"].crush_force() / 1000 * 0.5  # beside the pole, so loaded at half
    total = sill + cross + sp["door_and_seat_kn"]
    r.limit("Side pole: energy absorbed in 330 mm (need the 32 km/h crash energy)", total * sp["stroke_mm"] / 1000, E, "kJ", "min")

    structure = f.member_mass() * 1.12 + f.panel_mass      # 12 % for joints, brackets and welds
    r.table(["result", "value"], [
        ["Cell and crash structure mass, with 12 % for joints", f"{structure:.0f} kg"],
        ["Front rail mean crush force, each", f"{rail:.0f} kN"],
        ["Rear rail mean crush force, each", f"{rr:.0f} kN"],
        ["Sill force against the pole", f"{sill:.0f} kN"],
        ["Members that limit roof strength", ", ".join(w.replace("_", " ") for w in weakest[:3])]])
    r.values = dict(torsion=k, swr=swr, mass=structure, rail=rail)
    return r


def rail_fit(c: dict) -> Report:
    """The front rail must clear the engine, the front drive and the steered tire."""
    import cadquery as cq
    sys.path.insert(0, os.path.join(HERE, "..", "base_cad"))
    import base_reference as base
    with open(base.BMIS, "rb") as f:
        w = tomllib.load(f)["clearance"]["wheel"]
    with open(os.path.join(HERE, "..", "powertrain", "interface.toml"), "rb") as f:
        p = tomllib.load(f)
    _, _, _, b, h, *_ = c["member"]["front_rail_crush"]
    x0, y, z = c["node"]["rail_front"]
    x1 = c["node"]["rail_mid"][0]
    rail = base.box(x0, 230, y - b / 2, y + b / 2, z - h / 2, z + h / 2).val()
    boxes = [base.box(e["min"][0], e["max"][0], e["min"][1], e["max"][1], e["min"][2], e["max"][2]).val()
             for e in p["engine_envelope"][:3]]
    drive = [base.box(e["min"][0], e["max"][0], e["min"][1], e["max"][1], e["min"][2], e["max"][2]).val() for e in p["engine_keepout"]]
    left = base.box(x0, 230, -y - b / 2, -y + b / 2, z - h / 2, z + h / 2).val()
    r = Report("Front rail fit")
    r.limit("Rail to the steered front tire's envelope (which holds 25 mm more)", rail.distance(base.wheel_envelopes(w).val()), 10, "mm", "min")
    r.limit("Rail to the engine space", min(rail.distance(s) for s in boxes), 25, "mm", "min")
    r.limit("Rail to the front-drive and steering space", min(q.distance(s) for q in (rail, left) for s in drive), 10, "mm", "min")
    # every member against the wheels, the powertrain and the front drive
    wheels = [s for s in base.wheel_envelopes(w).val().Solids() if s.Center().y > 0]
    power = [base.box(e["min"][0], e["max"][0], e["min"][1], e["max"][1], e["min"][2], e["max"][2]).val()
             for e in p["engine_envelope"] + p["engine_keepout"] + p["gearbox_envelope"]]
    f, near = Frame(c), {}
    for name, i, j, s in f.el:
        m = tube(f.X[i], f.X[j], s, solid=True).val()
        for what, others in (("the tires' envelopes", wheels if not name.startswith("~") else []), ("the powertrain space", power)):
            for o in others:
                near[what] = min(near.get(what, (1e9, "")), (m.distance(o), name.lstrip("~").replace("_", " ")))
    for what, (d, name) in near.items():
        r.limit(f"Closest cell member to {what} ({name})", d, 3, "mm", "min")
    lo, hi = max(z - h / 2, 406), min(z + h / 2, 508)
    r.limit("Rail overlap with the 406 to 508 mm car-bumper zone", (hi - lo) / (508 - 406) * 100, 50, "%", "min")
    return r


def tube(a: np.ndarray, b: np.ndarray, s: Section, solid: bool = False):
    import cadquery as cq
    v = b - a
    L = float(np.linalg.norm(v))
    x = v / L
    up = np.array([0, 0, 1.0]) if abs(x[2]) < 0.8 else np.array([1.0, 0, 0])
    z = np.cross(x, up)
    plane = cq.Workplane(cq.Plane(origin=tuple(a), xDir=tuple(z / np.linalg.norm(z)), normal=tuple(x)))
    if solid:
        return plane.rect(s.b, s.h).extrude(L)
    t = plane.rect(s.b, s.h).rect(s.b - 2 * s.t, s.h - 2 * s.t).extrude(L)
    return t.union(plane.rect(s.b - s.t, s.t).extrude(L)) if s.web else t


def cad(c: dict, out: str) -> None:
    import cadquery as cq
    f = Frame(c)
    colors = {"boron": (0.75, 0.22, 0.17, 1), "dp800": (0.2, 0.45, 0.75, 1), "al6000": (0.72, 0.74, 0.77, 1)}
    asm = cq.Assembly(name="open_safety_cell")
    kind = {n: v[2] for n, v in c["member"].items()}
    for name, i, j, s in f.el:
        asm.add(tube(f.X[i], f.X[j], s), name=name.replace("~", "left_"), color=cq.Color(*colors[kind[name.lstrip("~")]]))
    os.makedirs(out, exist_ok=True)
    asm.export(os.path.join(out, "safety_cell.step"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--cad", action="store_true", help="also write STEP and check the rail's fit")
    a = ap.parse_args()
    with open(os.path.join(HERE, "cell.toml"), "rb") as fh:
        c = tomllib.load(fh)
    r = run(c)
    code = r.finish("hardware/safety_cell/safety_cell.py", "docs/safety-cell.md", "write" if a.write else "check" if a.check else None)
    if a.cad:
        cad(c, os.path.join(HERE, "out"))
        fit = rail_fit(c)
        print(fit.markdown())
        code = code or (0 if fit.ok else 1)
    return code


if __name__ == "__main__":
    sys.exit(main())
