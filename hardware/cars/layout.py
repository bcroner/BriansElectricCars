# SPDX-License-Identifier: AGPL-3.0-or-later
"""Layout CAD and scale drawings of the two cars. Called by cars.py --cad."""
from __future__ import annotations

import math
import os

import cadquery as cq
import numpy as np

import safety_cell

HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
COLOR = dict(cell="#7c93ad", engine="#c8553d", drive="#b98a3e", motor="#e0a030", battery="#3f8f5b", fuel="#8a6fb0", cooling="#3b7dc4", suspension="#6b7078", tire="#2b2d31")
LABEL = dict(cell="safety cell", engine="V8", drive="gearbox and shafts", motor="electric motors", battery="battery", fuel="fuel tank", cooling="radiators", suspension="suspension", tire="tires")
# Outline of a possible body, side view, x and z. A brand draws its own.
SHAPE = dict(
    sedan=[(-900, 250), (-950, 480), (-930, 640), (-780, 770), (-300, 875), (200, 925), (590, 985), (890, 1220), (1180, 1385), (1650, 1430), (2200, 1425), (2620, 1360), (3020, 1190), (3380, 1095), (3850, 1080), (3975, 1010), (3990, 640), (3950, 400), (3800, 250), (3350, 165), (500, 130), (-600, 160), (-900, 250)],
    supercar=[(-820, 150), (-965, 230), (-970, 390), (-790, 570), (-430, 725), (0, 790), (430, 815), (760, 990), (1110, 1135), (1480, 1170), (1880, 1150), (2350, 1035), (2900, 935), (3450, 895), (3690, 860), (3735, 640), (3680, 390), (3500, 230), (3150, 130), (2600, 110), (-250, 110), (-820, 150)])


def box(x, y, z):
    return cq.Workplane("XY").box(x[1] - x[0], y[1] - y[0], z[1] - z[0], centered=False).translate((x[0], y[0], z[0]))


def rod(a, b, r, hole=0.0):
    v = np.array(b, float) - np.array(a, float)
    w = cq.Workplane(cq.Plane(origin=tuple(map(float, a)), normal=tuple(v))).circle(r)
    return (w.circle(hole) if hole else w).extrude(float(np.linalg.norm(v)))


def parts(c: dict) -> list:
    """(kind, name, shape) for everything in the car."""
    out, z, p = [], c["size"], c["place"]
    f = safety_cell.Frame(c["cellmodel"])
    for name, i, j, s in f.el:
        out.append(("cell", name.replace("~", "left_"), safety_cell.tube(f.X[i], f.X[j], s)))
    dx, dz = p["engine"][1] - 230.0, p["crank"] - 470.0
    v8 = cq.importers.importStep(os.path.join(HW, "engine_v8", "out", "open_v8.step")).translate((dx, 0, dz))
    for k, s in enumerate(v8.solids().vals()):
        if c["key"] == "supercar" and (k == 23 or k >= 24):                      # dry sump instead of the deep one; turbo outlets still to be redrawn
            s = cq.Workplane(obj=s).intersect(box((p["engine"][0], p["engine"][1]), (-400, 400), (0, 900))).val() if k >= 24 else None
        if s is not None:
            out.append(("engine", f"v8_{k}", cq.Workplane(obj=s)))
    k = c["sus"].k
    for n in ("front", "rear"):
        t = c["tire"][n]
        r, rim = (t[2] * 25.4 / 2 + t[0] * t[1]), t[2] * 25.4 / 2
        for side in (1, -1):
            tag = f"{n}_{'right' if side > 0 else 'left'}"
            for i, nm in enumerate(k[n].names):
                out.append(("suspension", f"{tag}_{nm}", rod(k[n].inner[i] * (1, side, 1), k[n].outer[i] * (1, side, 1), 18 if nm.startswith("lower") else 14)))
            x, y, h = k[n].wc
            out.append(("tire", f"{tag}_tire", rod((x, side * y - t[0] / 2, h), (x, side * y + t[0] / 2, h), r, rim)))
    out += [("battery", f"battery_{i + 1}", box(*b)) for i, b in enumerate(c["battery"]["boxes"])]
    wheel = {n: k[n].wc for n in k}
    if c["key"] == "sedan":
        drop = c["drive"]["powertrain_drop"]
        g = cq.importers.importStep(os.path.join(HW, "gearbox", "out", "open_gearbox.step"))
        for i, s in enumerate(g.solids().vals()):
            b = s.BoundingBox()
            s = cq.Workplane(obj=s).rotate((0, 0, 0), (0, 1, 0), 3.0).translate((230, 0, 470 - drop))
            out.append(("motor" if b.xmax < 215 and b.xmin > 65 else "drive", f"gearbox_{i}", s))
        out += [("drive", "center_coupling", box((900, 1130), (-140, 140), (270, 520))), ("drive", "propeller_shaft", rod((1130, 0, 390), (2860, 0, 330), 40)),
                ("drive", "rear_differential", box((2860, 3110), (-130, 130), (235, 430))), ("drive", "front_differential", box((-110, 110), (-300, -160), (205, 360))),
                ("drive", "front_propeller_shaft", rod((110, -282, 298), (950, -282, 298), 30))]
        for side in (1, -1):
            out.append(("drive", f"front_half_shaft_{side}", rod((0, side * 250, 305), (0, side * 700, 365), 16)))
            out.append(("drive", f"rear_half_shaft_{side}", rod((3000, side * 130, 335), (3000, side * 690, 365), 18)))
        out += [("fuel", f"fuel_tank_{i + 1}", box(*b)) for i, b in enumerate(c["fuel"]["boxes"])]
        from cooling import load
        units, down = load()["unit"], drop
    else:
        t, x0 = c["transaxle"], p["engine"][1]
        cz, ax = p["crank"], z["wheelbase"]
        out += [("drive", "clutches", rod((x0 + 5, 0, cz), (x0 + t["clutch_housing_length"], 0, cz), t["bell_radius"])), ("drive", "ring_gear", rod((ax, 55, p["half"]), (ax, 95, p["half"]), t["ring_gear_radius"])),
                ("drive", "differential", rod((ax, -95, p["half"]), (ax, 55, p["half"]), 62)), ("drive", "gears", box((ax + 128, p["tail"]), (-190, 190), (cz - 90, cz + 120))),
                ("motor", "rear_motor", rod((ax + 150, 0, cz + 215), (ax + 330, 0, cz + 215), 92))]
        for side in (1, -1):
            out.append(("drive", f"rear_half_shaft_{side}", rod((ax, side * 95, p["half"]), (ax, side * 680, wheel["rear"][2]), 20)))
            out.append(("motor", f"front_motor_{side}", rod((0, side * 25, 320), (0, side * 150, 320), 110)))
            out.append(("drive", f"front_half_shaft_{side}", rod((0, side * 150, 320), (0, side * 700, wheel["front"][2]), 15)))
        h = c["fuel"]["half_width"]
        out.append(("fuel", "fuel_tank", cq.Workplane("XZ").polyline([tuple(q) for q in c["fuel"]["profile"]]).close().extrude(2 * h).translate((0, h, 0))))
        units, down = c["cooling"]["unit"], 0.0
    for u in units:
        (a, b_, c_), (d, e, f_) = u["box_min"], u["box_max"]
        if u["count"] == 1:
            out.append(("cooling", u["name"], box((a, d), (b_, e), (c_ - down, f_ - down))))
        else:
            for side in (1, -1):
                w = box((-u["height"] * 500, u["height"] * 500), (-55, 55), (0, 1e3 * (u["width"] + 2 * u["tank"]))).rotate((0, 0, 0), (0, 0, 1), side * -(90 - u["turn_deg"]) if u["box_min"][0] < 0 else side * (90 - u["turn_deg"]))
                out.append(("cooling", f"{u['name']}_{side}", w.translate(((a + d) / 2, side * (b_ + e) / 2, c_ - down + 5))))
    return out


def meshes(items: list, tol: float = 4.0) -> dict:
    out = {}
    for kind, _, w in items:
        for s in w.solids().vals():
            v, t = s.tessellate(tol, 0.5)
            v = np.array([(q.x, q.y, q.z) for q in v])
            out.setdefault(kind, []).append(v[np.array(t)])
    return {k: np.concatenate(v) for k, v in out.items()}


def curve(pts: list) -> np.ndarray:
    """Smooth closed outline through the points (Catmull-Rom)."""
    p, out = np.array(pts[:-1], float), []
    n = len(p)
    for i in range(n):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + out[:1])


def draw(c: dict, m: dict, path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.colors import to_rgb
    from matplotlib.patches import Circle, Patch
    z = c["size"]
    wide, ha, hb = z["rear_end"] - z["front_end"] + 540, z["height"] + 480, z["width"] + 120
    fig, (a, b) = plt.subplots(2, 1, figsize=(13, 13 * (ha + hb) / wide / 0.92), gridspec_kw=dict(height_ratios=[ha, hb], hspace=0.02, left=0, right=1, top=0.96, bottom=0.05))
    light = np.array([-0.35, 0.5, 0.79])
    for ax, (i, j), deep in ((a, (0, 2), 1), (b, (0, 1), 2)):
        T, C = [], []
        for kind, tri in m.items():
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
            col = np.array(to_rgb(COLOR[kind])) * (0.5 + 0.5 * np.abs(n @ light))[:, None]
            alpha = 0.30 if kind == "tire" else 0.42 if kind == "cell" else 1.0
            T.append(tri); C.append(np.c_[np.clip(col, 0, 1), np.full(len(tri), alpha)])
        T, C = np.concatenate(T), np.concatenate(C)
        order = np.argsort(T[:, :, deep].mean(1) + np.where(C[:, 3] < 1, 5000, 0))              # see-through parts last, so the powertrain shows
        ax.add_collection(PolyCollection(T[order][:, :, [i, j]], facecolors=C[order], edgecolors="none"))
        ax.set_aspect("equal"); ax.set_axis_off()
    s = curve(SHAPE[c["key"]])
    a.plot(s[:, 0], s[:, 1], color="#222", lw=1.6)
    a.plot([z["front_end"] - 150, z["rear_end"] + 150], [0, 0], color="#888", lw=1)
    people = [c["place"]["head"] + c["place"]["hip"]] if "head" in c["place"] else [(1590, 1185, 1330, 520), (2480, 1165, 2230, 545)]
    for hx, hz, px, pz in people:
        a.add_patch(Circle((hx, hz), 125 if c["key"] == "supercar" else 112, fc="none", ec="#222", lw=1.3))
        a.plot([hx, px, px - 420, px - 830], [hz - 110, pz, pz + (150 if c["key"] == "supercar" else 90), pz - (110 if c["key"] == "supercar" else 250)], color="#222", lw=1.3, solid_joinstyle="round")

    def dim(ax, p, q, text, vertical=False):
        ax.annotate("", p, q, arrowprops=dict(arrowstyle="<->", color="#333", lw=0.9, shrinkA=0, shrinkB=0))
        ax.text((p[0] + q[0]) / 2 - (45 if vertical else 0), (p[1] + q[1]) / 2 + (0 if vertical else 25), text, ha="right" if vertical else "center", va="center" if vertical else "bottom", fontsize=11, color="#222")
    x0, x1, L = z["front_end"], z["rear_end"], z["wheelbase"]
    dim(a, (0, -150), (L, -150), f"{L:,.0f} mm wheelbase")
    dim(a, (x0, -330), (x1, -330), f"{x1 - x0:,.0f} mm long")
    dim(a, (x0 - 130, 0), (x0 - 130, z["height"]), f"{z['height']:,.0f}\nmm", True)
    dim(b, (x0 - 130, -z["width"] / 2), (x0 - 130, z["width"] / 2), f"{z['width']:,.0f}\nmm", True)
    for y in (-z["width"] / 2, z["width"] / 2):
        b.plot([x0, x1], [y, y], color="#aaa", lw=0.8, ls=(0, (6, 4)))
    for ax, lo, hi in ((a, -420, z["height"] + 60), (b, -z["width"] / 2 - 60, z["width"] / 2 + 60)):
        ax.set_xlim(x0 - 420, x1 + 120); ax.set_ylim(lo, hi)
    b.invert_yaxis()
    a.set_title(f"{c['name']}: from the left side and from above, front to the left", loc="left", fontsize=14)
    fig.legend(handles=[Patch(color=COLOR[k], alpha=0.55 if k in ("tire", "cell") else 1, label=LABEL[k]) for k in LABEL], loc="lower center", ncols=9, frameon=False, fontsize=11, handlelength=1.1, columnspacing=1.2, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(path, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def clash(items: list) -> list:
    """Overlap (cm3) between the heavy parts, where nothing may share space."""
    big = [(k, n, w) for k, n, w in items if k in ("engine", "battery", "fuel", "motor", "cooling") or n in ("clutches", "gears", "rear_differential", "center_coupling", "ring_gear", "differential") or n.startswith("gearbox") or "tire" in n]
    rest = [(k, n, w) for k, n, w in items if k in ("cell", "suspension", "drive")]
    out = []
    inside = lambda a, b: a.xmin < b.xmax and b.xmin < a.xmax and a.ymin < b.ymax and b.ymin < a.ymax and a.zmin < b.zmax and b.zmin < a.zmax
    seen = set()
    for k, n, w in big:
        A = w.val().BoundingBox()
        for k2, n2, w2 in big + rest:
            if n == n2 or (n2, n) in seen or (k, k2) == ("engine", "engine") or {k, k2} <= {"drive", "motor"} or ("tire" in n and k2 in ("suspension", "drive")):
                continue
            seen.add((n, n2))
            if inside(A, w2.val().BoundingBox()):
                v = sum(s.Volume() for s in w.intersect(w2).solids().vals()) / 1e3
                if v > 0.5:
                    out.append((n, n2, v))
    return out


def build(cars: dict, out: str) -> int:
    os.makedirs(out, exist_ok=True)
    bad = 0
    for n, c in cars.items():
        items = parts(c)
        for a, b, v in clash(items):
            bad += 1
            print(f"{n}: {a} and {b} share {v:.0f} cm3")
        asm = cq.Assembly(name=f"open_{n}")
        for kind, name, w in items:
            asm.add(w, name=name, color=cq.Color(*[int(COLOR[kind][i:i + 2], 16) / 255 for i in (1, 3, 5)]))
        asm.export(os.path.join(out, f"{n}.step"))
        draw(c, meshes(items), os.path.join(out, f"{n}.png"))
    print("heavy parts sharing space:", bad)
    return bad
