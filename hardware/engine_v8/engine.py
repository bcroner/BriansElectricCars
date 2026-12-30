#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Open V8: cycle, knock, turbocharger, strength and balance checks, and CAD.

    python3 engine.py [--write | --check] [--cad]

The cycle model is single-zone: Wiebe heat release, Woschni wall heat, and the
Douaud and Eyzat correlation for knock in the unburned gas. At each speed it
finds the spark timing (as the 50 % burn point) and boost that give the target
torque without knock. Such models are good to perhaps 5 to 10 % on output and
less than that on knock; they set a starting point for a real engine test.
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

R_AIR, P_ATM = 287.0, 101.3e3


def load() -> dict:
    with open(os.path.join(HERE, "engine.toml"), "rb") as f:
        return tomllib.load(f)


class Engine:
    def __init__(self, c: dict):
        self.c, g = c, c["geometry"]
        self.B, self.S, self.L = g["bore"] / 1e3, g["stroke"] / 1e3, g["rod"] / 1e3
        self.Ap = math.pi / 4 * self.B ** 2
        self.Vd = self.Ap * self.S
        self.Vc = self.Vd / (g["compression_ratio"] - 1)
        self.th = np.arange(-140.0, 130.01, 0.5)              # valves closed, degrees from top dead center
        a, t = self.S / 2, np.radians(self.th)
        x = a + self.L - a * np.cos(t) - np.sqrt(self.L ** 2 - (a * np.sin(t)) ** 2)
        self.V = self.Vc + self.Ap * x
        self.Aw = 2.1 * self.Ap + math.pi * self.B * x

    def cycle(self, rpm: float, p_man: float, ca50: float) -> dict:
        k = self.c["combustion"]
        T0 = k["intake_temp_k"] + 18.0 - k["injection_cooling_k"]    # wall and residual heating, less fuel cooling
        fill = 0.96 - 0.05 * ((rpm - 4200) / 3000) ** 2
        m_air = fill * p_man * self.Vd / (R_AIR * k["intake_temp_k"])
        lam = 1.0 if rpm < 5500 else 1.0 - 0.10 * (rpm - 5500) / 1500
        m_fuel = m_air / (k["stoich"] * lam)
        m = (m_air + m_fuel) * 1.04
        Q = m_air / k["stoich"] * k["fuel_lhv_mj_kg"] * 1e6 * k["combustion_efficiency"] * min(1.0, 1 / lam * lam)
        dur = k["burn_deg_at_2000"] * (rpm / 2000) ** 0.18
        a, w = k["wiebe_a"], k["wiebe_m"]
        start = ca50 - dur * (math.log(2) / a) ** (1 / (w + 1))
        z = np.clip((self.th - start) / dur, 0, None)
        xb = 1 - np.exp(-a * z ** (w + 1))
        V, th = self.V, self.th
        p, T = np.empty_like(V), np.empty_like(V)
        p[0] = m * R_AIR * T0 / V[0]; T[0] = T0
        sp = 2 * self.S * rpm / 60
        dt = 0.5 / (6 * rpm)
        heat = 0.0
        pm = p[0]
        for i in range(1, len(V)):
            gam = 1.37 - 7.0e-5 * T[i - 1] + 1.0e-8 * T[i - 1] ** 2
            pm *= (V[i - 1] / V[i]) ** 1.32                       # motored pressure for Woschni
            C2 = 3.24e-3 if xb[i] > 1e-4 else 0.0
            vel = 2.28 * sp + C2 * self.Vd * T[0] / (p[0] * V[0]) * max(p[i - 1] - pm, 0)
            h = k["wall_heat_factor"] * 3.26 * self.B ** -0.2 * (p[i - 1] / 1e3) ** 0.8 * T[i - 1] ** -0.55 * vel ** 0.8
            dq = h * self.Aw[i] * (T[i - 1] - k["wall_temp_k"]) * dt
            heat += dq
            dV = V[i] - V[i - 1]
            p[i] = p[i - 1] + ((gam - 1) * (Q * (xb[i] - xb[i - 1]) - dq) - gam * p[i - 1] * dV) / V[i - 1]
            T[i] = p[i] * V[i] / (m * R_AIR)
        work = float(np.sum((p[1:] + p[:-1]) / 2 * np.diff(V)))
        # compression below -140 and expansion past 130 degrees, to bottom dead center
        Vb = self.Vc + self.Vd
        work += p[0] * V[0] / 0.32 * ((V[0] / Vb) ** 0.32 - 1) + p[-1] * V[-1] / 0.28 * (1 - (V[-1] / Vb) ** 0.28) * 0.6
        # knock: unburned gas compressed by the rising pressure, until 85 % burned
        Tu = T0 * (p / p[0]) ** (0.33 / 1.33)
        tau = 17.68e-3 * (k["octane"] / 100) ** 3.402 * (p / P_ATM) ** -1.7 * np.exp(3800 / Tu)
        ki = float(np.sum(dt / tau[xb < 0.85]))
        T_evo = T[-1]
        return dict(work=work, pmax=float(p.max()), knock=ki, heat=heat, m_air=m_air, m_fuel=m_fuel, T_evo=T_evo, p_evo=float(p[-1]), Q=Q)

    def point(self, rpm: float, torque: float) -> dict | None:
        """Boost and combustion phasing that give the torque without knock."""
        tb = self.c["turbo"]
        want = torque * 4 * math.pi / 8                          # brake work per cylinder and cycle, J
        sp = 2 * self.S * rpm / 60
        p_exh = 1.8e5
        lo, hi = 0.6e5, 3.4e5
        for _ in range(16):
            p_man = (lo + hi) / 2
            ca = 8.0
            while True:
                r = self.cycle(rpm, p_man, ca)
                if (r["knock"] < 1.0 and r["pmax"] < self.c["combustion"]["peak_pressure_max_bar"] * 1e5) or ca >= 40:
                    break
                ca += 1.0
            # turbine: enough expansion to drive the compressor
            pr = (p_man + 0.12e5) / (P_ATM - 0.04e5)
            Tc = 298 * (max(pr, 1) ** 0.2857 - 1) / tb["compressor_efficiency"]
            wc = 1005 * Tc * r["m_air"]
            p4 = P_ATM + tb["backpressure_kpa"] * 1e3 * (rpm * r["m_air"] / (6500 * 1.75e-3)) ** 2
            T3 = r["T_evo"] * (0.45 + 0.55 * (p_exh / r["p_evo"]) ** 0.22) - self.c["combustion"]["port_heat_loss_k"]
            frac = wc / (1150 * T3 * tb["turbine_efficiency"] * (r["m_air"] + r["m_fuel"]) * 0.92)   # 8 % through the wastegate
            p_exh = p4 / (1 - min(frac, 0.6)) ** (1 / 0.245) if frac < 0.6 else 9e5
            fmep = (0.35 + 0.0045 * r["pmax"] / 1e5 + 0.075 * sp) * 1e5
            pmep = p_exh - p_man + 0.25e5 * (sp / 15) ** 2
            brake = r["work"] - (pmep + fmep) * self.Vd
            if brake < want:
                lo = p_man
            else:
                hi = p_man
        if abs(brake - want) > 0.02 * want or r["knock"] >= 1.0 or r["pmax"] > self.c["combustion"]["peak_pressure_max_bar"] * 1e5:
            return None
        cyc = 8 * rpm / 120
        kw = torque * rpm * math.pi / 30 / 1000
        fuel = r["m_fuel"] * cyc
        cac = 1005 * r["m_air"] * cyc * max(298 + Tc - self.c["combustion"]["intake_temp_k"], 0) / 1000
        coolant = r["heat"] * cyc / 1000 * 0.95 + fmep * self.Vd * cyc / 1000 + 1.15 * self.c["combustion"]["port_heat_loss_k"] * (r["m_air"] + r["m_fuel"]) * cyc  # friction and ports
        return dict(rpm=rpm, torque=torque, kw=kw, boost=p_man / 1e5, ca50=ca, pmax=r["pmax"] / 1e5, knock=r["knock"],
                    fuel_lh=fuel * 3600 / 0.745, bsfc=fuel * 3.6e6 / kw, air=r["m_air"] * cyc, pr=pr, t3=T3 - 273, p3=p_exh / 1e5,
                    coolant=coolant, cac=cac)


def balance(c: dict) -> dict:
    """Free forces and moments of the reciprocating parts of a 90 degree cross-plane V8, per unit m r w^2."""
    g = c["geometry"]
    lam = g["stroke"] / 2 / g["rod"]
    throws = [0, 90, 270, 180]
    half = math.radians(g["bank_angle_deg"] / 2)
    out = {}
    for order in (1, 2):
        F, M = [], []
        for th in np.radians(np.arange(0, 360, 5)):
            f, m = np.zeros(2), np.zeros(2)
            for k, a in enumerate(throws):
                for b in (1, -1):
                    ax = np.array([math.sin(b * half), math.cos(b * half)])
                    phi = th + math.radians(a) - b * half
                    val = math.cos(phi) if order == 1 else lam * math.cos(2 * phi)
                    f += val * ax
                    m += val * ax * ((k - 1.5) * g["bore_spacing"] + b * g["bank_offset"] / 2)
            F.append(np.linalg.norm(f)); M.append(np.linalg.norm(m))
        out[order] = (max(F), min(M), max(M))
    return out


def crank_z(x: float) -> float:
    return 470.0 + (230.0 - x) * math.tan(math.radians(3.0))


def cad(c: dict):
    """Concept solids in engine axes (x along the crank, z up), then tilted into the vehicle."""
    import cadquery as cq
    g = c["geometry"]
    xr, bs, off = g["rear_main_x"], g["bore_spacing"], g["bank_offset"]
    deck = g["stroke"] / 2 + g["rod"] + g["compression_height"]
    xf = xr - 4 * bs
    pins = [xf + bs * (k + 0.5) for k in range(4)]
    P = {}

    def cyl(d, x0, x1, y=0.0, z=0.0):
        return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(d / 2).extrude(x1 - x0)

    def bank(shape, side):                                       # local z up the bore -> 45 degrees outboard
        return shape.rotate((0, 0, 0), (1, 0, 0), -45 * side)

    # crankshaft with counterweights
    r = g["stroke"] / 2
    crank = cyl(g["main_diameter"], xf - 60, xr + 40)
    for k, a in enumerate([0, 90, 270, 180]):
        th = math.radians(a)
        y, z = r * math.sin(th), r * math.cos(th)
        gap = bs - g["main_width"] - 3
        x0 = xf + bs * k + (bs - gap) / 2
        x1 = x0 + gap
        crank = crank.cut(cyl(g["main_diameter"] + 1, x0 + g["web_thickness"], x1 - g["web_thickness"]))
        crank = crank.union(cyl(g["pin_diameter"], x0, x1, y, z))
        for xw in (x0, x1 - g["web_thickness"]):
            web = (cyl(g["web_width"] - 10, xw, xw + g["web_thickness"], y * 0.45, z * 0.45)
                   .union(cyl(150, xw, xw + g["web_thickness"]).intersect(
                       cq.Workplane("XY").box(400, 400, 74, centered=(True, True, False)).translate((xw, 0, -75)).rotate((0, 0, 0), (1, 0, 0), -a))))
            crank = crank.union(web)
    P["crankshaft"] = crank

    pistons = rods = None
    for k, a in enumerate([0, 90, 270, 180]):
        for side in (1, -1):
            x = pins[k] + side * off / 2
            phi = math.radians(a - 45 * side)
            h = r * math.cos(phi) + math.sqrt(g["rod"] ** 2 - (r * math.sin(phi)) ** 2)
            pist = bank(cq.Workplane("XY").workplane(offset=h - 22).center(x, 0).circle(g["bore"] / 2 - 0.05).extrude(22 + g["compression_height"]), side)
            pistons = pist if pistons is None else pistons.add(pist)
            v = cq.Vector(0, r * math.sin(phi), r * math.cos(phi)); top = cq.Vector(0, 0, h)
            d = (top - v)
            shank = cq.Workplane(cq.Plane(origin=(x, v.y, v.z), xDir=(1, 0, 0), normal=(d.x, d.y, d.z))).rect(16, 24).extrude(d.Length)
            big = cyl(78, x - 10, x + 10, v.y, v.z).cut(cyl(g["pin_diameter"], x - 11, x + 11, v.y, v.z))
            rod = bank(shank.union(big).cut(cyl(g["pin_diameter"], x - 11, x + 11, v.y, v.z)), side)
            rods = rod if rods is None else rods.add(rod)
    P["pistons"] = cq.Workplane(obj=cq.Compound.makeCompound(pistons.vals()))
    P["rods"] = cq.Workplane(obj=cq.Compound.makeCompound(rods.vals()))

    # block: crankcase and two banks, bored
    sweep = r + 39 + 4                                           # big end path plus clearance
    case = cq.Workplane("XY").box(218 - xf + 28, 2 * (sweep + 26), sweep + 2 + 60, centered=(False, True, False)).translate((xf - 28, 0, -(sweep + 2)))
    block = case
    for side in (1, -1):
        block = block.union(bank(cq.Workplane("XY").box(4 * bs + 8, 2 * 64, deck, centered=(False, True, False)).translate((xf - 4 + side * off / 2, 0, 0)), side))
    inner = cyl(2 * sweep, xf + 4, xr - 4)
    block = block.cut(inner)
    for side in (1, -1):
        for x in pins:
            block = block.cut(bank(cq.Workplane("XY").workplane(offset=40).center(x + side * off / 2, 0).circle(g["bore"] / 2).extrude(deck), side))
    P["block"] = block
    heads = covers = None
    for side in (1, -1):
        x0 = xf - 4 + side * off / 2
        hd = bank(cq.Workplane("XY").box(4 * bs + 8, 2 * g["head_half_width"], g["head_height"], centered=(False, True, False)).translate((x0, 0, deck)), side)
        cv = bank(cq.Workplane("XY").box(4 * bs + 8, 2 * g["cover_half_width"], g["cover_height"], centered=(False, True, False)).edges(">Z and |X").chamfer(22).translate((x0, 0, deck + g["head_height"])), side)
        heads = hd if heads is None else heads.union(hd)
        covers = cv if covers is None else covers.union(cv)
    P["heads"], P["covers"] = heads, covers
    P["front_cover"] = cq.Workplane("XY").box(48, 300, 330, centered=(False, True, False)).translate((xf - 28 - 48, 0, -120))
    P["sump"] = (cq.Workplane("XY").box(135, 330, 150, centered=False).translate((72, -140, -sweep - 150)))
    # turbochargers side by side in the V, catalysts behind them, downpipes over the bell-housing
    hot = None
    for side in (1, -1):
        y, z = side * 74, 296
        for d, x0, x1 in ((140, -55, 0), (90, 0, 25), (128, 25, 75), (112, 90, 218)):
            s = cyl(d, x0, x1, y, z)
            hot = s if hot is None else hot.union(s)
        hot = hot.union(cyl(84, 75, 90, y, z))
        pipe = cyl(89, 218, 285, y, z)
        y0, y1 = sorted((y, side * 280))
        pipe = pipe.union(cq.Workplane("XZ").workplane(offset=-y1).center(285, z).circle(44.5).extrude(y1 - y0))
        pipe = pipe.union(cq.Workplane("XY").workplane(offset=5).center(285, side * 280).circle(44.5).extrude(z - 5))
        pipe = pipe.union(cq.Workplane("XY").sphere(44.5).translate((285, side * 280, z))).union(cq.Workplane("XY").sphere(44.5).translate((285, y, z)))
        pipe = pipe.union(cq.Workplane("XY").sphere(44.5).translate((285, side * 280, 5))).union(cyl(89, 285, 464, side * 280, 5))
        hot = hot.union(pipe)
    P["turbochargers_and_exhaust"] = hot
    # engine axes to vehicle: 3 degrees nose-up about the joint datum
    for n, s in P.items():
        P[n] = s.translate((-230, 0, 0)).rotate((0, 0, 0), (0, 1, 0), 3.0).translate((230, 0, 470))
    return P, deck


def slices(zones: list) -> list:
    """Cut the zones where the crankcase passes the front drive, so tilted parts get close-fitting boxes."""
    for axis, cuts in ((0, (-120.0, -60.0, 60.0, 120.0)), (2, (455.0,))):
        for cut in cuts:
            new = []
            for z in zones:
                if z["min"][axis] < cut < z["max"][axis]:
                    lo, hi = list(z["max"]), list(z["min"])
                    lo[axis] = hi[axis] = cut
                    new += [dict(min=z["min"], max=lo), dict(min=hi, max=z["max"])]
                else:
                    new.append(z)
            zones = new
    return zones


def fit(P: dict) -> tuple[Report, list]:
    """Solid-by-solid check against the PTIS space, and boxes for ptis_check."""
    sys.path.insert(0, os.path.join(HERE, "..", "powertrain"))
    import powertrain_reference as ref
    import cadquery as cq
    with open(os.path.join(HERE, "..", "powertrain", "interface.toml"), "rb") as f:
        ptis = tomllib.load(f)
    space, keep = ref.boxes(ptis["engine_envelope"]), ref.boxes(ptis["engine_keepout"])
    r, parts = Report("Fit in the powertrain interface"), []
    for name, s in P.items():
        if name in ("pistons", "rods", "crankshaft"):
            continue
        out = sum(x.Volume() for x in s.cut(space).vals()) / 1e3
        hit = sum(x.Volume() for x in s.intersect(keep).vals()) / 1e3
        r.limit(f"{name.replace('_', ' ')}: volume outside the engine space", out, 0.5, "cm³", "max", ".1f")
        r.limit(f"{name.replace('_', ' ')}: volume inside the front-drive space", hit, 0.5, "cm³", "max", ".1f")
        for e in slices(ptis["engine_envelope"]):                # bounding box of the part in each slice
            zone = cq.Workplane("XY").box(*[e["max"][i] - e["min"][i] for i in range(3)], centered=False).translate(tuple(e["min"]))
            piece = s.intersect(zone)
            if piece.vals() and sum(x.Volume() for x in piece.vals()) > 1e3:
                for k, sol in enumerate(piece.solids().vals()):
                    b = sol.BoundingBox()
                    parts.append((f"{name} {len(parts) + 1}", [b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]))
    return r, parts


def run(c: dict, crank_kg: float) -> Report:
    r = Report("Open V8, first-order checks")
    e, t, g, st = Engine(c), c["target"], c["geometry"], c["structure"]
    peak_nm = t["power_kw"] * 1e3 / (t["power_rpm"] * math.pi / 30)
    asks = [(1500, 550.0), (2000, 680.0), (3000, t["torque_at_3000_nm"]), (t["torque_from_rpm"], t["torque_nm"]), (4000, t["torque_nm"]), (t["torque_to_rpm"], t["torque_nm"]),
            (6000, min(t["torque_nm"], t["power_kw"] * 1e3 / (6000 * math.pi / 30))), (t["power_rpm"], peak_nm)]
    pts = [(n, q, e.point(n, q)) for n, q in asks]
    r.points = pts
    ok = [p for _, _, p in pts if p]
    r.limit("Displacement", e.Vd * 8e6, 4000, "cm³")
    r.limit("Speeds at which the target torque is reached without modelled knock", len(ok), len(pts), f"of {len(pts)}", "min")
    r.limit("Highest cylinder pressure", max(p["pmax"] for p in ok), c["combustion"]["peak_pressure_max_bar"], "bar")
    r.limit("Turbine inlet temperature", max(p["t3"] for p in ok), c["turbo"]["turbine_inlet_max_c"], "°C")
    r.limit("Compressor pressure ratio", max(p["pr"] for p in ok), c["turbo"]["pressure_ratio_max"], "", "max", ".2f")
    r.limit("Heat to coolant and oil (PTIS)", max(p["coolant"] for p in ok), 250, "kW")
    r.limit("Heat to the charge-air coolers (PTIS)", max(p["cac"] for p in ok), 110, "kW")
    r.limit("Fuel flow (PTIS)", max(p["fuel_lh"] for p in ok), 220, "L/h")

    sp = 2 * e.S * t["speed_max_rpm"] / 60
    r.limit("Mean piston speed at maximum speed", sp, 21.5, "m/s", "max", ".1f")
    Av = 2 * math.pi / 4 * (c["valves"]["intake_diameter"] / 1e3) ** 2
    r.limit("Intake Mach index at peak power", e.Ap / Av * (2 * e.S * t["power_rpm"] / 60) / (0.38 * math.sqrt(1.4 * 287 * 318)), 0.55, "", "max", ".2f")
    pmax = c["combustion"]["peak_pressure_max_bar"] * 1e5        # design to the limit, not to the best point
    gas = pmax * e.Ap / 1000
    r.limit("Rod bearing pressure", gas * 1000 / (g["pin_diameter"] * g["pin_bearing_width"]), st["bearing_limit_mpa"], "MPa")
    r.limit("Rod compression, safety factor on yield", st["rod_yield_mpa"] * st["rod_section_mm2"] / (gas * 1000), 1.8, "", "min", ".2f")
    w = t["speed_max_rpm"] * math.pi / 30
    recip = st["piston_assembly_kg"] + st["rod_kg"] * st["rod_small_end_share"]
    pull = recip * e.S / 2 * w * w * (1 + e.S / 2 / e.L)
    r.limit("Rod tension at maximum speed, safety factor on fatigue", 0.4 * st["rod_yield_mpa"] * 1.35 * st["rod_section_mm2"] / pull, 1.8, "", "min", ".2f")
    arm = g["main_width"] / 2 + g["web_thickness"] / 2 + 1.5
    nominal = gas * 1000 / 2 * arm / (g["web_width"] * g["web_thickness"] ** 2 / 6)
    r.limit("Crank fillet, safety factor on fatigue", st["crank_fillet_fatigue_mpa"] / (nominal * st["fillet_factor"] * 0.55), 1.3, "", "min", ".2f")
    r.limit("Head bolt clamp over gas force", st["head_bolts_per_cylinder"] * st["head_bolt_clamp_kn"] / gas, st["clamp_ratio_min"], "", "min", ".2f")
    b = balance(c)
    r.limit("Free primary force, share of one cylinder's", b[1][0], 0.01, "", "max", ".3f")
    r.limit("Free secondary force, share of one cylinder's", b[2][0], 0.01, "", "max", ".3f")
    r.limit("Primary couple: variation over a turn (constant means counterweights cancel it)", (b[1][2] - b[1][1]) / b[1][2] * 100, 1.0, "%", "max", ".2f")
    mass = sum(c["masses_kg"].values()) + crank_kg
    r.limit("Engine module mass (PTIS)", mass, 275, "kg")
    r.table(["rpm", "torque, Nm", "power, kW", "manifold, bar abs.", "50 % burned, ° after TDC", "peak pressure, bar", "fuel, L/h", "g/kWh", "turbine inlet, °C", "coolant heat, kW"],
            [[f"{n:,.0f}", f"{q:.0f}", *([f"{p['kw']:.0f}", f"{p['boost']:.2f}", f"{p['ca50']:.0f}", f"{p['pmax']:.0f}", f"{p['fuel_lh']:.0f}", f"{p['bsfc']:.0f}", f"{p['t3']:.0f}", f"{p['coolant']:.0f}"] if p else ["not reached"] + [""] * 7)] for n, q, p in pts])
    r.mass, r.best = mass, ok
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true")
    ap.add_argument("--cad", action="store_true", help="rebuild the CAD, check its fit and write open_v8.toml for ptis_check")
    a = ap.parse_args()
    c = load()
    code, crank_kg = 0, 0.0
    weight = os.path.join(HERE, "out", "crank_mass.txt")
    if a.cad:
        import cadquery as cq
        P, deck = cad(c)
        out = os.path.join(HERE, "out"); os.makedirs(out, exist_ok=True)
        crank_kg = sum(s.Volume() for s in P["crankshaft"].vals()) * 7.85e-6
        with open(weight, "w") as f:
            f.write(f"{crank_kg:.1f}\n")
        colors = dict(crankshaft=(.45, .47, .5, 1), pistons=(.85, .85, .87, 1), rods=(.35, .36, .4, 1), block=(.62, .66, .7, .35), heads=(.55, .62, .7, .45),
                      covers=(.75, .15, .12, 1), front_cover=(.6, .64, .68, .5), sump=(.3, .32, .35, .6), turbochargers_and_exhaust=(.85, .5, .15, 1))
        asm = cq.Assembly(name="open_v8")
        for n, s in P.items():
            asm.add(s, name=n, color=cq.Color(*colors[n]))
        asm.export(os.path.join(out, "open_v8.step"))
        fr, parts = fit(P)
        print(fr.markdown())
        code = 0 if fr.ok else 1
    else:
        parts = None
    crank_kg = float(open(weight).read())
    r = run(c, crank_kg)
    code = r.finish("hardware/engine_v8/engine.py", "docs/engine.md", "write" if a.write else "check" if a.check else None) or code
    if parts:
        w = max(r.best, key=lambda p: p["kw"])
        t = c["target"]
        L = ["# SPDX-License-Identifier: AGPL-3.0-or-later", "# The open V8 as a PTIS engine module. Written by hardware/engine_v8/engine.py --cad.",
             f'name = "{c["name"]}"', 'ptis_version = "0.1"', f'power_kw = {t["power_kw"]}', f'torque_nm = {t["torque_nm"]}', f'speed_max_rpm = {t["speed_max_rpm"]}',
             f"mass_kg = {r.mass:.1f}", "cog_x = -5.0", f'coolant_heat_kw = {max(p["coolant"] for p in r.best):.0f}', f'charge_air_heat_kw = {max(p["cac"] for p in r.best):.0f}',
             f'fuel_flow_l_h = {w["fuel_lh"]:.0f}', "exhaust_gas_temp_c = 870", 'backpressure_allowed_kpa = 35', "supply_48v_a = 45", "supply_12v_a = 35", "accessories = []",
             "torque_request_control = true", "enable_wire = true", "", "[gearbox_module]", "mass_kg = 192", "cog_x = 600.0", ""]
        for n, lo, hi in parts:
            L += ["[[part]]", f'name = "{n.replace("_", " ")}"', "min = [" + ", ".join(f"{math.ceil(v * 10) / 10}" for v in lo) + "]", "max = [" + ", ".join(f"{math.floor(v * 10) / 10}" for v in hi) + "]"]
        with open(os.path.join(HERE, "open_v8.toml"), "w") as f:
            f.write("\n".join(L) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
