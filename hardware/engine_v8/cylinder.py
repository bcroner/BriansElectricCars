#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""One cylinder of the open V8, valve by valve, and the single-cylinder test engine.

    python3 cylinder.py [--write | --check] [--cad]

engine.py assumes how well the cylinder fills. This model computes it: flow
through each valve over the whole 720 degree cycle, hot gas left behind, fuel
cooling, wall heat, combustion and knock, repeated until the cycle settles.
Manifold pressures are constant, so there are no pressure waves, and one gas
temperature stands for the whole cylinder except in the knock calculation.
"""
from __future__ import annotations

import argparse
import copy
import math
import os
import sys
import tomllib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import engine  # noqa: E402
from report import Report  # noqa: E402

R, P0 = 287.0, 101.3e3
CV_A, CV_B = 690.0, 0.13          # gas: cv = a + b T, J/kgK


def load() -> dict:
    with open(os.path.join(HERE, "cylinder.toml"), "rb") as f:
        c = tomllib.load(f)
    c["engine"] = engine.load()
    return c


# Cam lift: 1 + c2 x^2 + c8 x^8 + c14 x^14 + c20 x^20 on x = -1..1, with lift,
# velocity, acceleration and jerk all zero at both ends.
_P = np.array([2, 8, 14, 20], float)
CAM = np.linalg.solve(np.array([np.ones(4), _P, _P * (_P - 1), _P * (_P - 1) * (_P - 2)]), np.array([-1.0, 0, 0, 0]))


def lift(x: float) -> float:
    if not -1 < x < 1:
        return 0.0
    y = x * x
    y3 = y * y * y
    return max(0.0, 1 + CAM[0] * y + y * y3 * (CAM[1] + y3 * (CAM[2] + y3 * CAM[3])))


def lift_accel(x: np.ndarray) -> np.ndarray:
    return sum(c * p * (p - 1) * x ** (p - 2) for c, p in zip(CAM, _P))


def nozzle(p1: float, T1: float, p2: float, area: float) -> float:
    """Mass flow (kg/s) from p1, T1 to p2 through an effective area."""
    if p2 >= p1:
        return 0.0
    pr = max(p2 / p1, 0.5283)
    return area * p1 / math.sqrt(R * T1) * math.sqrt(7.0 * (pr ** 1.42857 - pr ** 1.71429))


class Cylinder:
    def __init__(self, c: dict):
        self.c, self.e = c, engine.Engine(c["engine"])
        e, v = self.e, c["engine"]["valves"]
        self.k = c["engine"]["combustion"]
        self.th = np.concatenate([np.arange(-100, 100, 0.5), np.arange(100, 620, 1.0)])      # to 620 = -100 of the next cycle
        a, t = e.S / 2, np.radians(self.th)
        self.x = a + e.L - a * np.cos(t) - np.sqrt(e.L ** 2 - (a * np.sin(t)) ** 2)
        self.V = e.Vc + e.Ap * self.x
        self.Di, self.De = v["intake_diameter"] / 1e3, v["exhaust_diameter"] / 1e3

    def areas(self, shift_in: float, shift_ex: float) -> tuple[np.ndarray, np.ndarray]:
        """Effective flow area of both intake and both exhaust valves over the cycle."""
        k = self.c["cam"]
        out = []
        for n, D, s in (("intake", self.Di, shift_in), ("exhaust", self.De, shift_ex)):
            o, z = k[f"{n}_open"] + s, k[f"{n}_close"] + s
            L = np.array([lift((2 * t - o - z) / (z - o)) for t in self.th]) * k[f"{n}_lift"] / 1e3
            curtain = math.pi * D * L * math.cos(math.radians(45)) * (1 + 0.5 * L / D)
            out.append(2 * k["flow_coefficient"] * np.minimum(curtain, k["port_area_ratio"] * math.pi / 4 * D * D))
        return tuple(out)

    def run(self, rpm: float, p_in: float, p_ex: float, ca50: float, shift_in=0.0, shift_ex=0.0, octane=None, T_in=None, cycles=4, trace=False) -> dict:
        k, g, e = self.k, self.c["gas"], self.e
        T_in = T_in or k["intake_temp_k"]
        octane = (octane or k["octane"]) + g["octane_index_gain"]
        Ai, Ae = self.areas(shift_in, shift_ex)
        th, V, x = self.th, self.V, self.x
        dts = np.diff(th) / (6 * rpm)
        sp = 2 * e.S * rpm / 60
        lam = 1.0 if rpm < 5500 else 1.0 - 0.10 * (rpm - 5500) / 1500
        open_i = self.c["cam"]["intake_open"] + shift_in
        close_i = self.c["cam"]["intake_close"] + shift_in
        inject = (open_i + 40, open_i + 150)
        i_ivc = int(np.searchsorted(th, close_i))              # inlet closes before this trace's end
        m, T, xr = p_in * 0.9 * V[0] / (R * 420), 420.0, 0.05   # start guess at -100 degrees, valves closed
        fresh = m * (1 - xr)
        back, T_back, x_back = 0.0, 350.0, 0.0                 # gas waiting in the intake port, pushed back by the cylinder
        p_ivc, T_ivc, V_ivc = p_in, 350.0, V[0]
        a_w, w_w = k["wiebe_a"], k["wiebe_m"]
        head, crown = 1.15 * e.Ap, 1.10 * e.Ap
        for cyc in range(cycles):
            dur = k["burn_deg_at_2000"] * (rpm / 2000) ** 0.18 * (1 + g["residual_slows_burn"] * max(xr - 0.03, 0))
            start = ca50 - dur * (math.log(2) / a_w) ** (1 / (w_w + 1))
            Q = fresh / k["stoich"] * k["fuel_lhv_mj_kg"] * 1e6 * k["combustion_efficiency"]
            fuel = fresh / (k["stoich"] * lam)
            evap = g["fuel_evaporation_kj_kg"] * 1e3 * g["evaporation_from_air"]
            xb0 = 0.0
            U = m * (CV_A * T + CV_B / 2 * T * T)
            h_dt = hT_dt = 0.0
            work = heat = knock = m_in = m_ex = H_ex = heat_head = 0.0
            p = m * R * T / V[0]
            pmax, th_pmax, pm = p, 0.0, p
            m_burn = m * xr                                      # exhaust gas in the cylinder
            closed_ref = (p_ivc, T_ivc, V_ivc)
            P = [p]; TT = [T]
            for i in range(len(dts)):
                dt, t = dts[i], th[i]
                V1, V2 = V[i], V[i + 1]
                # heat release
                dQ = 0.0
                z = (th[i + 1] - start) / dur
                firing = 0 < z < 1.6
                if firing:
                    xb = 1 - math.exp(-a_w * z ** (w_w + 1))
                    dQ = Q * (xb - xb0)
                    xb0 = xb
                # wall heat (Woschni)
                exchange = Ae[i] > 0 or Ai[i] > 0
                pm = p if exchange else pm * (V1 / V2) ** 1.33
                vel = (6.18 if exchange else 2.28) * sp
                if firing:
                    vel += 3.24e-3 * e.Vd * closed_ref[1] / (closed_ref[0] * closed_ref[2]) * max(p - pm, 0)
                h = (1.0 if exchange else k["wall_heat_factor"]) * 3.26 * e.B ** -0.2 * (p / 1e3) ** 0.8 * T ** -0.55 * max(vel, 0.1) ** 0.8
                qh = h * head * (T - g["head_temp_k"]) * dt
                dqw = qh + h * (crown * (T - g["piston_temp_k"]) + math.pi * e.B * x[i] * (T - g["liner_temp_k"])) * dt
                heat += dqw; heat_head += qh
                h_dt += h * dt; hT_dt += h * T * dt
                dH = 0.0
                if Ai[i] > 0:
                    if p_in > p:
                        dm = nozzle(p_in, T_in, p, Ai[i]) * dt
                        hot = min(back, dm)
                        back -= hot
                        cold = dm - hot
                        dH += hot * ((CV_A + R) * T_back + CV_B / 2 * T_back * T_back) + cold * ((CV_A + R) * T_in + CV_B / 2 * T_in * T_in)
                        m += dm; m_in += cold; m_burn += hot * x_back
                    else:
                        dm = nozzle(p, T, p_in, Ai[i]) * dt
                        s = m_burn / m
                        T_back = (back * T_back + dm * T) / (back + dm)
                        x_back = (back * x_back + dm * s) / (back + dm)
                        back += dm
                        m_burn -= dm * s
                        dH -= dm * ((CV_A + R) * T + CV_B / 2 * T * T)
                        m -= dm
                if Ae[i] > 0:
                    if p > p_ex:
                        dm = nozzle(p, T, p_ex, Ae[i]) * dt
                        hx = (CV_A + R) * T + CV_B / 2 * T * T
                        s = m_burn / m
                        m_burn -= dm * s
                        m -= dm; m_ex += dm; dH -= dm * hx; H_ex += dm * hx
                    else:
                        dm = nozzle(p_ex, 1150.0, p, Ae[i]) * dt
                        hx = (CV_A + R) * 1150 + CV_B / 2 * 1150 ** 2
                        m_burn += dm; m += dm; m_ex -= dm; dH += dm * hx; H_ex -= dm * hx
                if inject[0] <= t < inject[1]:
                    df = fuel * (th[i + 1] - t) / (inject[1] - inject[0])
                    dH += df * (CV_A * 300 - evap)
                    m += df
                dV = V2 - V1
                # energy balance, with the pressure at mid step
                U1 = U + dQ - dqw + dH
                pn = p
                for _ in range(2):
                    Un = U1 - (p + pn) / 2 * dV
                    q = Un / m
                    Tn = (-CV_A + math.sqrt(CV_A * CV_A + 2 * CV_B * q)) / CV_B
                    pn = m * R * Tn / V2
                work += (p + pn) / 2 * dV
                U, T = Un, Tn
                p = pn
                if p > pmax:
                    pmax, th_pmax = p, th[i + 1]
                if xb0 < 0.85 and t > -100 and t < 90:
                    Tu = closed_ref[1] * (p / closed_ref[0]) ** (0.33 / 1.33)
                    knock += dt / (g["knock_delay_scale"] * 17.68e-3 * (octane / 100) ** 3.402 * (p / P0) ** -1.7 * math.exp(3800 / Tu))
                if xb0 > 0.999 and firing:
                    m_burn = m
                if i + 1 == i_ivc:
                    p_ivc, T_ivc, V_ivc = p, T, V2
                if trace and cyc == cycles - 1:
                    P.append(p); TT.append(T)
            # end of cycle: what is trapped for the next one
            xr = m_burn / m
            fresh = max(m - m_burn - fuel, 1e-6)
        out = dict(h_dt=h_dt, hT_dt=hT_dt, work=work, pmax=pmax, th_pmax=th_pmax, knock=knock, heat=heat, heat_head=heat_head, m_in=m_in, fresh=fresh, fuel=fuel, Q=Q, m_ex=m_ex,
                   T_ex=self._T(H_ex / max(m_ex, 1e-9)), residual=xr, fill=m_in / (p_in * e.Vd / (R * T_in)), trapped=fresh / max(m_in, 1e-9), T_ivc=T_ivc, lam=lam)
        if trace:
            out.update(p=np.array(P), T=np.array(TT))
        return out

    @staticmethod
    def _T(h: float) -> float:
        return (-(CV_A + R) + math.sqrt((CV_A + R) ** 2 + 2 * CV_B * h)) / CV_B

    def point(self, rpm: float, torque: float, shift_in=0.0, shift_ex=0.0, octane=None, T_in=None) -> dict | None:
        """Boost and phasing that give the V8's torque per cylinder at the knock limit."""
        tb, k, e = self.c["engine"]["turbo"], self.k, self.e
        want = torque * 4 * math.pi / 8
        sp = 2 * e.S * rpm / 60
        tin = T_in or k["intake_temp_k"]
        p_in = torque * 4 * math.pi / 8 / (e.Vd * 11.5) + 0.35e5
        p_ex, ca = 1.6e5, 15.0
        hist = []
        for it in range(14):
            # earliest phasing without knock or excess pressure
            lo, hi = 7.0, 38.0
            for _ in range(7):
                ca = (lo + hi) / 2
                r = self.run(rpm, p_in, p_ex, ca, shift_in, shift_ex, octane, T_in, cycles=3)
                if r["knock"] < 1.0 and r["pmax"] < k["peak_pressure_max_bar"] * 1e5:
                    hi = ca
                else:
                    lo = ca
            ca = hi
            r = self.run(rpm, p_in, p_ex, ca, shift_in, shift_ex, octane, T_in)
            cyc = 8 * rpm / 120
            pr = (p_in + 0.12e5) / (P0 - 0.04e5)
            Tc = 298 * (max(pr, 1) ** 0.2857 - 1) / tb["compressor_efficiency"]
            p4 = P0 + tb["backpressure_kpa"] * 1e3 * (cyc * r["m_in"] / (8 * 6500 / 120 * 1.75e-3 / 2)) ** 2 / 4
            T3 = r["T_ex"] - k["port_heat_loss_k"]
            frac = 1005 * Tc * r["m_in"] / (1150 * T3 * tb["turbine_efficiency"] * r["m_ex"] * 0.92)
            new_ex = p4 / (1 - min(frac, 0.5)) ** (1 / 0.245)
            fmep = (0.35 + 0.0045 * r["pmax"] / 1e5 + 0.075 * sp) * 1e5
            brake = r["work"] - fmep * e.Vd
            settled = abs(new_ex - p_ex) < 0.02e5
            hist.append((p_in, brake))
            if abs(brake - want) < 0.004 * want and settled:
                break
            if len(hist) > 1 and abs(hist[-1][0] - hist[-2][0]) > 100:
                slope = (hist[-1][1] - hist[-2][1]) / (hist[-1][0] - hist[-2][0])
            else:
                slope = 0
            slope = min(max(slope, 0.5 * brake / p_in), 2.0 * brake / p_in)
            p_in = min(max(p_in + 0.9 * (want - brake) / slope, 0.8 * p_in), 1.25 * p_in, 4.0e5)
            p_ex += 0.8 * (new_ex - p_ex)
        if abs(brake - want) > 0.02 * want or hi > 37.5:
            return None
        kw = torque * rpm * math.pi / 30 / 1000
        fuel = r["fuel"] * cyc
        return dict(rpm=rpm, torque=torque, kw=kw, boost=p_in / 1e5, p_ex=p_ex / 1e5, ca50=ca, pmax=r["pmax"] / 1e5, knock=r["knock"], fill=r["fill"], residual=r["residual"],
                    trapped=r["trapped"], bsfc=fuel * 3.6e6 / kw, t3=T3 - 273, pr=pr, heat_kw=r["heat"] * rpm / 120 / 1000, head_kw=r["heat_head"] * rpm / 120 / 1000,
                    air_g_s=r["m_in"] * rpm / 120 * 1000, fuel_lh=fuel * 3600 / 0.745, fmep=fmep / 1e5, shift_in=shift_in, shift_ex=shift_ex, imep=r["work"] / e.Vd / 1e5, tin=tin)


def benchmark(c: dict) -> dict:
    """The same data with the benchmark engine's bore, stroke and compression ratio."""
    c = copy.deepcopy(c)
    c["engine"]["geometry"].update({k: c["benchmark"][k] for k in ("bore", "stroke", "compression_ratio")})
    c["gas"]["piston_temp_k"] = c["benchmark"]["piston_temp_k"]
    return c


def piston_gap(c: dict, valve: str, shift: float) -> float:
    """Smallest vertical gap (mm) between an open valve's edge and the piston pocket."""
    g, k, ch, e = c["engine"]["geometry"], c["cam"], c["chamber"], engine.Engine(c["engine"])
    a = math.radians(ch["roof_angle_deg"])
    D = c["engine"]["valves"][f"{valve}_diameter"]
    edge = abs(ch[f"{valve}_center"][1]) + D / 2 * math.cos(a)
    o, z = k[f"{valve}_open"] + shift, k[f"{valve}_close"] + shift
    best = 1e9
    for t in np.arange(280, 441, 1.0):
        th = math.radians(t)
        x = (e.S / 2 + e.L - e.S / 2 * math.cos(th) - math.sqrt(e.L ** 2 - (e.S / 2 * math.sin(th)) ** 2)) * 1000
        L = lift((2 * t - o - z) / (z - o)) * k[f"{valve}_lift"]
        best = min(best, x + ch["squish"] + ch["gasket"] + (g["bore"] / 2 - edge) * math.tan(a) + ch["valve_relief"] - L * math.cos(a))
    return best


def spring_margin(c: dict, valve: str) -> float:
    """Smallest spring force over the force needed to keep the valve on its cam."""
    v, k = c["valvetrain"], c["cam"]
    half = (k[f"{valve}_close"] - k[f"{valve}_open"]) / 2 / (6 * v["control_speed_rpm"])
    x = np.linspace(-0.98, 0.98, 393)
    L = k[f"{valve}_lift"]
    acc = lift_accel(x) * L / 1e3 / half ** 2
    y = np.array([lift(q) for q in x]) * L
    need = -acc * v[f"{valve}_mass_g"] / 1e3
    pull = need > 1.0
    return float(np.min((v["spring_seat_n"] + v["spring_rate_n_mm"] * y[pull]) / need[pull]))


def chamber(c: dict) -> dict:
    """Volumes (cm3) and metal thicknesses (mm) of the pent-roof chamber."""
    ch, g, v = c["chamber"], c["engine"]["geometry"], c["engine"]["valves"]
    r, a = g["bore"] / 2, math.radians(ch["roof_angle_deg"])
    total = math.pi * r * r * g["stroke"] / (g["compression_ratio"] - 1) / 1e3
    # roof volume by integration: the pent roof, cut back by a cone at the bore
    s = np.linspace(-r, r, 401)
    X, Y = np.meshgrid(s, s)
    q = np.hypot(X, Y)
    top = np.minimum((r - np.abs(Y)) * math.tan(a), ch["end_height"] + (r - q) * math.tan(math.radians(ch["end_angle_deg"])))
    roof = float(np.where(q <= r, top, 0).sum()) * (s[1] - s[0]) ** 2 / 1e3
    flat = math.pi * r * r * (ch["gasket"] + ch["squish"]) / 1e3
    pockets = 2 * math.pi / 4 * (v["intake_diameter"] ** 2 + v["exhaust_diameter"] ** 2) * ch["valve_relief"] / 1e3 * 0.8
    ri, re = v["intake_diameter"] / 2, v["exhaust_diameter"] / 2
    (xi, yi), (xe, ye) = ch["intake_center"], ch["exhaust_center"]
    ca = math.cos(a)
    slant = lambda dx, dy: math.hypot(dx, dy / ca)            # along the roof
    plug = ch["plug_thread"] / 2
    px, py = ch["plug_center"]
    return dict(total=total, roof=roof, flat=flat, pockets=pockets, bowl=total - roof - flat - pockets,
                bridge=min(2 * xi - 2 * ri, 2 * xe - 2 * re, slant(xi - xe, yi - ye) - ri - re),
                wall=min(r - math.hypot(xi, yi) - ri, r - math.hypot(xe, ye) - re),
                plug=min(slant(xi - px, yi - py) - ri, slant(xe - px, ye - py) - re) - plug)


def head_flux(c: dict, p: dict) -> float:
    """Hottest heat flux into the head, MW/m2: the average times a local factor."""
    return p["head_kw"] * 1e3 / (1.15 * engine.Engine(c["engine"]).Ap) * c["cooling"]["local_heat_factor"] / 1e6


def shafts(c: dict) -> dict:
    """Balance shafts of the test engine: a pair at crank speed and a pair at twice crank speed."""
    s, g, t = c["engine"]["structure"], c["engine"]["geometry"], c["test_engine"]
    m = s["piston_assembly_kg"] + s["rod_kg"] * s["rod_small_end_share"]
    r, lam = g["stroke"] / 2, g["stroke"] / 2 / g["rod"]
    # exact piston motion, then what is left after perfect first- and second-order shafts
    th = np.radians(np.arange(0, 360, 1.0))
    x = r * np.cos(th) + np.sqrt(g["rod"] ** 2 - (r * np.sin(th)) ** 2)
    acc = np.real(np.fft.ifft(-(np.fft.fftfreq(360, 1 / 360) ** 2) * np.fft.fft(x))) / 1e3
    w = c["engine"]["target"]["speed_max_rpm"] * math.pi / 30
    F = -m * acc * w * w
    f = np.fft.fft(F) / 360
    rest = F - 2 * np.real(f[1] * np.exp(1j * th)) - 2 * np.real(f[2] * np.exp(2j * th))
    return dict(m=m, first=2 * abs(f[1]), second=2 * abs(f[2]), rest=float(np.abs(rest - rest.mean()).max()),
                w1=m * r / 2 / t["shaft_radius_mm"], w2=m * r * lam / 4 / 2 / t["shaft_radius_mm"])


SHIFTS = (-30.0, -15.0, 0.0)


def best_point(cyl: Cylinder, rpm: float, torque: float, shifts=SHIFTS, **kw) -> dict | None:
    pts = [q for q in (cyl.point(rpm, torque, s, **kw) for s in shifts) if q]
    return min(pts, key=lambda q: q["ca50"] + 0.05 * max(q["t3"] - 950, 0)) if pts else None


def torque_limit(cyl: Cylinder, rpm: float, t3: float, shift: float, **kw) -> float:
    """Highest V8 torque (Nm) without knock and inside the turbine's temperature limit."""
    lo, hi = 400.0, 1100.0
    for _ in range(7):
        mid = (lo + hi) / 2
        p = cyl.point(rpm, mid, shift, **kw)
        lo, hi = (mid, hi) if p and p["t3"] <= t3 else (lo, mid)
    return lo


def variant(c: dict, **gas) -> Cylinder:
    c = copy.deepcopy(c)
    c["gas"].update(gas)
    return Cylinder(c)


def run(c: dict) -> Report:
    r = Report("Open V8 cylinder, first-order checks")
    t, tb = c["engine"]["target"], c["engine"]["turbo"]
    cyl, lim = Cylinder(c), tb["turbine_inlet_max_c"]

    # benchmark: does the model give a real engine its published torque?
    b = c["benchmark"]
    ref = Cylinder(benchmark(c))
    rp = [(n, q, best_point(ref, n, q)) for n, q in [(x, b["torque_nm"]) for x in b["torque_rpm"]] + [(x, b["power_kw"] * 1e3 / (x * math.pi / 30)) for x in b["power_rpm"]]]
    r.limit("Benchmark: published points of the M177 reached without knock", sum(p is not None for *_, p in rp), len(rp), f"of {len(rp)}", "min")

    peak = t["power_kw"] * 1e3 / (t["power_rpm"] * math.pi / 30)
    asks = [(1500, 450.0), (2000, 680.0), (3000, t["torque_at_3000_nm"]), (t["torque_from_rpm"], t["torque_nm"]), (4000, t["torque_nm"]), (t["torque_to_rpm"], t["torque_nm"]), (6000, t["power_kw"] * 1e3 / (6000 * math.pi / 30)), (t["power_rpm"], peak)]
    pts = [(n, q, best_point(cyl, n, q)) for n, q in asks]
    ok = [p for *_, p in pts if p]
    r.limit("Target points reached without modelled knock", len(ok), len(pts), f"of {len(pts)}", "min")
    r.limit("Turbine inlet temperature", max(p["t3"] for p in ok), lim, "°C")
    r.limit("Highest cylinder pressure", max(p["pmax"] for p in ok), c["engine"]["combustion"]["peak_pressure_max_bar"], "bar")
    r.limit("Compressor pressure ratio", max(p["pr"] for p in ok), tb["pressure_ratio_max"], "", "max", ".2f")

    ch = chamber(c)
    r.limit("Thinnest metal between valves", ch["bridge"], c["chamber"]["bridge_min"], "mm", "min", ".1f")
    r.limit("Valve head to cylinder wall", ch["wall"], c["chamber"]["wall_gap_min"], "mm", "min", ".1f")
    r.limit("Spark plug thread to valve seat", ch["plug"], 2.0, "mm", "min", ".1f")
    r.limit("Piston bowl volume that gives the compression ratio", ch["bowl"], 0, "cm³", "min", ".1f")
    v = c["valvetrain"]
    r.limit("Intake valve to piston, cam fully advanced", piston_gap(c, "intake", min(SHIFTS)), v["piston_clearance_min"], "mm", "min", ".1f")
    r.limit("Exhaust valve to piston, cam at base timing", piston_gap(c, "exhaust", 0), v["piston_clearance_min"], "mm", "min", ".1f")
    for n in ("intake", "exhaust"):
        r.limit(f"{n.capitalize()} spring force over valve inertia at {v['control_speed_rpm']:,.0f} rpm", spring_margin(c, n), v["spring_margin_min"], "", "min", ".2f")

    hot = max(ok, key=lambda p: p["head_kw"])
    ps, e = c["piston"], cyl.e
    gas = c["engine"]["combustion"]["peak_pressure_max_bar"] * 1e5 * e.Ap
    r.limit("Piston pin pressure, small end", gas / (ps["pin_diameter"] * ps["small_end_width"]), ps["pin_pressure_max_mpa"], "MPa")
    r.limit("Piston pin pressure, bosses", gas / (2 * ps["pin_diameter"] * ps["boss_width"]), ps["pin_pressure_max_mpa"], "MPa")

    te, sh = c["test_engine"], shafts(c)
    r.limit("Test engine: shaking force left after the balance shafts, 7,000 rpm", sh["rest"], te["residual_force_max_n"], "N")
    r.limit("Test engine: air supply needed", max(p["air_g_s"] for p in ok), te["air_supply_g_s"], "g/s")
    r.limit("Test engine: air pressure needed", max(p["boost"] for p in ok) + 0.3, te["air_supply_bar"], "bar", "max", ".2f")
    r.limit("Test engine: brake power to absorb", max(p["kw"] for p in ok) / 8, te["dyno_kw"], "kW")
    r.limit("Test engine: brake torque to absorb", max(p["torque"] for p in ok) / 8, te["dyno_nm"], "Nm")

    row = lambda n, q, p: [f"{n:,.0f}", f"{q:.0f}"] + ([f"{p['boost']:.2f}", f"{p['p_ex']:.2f}", f"{p['shift_in']:+.0f}°", f"{p['ca50']:.0f}", f"{p['pmax']:.0f}", f"{p['imep']:.1f}", f"{p['residual'] * 100:.1f} %", f"{p['t3']:.0f}", f"{p['bsfc']:.0f}"] if p else ["not reached"] + [""] * 8)
    head = ["rpm", "V8 torque, Nm", "intake, bar abs.", "exhaust, bar abs.", "intake cam", "50 % burned, ° after TDC", "peak pressure, bar", "gross work + pumping, bar", "exhaust gas left behind", "turbine inlet, °C", "g/kWh"]
    r.table(head, [row(*p) for p in pts])
    r.table(["benchmark: " + b["name"] + ", rpm"] + head[1:], [row(*p) for p in rp])
    n0 = 3000
    s0 = next((p["shift_in"] for n, _, p in pts if n == n0 and p), SHIFTS[0])
    cases = [("as designed", cyl, {}), ("knock formula not calibrated", variant(c, knock_delay_scale=1.0), {}), ("fuel 2 octane worse", cyl, dict(octane=94.0)), ("charge air 15 °C hotter", cyl, dict(T_in=333.0))]
    limits = [(n, torque_limit(cy, n0, lim, s0, **k)) for n, cy, k in cases]
    r.table([f"what could go wrong, at {n0:,.0f} rpm", "highest torque without knock or an overheated turbine"], [[n, f"{x:.0f} Nm"] for n, x in limits])
    r.table(["result", "value"], [["Chamber volume: roof, gasket and squish, pockets, piston bowl", f"{ch['roof']:.1f}, {ch['flat']:.1f}, {ch['pockets']:.1f}, {ch['bowl']:.1f} cm³"],
                                  ["Hottest heat flux into the head", f"{head_flux(c, hot):.1f} MW/m²"],
                                  ["Balance shafts, each: at crank speed, at twice crank speed", f"{sh['w1'] * 1000:.0f} g and {sh['w2'] * 1000:.0f} g at {te['shaft_radius_mm']:.0f} mm"]])
    r.points, r.ref, r.limits = pts, rp, limits
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    c = load()
    if a.cad:
        import cylinder_cad
        if cylinder_cad.build(c, os.path.join(HERE, "out"))["clash"]:
            return 1
    return run(c).finish("hardware/engine_v8/cylinder.py", "docs/cylinder.md", "write" if a.write else "check" if a.check else None)


if __name__ == "__main__":
    sys.exit(main())
