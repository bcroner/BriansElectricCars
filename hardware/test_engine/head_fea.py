#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Temperature and stress of the test engine's head exactly as drawn (head.py), at full power.

    python3 head_fea.py [--write] [--scale 1.4]

The solver, loads and alloy are those of ../engine_v8/fea.py, so results compare.
Half the head is modelled, cut at the cylinder's center plane. Needs scikit-fem, gmsh and pypardiso.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import head as M  # noqa: E402
import joint  # noqa: E402
from parts import cylz  # noqa: E402
from report import Report  # noqa: E402
import fea  # noqa: E402
import skfem as fem  # noqa: E402


def tools(p, front: bool) -> list:
    """[(name, faces)] of everything that shapes a surface of the head, in order of precedence."""
    import cadquery as cq
    h, F, B = p["hd"], p["fea"]["head"], p["eng"]["geometry"]["bore"]
    q, i, W = h["head"], h["injector"], h["water"]
    px, py = p["cyl"]["chamber"]["plug_center"]
    out = [("flame", [M.chamber(p)])]
    for n in M.SIDES:
        x = p["vx"][n] * (-1 if front else 1)                     # mirrored with the rest below
        out.append((f"seat {n}", [M.put(p, M.seat_cone(p, n), n, x)]))
        out.append((f"port {n}", [M.port(p, n, x, M.port_bore(p, n))]))
    wet = M.water(p, False).solids().vals()
    wet.sort(key=lambda s: -s.Volume())
    full = M.water(p)
    out += [("outer water", [cq.Workplane(obj=wet[0])]), ("inner water", [cq.Workplane(obj=wet[1])]), ("passages and ducts", [full])]
    out.append(("plug", [cylz(p["cyl"]["chamber"]["plug_thread"] - 1.2, 0, 60, px, py), cylz(q["plug_socket"], q["plug_seat"], 100, px, py), cylz(q["plug_tube"], 60.0, 100, px, py)]))
    out.append(("injector", [M.bar(M.injector_axis(p, -6), M.injector_axis(p, i["tip_length"] + 1), i["tip_bore"]), M.bar(M.injector_axis(p, i["tip_length"]), M.injector_axis(p, 80), i["body_bore"])]))
    out.append(("studs", [cylz(p["h"]["block"]["stud_hole"], -1, 200, p["h"]["studs"][0] * (-1 if front else 1), s * p["h"]["studs"][1]) for s in (1, -1)]))
    turn = lambda w: w.mirror("YZ") if front else w
    faces = lambda ws: cq.Compound.makeCompound([f for w in ws for f in turn(w).faces().vals()])
    return [(n, faces(w)) for n, w in out]


def mesh(p, scale: float = 1.0, row: bool = False, front: bool = False):
    """Tetrahedra of half the head (row: cut halfway to the next cylinder of the V8; front: the front half, mirrored), and for each boundary facet the name of what shaped it."""
    import cadquery as cq
    c = p["hd"]["head_fea"]
    whole = M.head(p, seats_done=True)
    half = (whole.mirror("YZ") if front else whole).intersect(M.box(0.0, p["eng"]["geometry"]["bore_spacing"] / 2 if row else 80, -120, 120, -10, 130))
    path = os.path.join(tempfile.mkdtemp(), "half.step")
    cq.exporters.export(half, path)
    g = fea._gmsh(c["fine_mm"] * scale, c["coarse_mm"] * scale)
    g.option.setNumber("Mesh.MeshSizeFromCurvature", 10)
    g.option.setNumber("Mesh.MeshSizeMin", 0.4 * scale)
    g.model.occ.importShapes(path); g.model.occ.synchronize()
    r = p["eng"]["geometry"]["bore"] / 2
    F, a = p["fea"]["head"], p["roof"]
    zp = lambda y: (r - abs(y)) * math.tan(a) + F["passage_above_deck"] / math.cos(a)
    segs = []
    for y0, y1 in ((F["passage_to"], F["passage_from"]), tuple(F["intake_passage"])):
        segs.append((np.array([0, y0, zp(y0)]), np.array([0, y1, zp(y1)])))
    x0, x1 = F["cross_passage_x"]; yc = F["cross_passage_y"]
    segs.append((np.array([x0, yc, zp(yc)]), np.array([x1, yc, zp(yc)])))

    def near(q):
        best = 99.0
        for s, e in segs:
            t = np.clip(np.dot(q - s, e - s) / np.dot(e - s, e - s), 0, 1)
            best = min(best, float(np.linalg.norm(q - s - t * (e - s))))
        return best

    def size(d, tag, x, y, z, lc):
        s = c["coarse_mm"]
        deep = z - float(fea.roof_height(p["cyl"], x, y))
        if math.hypot(x, y) < r + 4 and deep < 14:
            s = c["fine_mm"] * (1.0 if x < 12 and y < 4 else 1.7)
            s = min(s, c["passage_mm"] + 0.35 * max(0.0, near(np.array([x, y, z])) - 2.6))
        return min(lc, s * scale)
    g.model.mesh.setSizeCallback(size)
    g.model.mesh.generate(3); g.model.mesh.optimize("Netgen")
    tag, xyz, _ = g.model.mesh.getNodes()
    ix = np.zeros(int(tag.max()) + 1, int); ix[tag.astype(int)] = np.arange(len(tag))
    xyz = xyz.reshape(-1, 3)
    grab = lambda dim, kind, k, e=-1: (lambda t: ix[t[2][list(t[0]).index(kind)].astype(int)].reshape(-1, k) if kind in list(t[0]) else np.zeros((0, k), int))(g.model.mesh.getElements(dim, e))
    tets = grab(3, 4, 4)
    surf = {e: grab(2, 2, 3, e) for _, e in g.model.getEntities(2)}
    g.finalize()
    used = np.unique(tets); new = np.full(len(tag), -1); new[used] = np.arange(len(used))
    m = fem.MeshTet(xyz[used].T.copy(), new[tets].T.copy())
    # name every surface by the tool whose faces its nodes lie on
    T = tools(p, front)
    name = {}
    L = p["hd"]["head"]["half_length"]
    for e, tri in surf.items():
        if not len(tri):
            continue
        nodes, times = np.unique(tri, return_counts=True)
        inner = nodes[times >= 4]                                 # nodes away from the surface's edge
        pts = xyz[inner[np.linspace(0, len(inner) - 1, min(4, len(inner))).astype(int)]] if len(inner) else xyz[tri[:: max(1, len(tri) // 3)]].mean(axis=1)
        tol = 0.02 if len(inner) else 0.25
        q = xyz[np.unique(tri)]
        if np.abs(q[:, 0]).max() < 1e-6:
            name[e] = "middle"; continue
        if row and np.abs(q[:, 0] - p["eng"]["geometry"]["bore_spacing"] / 2).max() < 1e-6:
            name[e] = "end"; continue
        if np.abs(q[:, 2]).max() < 1e-6:
            name[e] = "face"; continue
        for n, f in T:
            if all(cq.Vertex.makeVertex(*map(float, x)).distance(f) < tol for x in pts):
                name[e] = n; break
        else:
            z72 = p["hd"]["head"]["cavity_floor"] - 1e-6
            skin = np.abs(q[:, 0] - L).max() < 1e-6 or np.abs(np.abs(q[:, 1]) - p["hd"]["head"]["half_width"]).max() < 1e-6
            name[e] = "outside" if skin or q[:, 2].mean() < z72 else "oil side"
    key = {tuple(sorted(t)): name[e] for e, tri in surf.items() for t in new[tri].tolist()}
    bf = m.boundary_facets()
    lab = np.array([key.get(tuple(sorted(t)), "?") for t in m.facets[:, bf].T.tolist()])
    return m, lab


def burnout(p, slower: float = 1.0) -> float:
    """MW/m2 at which steam blankets a wall under half water, half glycol; where the drawn flow is slowest, or that many times slower still.

    Conde-Fontenla et al. 2025 (Bo_base and the mixture factor at its lowest, 0.51), fitted to 0.2 to 0.8 m/s in flat channels."""
    c, W = p["hd"]["head_fea"], p["hd"]["water"]
    flow = min(M.outer_flow(p).values(), key=lambda x: x["speed"])
    rho, steam, sigma, latent, cp = 1000.0, 1.13, 0.047, 2.18e6, 3700.0
    G = rho * flow["speed"] / slower
    wide, long = c["hot_patch"]                                   # heated width and length, mm
    D = 4 * flow["area"] / wide / 1e3
    x = -cp * (c["boiling_c"] - p["fea"]["head_heat"]["jacket"][1]) / latent
    ratio = rho / steam
    base = 0.353 * (G ** 2 * D / rho / sigma) ** -0.314 * (long / 1e3 / D) ** -0.226 * ratio ** -0.481 * (1 - x * ratio ** -0.094)
    mixture = -4.2052 * 5.0 ** -0.6254 + 2.0481
    return base * mixture * G * latent / 1e6


def clamp(p, part, free, nut, washer, ring, k_ring, k_washer, ut, up):
    """Movement from the studs' clamping, running, and what each stud and the ring carry: cold, warming up, running, and running at peak pressure."""
    m, st = part.mesh, p["h"]["studs"]
    J, F0 = joint.growth(p), p["j"]["stud"]["clamp_kn"] * 1e3
    uz = lambda u, f: u[part.Vu.nodal_dofs[2]][m.facets[:, f]].mean(axis=0)
    mid = m.p[:, m.facets[:, washer]].mean(axis=1)
    a_w = part.area[nut]
    side = [mid[1] < 0, mid[1] > 0]
    push = part.push(washer, [0, 0, -2 * F0])
    u1 = free(push)                                               # the springs of the studs are in this one too: scale it to the force wanted
    left = lambda u: np.array([(k_washer * uz(u, washer) * a_w)[s].sum() for s in side])       # change of each stud's force: more as the washer rises
    s = 2 * F0 / (2 * F0 + left(u1).sum())
    a_r = part.area[np.isin(part.bf, ring)]
    c = m.p[:, m.facets[:, ring]].mean(axis=1)
    press = lambda u: -k_ring * uz(u, ring)
    out = {}
    for name, off, heat, gas in (("cold", 0.0, 0, 0), ("warming", J["warming"], 1, 0), ("running", J["running"], 1, 0), ("peak", J["running"], 1, 1)):
        k = s - off * joint.stiffness(p)["stud"] / F0                          # studs that grow more than the block pull less
        u = k * u1 + heat * ut + gas * up
        q = press(u)
        ang = np.degrees(np.arctan2(c[1], c[0]))
        around = [float((q * a_r)[b].sum() / a_r[b].sum()) for b in (np.abs(ang - x) < 7.5 for x in np.arange(-82.5, 90, 15))]
        out[name] = dict(stud=(k * F0 * np.ones(2) + left(u)).tolist(), ring=2 * float((q * a_r).sum()), around=around, low=min(around))
        if name == "running":
            keep = k
    face = np.flatnonzero((np.abs(m.p[2]) < 1e-6) & (np.hypot(m.p[0], m.p[1]) > 55))
    w = (keep * u1 + ut)[part.Vu.nodal_dofs[2]][face]
    cold = (s * u1)[part.Vu.nodal_dofs[2]][face]
    out["outer"] = dict(cold=float(-cold.min()), running=float(-w.min()))      # how far the head's rim comes down past where it started
    return keep * u1, out


def seat(p) -> dict:
    """Stiffness (N/mm3) of liner and block under the gasket's ring: a uniform push on half of them, held at the crankcase."""
    import cadquery as cq
    import housing
    import parts
    b, deck, z0 = p["j"]["block"], p["h"]["deck"], p["h"]["case"]["top"]
    s = housing.block(p).union(parts.liner(p).translate((0, 0, deck))).intersect(M.box(0, 200, -200, 200, z0, 400))
    path = os.path.join(tempfile.mkdtemp(), "seat.step")
    cq.exporters.export(s, path)
    g = fea._gmsh(2.2, 8.0)
    g.model.occ.importShapes(path); g.model.occ.synchronize()
    g.model.mesh.setSizeCallback(lambda d, t, x, y, z, lc: 2.2 if z > deck - 20 and math.hypot(x, y) < 62 else 8.0)
    g.model.mesh.generate(3)
    tag, xyz, _ = g.model.mesh.getNodes()
    ix = np.zeros(int(tag.max()) + 1, int); ix[tag.astype(int)] = np.arange(len(tag))
    m = fem.MeshTet(xyz.reshape(-1, 3).T.copy(), ix[g.model.mesh.getElementsByType(4)[1].astype(int)].reshape(-1, 4).T.copy())
    g.finalize()
    part = fea.Part(m, b)
    x, y, z = part.mid
    ring = (np.abs(z - deck) < 1e-6) & (np.hypot(x, y) < p["j"]["gasket"]["ring_to"])
    base = part.facets(np.abs(z - z0) < 1e-6)
    part.elastic([], [(part.facets(x < 1e-6), 0), (base, 1), (base, 2)])
    F, a = 1e5, part.area[ring]
    u = part.displace(part.push(part.facets(ring), [0, 0, -F]))
    down = -u[part.Vu.nodal_dofs[2]][m.facets[:, part.facets(ring)]].mean(axis=0)
    fea.release(part)
    return dict(k=F / a.sum() / float((down * a).sum() / a.sum()), elements=m.nelements)


def analyse(p, m, lab, gas, water: str, mat: dict | None = None, boiling: float | None = None, heat_only: bool = False, limit: float | None = None, dry: bool = False) -> dict:
    """water: "assumed", as in ../engine_v8/fea.py, or "drawn", at the drawn flow with boiling, never above the burnout flux.
    dry: wherever the wall would pass the burnout flux, steam blankets it for good, and the patch may spread."""
    row = bool((lab == "end").any())
    F, q, c = p["fea"]["head"], p["fea"]["head_heat"], p["hd"]["head_fea"]
    part = fea.Part(m, mat or p["fea"][F["material"]])
    x, y, z = part.mid
    r, a = p["eng"]["geometry"]["bore"] / 2, p["roof"]
    rr = np.hypot(x, y)
    on = lambda *names: np.isin(lab, names)
    flame = on("flame")
    zp = lambda v: (r - abs(v)) * math.tan(a) + F["passage_above_deck"] / math.cos(a)
    # the passages: the part of that surface within reach of their center lines
    pas = on("passages and ducts")
    yc = F["cross_passage_y"]
    d = np.minimum.reduce([np.hypot(x, (z - (r - np.abs(y)) * math.tan(a)) * math.cos(a) - F["passage_above_deck"]) + 9 * ((y > F["passage_to"] + 1) & (y < F["intake_passage"][0] - 1)), np.hypot(y - yc, z - zp(yc))])
    small = pas & (d < F["passage_diameter"] / 2 + 0.25)
    duct = pas & ~small
    films = [(part.facets(flame & (y < 0)), gas["h"] * q["exhaust_side_factor"], gas["T"]), (part.facets(flame & (y >= 0)), gas["h"] * q["intake_side_factor"], gas["T"]),
             (part.facets(on("port exhaust")), *q["exhaust_port"]), (part.facets(on("port intake")), *q["intake_port"]), (part.facets(small), *q["passage"]), (part.facets(on("oil side")), *c["oil"]),
             (part.facets(on("outside") | on("face") & (rr > r + F["gasket_width"])), *q["outside"])]
    fluxes, forces = [], []
    for n, Tv, share in zip(("intake", "exhaust"), q["valve_temp"], q["valve_heat_share"]):
        A, s = math.pi / 4 * M.D(p, n) ** 2, M.SIDES[n]
        fluxes.append((part.facets(on(f"seat {n}")), gas["h"] / 1e6 * (gas["T"] - Tv) * A * share))
        forces.append((part.facets(on(f"seat {n}")), p["fea"]["load"]["peak_bar"] / 10 * A * np.array([0, s * math.sin(a), math.cos(a)])))
    slow = on("outer water", "inner water") | duct
    bulk = q["jacket"][1]
    if water == "assumed":
        T = part.heat(films + [(part.facets(slow), *q["jacket"])], fluxes)
        steam, boils, full = np.zeros(slow.sum()), 0.0, 0.0
    else:
        flow = M.outer_flow(p)
        outer = np.where(y < -26, flow["under the exhaust ports"]["film"], np.where(y > 26, flow["under the intake ports"]["film"], min(flow["rear"]["film"], flow["front, beside the exhaust port"]["film"])))
        conv = np.where(on("outer water"), outer, np.where(on("inner water"), c["inner_film"], c["duct_film"]))[slow]
        ids, area = part.bf[slow], part.area[slow]
        film = conv.copy()
        k3, top = boiling or c["boiling_factor"], (limit or c["burnout_mw_m2"]) * 1e6
        blanket = np.zeros(len(ids), bool)
        for turn in range(80):
            edges = np.geomspace(1000, 60000, 60)
            b = np.digitize(film, edges)
            groups = [(ids[b == j], float((film * area)[b == j].sum() / area[b == j].sum()), bulk) for j in np.unique(b)]
            T = part.heat(films + groups, fluxes)
            wall = T[part.Vt.nodal_dofs[0]][m.facets[:, ids]].mean(axis=0)
            over = np.maximum(wall - bulk, 1)
            want = np.minimum(conv + k3 * np.maximum(wall - c["boiling_c"], 0) ** 3 / over, np.maximum(top / over, conv))
            if dry and turn % 8 == 7:                             # let the rest settle before more goes dry
                more = (film * (wall - bulk) > 0.97 * top) & ~blanket
                blanket |= more
                if turn > 8 and not more.any():
                    break
            want[blanket] = film[blanket] = c["steam_film"]
            change = np.abs(want / film - 1).max()
            film = np.exp(0.6 * np.log(film) + 0.4 * np.log(want))
            if change < 0.03 and not dry:
                break
        flux = film * (wall - bulk)
        steam = np.maximum(flux - conv * (wall - bulk), 0)
        boils, full = 2 * float(area[flux > 1.2 * conv * (wall - bulk)].sum()), 2 * float(area[flux > 0.97 * top].sum())
    if heat_only:
        k = slow
        w = T[part.Vt.nodal_dofs[0]]
        return dict(mid=part.mid[:, k], n=part.n[:, k], flux=flux / 1e6, wall=wall, dry=2 * float(area[blanket].sum()), area=2 * part.area[k], lab=lab[k], full=full, boils=boils, flame_max=float(w[np.unique(m.facets[:, part.facets(flame)])].max()))
    # joint: the gasket's ring on the liner, and the drawn studs, act as springs both ways; joint_state() shows the ring never lets go
    st = p["h"]["studs"]
    nut = (np.abs(z - p["hd"]["head"]["cavity_floor"]) < 1e-6) & (np.minimum(np.hypot(x - st[0], y - st[1]), np.hypot(x - st[0], y + st[1])) < p["hd"]["head"]["washer"] / 2)
    J = joint.stiffness(p)
    ring, washer = part.facets(on("face") & (rr < p["j"]["gasket"]["ring_to"])), part.facets(nut)
    k_ring, k_washer = J["ring_mm3"], 2 * J["stud"] / part.area[nut].sum()          # two studs in this half
    part.elastic([(ring, k_ring), (washer, k_washer)], [(part.facets(on("middle")), 0)] + ([(part.facets(on("end")), 0)] if row else []))
    P = part.mesh.p
    pin = np.argmin(P[0] * 50 + np.abs(P[1]) + np.abs(P[2] - 60))
    part.D = np.unique(np.r_[part.D, part.Vu.nodal_dofs[1, pin]])
    ft = part.thermal_load()
    fp = part.pressure(part.facets(flame), p["fea"]["load"]["peak_bar"] / 10) + sum(part.push(*v) for v in forces)
    lifted = 2 * (fp[part.Vu.nodal_dofs[2]].sum() + fp[part.Vu.edge_dofs[2]].sum())
    if row:                                                       # the row may grow along x, but its cut planes stay flat
        side = part.Vu.get_dofs(part.facets(on("end"))).all("u^1")
        unit = np.zeros(part.Vu.N); unit[side] = 1.0
        u1 = part.displace(np.zeros(part.Vu.N), unit)
        k1 = (part.K @ u1)[side].sum()
        free = lambda f: (lambda u0: u0 - u1 * (part.K @ u0 - f)[side].sum() / k1)(part.displace(f))
        ut, up = free(ft), free(fp)
    else:
        free = part.displace
        ut, up = part.displace(ft), part.displace(fp)
    uc, forces_at = clamp(p, part, free, nut, washer, ring, k_ring, k_washer, ut, up)
    s0 = part.stress(uc, False)
    s1, s2 = part.stress(ut, True), part.stress(up, False)
    fea.release(part)
    sf = fea.fatigue(part, s0 + s1, s0 + s1 + s2, "yield")
    vol = part.Vt.dx.sum(axis=1)
    cx = m.p[:, m.t].mean(axis=1)
    near = (np.hypot(cx[0], cx[1]) < r + 2) & (cx[2] - fea.roof_height(p["cyl"], cx[0], cx[1]) < 16)
    strain = (fea.mises(s1) / part.mat["E"]).mean(axis=1) * 100
    Tn = T[part.Vt.nodal_dofs[0]]
    at = lambda mask: np.unique(m.facets[:, part.facets(mask)])
    hot = at(flame)
    return dict(joint=forces_at, any_max=float(Tn.max()), any_at=m.p[:, np.argmax(Tn)], part=part, T=Tn, sf=sf, st=s1, sp=s2, vol=vol, center=cx, near=near, strain_all=strain, lab=lab, flame_max=float(Tn[hot].max()), flame_at=m.p[:, hot[np.argmax(Tn[hot])]],
                wet_max=float(Tn[at(slow | small)].max()), passage_max=float(Tn[at(small)].max()), steam=float(steam.max()) / 1e6, slow_flux=float(flux.max()) / 1e6 if water == "drawn" else float("nan"),
                boils=boils, full=full, heat=2 * (part.into[0] + part.into[1] + part.flux_in), balance=(sum(part.into) + part.flux_in) / (part.into[0] + part.into[1]), lifted=lifted,
                into=dict(small=-2 * part.into[4], slow=-2 * sum(part.into[7:])), min_sf=fea.worst(sf, vol, near, 1.0), rest_sf=fea.worst(sf, vol, ~near, 1.0), strain=fea.worst(-strain, vol, near, 1.0),
                elements=m.nelements, areas={n: 2 * float(part.area[lab == n].sum()) for n in np.unique(lab)}, small_area=2 * float(part.area[small].sum()))


def asked(p, m, lab, gas) -> dict:
    """Heat flux the metal asks the water to carry, if the water never ran dry: the most that 20, 100 and 300 mm2 reach."""
    h = analyse(p, m, lab, gas, "drawn", heat_only=True, limit=9.0)
    out = {}
    for n in ("outer water", "inner water"):
        k = h["lab"] == n
        f, a = h["flux"][k], h["area"][k]
        o = np.argsort(-f)
        c = np.cumsum(a[o])
        out[n] = [float(f[o[min(np.searchsorted(c, v), len(o) - 1)]]) for v in (20, 100, 300)]
    return out


def picture(p, res: dict, path: str) -> None:
    """Temperatures on the flame face and on the cut through the cylinder's middle."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.tri import Triangulation
    m, T, lab = res["part"].mesh, res["T"], res["lab"]
    tri = m.facets[:, m.boundary_facets()]
    levels = np.arange(90, 241, 10)
    fig, ax = plt.subplots(1, 2, figsize=(10, 5.4), gridspec_kw=dict(width_ratios=(1, 2.05)), layout="constrained")
    fmt = lambda t: f"{t:.0f}"
    for a, names, (i, j), title, xl, yl in ((ax[0], ("flame", "face"), (0, 1), "Chamber and gasket face, from below", "behind the cylinder's middle, mm", "exhaust side  -  intake side, mm"),
                                            (ax[1], ("middle",), (1, 2), "Cut through the cylinder's middle", "exhaust side  -  intake side, mm", "above the gasket face, mm")):
        t = tri[:, np.isin(lab, names)].T
        used, new = np.unique(t, return_inverse=True)
        g = Triangulation(m.p[i, used], m.p[j, used], new.reshape(t.shape))
        c = a.tricontourf(g, T[used], levels=levels, cmap="inferno", extend="both")
        a.set_aspect("equal"); a.set_title(title, fontsize=11); a.set_xlabel(xl, fontsize=9); a.set_ylabel(yl, fontsize=9); a.tick_params(labelsize=9)
        for side in ("top", "right"):
            a.spines[side].set_visible(False)
        k = used[np.argmax(T[used])]
        a.plot(m.p[i, k], m.p[j, k], "o", ms=6, mfc="none", mec="black", mew=1.3, clip_on=False)
        a.annotate(f"{fmt(T[k])} °C", (m.p[i, k], m.p[j, k]), xytext=(6, 0) if i else (0, -9), textcoords="offset points", fontsize=9, ha="left" if i else "center", va="center" if i else "top", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    ax[0].set_xlim(0, None)
    cb = fig.colorbar(c, ax=ax, orientation="horizontal", shrink=0.5, aspect=40, pad=0.03)
    cb.set_label("metal temperature at full power, °C", fontsize=9); cb.ax.tick_params(labelsize=9)
    fig.savefig(path, dpi=170)
    plt.close(fig)


def run(p, scale: float = 1.0, full: bool = False, png: str | None = None) -> Report:
    import cylinder
    r = Report("Test engine head as drawn: temperature and stress at full power")
    gas, c, q = fea.gas_side(cylinder.load()), p["hd"]["head_fea"], p["fea"]
    al, lim = q[q["head"]["material"]], q["load"]["head_safety_min"]
    say = lambda *a: print(*a, file=sys.stderr, flush=True)
    keep = ("joint", "any_max", "flame_max", "wet_max", "min_sf", "rest_sf", "strain", "full", "elements", "heat", "balance", "lifted")
    small = lambda x: {k: x[k] for k in keep}
    m, lab = mesh(p, scale)
    say("rear half", m.nelements)
    rear = analyse(p, m, lab, gas, "drawn")
    if png:
        picture(p, rear, png)
    rear = small(rear)
    coarse = 1.4 * scale if full else scale
    m1, lab1 = mesh(p, scale, front=True)
    say("front half", m1.nelements)
    front = small(analyse(p, m1, lab1, gas, "drawn"))
    worst = lambda k, f=max: f(rear[k], front[k])
    sf = lambda k: min(rear[k][0], front[k][0])
    r.limit("Hottest metal on the flame face", worst("flame_max"), al["limit_c"], "°C")
    r.limit("Hottest metal anywhere, in the exhaust ports' walls", worst("any_max"), al["limit_c"], "°C")
    r.limit("Fatigue safety around the chamber, if the alloy proves its listed strength", sf("min_sf"), lim, "", "min", ".2f")
    r.limit("Fatigue safety in the rest of the head", sf("rest_sf"), lim, "", "min", ".2f")
    r.limit("Local strain, cold to full load", max(-rear["strain"][0], -front["strain"][0]), al["strain_limit_percent"], "%", "max", ".2f")
    r.limit("Heat in against heat out", 100 * abs(rear["balance"]), 0.1, "%", "max", ".3f")
    J, R, G = [rear["joint"], front["joint"]], p["j"]["running"], p["j"]["gasket"]
    most = lambda name: max(max(x[name]["stud"]) for x in J) / 1e3
    share = max(b - a for x in J for a, b in zip(x["running"]["stud"], x["peak"]["stud"])) / 1e3
    r.limit("Gasket: lowest pressure anywhere round the bore at peak gas pressure", min(x["peak"]["low"] for x in J), G["pressure_min"], "MPa", "min")
    r.limit("Force on the joint against studs less gas", 100 * max(abs(1 - (2 * sum(x["peak"]["stud"]) - rear["lifted"]) / x["peak"]["ring"]) for x in J), 1.0, "%", "max", ".2f")
    off = max(most("warming") / R["warming_kn"], most("running") / R["running_kn"], share / R["gas_share_kn"], max(max(x["outer"].values()) for x in J) / R["rim_down_mm"])
    r.limit("Stud forces and head bending against those joint.py uses", 100 * (off - 1), 10 if scale > 1.2 else 3, "%", "max", ".1f")
    if not full:
        return r
    stiff = seat(p)
    r.limit("Block under the gasket: stiffness off the value in joint.toml", 100 * abs(stiff["k"] / p["j"]["block"]["seat_stiffness"] - 1), 3.0, "%", "max", ".1f")
    label = dict(cold="cold, just tightened", warming="full power soon after a cold start", running="full power, warm", peak="the same, at peak gas pressure")
    r.table(["each stud and the gasket", "studs, exhaust side, kN", "studs, intake side, kN", "gasket ring, kN", "its pressure, lowest to highest, MPa"],
            [[t] + [f"{max(x[n]['stud'][i] for x in J) / 1e3:.1f}" for i in (0, 1)] + [f"{J[0][n]['ring'] / 1e3:.0f}", f"{min(x[n]['low'] for x in J):.0f} to {max(max(x[n]['around']) for x in J):.0f}"] for n, t in label.items()])
    a0, a1 = asked(p, m, lab, gas), asked(p, m1, lab1, gas)
    ask = {n: [max(v) for v in zip(a0[n], a1[n])] for n in a0}
    dry = [analyse(p, *half, gas, "drawn", heat_only=True, dry=True) for half in ((m, lab), (m1, lab1))]
    say("asked", ask, "dry", [(x["dry"], x["flame_max"]) for x in dry])
    r.limit("Heat the water must carry under the ports, worst 20 mm²; steam blankets the wall above the limit", ask["outer water"][0], burnout(p, 2.0), "MW/m²", "max", ".2f")
    f3 = lambda v: ", ".join(f"{x:.1f}" for x in v)
    r.table(["the water's side", "value"], [
        ["heat asked for by the worst 20, 100 and 300 mm², outer space", f3(ask["outer water"]) + " MW/m²"],
        ["the same round the plug, where the four jets strike", f3(ask["inner water"]) + " MW/m²"],
        ["steam blankets a wall at, with the drawn speed, half and a quarter of it", f3(burnout(p, k) for k in (1, 2, 4)) + " MW/m²"],
        [f"if steam stays wherever more than {c['burnout_mw_m2']:.1f} MW/m² is asked: area, flame face", f"{max(x['dry'] for x in dry):.0f} mm², {max(x['flame_max'] for x in dry):.0f} °C"]])
    m2, lab2 = mesh(p, coarse)
    row = lambda name, x: [name, f"{x['flame_max']:.0f}", f"{x['min_sf'][0]:.2f}", f"{x['rest_sf'][0]:.2f}", f"{-x['strain'][0]:.2f}"]
    rows = [row("**rear half**", rear), row("**front half**", front)]
    rows.append(row("rear half, coarse mesh", small(analyse(p, m2, lab2, gas, "drawn"))))
    rows.append(row("same, water boils more easily", small(analyse(p, m2, lab2, gas, "drawn", boiling=c["boiling_factor_high"]))))
    rows.append(row("same, water as the simple model assumed", small(analyse(p, m2, lab2, gas, "assumed"))))
    say("row")
    m3, lab3 = mesh(p, coarse, row=True)
    rows.append(row("the same head in a V8's row of four, coarse mesh", small(analyse(p, m3, lab3, gas, "drawn"))))
    r.table(["case", "hottest metal, °C", "fatigue safety, chamber", "fatigue safety, rest", "strain, %"], rows)
    r.table(["also computed", "value"], [["elements, fine and coarse", f"{rear['elements']:,}, {m2.nelements:,}"], ["heat from the gas through this head", f"{rear['heat'] / 1e3:.1f} kW"],
                                         ["gas force lifting the head", f"{rear['lifted'] / 1e3:.1f} kN; {q['load']['peak_bar'] / 10 * math.pi / 4 * p['eng']['geometry']['bore'] ** 2 / 1e3:.1f} kN on the full bore, less the plug's and injector's holes"]])
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="all cases; refresh the document and the picture (about half an hour, 16 GB)")
    ap.add_argument("--scale", type=float, default=1.0, help="element size, times the one in head.toml")
    a = ap.parse_args()
    png = os.path.join(HERE, "out", "head_temperature.png") if a.write else None
    return run(M.load(), a.scale, a.write, png).finish("hardware/test_engine/head_fea.py", "docs/test-engine-head.md", "write" if a.write else None)


if __name__ == "__main__":
    raise SystemExit(main())
