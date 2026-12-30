#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Finite-element temperature and stress of the open V8's piston and head.

    python3 fea.py [--write] [--scale 1.4]
    needs: pip install scikit-fem gmsh pypardiso   (gmsh also needs libGLU)

3D, ten-node tetrahedra, linear elastic. Steady heat flow first, with the gas
side averaged over the engine cycle, then two stress cases: temperature alone,
and temperature with peak gas pressure. A quarter of the piston and half of one
cylinder's head are modelled; symmetry supplies the rest.
"""
from __future__ import annotations

import argparse
import copy
import gc
import math
import os
import sys
import tomllib

import numpy as np
import skfem as fem
from skfem.helpers import ddot, dot, eye, grad, sym_grad, trace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import cylinder  # noqa: E402
from report import Report  # noqa: E402


def load() -> dict:
    with open(os.path.join(HERE, "fea.toml"), "rb") as f:
        return tomllib.load(f)


def roof_height(c: dict, x, y):
    ch, r = c["chamber"], c["engine"]["geometry"]["bore"] / 2
    return np.maximum(np.minimum((r - np.abs(y)) * math.tan(math.radians(ch["roof_angle_deg"])), ch["end_height"] + (r - np.hypot(x, y)) * math.tan(math.radians(ch["end_angle_deg"]))), 0)


def solve(K, f):
    try:
        import pypardiso
        return pypardiso.spsolve(K.tocsr(), f)
    except ImportError:
        from scipy.sparse.linalg import spsolve
        return spsolve(K.tocsc(), f)


def gas_side(c: dict) -> dict:
    """Cycle-averaged film coefficient and gas temperature at the hottest full-load point."""
    cy = cylinder.Cylinder(c)
    best = None
    t = c["engine"]["target"]
    for rpm, tq in ((t["torque_to_rpm"], t["torque_nm"]), (t["power_rpm"], t["power_kw"] * 1e3 / (t["power_rpm"] * math.pi / 30))):
        p = cy.point(rpm, tq, -30.0)
        r = cy.run(rpm, p["boost"] * 1e5, p["p_ex"] * 1e5, p["ca50"], -30.0)
        h = r["h_dt"] / (120.0 / rpm)
        if best is None or h * r["hT_dt"] / r["h_dt"] > best["h"] * best["T"]:
            best = dict(rpm=rpm, h=h, T=r["hT_dt"] / r["h_dt"], pmax=p["pmax"])
    best["T"] -= 273.0
    return best


# ---------------------------------------------------------------- geometry

def _gmsh(fine: float, coarse: float):
    import gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("Mesh.RandomSeed", 1)
    gmsh.option.setNumber("Mesh.MeshSizeMax", coarse)
    gmsh.option.setNumber("Mesh.MeshSizeMin", fine * 0.5)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 14)
    gmsh.model.add("part")
    return gmsh


def _finish(gmsh, size) -> fem.MeshTet:
    gmsh.model.mesh.setSizeCallback(lambda d, t, x, y, z, lc: min(lc, size(x, y, z)))
    gmsh.model.mesh.generate(3)
    gmsh.model.mesh.optimize("Netgen")
    tag, xyz, _ = gmsh.model.mesh.getNodes()
    ix = np.zeros(int(tag.max()) + 1, int)
    ix[tag.astype(int)] = np.arange(len(tag))
    types, _, conn = gmsh.model.mesh.getElements(3)
    t = ix[conn[list(types).index(4)].astype(int)].reshape(-1, 4)
    used = np.unique(t)
    new = np.zeros(len(tag), int); new[used] = np.arange(len(used))
    gmsh.finalize()
    return fem.MeshTet(xyz.reshape(-1, 3)[used].T.copy(), new[t].T.copy())


def piston_mesh(c: dict, f: dict, scale: float = 1.0) -> fem.MeshTet:
    p, m = f["piston"], f["mesh"]
    R = c["engine"]["geometry"]["bore"] / 2 - 0.05
    pin_z, pin_r = -c["engine"]["geometry"]["compression_height"], c["piston"]["pin_diameter"] / 2
    depth = cylinder.chamber(c)["bowl"] * 1e3 / (math.pi * p["bowl_radius"] ** 2)
    g = _gmsh(m["piston_fine_mm"] * scale, m["piston_mm"] * scale)
    o = g.model.occ
    q = math.pi / 2

    def ring(r0, r1, z0, z1, fil=0.0):                        # quarter turn of a rectangle, rounded corners
        s = o.addRectangle(r0, 0, 0, r1 - r0, z1 - z0, roundedRadius=fil)
        o.rotate([(2, s)], 0, 0, 0, 1, 0, 0, q)               # its height becomes z
        o.translate([(2, s)], 0, 0, z0)
        return [e for e in o.revolve([(2, s)], 0, 0, 0, 0, 0, 1, q) if e[0] == 3]

    r0, r1, z0, z1 = p["gallery"]
    belt = z0 - p["belt_floor"]
    under = -(depth + p["bowl_floor"])
    body = ring(0, R, belt, 0)
    skirt = ring(R - p["skirt_wall"], R, -p["skirt_length"], belt + 1)
    side = [(3, o.addBox(p["skirt_half_width"], -1, -100, 60, 60, 100 + belt))]
    skirt, _ = o.cut(skirt, side)
    # pin boss, rounded into the crown by a chamfer-like web
    half = c["piston"]["small_end_width"] / 2 + 0.5
    boss = [(3, o.addBox(half, 0, pin_z - p["boss_half_height"] + 4, c["piston"]["boss_width"] + 3, p["boss_half_width"], under - 1 - pin_z + p["boss_half_height"] - 4 + 3))]
    cavity = ring(0, r0 - p["belt_wall"], belt - 1, under, 0)
    body, _ = o.cut(body, cavity)
    part, _ = o.fuse(body, skirt + boss)
    keep = [(3, o.addCylinder(0, 0, -60, 0, 0, 70, R))]
    part, _ = o.intersect(part, keep)
    cut = [(3, o.addCylinder(0, 0, pin_z, 60, 0, 0, pin_r))]
    bowl = o.addRectangle(-p["bowl_radius"], 0, 0, 2 * p["bowl_radius"], depth + 10, roundedRadius=p["bowl_fillet"])
    half_plane = o.addRectangle(0, -1, 0, 60, 60)
    prof, _ = o.intersect([(2, bowl)], [(2, half_plane)])
    o.rotate(prof, 0, 0, 0, 1, 0, 0, q)
    o.translate(prof, 0, 0, -depth)
    cut += [e for e in o.revolve(prof, 0, 0, 0, 0, 0, 1, q) if e[0] == 3]
    cut += ring(r0, r1, z0, z1, p["gallery_fillet"])
    for top, h in p["grooves"]:
        cut += ring(R - p["groove_depth"], R + 5, top - h, top)
    part, _ = o.cut(part, cut)
    o.synchronize()
    if p["boss_fillet"] > 0:
        edges = []
        for _, s in g.model.getEntities(1):
            a = g.model.getBoundingBox(1, s)
            if abs(a[2] - under) < 1e-3 and abs(a[5] - under) < 1e-3 and a[0] > half - 0.01 and math.hypot(a[3], a[4]) < r0 - p["belt_wall"] + 0.01 and (abs(a[0] - half) < 1e-3 and abs(a[3] - half) < 1e-3 or abs(a[1] - p["boss_half_width"]) < 1e-3 and abs(a[4] - p["boss_half_width"]) < 1e-3):
                edges.append(s)
        if not edges:
            raise ValueError("no edges found for the boss fillet")
        vol = max(g.model.getEntities(3), key=lambda q: o.getMass(3, q[1]))[1]
        o.fillet([vol], edges, [p["boss_fillet"]]); o.synchronize()
    vols = g.model.getEntities(3)
    if len(vols) > 1:                                         # keep the main body only
        vols.sort(key=lambda e: -o.getMass(3, e[1]))
        o.remove(vols[1:], recursive=True); o.synchronize()

    def size(x, y, z):
        r = math.hypot(x, y)
        near = min(abs(z) if r < R else 9, abs(math.hypot(y, z - pin_z) - pin_r) if x > half - 1 else 9, abs(z - under) if r < r0 else 9)
        hot = r > p["bowl_radius"] - 4 and z > belt
        return scale * (m["piston_fine_mm"] if hot or near < 1.5 else m["piston_mm"])
    return _finish(g, size)


def head_shape(c: dict) -> dict:
    ch, v, k = c["chamber"], c["engine"]["valves"], c["cam"]
    al, r = math.radians(ch["roof_angle_deg"]), c["engine"]["geometry"]["bore"] / 2
    out = dict(al=al, r=r, valves=[])
    for n, s in (("intake", 1), ("exhaust", -1)):
        x, y = ch[f"{n}_center"]
        D = v[f"{n}_diameter"]
        out["valves"].append(dict(name=n, s=s, x=x, y=y, z=(r - abs(y)) * math.tan(al), D=D, d=D * math.sqrt(k["port_area_ratio"])))
    return out


def head_mesh(c: dict, f: dict, scale: float = 1.0) -> fem.MeshTet:
    h, m, s = f["head"], f["mesh"], head_shape(c)
    al, r = s["al"], s["r"]
    g = _gmsh(m["head_fine_mm"] * scale, m["head_mm"] * scale)
    o = g.model.occ
    L, W = h["half_length"], h["half_width"]

    def pent(half_w, z_side, extra):                          # prism under the roof line, along x
        pts = [(-half_w, -80), (half_w, -80), (half_w, z_side), (0, z_side + half_w * math.tan(al) + extra), (-half_w, z_side)]
        p = [o.addPoint(-1, a, b) for a, b in pts]
        w = o.addCurveLoop([o.addLine(p[i], p[(i + 1) % 5]) for i in range(5)])
        return [e for e in o.extrude([(2, o.addPlaneSurface([w]))], L + 40, 0, 0) if e[0] == 3]

    def port(v, d):                                           # up the valve axis, then out of the side
        ax = (0, v["s"] * math.sin(al), math.cos(al))
        a = (v["x"], v["y"] - 8 * ax[1], v["z"] - 8 * ax[2])
        e = (v["x"], v["y"] + 30 * ax[1], v["z"] + 30 * ax[2])
        t = (0, v["s"] * math.cos(math.radians(22)), math.sin(math.radians(22)))
        n = [(3, o.addCylinder(*a, *[38 * q for q in ax], d / 2)), (3, o.addSphere(*e, d / 2)), (3, o.addCylinder(*e, *[90 * q for q in t], d / 2))]
        w, _ = o.fuse(n[:1], n[1:])
        return w

    body = [(3, o.addBox(0, -W, 0, L, 2 * W, h["height"]))]
    ch = c["chamber"]
    cone, _ = o.fuse([(3, o.addCone(0, 0, ch["end_height"], 0, 0, 30 * math.tan(math.radians(ch["end_angle_deg"])), r, r - 30))], [(3, o.addCylinder(0, 0, -20, 0, 0, 20 + ch["end_height"], r))])
    chamber, _ = o.intersect(pent(r, 0, 0), cone)
    # water jacket: a layer that follows the roof, less the walls around everything that passes through it
    top, low = pent(h["jacket_half_width"], 0, 0), pent(h["jacket_half_width"], 0, 0)
    rise = (r - h["jacket_half_width"]) * math.tan(al)
    o.translate(top, 0, 0, rise + h["deck"] / math.cos(al) + h["jacket_height"]); o.translate(low, 0, 0, rise + h["deck"] / math.cos(al))
    jacket, _ = o.cut(top, low)
    jacket, _ = o.intersect(jacket, [(3, o.addBox(-1, -h["jacket_half_width"], h["deck"] if h["deck_outer_from"] else h["deck_outer"], L + 2, 2 * h["jacket_half_width"], 80))])
    walls = [w for v in s["valves"] for w in port(v, v["d"] + 2 * h["port_wall"])]
    walls.append((3, o.addCylinder(0, c["chamber"]["plug_center"][1], -10, 0, 0, 120, h["plug_boss_radius"])))
    if h["bridge_fill"] > 0:
        v = s["valves"][1]
        R = v["d"] / 2 + h["port_wall"]
        half = math.sqrt(R * R - (v["x"] - h["bridge_fill"]) ** 2)
        ax = (0, -math.sin(al), math.cos(al)); t = (0, -math.cos(math.radians(22)), math.sin(math.radians(22)))
        e0 = [0, v["y"] + 30 * ax[1], v["z"] + 30 * ax[2]]
        slab = o.addBox(-1, -half, 0, 1 + h["bridge_fill"], half + 8, 60)          # beside the outlet run: below the axis
        o.rotate([(3, slab)], 0, 0, 0, 1, 0, 0, math.pi / 2 - math.radians(22))
        o.translate([(3, slab)], *e0)
        walls.append((3, slab))
    bx, by = h["bolt"]
    walls += [(3, o.addCylinder(bx, sy * by, -10, 0, 0, 120, h["bolt_boss_radius"])) for sy in (1, -1)]
    if h["deck_outer_from"]:
        ring, _ = o.cut([(3, o.addBox(-2, -W, 0, L + 4, 2 * W, h["deck_outer"]))], [(3, o.addCone(0, 0, -1, 0, 0, h["deck_outer"] + 2, h["deck_outer_from"] - h["deck_outer"] / 2, h["deck_outer_from"] + h["deck_outer"] / 2))])
        walls += ring                                          # its edge slopes at about 45 degrees
    if h["web_pocket"]:
        px, py, pz = h["web_pocket"]
        R = ((L - px) ** 2 + py ** 2) / 2 / (L - px)            # an arc through (px, 0) and (L, +-py): no sharp corners
        jacket, _ = o.fuse(jacket, [(3, o.addCylinder(px + R, 0, pz, 0, 0, 22 - pz, R))])
    jacket, _ = o.cut(jacket, walls)
    tools = chamber + jacket + [w for v in s["valves"] for w in port(v, v["d"])]
    # valve seats: a 45 degree cone opening to the valve head
    for v in s["valves"]:
        ax = (0, v["s"] * math.sin(al), math.cos(al))
        w = (v["D"] - v["d"]) / 2
        tools.append((3, o.addCone(v["x"], v["y"] - 0.5 * ax[1], v["z"] - 0.5 * ax[2], *[(w + 0.5) * q for q in ax], v["D"] / 2 + 0.5, v["d"] / 2)))
    tools.append((3, o.addCylinder(0, c["chamber"]["plug_center"][1], -10, 0, 0, 130, c["chamber"]["plug_thread"] / 2)))
    tools += [(3, o.addCylinder(bx, sy * by, -10, 0, 0, 130, 6.0)) for sy in (1, -1)]
    if h["passage_diameter"] > 0:
        # square to the exhaust side's roof, so it runs parallel to the flame face
        y0, z0 = h["passage_to"], (r - abs(h["passage_to"])) * math.tan(al) + h["passage_above_deck"] / math.cos(al)
        run = y0 - h["passage_from"]
        tools.append((3, o.addCylinder(0, y0, z0, 0, -run, -run * math.tan(al), h["passage_diameter"] / 2)))
        i0, i1 = h["intake_passage"]
        if i1 > i0:
            tools.append((3, o.addCylinder(0, i0, (r - i0) * math.tan(al) + h["passage_above_deck"] / math.cos(al), 0, i1 - i0, -(i1 - i0) * math.tan(al), h["passage_diameter"] / 2)))
        if h["cross_passage_y"]:
            yc, (x0, x1) = h["cross_passage_y"], h["cross_passage_x"]
            xr, zc = h["cross_passage_rise_from"], (r - abs(yc)) * math.tan(al) + h["passage_above_deck"] / math.cos(al)
            tools += [(3, o.addCylinder(x0, yc, zc, xr - x0, 0, 0, h["passage_diameter"] / 2)), (3, o.addSphere(xr, yc, zc, h["passage_diameter"] / 2)),
                      (3, o.addCylinder(xr, yc, zc, x1 - xr, 0, h["cross_passage_rise"], h["passage_diameter"] / 2))]
            fx, fr = h["mouth_flare"]
            if fr > 0:
                tools.append((3, o.addCone(fx, yc, (r - abs(yc)) * math.tan(al) + h["passage_above_deck"] / math.cos(al), L + 1 - fx, 0, 0, h["passage_diameter"] / 2, fr)))
    part, _ = o.cut(body, tools)
    o.synchronize()
    vols = g.model.getEntities(3)
    if len(vols) > 1:
        vols.sort(key=lambda e: -o.getMass(3, e[1]))
        o.remove(vols[1:], recursive=True); o.synchronize()

    mouth = np.array([44.0, h["cross_passage_y"], (r - abs(h["cross_passage_y"])) * math.tan(al) + h["passage_above_deck"]])

    def size(x, y, z):
        near = math.dist((x, y, z), mouth)
        if h["cross_passage_y"] and near < 12:                # a fine patch that coarsens outward
            return scale * min(m["head_mouth_mm"] + max(0.0, near - 5) * 0.3, 1.7 * m["head_fine_mm"])
        deep = z - float(roof_height(c, x, y))
        if math.hypot(x, y) < r + 4 and deep < 14:
            return scale * (m["head_fine_mm"] if x < 12 and y < 4 else 1.7 * m["head_fine_mm"])
        return scale * m["head_mm"]
    return _finish(g, size)


# ---------------------------------------------------------------- physics

class Part:
    """A meshed part: heat flow, then elasticity on the same ten-node tetrahedra."""
    def __init__(self, mesh: fem.MeshTet, mat: dict):
        self.mesh, self.mat = mesh, mat
        self.Vt = fem.Basis(mesh, fem.ElementTetP2(), intorder=3)
        self.Vu = fem.Basis(mesh, fem.ElementVector(fem.ElementTetP2()), intorder=3)
        self.bf = mesh.boundary_facets()
        self.mid = mesh.p[:, mesh.facets[:, self.bf]].mean(axis=1)
        a, b, c = (mesh.p[:, mesh.facets[i, self.bf]] for i in range(3))
        n = np.cross((b - a).T, (c - a).T).T
        inside = mesh.p[:, mesh.t[:, mesh.f2t[0, self.bf]]].mean(axis=1)
        n *= np.sign(np.sum(n * (self.mid - inside), axis=0))
        self.area = np.linalg.norm(n, axis=0) / 2
        self.n = n / np.linalg.norm(n, axis=0)

    def facets(self, mask) -> np.ndarray:
        return self.bf[mask]

    def heat(self, films: list, fluxes: list = ()) -> np.ndarray:
        """films: (facets, h in W/m2K, temperature). fluxes: (facets, W). Returns nodal temperature."""
        k = self.mat["conductivity"] / 1e3                    # W/mmK
        A = fem.BilinearForm(lambda u, v, w: k * dot(grad(u), grad(v))).assemble(self.Vt)
        f = np.zeros(self.Vt.N)
        self.flows = []
        for fac, h, T in films:
            if len(fac) == 0:
                self.flows.append(None); continue
            B = fem.FacetBasis(self.mesh, fem.ElementTetP2(), facets=fac, intorder=4)
            hm = h / 1e6
            M = fem.BilinearForm(lambda u, v, w: hm * u * v).assemble(B)
            g = fem.LinearForm(lambda v, w: hm * T * v).assemble(B)
            A = A + M; f = f + g
            self.flows.append((M, g))
        self.flux_in = 0.0
        for fac, W in fluxes:
            g = fem.LinearForm(lambda v, w: v).assemble(fem.FacetBasis(self.mesh, fem.ElementTetP2(), facets=fac, intorder=4))
            f = f + g * (W / g.sum()); self.flux_in += W
        self.T = solve(A, f)
        one = np.ones(self.Vt.N)
        self.into = [0.0 if x is None else float(one @ (x[1] - x[0] @ self.T)) for x in self.flows]    # W into the part
        return self.T

    def lame(self):
        E, nu = self.mat["E"], self.mat["nu"]
        return E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu)

    def elastic(self, springs: list, fixed: list):
        """springs: (facets, normal stiffness N/mm3). fixed: (facets, axis)."""
        lam, mu = self.lame()

        @fem.BilinearForm
        def a(u, v, w):
            e = sym_grad(u)
            return ddot(lam * eye(trace(e), 3) + 2 * mu * e, sym_grad(v))
        K = a.assemble(self.Vu)
        for fac, k in springs:
            B = fem.FacetBasis(self.mesh, self.Vu.elem, facets=fac, intorder=4)
            K = K + fem.BilinearForm(lambda u, v, w: k * dot(u, w.n) * dot(v, w.n)).assemble(B)
        self.K = K
        self.D = np.unique(np.concatenate([self.Vu.get_dofs(fac).all(f"u^{ax + 1}") for fac, ax in fixed]))

    def thermal_load(self, T0: float = 20.0) -> np.ndarray:
        lam, mu = self.lame()
        beta = (3 * lam + 2 * mu) * self.mat["alpha"]
        Ti = self.Vt.interpolate(self.T)
        return fem.LinearForm(lambda v, w: beta * (w["T"] - T0) * trace(sym_grad(v))).assemble(self.Vu, T=Ti)

    def pressure(self, fac, p: float) -> np.ndarray:
        B = fem.FacetBasis(self.mesh, self.Vu.elem, facets=fac, intorder=4)
        return fem.LinearForm(lambda v, w: -p * dot(v, w.n)).assemble(B)

    def push(self, fac, force) -> np.ndarray:
        """A total force (N) spread evenly over facets."""
        B = fem.FacetBasis(self.mesh, self.Vu.elem, facets=fac, intorder=4)
        A = self.mesh.p[:, self.mesh.facets[:, fac]]
        area = np.linalg.norm(np.cross((A[:, 1] - A[:, 0]).T, (A[:, 2] - A[:, 0]).T), axis=1).sum() / 2
        t = np.asarray(force, float) / area
        return fem.LinearForm(lambda v, w: t[0] * v[0] + t[1] * v[1] + t[2] * v[2]).assemble(B)

    def displace(self, f, given: np.ndarray | None = None) -> np.ndarray:
        x = np.zeros(self.Vu.N) if given is None else given.copy()
        I = np.setdiff1d(np.arange(self.Vu.N), self.D)
        x[I] = solve(self.K[I][:, I], f[I] - self.K[I][:, self.D] @ x[self.D])
        return x

    def stress(self, u: np.ndarray, with_T: bool, T0: float = 20.0) -> np.ndarray:
        """Stress (3, 3, element, point) at the integration points."""
        lam, mu = self.lame()
        e = np.array(sym_grad(self.Vu.interpolate(u)))
        s = lam * np.einsum("ii...", e) * np.eye(3)[:, :, None, None] + 2 * mu * e
        if with_T:
            T = np.array(self.Vt.interpolate(self.T))
            s = s - (3 * lam + 2 * mu) * self.mat["alpha"] * (T - T0) * np.eye(3)[:, :, None, None]
        return s

    def T_quad(self) -> np.ndarray:
        return np.array(self.Vt.interpolate(self.T))

    def volume(self) -> float:
        return float(self.Vt.dx.sum())


def mises(s: np.ndarray) -> np.ndarray:
    m = np.einsum("ii...", s) / 3
    d = s - m * np.eye(3)[:, :, None, None]
    return np.sqrt(1.5 * np.einsum("ij...,ij...", d, d))


def signed(s: np.ndarray) -> np.ndarray:
    return np.sign(np.einsum("ii...", s)) * mises(s)


def fatigue(part: Part, hot: np.ndarray, peak: np.ndarray, tensile: str) -> np.ndarray:
    """Goodman safety factor per element: gas pressure cycles on top of the thermal stress."""
    m = part.mat
    T = part.T_quad().mean(axis=1)
    amp = mises((peak - hot) / 2).mean(axis=1)
    mean = signed((peak + hot) / 2).mean(axis=1)
    Sf, Su = np.interp(T, m["strength_c"], m["fatigue"]), np.interp(T, m["strength_c"], m[tensile])
    # compression is not counted as a benefit; mean stress is capped at yield, where it relaxes
    return 1 / (amp / Sf + np.clip(mean, 0, 0.9 * Su) / Su)


def worst(sf: np.ndarray, vol: np.ndarray, where: np.ndarray, share_mm3: float) -> tuple[float, int]:
    """Lowest value that at least share_mm3 of metal falls to: ignores single elements at sharp corners."""
    ix = np.flatnonzero(where)
    o = ix[np.argsort(sf[ix])]
    k = min(np.searchsorted(np.cumsum(vol[o]), share_mm3), len(o) - 1)
    return float(sf[o[k]]), int(o[0])


def release(part: Part) -> None:
    """Drop the stiffness matrix and the solver's factors, which take gigabytes, once a part is solved."""
    part.K = None
    try:
        import pypardiso
        pypardiso.ps.free_memory(everything=True)
    except ImportError:
        pass
    gc.collect()


def run_piston(c: dict, f: dict, gas: dict, scale: float = 1.0) -> dict:
    p, q = f["piston"], f["piston_heat"]
    R = c["engine"]["geometry"]["bore"] / 2 - 0.05
    pin_z, pin_r = -c["engine"]["geometry"]["compression_height"], c["piston"]["pin_diameter"] / 2
    mat = f[p["material"]]
    part = Part(piston_mesh(c, f, scale), mat)
    x, y, z = part.mid
    r, n = np.hypot(x, y), part.n
    r0, r1, z0, z1 = p["gallery"]
    belt = z0 - p["belt_floor"]
    sym = (x < 1e-6) & (n[0] < -0.99) | (y < 1e-6) & (n[1] < -0.99)
    hole = (np.abs(np.hypot(y, z - pin_z) - pin_r) < 0.15) & (x > 5)
    bowl = (r < p["bowl_radius"] + 0.01) & (z > -(cylinder.chamber(c)["bowl"] * 1e3 / math.pi / p["bowl_radius"] ** 2) - 0.05)
    crown = ((z > -1e-3) | bowl) & ~sym
    gallery = (r > r0 - 0.05) & (r < r1 + 0.05) & (z > z0 - 0.05) & (z < z1 + 0.05) & ~sym
    outer = (r > R - 0.1) & ~sym
    land = outer & (z > p["grooves"][0][0]) & ~crown
    groove = [(r > R - p["groove_depth"] - 0.05) & (r < R - 0.02) & (z < t + 0.02) & (z > t - h - 0.02) & ~sym & ~(n[2] < -0.9) for t, h in p["grooves"]]
    skirt = outer & (z < belt)
    under = (n[2] < -0.5) & (r < r0) & (z > belt + 0.5) & ~sym & ~gallery & ~hole
    taken = sym | hole | crown | gallery | outer | under | groove[0] | groove[1] | groove[2]
    t_c, k_c = q["coating"]
    h_crown = 1 / (1 / gas["h"] + t_c / 1e3 / k_c)              # gas film and ceramic in series
    films = [(part.facets(crown), h_crown, gas["T"]), (part.facets(gallery), *q["gallery"]), (part.facets(under), *q["underside"]),
             (part.facets(land), *q["top_land"])] + [(part.facets(g), h, q["groove_wall_c"]) for g, h in zip(groove, q["grooves"])] + \
            [(part.facets(skirt), *q["skirt"]), (part.facets(~taken & (r < R - 0.5)), *q["inside"])]
    T = part.heat(films)
    # the pin carries the piston on the upper half of its hole
    part.elastic([(part.facets(hole & (n[2] > 0.2)), 2.0e4)], [(part.facets((x < 1e-6) & (n[0] < -0.99)), 0), (part.facets((y < 1e-6) & (n[1] < -0.99)), 1)])
    P = f["load"]["peak_bar"] / 10
    top = crown | land | (groove[0] | ((z < p["grooves"][0][0] + 0.02) & (z > p["grooves"][0][0] - p["grooves"][0][1] - 0.02) & (r > R - p["groove_depth"] - 0.05) & (r < R - 0.02) & ~sym))
    ft, fp = part.thermal_load(), part.pressure(part.facets(top), P)
    ut, up = part.displace(ft), part.displace(fp)
    st, sp = part.stress(ut, True), part.stress(up, False)
    sf = fatigue(part, st, st + sp, "tensile")
    vol = part.Vt.dx.sum(axis=1)
    cx = part.mesh.p[:, part.mesh.t].mean(axis=1)
    zones = dict(all=np.ones(len(sf), bool), crown=(cx[2] > belt), boss=(cx[2] <= belt))
    surf = np.unique(part.mesh.facets[:, part.facets(crown)])
    gal = np.unique(part.mesh.facets[:, part.facets(gallery)])
    g1 = np.unique(part.mesh.facets[:, part.facets(groove[0])])
    Tn = T[part.Vt.nodal_dofs[0]]
    react = -sum(fp[part.Vu.nodal_dofs[2]]) - sum(fp[part.Vu.edge_dofs[2]])
    release(part)
    return dict(part=part, T=Tn, sf=sf, st=st, sp=sp, u=up, ut=ut, vol=vol, center=cx, crown_max=Tn[surf].max(), surface=gas["T"] - part.into[0] / (part.area[crown].sum() * gas["h"] / 1e6), rim=Tn[surf][np.hypot(*part.mesh.p[:2, surf]) > p["bowl_radius"] - 1].max(),
                gallery_max=Tn[gal].max(), groove=Tn[g1].max(), heat=4 * part.into[0], balance=sum(part.into) / part.into[0], shares=[4 * v for v in part.into],
                mass=4 * part.volume() * mat["density"] * 1e-9, load=4 * react, min_sf={k: worst(sf, vol, w, 0.5) for k, w in zones.items()}, elements=part.mesh.nelements)


def run_head(c: dict, f: dict, gas: dict, scale: float = 1.0) -> dict:
    h, q, s = f["head"], f["head_heat"], head_shape(c)
    al, r, L = s["al"], s["r"], h["half_length"]
    part = Part(head_mesh(c, f, scale), f[f["head"]["material"]])
    x, y, z = part.mid
    n = part.n
    rr = np.hypot(x, y)
    roof = roof_height(c, x, y)
    sym0, sym1 = (x < 1e-6) & (n[0] < -0.99), (x > L - 1e-6) & (n[0] > 0.99)
    ports, seats = {}, {}
    for v in s["valves"]:
        ax = np.array([0, v["s"] * math.sin(al), math.cos(al)])
        d = part.mid - np.array([v["x"], v["y"], v["z"]])[:, None]
        t = ax @ d
        rad = np.linalg.norm(d - ax[:, None] * t, axis=0)
        e = np.array([v["x"], v["y"] + 30 * ax[1], v["z"] + 30 * ax[2]])
        tt = np.array([0, v["s"] * math.cos(math.radians(22)), math.sin(math.radians(22))])
        d2 = part.mid - e[:, None]
        t2 = tt @ d2
        rad2 = np.linalg.norm(d2 - tt[:, None] * t2, axis=0)
        ports[v["name"]] = (((rad < v["D"] / 2 + 0.6) & (t > -0.6) & (t < 31)) & (n.T @ ax < 0.99) | (rad2 < v["d"] / 2 + 0.1) & (t2 > -1) | (np.linalg.norm(d2, axis=0) < v["d"] / 2 + 0.1)) & ~sym0 & ~sym1
        seats[v["name"]] = (rad > v["d"] / 2 + 0.05) & (rad < v["D"] / 2 + 0.6) & (t > -0.6) & (t < (v["D"] - v["d"]) / 2 + 0.1) & (n.T @ ax < -0.3) & (n.T @ ax > -0.95) & ~sym0
    plug = (np.hypot(x, y - c["chamber"]["plug_center"][1]) < c["chamber"]["plug_thread"] / 2 + 0.1)
    bolt = np.minimum(np.hypot(x - h["bolt"][0], y - h["bolt"][1]), np.hypot(x - h["bolt"][0], y + h["bolt"][1])) < 6.1
    flame = (rr < r + 0.05) & (z < roof + 0.05) & (z > -1e-6) & ~sym0 & ~plug & ~ports["intake"] & ~ports["exhaust"] & ~((z < 1e-6) & (rr > r))
    face = (z < 1e-6)
    pd = h["passage_diameter"] / 2
    if pd > 0:
        y0, z0 = h["passage_to"], (r - abs(h["passage_to"])) * math.tan(al) + h["passage_above_deck"] / math.cos(al)
        a = np.array([0, -math.cos(al), -math.sin(al)])
        d = part.mid - np.array([0, y0, z0])[:, None]
        t = a @ d
        passage = (np.linalg.norm(d - a[:, None] * t, axis=0) < pd + 0.05) & (t > -0.1) & ~sym0
        i0, i1 = h["intake_passage"]
        if i1 > i0:
            b = np.array([0, math.cos(al), -math.sin(al)])
            d = part.mid - np.array([0, i0, (r - i0) * math.tan(al) + h["passage_above_deck"] / math.cos(al)])[:, None]
            t = b @ d
            passage |= (np.linalg.norm(d - b[:, None] * t, axis=0) < pd + 0.05) & (t > -0.1) & (y < i1 + 1) & ~sym0
        if h["cross_passage_y"]:
            yc = h["cross_passage_y"]
            x0, x1 = h["cross_passage_x"]
            climb = h["cross_passage_rise"] * np.maximum(x - h["cross_passage_rise_from"], 0) / (x1 - h["cross_passage_rise_from"])
            passage |= (np.hypot(y - yc, z - climb - (r - abs(yc)) * math.tan(al) - h["passage_above_deck"] / math.cos(al)) < pd + 0.05) & (x > h["cross_passage_x"][0] - 0.1) & (x < h["cross_passage_x"][1] + 0.1)
    else:
        passage = np.zeros(len(x), bool)
    outside = (np.abs(y) > h["half_width"] - 1e-6) | (z > h["height"] - 1e-6)
    wet = ~(sym0 | sym1 | ports["intake"] | ports["exhaust"] | plug | bolt | flame | face | passage | outside)
    films = [(part.facets(flame & (y < 0)), gas["h"] * q["exhaust_side_factor"], gas["T"]), (part.facets(flame & (y >= 0)), gas["h"] * q["intake_side_factor"], gas["T"]),
             (part.facets(ports["exhaust"]), *q["exhaust_port"]), (part.facets(ports["intake"]), *q["intake_port"]), (part.facets(wet & (rr < r + 1)), *q["jacket"]), (part.facets(wet & (rr >= r + 1)), q["jacket"][0] * q["jacket_outer_factor"], q["jacket"][1]), (part.facets(passage), *q["passage"]),
             (part.facets(outside | face & (rr > r + h["gasket_width"])), *q["outside"])]
    # heat and gas force that reach the head through the valves (one of each pair is in this half)
    fluxes, forces = [], []
    for v, Tv, share in zip(s["valves"], q["valve_temp"], q["valve_heat_share"]):
        A = math.pi / 4 * v["D"] ** 2
        fluxes.append((part.facets(seats[v["name"]]), gas["h"] / 1e6 * (gas["T"] - Tv) * A * share))
        forces.append((part.facets(seats[v["name"]]), f["load"]["peak_bar"] / 10 * A * np.array([0, v["s"] * math.sin(al), math.cos(al)])))
    T = part.heat(films, fluxes)
    # preloaded joint: gasket ring and bolt seats act as springs both ways
    seat = (z > h["height"] - 1e-6) & (np.minimum(np.hypot(x - h["bolt"][0], y - h["bolt"][1]), np.hypot(x - h["bolt"][0], y + h["bolt"][1])) < 12)
    part.elastic([(part.facets(face & (rr < r + h["gasket_width"])), h["gasket_stiffness"]), (part.facets(seat), 1500.0)], [(part.facets(sym0), 0), (part.facets(sym1), 0)])
    mid = np.argmin(np.abs(part.mesh.p[1]) + np.abs(part.mesh.p[2] - h["height"]) + part.mesh.p[0])
    part.D = np.unique(np.r_[part.D, part.Vu.nodal_dofs[1, mid]])        # stop it sliding sideways
    P = f["load"]["peak_bar"] / 10
    ft, fp = part.thermal_load(), part.pressure(part.facets(flame), P) + sum(part.push(*x) for x in forces)
    lifted = 2 * (sum(fp[part.Vu.nodal_dofs[2]]) + sum(fp[part.Vu.edge_dofs[2]]))
    # the row of cylinders may grow along x: find the movement of the x = 48 plane that leaves no net force on it
    side = part.Vu.get_dofs(part.facets(sym1)).all("u^1")
    unit = np.zeros(part.Vu.N); unit[side] = 1.0
    u1 = part.displace(np.zeros(part.Vu.N), unit)
    k1 = (part.K @ u1)[side].sum()
    out = []
    for load in (ft, fp):
        u0 = part.displace(load)
        react = (part.K @ u0 - load)[side].sum()
        out.append(u0 - u1 * react / k1)
    ut, up = out
    st, sp = part.stress(ut, True), part.stress(up, False)
    sf = fatigue(part, st, st + sp, "yield")
    vol = part.Vt.dx.sum(axis=1)
    cx = part.mesh.p[:, part.mesh.t].mean(axis=1)
    near = (np.hypot(cx[0], cx[1]) < r + 2) & (cx[2] - roof_height(c, cx[0], cx[1]) < 16)
    # strain from cold to full load, free growth taken out
    strain = (mises(st) / part.mat["E"]).mean(axis=1) * 100
    Tn = T[part.Vt.nodal_dofs[0]]
    fl = np.unique(part.mesh.facets[:, part.facets(flame)])
    px = part.mesh.p[:, fl]
    we = np.unique(part.mesh.facets[:, part.facets(wet | passage)])
    ex = (px[0] < 3.5) & (px[1] < -8) & (px[1] > -34)
    release(part)
    return dict(part=part, T=Tn, sf=sf, st=st, sp=sp, vol=vol, center=cx, flame_max=Tn[fl].max(), wet_max=Tn[we].max(), flame_at=px[:, np.argmax(Tn[fl])], bridge=Tn[fl][ex].max() if ex.any() else float("nan"),
                heat=2 * (part.into[0] + part.into[1] + part.flux_in), balance=(sum(part.into) + part.flux_in) / part.into[0], load=lifted, shares=[2 * v for v in part.into],
                min_sf=worst(sf, vol, near, 1.0), strain=worst(-strain, vol, near, 1.0), near=near, elements=part.mesh.nelements,
                areas=dict(flame=2 * part.area[flame].sum(), wet=2 * part.area[wet].sum(), passage=2 * part.area[passage].sum()))


def picture(piston: dict, head: dict, path: str) -> None:
    """Temperatures on the cut faces and surfaces of both parts."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import Normalize
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(10, 4.6))
    for i, (res, name, azim, elev, zoom) in enumerate(((piston, "Piston, a quarter", 215, 22, 1.25), (head, "Cylinder head, half a cylinder, from below", 200, -28, 1.25))):
        m, T = res["part"].mesh, res["T"]
        ax = fig.add_axes([0.01 + 0.5 * i, 0.16, 0.47, 0.74], projection="3d")
        tri = m.facets[:, m.boundary_facets()]
        lo, hi = 100 if i == 0 else 90, res["crown_max" if i == 0 else "flame_max"]
        norm = Normalize(lo, hi)
        ax.add_collection3d(Poly3DCollection(m.p[:, tri].transpose(2, 1, 0), facecolors=plt.get_cmap("inferno")(norm(T[tri].mean(axis=0))), edgecolor="none", antialiased=False))
        a, b = m.p.min(axis=1), m.p.max(axis=1)
        ax.set_xlim(a[0], b[0]); ax.set_ylim(a[1], b[1]); ax.set_zlim(a[2], b[2])
        ax.set_box_aspect(b - a, zoom=zoom); ax.view_init(elev, azim); ax.set_axis_off()
        fig.text(0.245 + 0.5 * i, 0.93, name, ha="center", fontsize=11)
        cb = fig.colorbar(ScalarMappable(norm, "inferno"), cax=fig.add_axes([0.1 + 0.5 * i, 0.12, 0.29, 0.025]), orientation="horizontal")
        cb.set_label("metal temperature, °C", fontsize=9); cb.ax.tick_params(labelsize=8)
    fig.savefig(path, dpi=170)
    plt.close(fig)


def yield_needed(res: dict, mat: dict, target: float, at_c: float = 175.0) -> float:
    """Yield strength at one temperature that gives the target safety, with the shape of the strength curve kept."""
    part, T = res["part"], res["part"].T_quad().mean(axis=1)
    keep, lo, hi = part.mat, 0.4, 4.0
    for _ in range(30):
        k = (lo + hi) / 2
        part.mat = {**mat, "yield": [k * v for v in mat["yield"]]}
        sf = fatigue(part, res["st"], res["st"] + res["sp"], "yield")
        lo, hi = (k, hi) if worst(sf, res["vol"], res["near"], 1.0)[0] < target else (lo, k)
    part.mat = keep
    return hi * float(np.interp(at_c, mat["strength_c"], mat["yield"]))


def alloys(c: dict, f: dict, gas: dict, chosen: dict, scale: float) -> list:
    """The same head in each alloy, one at a time."""
    rows = []
    for key in ("head_printed", "head_cast", "head_ht1", "head_a205"):
        g = copy.deepcopy(f)
        g["head"]["material"] = key
        m = g[key]
        x = chosen if key == f["head"]["material"] else run_head(c, g, gas, scale)
        rows.append([m["name"], f"{m['conductivity']:.0f}", f"{x['flame_max']:.0f} of {m['limit_c']:.0f}", f"{x['min_sf'][0]:.2f}", f"{-x['strain'][0]:.2f}",
                     f"{np.interp(175, m['strength_c'], m['yield']):.0f}", f"{yield_needed(x, m, f['load']['head_safety_min']):.0f}"])
    return rows


def run(c: dict, f: dict, scale: float = 1.0, compare: float | None = None, png: str | None = None) -> Report:
    r = Report("Open V8 piston and head: temperature and stress")
    gas = gas_side(c)
    ps, hd = run_piston(c, f, gas, scale), run_head(c, f, gas, scale)
    if png:
        picture(ps, hd, png)
    mat, al, lim = f[f["piston"]["material"]], f[f["head"]["material"]], f["load"]["safety_min"]
    r.limit("Piston: hottest metal, crown edge", ps["crown_max"], mat["crown_limit_c"], "°C")
    r.limit("Piston: mean surface the gas sees, as the knock model assumes", ps["surface"], c["gas"]["piston_temp_k"] - 273, "°C")
    r.limit("Piston: top ring groove", ps["groove"], f["piston"]["groove_limit_c"], "°C")
    r.limit("Piston: fatigue safety, crown and oil gallery", ps["min_sf"]["crown"][0], lim, "", "min", ".2f")
    r.limit("Piston: fatigue safety, pin bosses and skirt", ps["min_sf"]["boss"][0], lim, "", "min", ".2f")
    r.limit("Piston: mass without pin and rings", ps["mass"] * 1e3, f["piston"]["mass_max_g"], "g")
    r.limit("Head: hottest metal on the flame face", hd["flame_max"], al["limit_c"], "°C")
    r.limit("Head: fatigue safety around the chamber, if the alloy proves its listed strength", hd["min_sf"][0], f["load"]["head_safety_min"], "", "min", ".2f")
    r.limit("Head: local strain, cold to full load", -hd["strain"][0], al["strain_limit_percent"], "%", "max", ".2f")
    small = lambda x, lim: float(x["vol"][(x["sf"] < lim) & x.get("near", True)].sum())
    r.table(["also computed", "piston", "head"], [
        ["heat from the gas, kW per cylinder", f"{ps['heat'] / 1e3:.1f}", f"{hd['heat'] / 1e3:.1f}"],
        ["hottest metal at the oil or water side, °C", f"{ps['gallery_max']:.0f} (oil gallery)", f"{hd['wet_max']:.0f}"],
        ["metal below the required safety, at sharp corners, mm³", f"{4 * small(ps, lim):.1f}", f"{2 * small(hd, f['load']['head_safety_min']):.1f}"],
        ["elements in the model", f"{ps['elements']:,}", f"{hd['elements']:,}"]])
    if compare:
        r.table(["head alloy", "conducts heat, W/mK", "hottest metal, °C, of its limit", "fatigue safety", "strain, %", "yield at 175 °C, MPa", f"yield needed for {f['load']['head_safety_min']}"], alloys(c, f, gas, hd, scale))
        p2, h2 = run_piston(c, f, gas, compare), run_head(c, f, gas, compare)
        r.table(["does the mesh matter?", f"elements {compare} times larger", "as reported"], [
            ["piston crown, °C", f"{p2['crown_max']:.0f}", f"{ps['crown_max']:.0f}"], ["piston fatigue safety", f"{p2['min_sf']['all'][0]:.2f}", f"{ps['min_sf']['all'][0]:.2f}"],
            ["head flame face, °C", f"{h2['flame_max']:.0f}", f"{hd['flame_max']:.0f}"], ["head fatigue safety", f"{h2['min_sf'][0]:.2f}", f"{hd['min_sf'][0]:.2f}"],
            ["head strain, %", f"{-h2['strain'][0]:.2f}", f"{-hd['strain'][0]:.2f}"]])
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="refresh the document and the picture")
    ap.add_argument("--scale", type=float, default=1.0, help="element size, times the one in fea.toml")
    a = ap.parse_args()
    png = os.path.join(HERE, "out", "piston_and_head_temperature.png") if a.write else None
    return run(cylinder.load(), load(), a.scale, 1.4 * a.scale if a.write else None, png).finish("hardware/engine_v8/fea.py", "docs/piston-and-head.md", "write" if a.write else None)


if __name__ == "__main__":
    sys.exit(main())
