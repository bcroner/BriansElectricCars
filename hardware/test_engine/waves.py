# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pressure waves in the test engine's intake and exhaust, solved together with the cylinder.

Each pipe is a row of cells along its axis, with its own area and temperature
at every place (Euler equations, HLL fluxes, second order). Pipes end in a tank
of finite size. The cylinder is the one in engine_v8/cylinder.py: same valves,
burning, wall heat and gas; only the pressures at the valves are no longer fixed.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine_v8"))
import cylinder as C  # noqa: E402

R, CPA, CVB = C.R, C.CV_A, C.CV_B
nozzle = C.nozzle


class Pipe:
    """Gas in a pipe. Cell 0 is at the valves, the last cell at the tank. area(x) in m2, wall heat by h = Stanton number times flow."""
    def __init__(self, stations: list, cell: float, p: float, T: float, gamma: float, wall: float, friction: float, end_loss: float):
        L = stations[-1][0]
        n = max(8, round(L / cell))
        self.dx, self.g, self.n = L / n, gamma, n
        self.xf = np.linspace(0, L, n + 1)
        xs, ds = [s[0] for s in stations], [s[1] for s in stations]           # x, m; area, m2
        self.Af = np.interp(self.xf, xs, ds)
        self.A = (self.Af[1:] + self.Af[:-1]) / 2
        self.per = np.sqrt(4 * math.pi * self.A) * math.sqrt(2)               # wetted edge: two round pipes side by side
        rho = p / R / T
        self.U = np.array([np.full(n, rho), np.zeros(n), np.full(n, p / (gamma - 1))])
        x = (self.xf[1:] + self.xf[:-1]) / 2
        self.wall = np.interp(x, *zip(*wall)) if isinstance(wall, list) else wall         # one temperature, or places and temperatures
        self.f, self.k = friction, end_loss
        self.heat = 0.0

    def prim(self):
        r, m, e = self.U
        u = m / r
        return r, u, (self.g - 1) * (e - 0.5 * m * u)

    def fastest(self) -> float:
        r, u, p = self.prim()
        return float((np.abs(u) + np.sqrt(self.g * p / r)).max())

    def step(self, dt, valve, tank_p, tank_T) -> tuple:
        """valve: mass, momentum-free enthalpy flow (kg/s, W) into cell 0. Returns mass and total enthalpy flow out into the tank."""
        g = self.g
        r, u, p = self.prim()
        W = np.array([r, u, p])
        d = np.diff(W, axis=1)
        s = np.zeros_like(W)
        a, b = d[:, :-1], d[:, 1:]
        s[:, 1:-1] = np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)          # van Leer's limiter
        # half a step ahead in time
        ux, px, rx = s[1] / self.dx, s[2] / self.dx, s[0] / self.dx
        lnA = (self.Af[1:] - self.Af[:-1]) / self.dx / self.A
        h = dt / 2
        W2 = np.array([r - h * (u * rx + r * ux + r * u * lnA), u - h * (u * ux + px / r), p - h * (u * px + g * p * ux + g * p * u * lnA)])
        Lft, Rgt = W2[:, :-1] + s[:, :-1] / 2, W2[:, 1:] - s[:, 1:] / 2
        F = np.zeros((3, self.n + 1))
        F[:, 1:-1] = self.hll(Lft, Rgt)
        mv, Hv = valve
        F[0, 0], F[2, 0] = mv / self.Af[0], Hv / self.Af[0]
        F[1, 0] = p[0]                                                          # end wall
        F[:, -1] = self.end(r[-1], u[-1], p[-1], tank_p, tank_T)
        dU = -(F[:, 1:] * self.Af[1:] - F[:, :-1] * self.Af[:-1]) / (self.A * self.dx)
        dU[1] += p * (self.Af[1:] - self.Af[:-1]) / (self.A * self.dx)
        flow = r * np.abs(u)
        dU[1] -= self.f / 2 * flow * u * self.per / self.A
        T = p / r / R
        cp = g * R / (g - 1)
        q = 1.6 * self.f / 2 * np.maximum(flow, 25.0) * cp * (T - self.wall) * self.per / self.A   # Reynolds' analogy; pulses raise it by 1.6
        dU[2] -= q
        self.heat += float((q * self.A).sum()) * self.dx * dt
        self.U += dt * dU
        return F[0, -1] * self.Af[-1], F[2, -1] * self.Af[-1]

    def hll(self, a, b):
        g = self.g
        def flux(w):
            e = w[2] / (g - 1) + 0.5 * w[0] * w[1] ** 2
            return np.array([w[0], w[0] * w[1], e]), np.array([w[0] * w[1], w[0] * w[1] ** 2 + w[2], w[1] * (e + w[2])])
        ca, cb = np.sqrt(g * a[2] / a[0]), np.sqrt(g * b[2] / b[0])
        sl, sr = np.minimum(np.minimum(a[1] - ca, b[1] - cb), 0), np.maximum(np.maximum(a[1] + ca, b[1] + cb), 0)
        Ua, Fa = flux(a); Ub, Fb = flux(b)
        return (sr * Fa - sl * Fb + sl * sr * (Ub - Ua)) / (sr - sl)

    def end(self, r, u, p, pt, Tt):
        """Open end at a tank: the pipe's gas leaves at the tank's pressure, or the tank's gas is drawn in with a loss."""
        g = self.g
        c = math.sqrt(g * p / r)
        inv = u + 2 * c / (g - 1)                                               # wave arriving from inside
        s = p / r ** g
        re = (pt / s) ** (1 / g)
        ce = math.sqrt(g * pt / re)
        ue = inv - 2 * ce / (g - 1)
        if ue >= 0:
            if ue > ce or u > c:                                                # sonic or faster: nothing comes back
                if u > c:
                    re, ue, pe = r, u, p
                else:
                    ce = inv * (g - 1) / (g + 1); ue = ce; re = (ce * ce / g / s) ** (1 / (g - 1)); pe = s * re ** g
            else:
                pe = pt
        else:                                                                   # drawn in: total temperature Tt, pressure lost at the mouth
            cp = g * R / (g - 1)
            lo, hi = 0.0, math.sqrt(2 * g / (g + 1) * R * Tt)
            for _ in range(30):
                v = (lo + hi) / 2
                T = Tt - v * v / 2 / cp
                want = 2 * math.sqrt(g * R * T) / (g - 1) - inv                 # speed inwards that the arriving wave allows
                lo, hi = (v, hi) if want > v else (lo, v)
            T = Tt - v * v / 2 / cp
            pe = pt * (T / Tt) ** (g / (g - 1))
            pe -= self.k * 0.5 * pe / R / T * v * v
            re, ue = pe / R / T, -v
        E = pe / (g - 1) + 0.5 * re * ue * ue
        return np.array([re * ue, re * ue * ue + pe, ue * (E + pe)])


def simulate(cyl, rpm, p_in, p_ex, ca50, shift, pipes: dict | None, cycles=6, T_in=318.0, step_deg=0.25, trace=True) -> dict:
    """Run the engine until it repeats. pipes: intake and exhaust, each with stations, tank volume and tank gas temperature; None: fixed pressures at the valves.

    The stand holds each tank's average pressure at p_in and p_ex.
    """
    e, k, g = cyl.e, cyl.k, cyl.c["gas"]
    a_w, w_w = k["wiebe_a"], k["wiebe_m"]
    Ai_t, Ae_t = cyl.areas(shift, 0.0)
    th_t = cyl.th
    w = rpm * 6.0                                                              # degrees a second
    sp = 2 * e.S * rpm / 60
    lam = 1.0 if rpm < 5500 else 1.0 - 0.10 * (rpm - 5500) / 1500
    crank, rod, head, crown = e.S / 2, e.L, 1.15 * e.Ap, 1.10 * e.Ap

    def volume(t):
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        x = crank + rod - crank * c - math.sqrt(rod ** 2 - (crank * s) ** 2)
        return e.Vc + e.Ap * x, x
    use = lambda T: CPA * T + CVB / 2 * T * T                                  # internal energy, J/kg
    enth = lambda T: use(T) + R * T
    P = None
    if pipes:
        P = {n: Pipe(q["stations"], q["cell"], pr, q["start"], q["gamma"], q["wall"], q["friction"], q["end_loss"]) for (n, q), pr in zip(sorted(pipes.items(), reverse=True), (p_in, p_ex))}
        tank = {"intake": dict(p=p_in, T=T_in, V=pipes["intake"]["tank"], want=p_in, trim=0.0, sum=0.0, t=0.0), "exhaust": dict(p=p_ex, T=pipes["exhaust"]["tank_T"], V=pipes["exhaust"]["tank"], want=p_ex, trim=0.0, sum=0.0, t=0.0)}
    t = -100.0
    V, x = volume(t)
    m, T, xr = p_in * 0.9 * V / (R * 420), 420.0, 0.05
    p = m * R * T / V
    fresh, burned, energy = m * (1 - xr), m * xr, m * use(T)
    back, T_back, x_back = 0.0, 350.0, 0.0                                    # gas the cylinder pushed into the intake port, taken back first
    ref = (p, T, V)
    out, log = [], []
    supply = {"intake": 0.0, "exhaust": 0.0}
    for cyc in range(cycles):
        dur = k["burn_deg_at_2000"] * (rpm / 2000) ** 0.18 * (1 + g["residual_slows_burn"] * max(xr - 0.03, 0))
        start = ca50 - dur * (math.log(2) / a_w) ** (1 / (w_w + 1))
        Q = fresh / k["stoich"] * k["fuel_lhv_mj_kg"] * 1e6 * k["combustion_efficiency"]
        fuel = fresh / (k["stoich"] * lam)
        evap = g["fuel_evaporation_kj_kg"] * 1e3 * g["evaporation_from_air"]
        io, ic = cyl.c["cam"]["intake_open"] + shift, cyl.c["cam"]["intake_close"] + shift
        xb0 = work = m_in = m_ex = H_ex = pump = 0.0
        pmax, pm = p, p
        if P:
            for q in tank.values():
                q["sum"] = q["t"] = 0.0
            tot = {"intake": 0.0, "exhaust": 0.0}
            hot_out = 0.0
            for q in P.values():
                q.heat = 0.0
        while t < 620.0 - 1e-9:
            dt = step_deg / w
            if P:
                dt = min(dt, 0.6 * P["intake"].dx / P["intake"].fastest(), 0.6 * P["exhaust"].dx / P["exhaust"].fastest())
            dt = min(dt, (620.0 - t) / w)
            t2 = t + dt * w
            V2, x2 = volume(t2)
            Ai, Ae = float(np.interp(t, th_t, Ai_t)), float(np.interp(t, th_t, Ae_t))
            pi, Ti, pe, Te = p_in, T_in, p_ex, 1150.0
            if P:
                r_, u_, p_ = P["intake"].prim(); pi, Ti = float(p_[0]), float(p_[0] / r_[0] / R)
                r_, u_, p_ = P["exhaust"].prim(); pe, Te = float(p_[0]), float(p_[0] / r_[0] / R)
            z = (t2 - start) / dur
            firing = 0 < z < 1.6
            dQ = 0.0
            if firing:
                xb = 1 - math.exp(-a_w * z ** (w_w + 1)); dQ = Q * (xb - xb0); xb0 = xb
                if xb0 > 0.999:
                    burned = m
            exchange = Ae > 0 or Ai > 0
            pm = p if exchange else pm * (V / V2) ** 1.33
            vel = (6.18 if exchange else 2.28) * sp + (3.24e-3 * e.Vd * ref[1] / (ref[0] * ref[2]) * max(p - pm, 0) if firing else 0.0)
            h = (1.0 if exchange else k["wall_heat_factor"]) * 3.26 * e.B ** -0.2 * (p / 1e3) ** 0.8 * T ** -0.55 * max(vel, 0.1) ** 0.8
            dqw = h * (head * (T - g["head_temp_k"]) + crown * (T - g["piston_temp_k"]) + math.pi * e.B * x * (T - g["liner_temp_k"])) * dt
            dH = 0.0
            fi = Hi = fe = He = 0.0
            if Ai > 0:
                if pi > p:
                    fi = nozzle(pi, Ti, p, Ai); dm = fi * dt
                    if P:                                                      # what came back is already in the pipe as heat; keep only its share of burned gas
                        hot = min(back, dm); back -= hot
                        Hi = fi * enth(Ti); dH += Hi * dt
                        m_in += dm - hot; burned += hot * x_back
                    else:
                        hot = min(back, dm); back -= hot
                        dH += hot * enth(T_back) + (dm - hot) * enth(Ti); m_in += dm - hot; burned += hot * x_back
                    m += dm; fi = -fi
                else:
                    fi = nozzle(p, T, pi, Ai); dm = fi * dt
                    s = burned / m
                    T_back = (back * T_back + dm * T) / (back + dm) if back + dm > 0 else T
                    x_back = (back * x_back + dm * s) / (back + dm) if back + dm > 0 else s
                    back += dm; burned -= dm * s; Hi = fi * enth(T); dH -= Hi * dt; m -= dm
                    Hi = -Hi
            if Ae > 0:
                if p > pe:
                    fe = nozzle(p, T, pe, Ae); dm = fe * dt
                    s = burned / m
                    burned -= dm * s; m -= dm; m_ex += dm; He = fe * enth(T); dH -= He * dt; H_ex += He * dt
                else:
                    fe = -nozzle(pe, Te, p, Ae); dm = -fe * dt
                    burned += dm; m += dm; m_ex -= dm; He = fe * enth(Te); dH -= He * dt; H_ex += He * dt
            a0, a1 = io + 40, io + 150
            if a0 <= t < a1:
                df = fuel * (min(t2, a1) - t) / (a1 - a0)
                dH += df * (CPA * 300 - evap); m += df
            U = energy + dQ - dqw + dH
            pn = p
            for _ in range(2):
                Un = U - (p + pn) / 2 * (V2 - V)
                Tn = (-CPA + math.sqrt(CPA * CPA + 2 * CVB * Un / m)) / CVB
                pn = m * R * Tn / V2
            work += (p + pn) / 2 * (V2 - V)
            if 180 < t < 540:
                pump += (p + pn) / 2 * (V2 - V)
            energy, T, p, V, x = Un, Tn, pn, V2, x2
            pmax = max(pmax, p)
            if P:
                gp = {n: q.g for n, q in P.items()}
                cpg = lambda n: gp[n] * R / (gp[n] - 1)
                # same mass; enthalpy at the pipe's own heat capacity, from the real temperature
                Tv = T if fi > 0 else Ti
                Hin = fi * cpg("intake") * (Tv if fi > 0 else Ti)
                Hex = fe * cpg("exhaust") * (T if fe > 0 else Te)
                for n, q, v in (("intake", P["intake"], (fi, Hin)), ("exhaust", P["exhaust"], (fe, Hex))):
                    K = tank[n]
                    mo, Ho = q.step(dt, v, K["p"], K["T"])
                    if n == "exhaust":
                        hot_out += Ho * dt / cpg(n)
                    tot[n] += mo * dt
                    K["p"] += gp[n] * R * K["T"] / K["V"] * (mo - supply[n]) * dt          # the valve or regulator passes a steady flow
                    K["sum"] += K["p"] * dt; K["t"] += dt
                if trace and cyc == cycles - 1:
                    log.append((t2, p, pi, pe, tank["intake"]["p"], tank["exhaust"]["p"], fi, fe, float(P["exhaust"].prim()[1].max())))
            if t <= ic < t2:
                ref = (p, T, V)
            t = t2
        t = -100.0
        xr = burned / m
        fresh = max(m - burned - fuel, 1e-6)
        burn_T = C.Cylinder._T(H_ex / max(m_ex, 1e-9))
        r = dict(work=work, pump=pump, m_in=m_in, fresh=fresh, residual=xr, pmax=pmax, T_ex=burn_T, fill=m_in / (p_in * e.Vd / (R * T_in)), m_ex=m_ex)
        if P:
            for n, K in tank.items():
                mean = K["sum"] / K["t"]
                supply[n] = tot[n] / K["t"]
                K["p"] += K["want"] - mean
            r["heat_ex"] = P["exhaust"].heat / (120 / rpm)
            r["T_pipe"] = hot_out / tot["exhaust"]                             # average over the gas that flows
        out.append(r)
    r = dict(out[-1], history=out)
    if log:
        r["log"] = np.array(log)
    return r
