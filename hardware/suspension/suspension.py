#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Open suspension: 3D geometry, ride, roll and link-load checks.

    python3 suspension.py [--write | --check] [--cad]

Each corner is a rigid wheel carrier held by five links of fixed length. The
solver finds the carrier's position for each wheel height and steering input
exactly. Bushing compliance, friction and tire behaviour aren't modelled.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

import numpy as np
from scipy.optimize import fsolve

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
from report import Report  # noqa: E402

G = 9.80665


def load() -> dict:
    with open(os.path.join(HERE, "suspension.toml"), "rb") as f:
        return tomllib.load(f)


def rot(v: np.ndarray) -> np.ndarray:
    a = np.linalg.norm(v)
    if a < 1e-12:
        return np.eye(3)
    k = v / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


class Corner:
    def __init__(self, a: dict):
        self.names = list(a["link"])
        self.inner = np.array([a["link"][n][0] for n in self.names], float)
        self.outer = np.array([a["link"][n][1] for n in self.names], float)
        self.wc = np.array(a["wheel_center"], float)
        self.L = np.linalg.norm(self.outer - self.inner, axis=1)
        self.up, self.low, self.rod = (self.names.index(a["steer"][k]) for k in ("upper", "lower", "rod"))
        self.last = np.zeros(6)

    def pose(self, dz: float, rack: float = 0.0, guess=None):
        """Wheel center lifted by dz, steering rod's inboard end moved sideways by rack."""
        inner = self.inner.copy()
        inner[self.rod, 1] += rack

        def f(q):
            R = rot(q[3:] / 100)
            P = (self.outer - self.wc) @ R.T + self.wc + q[:3]
            return np.r_[(np.linalg.norm(P - inner, axis=1) - self.L), q[2] - dz]
        q, _, ok, _ = fsolve(f, self.last if guess is None else guess, full_output=True, xtol=1e-11)
        if ok != 1 and np.abs(f(q)).max() > 1e-6:
            raise ValueError(f"no position at height {dz:.0f} mm, rack {rack:.0f} mm")
        self.last = q
        R = rot(q[3:] / 100)
        axis = R @ np.array([0, 1.0, 0])                      # wheel spin axis, outboard
        return dict(center=self.wc + q[:3], R=R, outer=(self.outer - self.wc) @ R.T + self.wc + q[:3], inner=inner,
                    toe=math.degrees(math.atan2(axis[0], axis[1])), camber=math.degrees(math.asin(axis[2])) * -1)

    def reach(self, dz: float, rack: float) -> dict:
        """Pose reached in small steps, so the solver stays on the real branch."""
        self.last = np.zeros(6)
        for s in np.linspace(0, 1, 13):
            p = self.pose(dz * s, rack * s)
        return p

    def sweep(self, lo, hi, n=9, rack=0.0):
        self.last = np.zeros(6)
        out = {}
        for z in np.linspace(0, hi, n):
            out[z] = self.pose(z, rack)
        self.last = np.zeros(6)
        for z in np.linspace(0, lo, n):
            out[z] = self.pose(z, rack)
        return dict(sorted(out.items()))

    def roll_center(self, rt: float) -> float:
        """Height of the roll center: from the direction the contact patch moves in bump."""
        self.last = np.zeros(6)
        a, b = self.pose(-1.0), self.pose(1.0)
        cp = lambda p: p["center"] + p["R"] @ np.array([0, 0, -rt])
        d = cp(b) - cp(a)
        return self.wc[1] * d[1] / d[2]                        # above ground when the track widens in bump

    def loads(self, F: np.ndarray, at: np.ndarray, spring_link_point: np.ndarray, spring_dir: np.ndarray) -> np.ndarray:
        """Axial link forces (tension positive) and spring force for a force at a point of the wheel."""
        u = (self.inner - self.outer) / self.L[:, None]
        A = np.zeros((6, 6))
        for i in range(5):
            A[:3, i] = u[i]
            A[3:, i] = np.cross(self.outer[i] - self.wc, u[i])
        A[:3, 5] = spring_dir
        A[3:, 5] = np.cross(spring_link_point - self.wc, spring_dir)
        b = -np.r_[F, np.cross(at - self.wc, F)]
        return np.linalg.solve(A, b)


def clearance_boxes(cell: dict | None = None) -> dict:
    """The crash rails beside each axle, from the safety cell (the SUV's unless another car's is given)."""
    if cell is None:
        with open(os.path.join(HERE, "..", "safety_cell", "cell.toml"), "rb") as f:
            cell = tomllib.load(f)
    out = {}
    for n, (m, a, b) in dict(front=("front_rail_crush", "rail_front", "rail_mid"), rear=("rear_rail_1", "rear_rail_front", "rear_rail_mid")).items():
        w, h = cell["member"][m][3:5]
        p, q = cell["node"][a], cell["node"][b]
        x1 = cell["node"]["rail_tower"][0] + 270.0 if n == "front" else cell["node"]["rear_rail_end"][0]
        out[n] = (np.array([p[0], p[1] - w / 2, p[2] - h / 2]), np.array([x1, p[1] + w / 2, p[2] + h / 2]))
    return out


def run(c: dict) -> Report:
    r = Report("Open suspension, first-order checks")
    t, v, rd, tv = c["target"], c["vehicle"], c["ride"], c["travel"]
    rt = v["tire_radius_mm"]
    rows, curves = [], {}
    for n in ("front", "rear"):
        k = Corner(c[n])
        s = k.sweep(-tv["rebound_mm"], tv["bump_mm"], 11)
        curves[n] = s
        N = n.capitalize()
        r.limit(f"{N}: carrier position found over full travel (1 = yes)", 1, 1, "", "min")
        near = {z: p for z, p in s.items() if abs(z) <= 56}
        toe0 = s[0.0]["toe"]
        r.limit(f"{N}: toe change within 50 mm of travel", max(abs(p["toe"] - toe0) for p in near.values()), t["bump_steer_deg"], "°", "max", ".2f")
        k.last = np.zeros(6)
        up, dn = k.pose(30), k.pose(-30)
        gain = -(up["camber"] - dn["camber"]) / 60
        r.limit(f"{N}: camber gained in bump, at least", gain, t["camber_gain_min"], "°/mm", "min", ".3f")
        r.limit(f"{N}: camber gained in bump, at most", gain, t["camber_gain_max"], "°/mm", "max", ".3f")
        cp = lambda p: p["center"] + p["R"] @ np.array([0, 0, -rt])
        base = cp(s[0.0])[1]
        r.limit(f"{N}: half-track change within 50 mm", max(abs(cp(p)[1] - base) for p in near.values()), t["track_change_mm"], "mm", "max", ".1f")
        rc = k.roll_center(rt)
        r.limit(f"{N}: roll center height, at least", rc, t["roll_center_mm"][0], "mm", "min")
        r.limit(f"{N}: roll center height, at most", rc, t["roll_center_mm"][1], "mm", "max")
        U, D = k.outer[k.up], k.outer[k.low]
        g0 = D + (D - U) * (D[2] - 5) / (U[2] - D[2])
        scrub, caster = k.wc[1] - g0[1], math.degrees(math.atan2(U[0] - D[0], U[2] - D[2]))
        if n == "front":
            r.limit("Front: scrub radius", abs(scrub), t["scrub_radius_mm"], "mm")
            r.limit("Front: caster, at least", caster, t["caster_deg"][0], "°", "min", ".1f")
            r.limit("Front: caster, at most", caster, t["caster_deg"][1], "°", "max", ".1f")
        rows.append([N, f"{rc:.0f} mm", f"{gain * 100:.1f}° per 100 mm", f"{caster:.1f}°", f"{scrub:.0f} mm"])
        k.rc = rc
        c.setdefault("_k", {})[n] = k

    # links against the crash rails, over travel (and steering at the front)
    rails = clearance_boxes(c.get("cell"))
    for n in ("front", "rear"):
        k, gap, who = c["_k"][n], 1e9, ""
        for rack in ((-100, -50, 0, 50, 100) if n == "front" else (0,)):
            for z in (-110, -80, -50, -20, 0, 20, 50, 90):
                p = k.reach(z, rack)
                for i, nm in enumerate(k.names):
                    seg = p["inner"][i] + np.linspace(0.0, 1, 60)[:, None] * (p["outer"][i] - p["inner"][i])
                    lo, hi = rails[n]
                    d = np.linalg.norm(np.maximum(np.maximum(lo - seg, seg - hi), 0), axis=1).min() - c["link_section"]["lower_outer_mm" if nm.startswith("lower") else "outer_mm"] / 2
                    if d < gap:
                        gap, who = d, nm.replace("_", " ")
        r.limit(f"{n.capitalize()}: closest link to the crash rail ({who})", gap, 8, "mm", "min")

    # steering: rack travel for 35 degrees, and the inner and outer angles
    k = c["_k"]["front"]
    k.last = np.zeros(6)
    lock = 0.0
    while k.pose(0, lock)["toe"] < t["steer_inner_deg"] and lock < 160:
        lock += 1.0
    outer = -k.reach(0, -lock)["toe"]
    ideal = math.degrees(math.atan(1 / (1 / math.tan(math.radians(t["steer_inner_deg"])) + v["track_mm"] / v["wheelbase_mm"])))
    r.limit("Front: rack travel for 35° on the inside wheel", lock, 125, "mm")
    r.limit("Front: outside wheel's angle then", outer, t["steer_inner_deg"], "°", "max", ".1f")
    r.limit("Front: share of ideal (Ackermann) steering difference", (t["steer_inner_deg"] - outer) / (t["steer_inner_deg"] - ideal) * 100, t["ackermann_share"] * 100, "%", "min")
    r.lock = lock

    # ride and roll
    ms = v["mass_kg"]
    W = {"front": ms * v["front_share"] / 2, "rear": ms * (1 - v["front_share"]) / 2}
    rate, table = {}, []
    for n in ("front", "rear"):
        sprung = W[n] - v[f"unsprung_{n}_kg"]
        kw = sprung * (2 * math.pi * rd[f"frequency_{n}_hz"]) ** 2 / 1000              # N/mm at the wheel
        rate[n] = kw
        mr = rd[f"spring_motion_ratio_{n}"]
        gross = v["gross_kg"] * (0.48 if n == "front" else 0.52) / 2 - v[f"unsprung_{n}_kg"]
        bar = gross * G / mr / rd[f"air_spring_area_{n}_mm2"] * 10
        r.limit(f"{n.capitalize()}: air spring pressure at gross weight", bar, rd["air_pressure_max_bar"], "bar", "max", ".1f")
        damp = 2 * rd["damping_ratio"] * math.sqrt(kw * 1000 * sprung)
        table.append([n.capitalize(), f"{kw:.0f} N/mm", f"{kw / mr ** 2:.0f} N/mm", f"{damp:,.0f} Ns/m", f"{math.sqrt((kw + 320) * 1000 / v[f'unsprung_{n}_kg']) / 2 / math.pi:.1f} Hz"])
    sprung = ms - 2 * (v["unsprung_front_kg"] + v["unsprung_rear_kg"])
    axis = c["_k"]["front"].rc * v["front_share"] + c["_k"]["rear"].rc * (1 - v["front_share"])
    moment = sprung * G * (v["cog_z_mm"] + 25 - axis) / 1000                            # Nm per g
    tr = v["track_mm"] / 1000
    spring_roll = sum(rate.values()) * 1000 * tr ** 2 / 2                                 # Nm/rad
    passive = math.degrees(moment / (spring_roll - moment))
    want = moment - math.radians(rd["roll_target_deg_per_g"]) * (spring_roll - moment)
    r.limit("Roll at 1 g, springs alone", passive, 9.0, "°", "max", ".1f")
    for n, share in (("front", rd["roll_moment_front_share"]), ("rear", 1 - rd["roll_moment_front_share"])):
        per_wheel = want * share / tr
        r.limit(f"{n.capitalize()}: active bar torque for {rd['roll_target_deg_per_g']:g}° per g", per_wheel * rd["bar_arm_ratio_mm"] / 1000, rd["bar_actuator_max_nm"], "Nm")

    # link loads: bump, cornering and braking at gross weight
    sec = c["link_section"]
    worst = []
    for n in ("front", "rear"):
        k = c["_k"][n]
        Fz = v["gross_kg"] * G * (0.48 if n == "front" else 0.52) / 2
        hz, L = v["cog_z_mm"], v["wheelbase_mm"]
        dz_brake = v["gross_kg"] * G * hz / L / 2 * (1 if n == "front" else -1)
        dz_corner = Fz * 2 * hz / v["track_mm"]
        contact = k.wc + np.array([0, 0, -rt])
        low = k.names.index("lower_rear")
        sp, sdir = k.outer[low] * 0.4 + k.inner[low] * 0.6, np.array([0.0, -0.15, -1.0])
        sp = k.outer[low] + np.array([0, -20, 25.0])            # equivalent spring force at the carrier
        cases = {"3 g bump": np.array([0, 0, 3 * Fz]), "1.2 g cornering, outer wheel": np.array([0, -1.2 * (Fz + 1.2 * dz_corner), Fz + 1.2 * dz_corner]),
                 "1.1 g braking": np.array([1.1 * (Fz + 1.1 * dz_brake), 0, Fz + 1.1 * dz_brake])}
        for case, F in cases.items():
            f = k.loads(F, contact, sp, sdir / np.linalg.norm(sdir))
            for i, nm in enumerate(k.names):
                big = nm.startswith("lower")
                do, di = (sec["lower_outer_mm"], sec["lower_inner_mm"]) if big else (sec["outer_mm"], sec["inner_mm"])
                A, I = math.pi / 4 * (do ** 2 - di ** 2), math.pi / 64 * (do ** 4 - di ** 4)
                sf = sec["material_yield_mpa"] * A / abs(f[i])
                if f[i] < 0:
                    sf = min(sf, math.pi ** 2 * sec["elastic_modulus_mpa"] * I / k.L[i] ** 2 / abs(f[i]))
                worst.append((sf, f"{n} {nm.replace('_', ' ')}", case, f[i] / 1000))
    worst.sort()
    r.limit(f"Links: lowest safety factor ({worst[0][1]}, {worst[0][2]})", worst[0][0], 3.0, "", "min", ".2f")

    r.table(["axle", "roll center", "camber gain", "kingpin caster", "scrub radius"], rows)
    r.table(["axle", "wheel rate", "spring rate", "damping at the wheel", "wheel hop"], table)
    r.table(["most loaded links", "case", "force", "safety factor"], [[w[1], w[2], f"{w[3]:+.0f} kN", f"{w[0]:.1f}"] for w in worst[:5]])
    r.curves, r.k = curves, c["_k"]
    return r


def tire_slices(k: Corner, lock: float, radius: float, half: float, cuts: np.ndarray, racks: int, heights: int, travel: dict) -> list:
    """Outline, seen from above, of everywhere the tire can be, between successive heights."""
    from shapely.geometry import MultiPoint
    from shapely.ops import unary_union
    ang = np.radians(np.arange(0, 360, 5))
    grow = 1 / math.cos(math.radians(2.5))
    ring = np.array([[radius * grow * math.cos(a), s, radius * grow * math.sin(a)] for s in (-half, half) for a in ang])
    n = len(ang)
    edges = [(i, (i + 1) % n) for i in range(n)] + [(n + i, n + (i + 1) % n) for i in range(n)] + [(i, n + i) for i in range(n)]
    A, B = np.array(edges).T
    shapes = [[] for _ in cuts[:-1]]
    for z in np.linspace(-travel["rebound_mm"], travel["bump_mm"], heights):
        for rack in np.linspace(-lock, lock, racks):
            p = k.reach(z, rack)
            q = p["center"] + ring @ p["R"].T
            planes = {}
            for c in cuts:
                d0, d1 = q[A, 2] - c, q[B, 2] - c
                m = d0 * d1 < 0
                t = (d0[m] / (d0[m] - d1[m]))[:, None]
                planes[c] = q[A[m], :2] + t * (q[B[m], :2] - q[A[m], :2])
            for i, (lo, hi) in enumerate(zip(cuts, cuts[1:])):
                pts = np.vstack([planes[lo], planes[hi], q[(q[:, 2] >= lo) & (q[:, 2] <= hi), :2]])
                if len(pts) >= 3:
                    shapes[i].append(MultiPoint(pts).convex_hull)
    return [unary_union(s) if s else None for s in shapes]


ENVELOPE = os.path.join(HERE, "..", "bmis", "front_wheel_envelope.json")


def write_envelope(c: dict, r: Report) -> None:
    """Publish the front wheel envelope for BMIS: the real tire motion plus its margin."""
    import json
    sys.path.insert(0, os.path.join(HERE, "..", "bmis"))
    with open(os.path.join(HERE, "..", "bmis", "hardpoints.toml"), "rb") as f:
        w = tomllib.load(f)["clearance"]["wheel"]
    m = w["margin_mm"]
    cuts = np.r_[-160.0, np.arange(-100, 901, 50.0), 930.0]
    s = tire_slices(r.k["front"], r.lock, w["tire_od_mm"] / 2 + m, w["tire_width_front_mm"] / 2 + m, cuts, 21, 6, c["travel"])
    slabs = []
    for lo, hi, g in zip(cuts, cuts[1:], s):
        if g is None:
            continue
        g = g.buffer(16.0, quad_segs=3).buffer(-12.0, quad_segs=3).simplify(3.5)   # smooths and covers the steps between positions
        slabs.append(dict(z=[float(lo), float(hi)], outline=[[round(x, 1), round(y, 1)] for x, y in list(g.exterior.coords)[:-1]]))
    with open(ENVELOPE, "w") as f:
        json.dump(dict(license="AGPL-3.0-or-later", note="Right front tire, all steering and travel, plus margin. Written by hardware/suspension/suspension.py --envelope.", slabs=slabs), f, separators=(",", ":"))
        f.write("\n")


def envelope(c: dict, r: Report) -> Report:
    """Check the published envelope against freshly sampled wheel positions."""
    import json
    from shapely.geometry import Point, Polygon
    with open(ENVELOPE) as f:
        slabs = [(s["z"], Polygon(s["outline"])) for s in json.load(f)["slabs"]]
    with open(os.path.join(HERE, "..", "bmis", "hardpoints.toml"), "rb") as f:
        w = tomllib.load(f)["clearance"]["wheel"]
    k, worst, rng = r.k["front"], 1e9, np.random.default_rng(1)
    for _ in range(250):
        p = k.reach(rng.uniform(-w["rebound_mm"], w["bump_mm"]), rng.uniform(-r.lock, r.lock))
        for a in rng.uniform(0, 2 * math.pi, 24):
            q = p["center"] + p["R"] @ np.array([w["tire_od_mm"] / 2 * math.cos(a), rng.choice((-1, 1)) * w["tire_width_front_mm"] / 2, w["tire_od_mm"] / 2 * math.sin(a)])
            for (lo, hi), g in slabs:
                if lo <= q[2] <= hi:
                    pt = Point(q[0], q[1])
                    worst = min(worst, g.exterior.distance(pt) * (1 if g.contains(pt) else -1))
    out = Report("Front wheel against the BMIS envelope")
    out.limit("Closest the moving tire comes to the envelope's side (margin 25 mm)", worst, 20, "mm", "min")
    return out


def cad(c: dict, r: Report, out: str) -> None:
    import cadquery as cq
    asm = cq.Assembly(name="open_suspension")
    sec = c["link_section"]
    for n in ("front", "rear"):
        k = r.k[n]
        for i, nm in enumerate(k.names):
            d = sec["lower_outer_mm" if nm.startswith("lower") else "outer_mm"]
            for side in (1, -1):
                a, b = k.inner[i] * (1, side, 1), k.outer[i] * (1, side, 1)
                v = b - a
                rod = cq.Workplane(cq.Plane(origin=tuple(a), normal=tuple(v))).circle(d / 2).extrude(float(np.linalg.norm(v)))
                for p in (a, b):
                    rod = rod.union(cq.Workplane("XY").sphere(d * 0.72).translate(tuple(p)))
                asm.add(rod, name=f"{n}_{nm}_{'right' if side > 0 else 'left'}", color=cq.Color(.72, .74, .77) if nm.startswith(("upper", "lower")) else cq.Color(.8, .3, .15))
        for side in (1, -1):
            x, y, z = k.wc
            tire = cq.Workplane("XZ").workplane(offset=-side * y - 147).center(x, z).circle(395).circle(285).extrude(295)
            asm.add(tire, name=f"{n}_tire_{'right' if side > 0 else 'left'}", color=cq.Color(.15, .15, .16, .35))
    os.makedirs(out, exist_ok=True)
    asm.export(os.path.join(out, "open_suspension.step"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    ap.add_argument("--envelope", action="store_true", help="rewrite the BMIS front wheel envelope")
    a = ap.parse_args()
    c = load()
    r = run(c)
    if a.envelope:
        write_envelope(c, r)
    code = r.finish("hardware/suspension/suspension.py", "docs/suspension.md", "write" if a.write else "check" if a.check else None)
    if a.cad:
        env = envelope(c, r)
        print(env.markdown())
        cad(c, r, os.path.join(HERE, "out"))
        code = code or (0 if env.ok else 1)
    return code


if __name__ == "__main__":
    sys.exit(main())
