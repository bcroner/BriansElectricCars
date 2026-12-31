#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test engine: intake, exhaust and back-pressure valve: waves, temperatures, strength and parts.

    python3 gas.py [--write | --check] [--cad]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import head as M  # noqa: E402
import housing as H  # noqa: E402
import waves  # noqa: E402
from head import bar, box  # noqa: E402
from report import Report  # noqa: E402

R, KC = 287.0, 273.15


def load() -> dict:
    p = M.load()
    with open(os.path.join(HERE, "gas.toml"), "rb") as f:
        p["g"] = tomllib.load(f)
    return p


def points() -> list:
    """The V8's full-load points from docs/cylinder.md: speed, intake and exhaust pressure, cam shift, burn, exhaust temperature after the port."""
    out = []
    with open(os.path.join(HERE, "..", "..", "docs", "cylinder.md"), encoding="utf-8") as f:
        for line in f:
            x = [s.strip().replace(",", "") for s in line.strip().strip("|").split("|")]
            if len(x) == 11 and x[0].isdigit():
                out.append(dict(rpm=float(x[0]), p_in=float(x[2]) * 1e5, p_ex=float(x[3]) * 1e5, shift=float(x[4].strip("°")), ca50=float(x[5]), t3=float(x[9])))
            elif out:
                break
    return out


# ---------------------------------------------------------------- where things are

def way(p, n) -> dict:
    """The axis of a port outside the head, in y and z: start at the head's face, direction."""
    s = M.SIDES[n]
    y, z = M.at(p, n, 0, 30.0)
    t = math.radians(p["hd"]["ports"][f"{n}_deg"])
    W = p["hd"]["head"]["half_width"]
    e = (W - abs(y)) / math.cos(t)
    return dict(face=(s * W, z + e * math.sin(t)), d=(s * math.cos(t), math.sin(t)), inside=30.0 + e)


def go(a, d, L):
    return (a[0] + d[0] * L, a[1] + d[1] * L)


def adapter_way(p) -> dict:
    a, w = p["g"]["adapter"], way(p, "intake")
    t = math.radians(a["turn_deg"])
    d2 = (math.cos(t), math.sin(t))
    bend = go(w["face"], w["d"], a["first"])
    return dict(**w, bend=bend, d2=d2, end=go(bend, d2, a["second"]), length=w["inside"] + a["first"] + a["second"])


def tank_center(p) -> tuple:
    """Axis of the intake tank, y and z. The neck ends flush with the tank's inner wall."""
    w, t = adapter_way(p), p["g"]["intake_tank"]
    half = (p["g"]["adapter"]["wall"] * 2 + M.port_bore(p, "intake")) / 2
    ri = t["outside"] / 2 - t["wall"]
    return go(w["end"], w["d2"], math.sqrt(ri ** 2 - half ** 2))


def exhaust_way(p) -> dict:
    w, c = way(p, "exhaust"), p["g"]["collector"]
    L = c["merge"] + c["straight"]
    return dict(**w, end=go(w["face"], w["d"], L), length=w["inside"] + L + p["g"]["bellows"]["length"] + p["g"]["exhaust_tank"]["stub"], bellows=go(w["face"], w["d"], L + p["g"]["bellows"]["length"]))


def exhaust_tank_at(p) -> dict:
    """Axis (x, y) and height of the straight part's upper end."""
    t, w = p["g"]["exhaust_tank"], exhaust_way(p)
    ri = t["outside"] / 2 - t["wall"]
    y, z = go(w["bellows"], w["d"], t["stub"])
    return dict(x=t["offset_x"], y=y - math.sqrt(ri ** 2 - t["offset_x"] ** 2), top=z + t["inlet_below_top"], enter=(y, z))


def p_front(p) -> float:
    """x of the intake tank's front end."""
    return p["g"]["intake_tank"]["from_x"]


def litres(p) -> dict:
    a, b = p["g"]["intake_tank"], p["g"]["exhaust_tank"]
    i = a["outside"] - 2 * a["wall"]
    d = b["outside"] - 2 * b["wall"]
    return dict(intake=math.pi / 4 * i * i * (a["length"] - 2 * a["end"]) / 1e6, exhaust=(math.pi / 4 * d * d * b["straight"] + 2 * math.pi * d ** 3 / 24) / 1e6)


# ---------------------------------------------------------------- waves

def pipes(p, tank_t: float) -> dict:
    g, w, c = p["g"], p["g"]["waves"], p["g"]["collector"]
    a = lambda d, n=1: n * math.pi / 4 * (d / 1e3) ** 2
    di, de = M.port_bore(p, "intake"), M.port_bore(p, "exhaust")
    i, e, v = adapter_way(p), exhaust_way(p), litres(p)
    return dict(intake=dict(stations=[(0, a(di, 2)), (i["length"] / 1e3, a(di, 2))], cell=w["cell"], start=g["supply"]["air_c"] + KC, gamma=1.4, wall=330.0, friction=w["friction"], end_loss=w["intake_loss"], tank=v["intake"] / 1e3),
                exhaust=dict(stations=[(0, a(de, 2)), (e["inside"] / 1e3, a(de, 2)), ((e["inside"] + c["merge"]) / 1e3, a(c["bore"])), (e["length"] / 1e3, a(c["bore"]))], cell=w["cell"], start=1150.0, gamma=w["gamma_exhaust"], wall=[(0, w["port_wall_k"]), (e["inside"] / 1e3, w["port_wall_k"]), (e["inside"] / 1e3 + 0.02, w["pipe_wall_k"]), (1, w["pipe_wall_k"])],
                             friction=w["friction"], end_loss=w["exhaust_loss"], tank=v["exhaust"] / 1e3, tank_T=tank_t))


def breathe(p, q: dict, rounds: int = 3) -> dict:
    """One full-load point: with the model's intake pressure in the tank, then with the pressure that gives the model's air."""
    cyl = waves.C.Cylinder(p["cyl"])
    T = p["g"]["supply"]["air_c"] + KC
    fixed = cyl.run(q["rpm"], q["p_in"], q["p_ex"], q["ca50"], q["shift"], 0.0, T_in=T, cycles=6)
    P = pipes(p, 900.0)
    sim = lambda pi: waves.simulate(cyl, q["rpm"], pi, q["p_ex"], q["ca50"], q["shift"], P, cycles=6, T_in=T)
    first = sim(q["p_in"])
    pi, now = q["p_in"], first
    for _ in range(rounds):
        pi *= 1 - 0.9 * (now["m_in"] / fixed["m_in"] - 1)
        now = sim(pi)
        if abs(now["m_in"] / fixed["m_in"] - 1) < 0.003:
            break
    L, cyc = now["log"], q["rpm"] / 120
    swing = lambda k: float(np.ptp(L[:, k]))
    return dict(q=q, extra=first["m_in"] / fixed["m_in"] - 1, p_tank=pi, off=now["m_in"] / fixed["m_in"] - 1, residual=(now["residual"], fixed["residual"]), pump=((now["pump"] - fixed_pump(cyl, q, T)) / cyl.e.Vd / 1e5),
                ripple=(swing(4) / pi, swing(5) / q["p_ex"]), port_peak=float(L[:, 3].max()), air=now["m_in"] * cyc, gas=now["m_ex"] * cyc, t_port=now["T_ex"], t_pipe=now["T_pipe"], heat=now["heat_ex"], log=L)


def fixed_pump(cyl, q, T) -> float:
    return waves.simulate(cyl, q["rpm"], q["p_in"], q["p_ex"], q["ca50"], q["shift"], None, cycles=5, T_in=T)["pump"]


# ---------------------------------------------------------------- heat

def cool(p, flow: float, t_in: float, pressure: float) -> dict:
    """Exhaust tank: gas stirred by its own swirl, wall kept near the water's temperature. Kelvin."""
    t, c = p["g"]["exhaust_tank"], p["g"]["collector"]
    d = (t["outside"] - 2 * t["wall"]) / 1e3
    area = math.pi * d * t["straight"] / 1e3 + 2 * 1.084 * math.pi / 4 * d * d
    wall, cp = t["water_c"] + 25 + KC, 1230.0
    a_in = math.pi / 4 * (c["bore"] / 1e3) ** 2
    T = t_in * 0.75
    for _ in range(80):
        film = (T + wall) / 2
        mu, k = 1.85e-5 * (film / 300) ** 0.68, 0.026 * (film / 300) ** 0.82
        v = t["swirl"] * flow / (pressure / R / t_in * a_in)
        rho = pressure / R / film
        h = 0.023 * (rho * v * d / mu) ** 0.8 * 0.9 * k / d + t["gas_emissivity"] * 5.67e-8 * (T ** 4 - wall ** 4) / (T - wall)
        T += 0.4 * ((flow * cp * t_in + h * area * wall) / (flow * cp + h * area) - T)
    q = flow * cp * (t_in - T)
    return dict(out=T, heat=q, h=h, rise=q / (1020 * 3620 * t["water_l_min"] / 6e4))


def collector_heat(p, flow: float, t_gas: float) -> dict:
    """Wall under its blanket, and the flange between the hot pipes and the cool head. Kelvin."""
    c = p["g"]["collector"]
    d, w = M.port_bore(p, "exhaust") / 1e3, c["wall"] / 1e3
    G = flow / (2 * math.pi / 4 * d * d)
    h = 1.6 * p["g"]["waves"]["friction"] / 2 * G * 1230
    lam_blanket, thick = 0.25, 0.012
    out = 1 / (thick / lam_blanket + 1 / 25)                         # through the blanket to the room
    wall = (h * t_gas + out * 1.4 * 313) / (h + out * 1.4)
    per, a = 2 * math.pi * d, 2 * math.pi * (d + w) * w
    fin = math.sqrt(h * per * c["conductivity"] * a)                 # W/K, both pipes, from the gas into the flange
    bore = h * per * c["flange"][3] / 1e3
    f = c["flange"]
    face = f[0] * (f[2] - f[1]) * 1e-6 * 0.86 - 2 * math.pi / 4 * d * d
    head_t = 225 + KC
    k = c["gasket_w_m2k"] * face
    flange = ((fin + bore) * t_gas + k * head_t) / (fin + bore + k)
    return dict(wall=wall, flange=flange, into_head=k * (flange - head_t), h=h)


# ---------------------------------------------------------------- the valve

def throat(p, flow, T, up) -> float:
    """Open area, mm2, that passes the flow from pressure up (Pa) at T."""
    return flow / (waves.nozzle(up, T, p["g"]["valve"]["after_kpa"] * 1e3, 1.0)) * 1e6


def opening(p, deg: float) -> float:
    """Effective open area of the butterfly, mm2, at an angle from closed."""
    v = p["g"]["valve"]
    A = math.pi / 4 * v["bore"] ** 2
    gap = math.pi * v["bore"] * (v["bore"] - v["disc"][0]) / 2
    free = A * (1 - math.cos(math.radians(deg))) + gap
    return v["flow"] * min(free, A - v["shaft"] * v["bore"])


def angle(p, area: float) -> float:
    lo, hi = 0.0, 90.0
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if opening(p, m) < area else (lo, m)
    return lo


def pressure_open(p, flow, T) -> float:
    """Tank pressure, Pa, with the valve wide open."""
    lo, hi = p["g"]["valve"]["after_kpa"] * 1e3, 1e6
    a = opening(p, 90.0) / 1e6
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if waves.nozzle(m, T, p["g"]["valve"]["after_kpa"] * 1e3, a) < flow else (lo, m)
    return lo


def stem_end(p, T: float) -> float:
    """Celsius at the actuator's end of the stem, from the valve's temperature in Kelvin."""
    d, w, L = p["g"]["valve"]["stem"]
    a = math.pi * (d - w) * w * 1e-6
    m = math.sqrt(10 * math.pi * d / 1e3 / (p["g"]["valve"]["stem_conductivity"] * a))
    return 40 + (T - KC - 40) / math.cosh(m * L / 1e3)


# ---------------------------------------------------------------- solids

def inj_space(p, more=0.0):
    i = p["g"]["injector"]
    P = lambda d: M.injector_axis(p, d)
    return bar(P(20.0), P(i["body"][0] + more), i["body"][1] + 2 * more).union(bar(P(i["body"][0] - 1), P(i["top"][0] + more), i["top"][1] + 2 * more))


def _slot(c, d, L, width, height, back=0.0):
    """Oval bar along (y, z) direction d from c, long way in x."""
    import cadquery as cq
    o = go(c, d, -back)
    return cq.Workplane(cq.Plane(origin=(0, *o), xDir=(1, 0, 0), normal=(0, *d))).slot2D(width, height).extrude(L + back)


def screws(p, n):
    return M.FLANGE[n]


def plate(p, n, f, corner=9.0):
    s, W = M.SIDES[n], p["hd"]["head"]["half_width"]
    w, z0, z1, t = f
    ys = sorted((s * W, s * (W + t)))
    return box(-w / 2, w / 2, *ys, z0, z1).edges("|Y").fillet(corner)


def adapter(p):
    import cadquery as cq
    a, w, g = p["g"]["adapter"], adapter_way(p), p["g"]
    d, x = M.port_bore(p, "intake"), p["vx"]["intake"]
    D = d + 2 * a["wall"]
    W, t = p["hd"]["head"]["half_width"], a["flange"][3]
    three = lambda q, sx: (sx * x, *q)
    s = plate(p, "intake", a["flange"])
    tube = None
    for sx in (1, -1):
        q = bar(three(w["face"], sx), three(w["bend"], sx), D).union(cq.Workplane("XY").sphere(D / 2).translate(three(w["bend"], sx))).union(bar(three(w["bend"], sx), three(w["end"], sx), D))
        tube = q if tube is None else tube.union(q)
    tube = tube.union(_slot(go(w["end"], w["d2"], -a["neck"]), w["d2"], a["neck"], 2 * x + D, D))
    mid = go(w["bend"], w["d2"], 6.0)
    tube = tube.union(_slot(mid, w["d2"], a["second"] - a["neck"] - 4, 2 * x, 9.0))                       # web between the tubes
    tube = tube.cut(box(-80, 80, 0, W, -50, 200))                      # nothing behind the head's face
    b0 = go(w["bend"], w["d2"], a["sensor_at"])
    s = s.union(tube).union(bar((x + d / 2, *b0), (x + D / 2 + 9, *b0), 10.0))
    for sx in (1, -1):
        s = s.cut(bar(three(go(w["face"], w["d"], -20), sx), three(w["bend"], sx), d)).cut(cq.Workplane("XY").sphere(d / 2).translate(three(w["bend"], sx))).cut(bar(three(w["bend"], sx), three(go(w["end"], w["d2"], 1), sx), d))
    s = s.cut(bar((x, *b0), (x + 40, *b0), 3.0)).cut(bar((x + D / 2, *b0), (x + 40, *b0), 4.5))
    for a_, b_ in screws(p, "intake"):
        s = s.cut(bar((a_, W - 1, b_), (a_, W + t + 1, b_), 8.6)).cut(bar((a_, W + t, b_), (a_, W + t + 60, b_), 14.5))
    s = s.cut(inj_space(p, a["injector_gap"]))
    return s


def intake_tank(p):
    import cadquery as cq
    t, a, w = p["g"]["intake_tank"], p["g"]["adapter"], adapter_way(p)
    y, z = tank_center(p)
    Ro, Ri, x0, L = t["outside"] / 2, t["outside"] / 2 - t["wall"], t["from_x"], t["length"]
    cx = lambda r, a_, b_: cq.Workplane("YZ").workplane(offset=a_).center(y, z).circle(r).extrude(b_ - a_)
    s = cx(Ro, x0, x0 + L)
    D, x = M.port_bore(p, "intake") + 2 * a["wall"], p["vx"]["intake"]
    f, sw, sl = t["fit"], t["socket_wall"], t["socket_length"]
    tip = w["end"]
    out = (-w["d2"][0], -w["d2"][1])
    s = s.union(_slot(tip, out, sl, 2 * x + D + 2 * sw, D + 2 * sw, back=4.0).cut(cx(Ri, x0, x0 + L)))
    s = s.cut(cx(Ri, x0 + t["end"], x0 + L - t["end"]))
    s = s.cut(_slot(tip, out, sl + 1, 2 * x + D + 2 * f, D + 2 * f, back=30.0))
    gw, gd = t["groove"]
    for k in (9.0,):                                                  # O-ring
        s = s.cut(_slot(go(tip, out, k), out, gw, 2 * x + D + 2 * f + 2 * gd, D + 2 * f + 2 * gd))
    s = s.cut(bar((x0 + L + 1, y, z), (x0 + L - 30, y, z), 44.8))      # G1 1/2: air in
    for (xx, ang, d) in tank_ports(p):
        q = math.radians(ang)
        n = (math.cos(q), math.sin(q))
        s = s.union(bar((xx, *go((y, z), n, Ri + 1)), (xx, *go((y, z), n, Ro + 14)), d + 14).cut(cx(Ri, x0, x0 + L))).cut(bar((xx, *go((y, z), n, Ri - 5)), (xx, *go((y, z), n, Ro + 15)), d))
    return s


def tank_ports(p) -> list:
    """x, angle from +y, tap drill: relief valve G1, burst... pressure, temperature, drain."""
    return [(420.0, 90.0, 30.3), (250.0, 90.0, 11.8), (320.0, 90.0, 18.6), (600.0, -90.0, 11.8)]


def _merge(p, extra, back=0.0, lead=14.0):
    """Two round bores that become one, along the exhaust's axis; extra: added to every radius."""
    import cadquery as cq
    c, w = p["g"]["collector"], way(p, "exhaust")
    d, x = M.port_bore(p, "exhaust"), p["vx"]["exhaust"]
    pl = lambda L: cq.Plane(origin=(0, *go(w["face"], w["d"], L)), xDir=(1, 0, 0), normal=(0, *w["d"]))
    n, s = c["merge"] - lead, None
    for sx in (1, -1):
        q = cq.Workplane(pl(-back)).center(sx * x, 0).circle(d / 2 + extra).extrude(back + lead)
        q = q.union(cq.Workplane(pl(lead)).center(sx * x, 0).circle(d / 2 + extra).workplane(offset=n).center(-sx * (x - 0.1), 0).circle(c["bore"] / 2 + extra - 0.05).loft(ruled=True))
        s = q if s is None else s.union(q)
    return s


def collector(p):
    import cadquery as cq
    c, w = p["g"]["collector"], way(p, "exhaust")
    W, t = p["hd"]["head"]["half_width"], c["flange"][3]
    A = lambda L: (0, *go(w["face"], w["d"], L))
    L1, L2, b = c["merge"], c["merge"] + c["straight"], c["bore"]
    s = plate(p, "exhaust", c["flange"]).cut(box(-31, 31, -W - 30, -W + 1, 70.5, 90)).union(_merge(p, c["wall"], back=20.0).cut(box(-90, 90, -W, 60, -60, 200))).union(bar(A(L1 - 0.01), A(L2), b + 2 * c["wall"])).union(bar(A(L2 - c["vband"][1]), A(L2), c["vband"][0]))
    nrm = (0, w["d"][1], -w["d"][0])      # square to the axis, upward
    for L, turns in ((c["sensors"][0], (0, 120, 240)), (c["sensors"][1], (0, 90))):
        for a_ in turns:
            q = math.radians(a_)
            v = (math.sin(q), nrm[1] * math.cos(q), nrm[2] * math.cos(q))
            o = A(L)
            P = lambda r: tuple(o[i] + r * v[i] for i in range(3))
            s = s.union(bar(P(b / 2 + 1), P(b / 2 + 16), 18.0))
    s = s.cut(_merge(p, 0.0, back=20.0)).cut(bar(A(L1 - 0.5), A(L2 + 1), b))
    for L, turns, d in ((c["sensors"][0], (0, 120, 240), 8.6), (c["sensors"][1], (0,), 8.6), (c["sensors"][1], (90,), 9.0)):
        for a_ in turns:
            q = math.radians(a_)
            v = (math.sin(q), nrm[1] * math.cos(q), nrm[2] * math.cos(q))
            o = A(L)
            P = lambda r: tuple(o[i] + r * v[i] for i in range(3))
            s = s.cut(bar(P(b / 2 - 4), P(b / 2 + 17), 4.0 if d < 9 else 6.0)).cut(bar(P(b / 2 + 5), P(b / 2 + 17), d))
    for a_, b_ in screws(p, "exhaust"):
        s = s.cut(bar((a_, -W + 1, b_), (a_, -W - t - 1, b_), 9.0))
    return s


def _dish(r, z, up=1):
    """Half of a 2:1 ellipsoid of radius r, flat side at z."""
    import cadquery as cq
    return cq.Workplane("XZ").moveTo(0, 0).lineTo(r, 0).ellipseArc(r, r / 2, 0, 90, sense=1, startAtCurrent=True).close().revolve(360, (0, 0, 0), (0, 1, 0)).mirror("XY") if up < 0 else \
        cq.Workplane("XZ").moveTo(0, 0).lineTo(r, 0).ellipseArc(r, r / 2, 0, 90, sense=1, startAtCurrent=True).close().revolve(360, (0, 0, 0), (0, 1, 0))


BURST = 118.0                                                     # length of its neck, along x and along z


def _vessel(r, h):
    """Closed round body, straight part from -h to 0, dished ends."""
    from parts import cylz
    return cylz(2 * r, -h, 0).union(_dish(r, 0)).union(_dish(r, 0, -1).translate((0, 0, -h)))


def exhaust_tank(p):
    """In its own frame: axis on z, upper end of the straight part at z = 0. Water jacket included."""
    from parts import cylz
    t, at, w, c = p["g"]["exhaust_tank"], exhaust_tank_at(p), exhaust_way(p), p["g"]["collector"]
    ro, h = t["outside"] / 2, t["straight"]
    ri, jo = ro - t["wall"], t["jacket_outside"] / 2
    ji = jo - t["jacket_wall"]
    shift = (-at["x"], -at["y"], -at["top"])
    A = lambda L: tuple(v + s for v, s in zip((0, *go(w["bellows"], w["d"], L)), shift))
    s = _vessel(jo, h).cut(_vessel(ji, h)).union(_vessel(ro, h))
    top = jo / 2 + 60
    s = s.union(bar(A(0), A(t["stub"] + 14), 66.0)).union(cylz(76.0, 0, top)).union(cylz(96.0, top - 14, top))
    s = s.union(bar(A(0), A(c["vband"][1]), c["vband"][0]))
    b0, b1 = (70, 0, 20), (70 + BURST, 0, 20 + BURST)
    s = s.union(bar(b0, b1, 98.0).cut(_vessel(ri, h)))                 # burst disc's neck, DN 80, leaning outward
    s = s.cut(_vessel(ri, h))
    bores = [bar(A(-1), A(t["stub"] + 30), 58.0), cylz(62.0, 0, top - 12), cylz(t["outlet"], 0, top + 1), bar((60, 0, 10), (71 + BURST, 0, 21 + BURST), 82.5)]
    for q in bores:
        s = s.cut(q)
    # thin inner sleeves take the heat; each is welded only at its cool-side end
    s = s.union(bar(A(0), A(t["stub"] + 34), 50.0).cut(bar(A(-1), A(t["stub"] + 40), c["bore"]))).union(bar(A(0), A(4), 60.0).cut(bar(A(-1), A(5), c["bore"])))
    s = s.union(cylz(56.0, -40 + ri / 2, top - 11).cut(cylz(t["outlet"], -80, top + 1)))
    for z, y in ((-h + 20, -1), (-10, -1)):                              # water in low, out high: G1
        s = s.union(bar((0, y * (ji - 1), z), (0, y * (jo + 16), z), 46.0)).cut(bar((0, y * (ji - 6), z), (0, y * (jo + 17), z), 30.3))
    s = s.union(cylz(34.0, -h - jo / 2 - 20, -h - ri / 2 - 1)).cut(cylz(11.8, -h - jo / 2 - 21, -h - ri / 2 + 4))             # drain, G1/4
    s = s.union(bar((-75, 0, 50), (-75, 0, jo / 2 + 34), 34.0).cut(_vessel(ri, h))).cut(bar((-75, 0, 20), (-75, 0, jo / 2 + 35), 16.6))        # oxygen sensor, M18
    for k in range(3):                                                 # feet
        q = math.radians(90 + 120 * k)
        s = s.union(box(jo - 2, jo + 44, -30, 30, -h, -h + 12).union(box(jo - 2, jo + 44, -5, 5, -h, -h + 60)).cut(bar((jo + 27, 17, -h - 1), (jo + 27, 17, -h + 13), 13.5)).rotate((0, 0, 0), (0, 0, 1), math.degrees(q)))
    return s


def valve_body(p):
    """Bore along z, shaft along x."""
    from parts import cylz
    v = p["g"]["valve"]
    D, L = v["body"]
    s = cylz(D, -L / 2, L / 2).union(bar((-D / 2 - 14, 0, 0), (D / 2 + 26, 0, 0), 28.0)).cut(cylz(v["bore"], -L, L))
    i, o, n = v["bushing"]
    s = s.cut(bar((-D / 2 - 8, 0, 0), (D / 2 + 27, 0, 0), v["shaft"] + 1.0)).cut(bar((v["bore"] / 2 + 6, 0, 0), (v["bore"] / 2 + 6 + 2 * n + 1, 0, 0), o)).cut(bar((D / 2 + 6, 0, 0), (D / 2 + 27, 0, 0), o)).cut(bar((-v["bore"] / 2 - 6, 0, 0), (-v["bore"] / 2 - 6 - n, 0, 0), o)).cut(bar((-D / 2 - 6, 0, 0), (-D / 2 - 15, 0, 0), o))
    for k in range(4):
        q = math.radians(45 + 90 * k)
        s = s.cut(cylz(9.0, -L, L, v["bolt_circle"] / 2 * math.cos(q), v["bolt_circle"] / 2 * math.sin(q)))
    for y in (10.0, -10.0):                                            # actuator bracket, M5
        s = s.cut(bar((D / 2 + 27, y, 0), (D / 2 + 15, y, 0), 4.2))
    return s


def valve_disc(p):
    from parts import cylz
    d, t = p["g"]["valve"]["disc"]
    s = cylz(d, -t / 2, t / 2).edges().chamfer(0.5)
    for x in (9.0, -9.0):
        s = s.cut(cylz(4.3, -9, 9, x, 0))
    return s


def valve_shaft(p):
    """Along x; its flat carries the disc, the hollow stem goes to the actuator."""
    v = p["g"]["valve"]
    D, n = v["body"][0], v["shaft"]
    d, t = v["disc"]
    a, b = -D / 2 - 4.0, D / 2 + 34.0
    s = bar((a, 0, 0), (b, 0, 0), n).cut(box(-d / 2 - 0.3, d / 2 + 0.3, -20, 20, -t / 2, 20))
    for x in (9.0, -9.0):
        s = s.cut(bar((x, 0, -9), (x, 0, 0), 3.3))
    return s.cut(bar((b - 12, 0, -9), (b - 12, 0, 9), 3.0))


PARTS = {"intake_adapter": adapter, "intake_tank": intake_tank, "exhaust_collector": collector, "exhaust_tank": exhaust_tank, "back_pressure_valve_body": valve_body, "back_pressure_valve_disc": valve_disc, "back_pressure_valve_shaft": valve_shaft}


def placed(p) -> dict:
    """Everything of the intake and exhaust where it sits, in the head's frame."""
    at, w, b = exhaust_tank_at(p), exhaust_way(p), p["g"]["bellows"]
    t = p["g"]["exhaust_tank"]
    top = t["jacket_outside"] / 4 + 60 + p["g"]["valve"]["body"][1] / 2 + 1.5
    return {"intake adapter": adapter(p), "intake tank": intake_tank(p), "exhaust collector": collector(p), "bellows": bar((0, *w["end"]), (0, *w["bellows"]), b["diameter"]), "exhaust tank": exhaust_tank(p).translate((at["x"], at["y"], at["top"])),
            "back-pressure valve": valve_body(p).rotate((0, 0, 0), (0, 0, 1), 180).translate((at["x"], at["y"], at["top"] + top))}


def engine_parts(p) -> dict:
    cams, f = M.V.cams_at(p), p["fire"]
    down = lambda s: s.translate((0, 0, -f))
    out = {"head": M.head(p), "cam carrier": M.carrier(p), "cam lid": M.lid(p), "block": down(H.block(p)), "crankcase": down(H.case(p)), "front cover": down(H.front_cover(p)), "injector": inj_space(p)}
    for n in cams:
        out[f"{n} cam pulley"] = down(M.cam_pulley(p).translate((0, *cams[n])))
        out[f"{n} end plate"] = down(M.end_plate(p, n).translate((0, *cams[n])))
    d = p["hd"]["cam_drive"]
    B = M.V.belt(p)
    for i, (_, _, q0, q1) in enumerate(B["strands"]):
        a = d["plane"]
        L = math.dist(q0, q1)
        s = box(a - d["belt_width"] / 2, a + d["belt_width"] / 2, 0, L, -3, 3).rotate((0, 0, 0), (1, 0, 0), math.degrees(math.atan2(q1[1] - q0[1], q1[0] - q0[0]))).translate((0, *q0))
        out[f"belt {i + 1}"] = down(s)
    return out


TOUCH = {("intake adapter", "head"), ("exhaust collector", "head"), ("intake tank", "intake adapter"), ("bellows", "exhaust collector"), ("bellows", "exhaust tank"), ("exhaust tank", "back-pressure valve")}


def gaps(p) -> dict:
    """Distance of every new part to the engine and to each other; those that touch by design: shared volume."""
    G, E = placed(p), engine_parts(p)
    out, touch = {}, {}
    names = list(G)
    val = lambda s: s.val()
    for i, a in enumerate(names):
        for b, s in list(E.items()) + [(k, G[k]) for k in names[i + 1:]]:
            if (a, b) in TOUCH or (b, a) in TOUCH:
                touch[(a, b)] = sum(x.Volume() for x in G[a].intersect(s).solids().vals())
            else:
                out[(a, b)] = val(G[a]).distance(val(s))
    return dict(gap=out, touch=touch)


# ---------------------------------------------------------------- checks

def run(p, full: bool = True) -> Report:
    g = p["g"]
    c, t, et, v, sup = g["collector"], g["intake_tank"], g["exhaust_tank"], g["valve"], g["supply"]
    r = Report("Test engine: intake, exhaust and back-pressure valve")
    te = p["cyl"]["test_engine"]
    P = [breathe(p, q) for q in points()]
    for b in P:
        b["cool"] = cool(p, b["gas"], b["t_pipe"], b["q"]["p_ex"])
        b["area"] = throat(p, b["gas"], b["cool"]["out"], b["q"]["p_ex"])
        b["angle"] = angle(p, b["area"])
        b["open"] = pressure_open(p, b["gas"], b["cool"]["out"])
    hot = max(P, key=lambda b: b["gas"] * b["t_pipe"])
    w = g["waves"]
    r.limit("Air per cycle against the cylinder model, tank pressure set for it", max(abs(b["off"]) for b in P) * 100, w["air_error_max"], "%", "max", ".1f")
    r.limit("Exhaust gas left behind against the cylinder model", max(abs(b["residual"][0] - b["residual"][1]) for b in P) * 100, 1.0, "points", "max", ".1f")
    r.limit("Intake tank: pressure swing in a cycle", max(b["ripple"][0] for b in P) * 100, w["ripple_max"], "%", "max", ".1f")
    r.limit("Exhaust tank: pressure swing in a cycle", max(b["ripple"][1] for b in P) * 100, w["ripple_max"], "%", "max", ".1f")
    r.limit("Shop air: pressure needed", max(b["p_tank"] for b in P) / 1e5 + sup["regulator_drop_min_bar"], te["air_supply_bar"], "bar abs", "max", ".2f")
    r.limit("Shop air: flow needed", max(b["air"] for b in P) * 1e3, te["air_supply_g_s"], "g/s")
    r.limit("Relief valve over the highest tank pressure", t["relief_bar"] + 1.013 - max(b["p_tank"] for b in P) / 1e5, 0.15, "bar", "min", ".2f")
    ri = t["outside"] / 2 - t["wall"]
    hoop, flat = t["design_bar"] / 10 * ri / t["wall"], 0.75 * t["design_bar"] / 10 * (ri / t["end"]) ** 2
    r.limit(f"Intake tank: highest stress at {t['design_bar']:.0f} bar gauge, test pressure 1.5 times that", 1.5 * max(hoop, flat) * 1.0, t["yield_mpa"] / 1.5, "MPa")
    ch = [collector_heat(p, b["gas"], b["t_port"]) for b in P]
    r.limit("Collector: wall under its blanket", max(x["wall"] for x in ch) - KC, c["wall_max_c"], "°C")
    r.limit("Collector: flange", max(x["flange"] for x in ch) - KC, c["flange_max_c"], "°C")
    r.limit("Collector: heat its flange gives the head, share of all the head's heat", max(x["into_head"] for x in ch) / 1e3 / p["hd"]["water"]["heat_kw"] * 100, 10, "%", "max", ".0f")
    worst = max(b["q"]["p_ex"] for b in P) * et["explosion_factor"] / 1e6 - 0.101               # MPa gauge
    r.limit("Collector: stress if unburned mixture explodes", worst * (c["bore"] / 2 + c["wall"] / 2) / c["wall"], c["strength_mpa"] / 1.5, "MPa")
    ro = et["outside"] / 2
    r.limit("Exhaust tank: stress if unburned mixture explodes, burst disc shut", worst * (ro - et["wall"] / 2) / et["wall"], et["yield_mpa"] / 1.5, "MPa")
    LD = et["straight"] / et["outside"]
    crush = 2.42 * 190000 * (et["wall"] / et["outside"]) ** 2.5 / (0.91 ** 0.75 * (LD - 0.45 * math.sqrt(et["wall"] / et["outside"]))) * 10
    r.limit("Exhaust tank: water pressure that would crush it, over the water's", crush / et["water_bar"], 5.0, "", "min")
    grow = c["expansion"] * (exhaust_way(p)["length"] - way(p, "exhaust")["inside"]) * (hot["t_port"] - KC)
    r.limit("Hot pipes: growth the bellows takes up", grow, g["bellows"]["travel"] / 2, "mm", "max", ".1f")
    r.limit("Exhaust tank: gas to the valve", max(b["cool"]["out"] for b in P) - KC, v["gas_max_c"], "°C")
    r.limit("Exhaust tank: its water warms by", max(b["cool"]["rise"] for b in P), 10.0, "K", "max", ".1f")
    r.limit("Valve: smallest angle in use", min(b["angle"] for b in P), v["angle"][0], "° from closed", "min")
    r.limit("Valve: largest angle in use", max(b["angle"] for b in P), v["angle"][1], "° from closed")
    r.limit("Valve open: exhaust pressure, share of what the test needs", max(b["open"] / b["q"]["p_ex"] for b in P) * 100, 85, "%")
    d_hot = 17.5e-6 * v["disc"][0] * 300
    r.limit("Valve: disc free all round, 300 K hotter than its body", (v["bore"] - v["disc"][0] - d_hot) / 2, 0.1, "mm", "min", ".2f")
    r.limit("Valve: actuator's end of the stem", stem_end(p, max(b["cool"]["out"] for b in P)), v["actuator_max_c"], "°C")
    load_n = 0.12 * math.pi / 4 * v["bore"] ** 2
    r.limit("Valve: torque of the opening spring over bushing friction", v["spring_nm"] * 1e3 / (0.5 * load_n * v["shaft"] / 2), 3.0, "", "min", ".1f")
    f1 = collector_hz(p)
    r.limit("Collector on the head: natural frequency over twice the crank's, 6,500 rpm", f1 / (2 * 6500 / 60), 1.5, "", "min", ".1f")
    pull = worst * (2 * math.pi / 4 * (M.port_bore(p, "exhaust") + 6) ** 2) / 1e3
    r.limit("Exhaust flange: screw force over the push of an explosion", 4 * c["screw_kn"] / pull, 2.0, "", "min", ".1f")
    if full:
        G = gaps(p)
        still, moving = {k: x for k, x in G["gap"].items() if not ("belt" in k[1] or "pulley" in k[1])}, {k: x for k, x in G["gap"].items() if "belt" in k[1] or "pulley" in k[1]}
        a, b_ = min(still, key=still.get), min(moving, key=moving.get)
        r.limit(f"Closest to anything that stands still ({a[0]}, {a[1]})", still[a], 1.4, "mm", "min", ".1f")
        r.limit(f"Closest to belt and pulleys ({b_[0]}, {b_[1]})", moving[b_], 10, "mm", "min", ".1f")
        r.limit("Parts that touch: shared space", max(G["touch"].values()), 5.0, "mm³")
        r.gaps = G
    V = litres(p)
    r.table(["rpm", "set the intake tank to, bar abs", "exhaust tank, bar abs", "extra air the waves would give at the V8's pressure", "exhaust gas left behind, here and in the model", "gas at the thermocouples, °C", "turbine inlet of the V8 in the model, °C", "gas to the valve, °C", "valve open, °"],
            [[f"{b['q']['rpm']:,.0f}", f"{b['p_tank'] / 1e5:.2f}", f"{b['q']['p_ex'] / 1e5:.2f}", f"{round(b['extra'] * 100):+d} %".replace("+0", "0"), f"{b['residual'][0] * 100:.1f} and {b['residual'][1] * 100:.1f} %", f"{b['t_pipe'] - KC:.0f}", f"{b['q']['t3']:.0f}", f"{b['cool']['out'] - KC:.0f}", f"{b['angle']:.0f}"] for b in P])
    top = max(P, key=lambda b: b["cool"]["heat"])
    r.table(["the stand must give", "value"], [["air", f"{te['air_supply_bar']:.1f} bar, {max(b['air'] for b in P) * 1e3:.0f} g/s, dry to -20 °C dew point, oil free, filtered to 1 µm, {sup['air_c']:.0f} °C"], ["water for the exhaust tank", f"{et['water_l_min']:.0f} L/min at {et['water_c']:.0f} °C; it takes up {top['cool']['heat'] / 1e3:.0f} kW"],
                                               ["exhaust duct", f"{max(b['gas'] for b in P) * 1e3:.0f} g/s at up to {max(b['cool']['out'] for b in P) - KC:.0f} °C, under {v['after_kpa'] - 101.3:.0f} kPa above the room's pressure"]])
    r.table(["also computed", "value"], [["pipe from the valves to the tank: intake, exhaust", f"{adapter_way(p)['length']:.0f} and {exhaust_way(p)['length']:.0f} mm"], ["tanks: intake, exhaust", f"{V['intake']:.0f} and {V['exhaust']:.0f} L"], ["highest pressure in the exhaust port, just after the valves open", f"{max(b['port_peak'] for b in P) / 1e5:.1f} bar abs"],
                                         ["collector's wall, flange", f"{max(x['wall'] for x in ch) - KC:.0f} and {max(x['flange'] for x in ch) - KC:.0f} °C"], ["pressure of an explosion in the exhaust, assumed", f"{worst * 10 + 1:.0f} bar abs"]])
    r.points = P
    return r


def collector_hz(p) -> float:
    """Cantilever with its own mass, and half the bellows on its end."""
    c = p["g"]["collector"]
    L = c["merge"] + c["straight"]
    do, di = c["bore"] + 2 * c["wall"], c["bore"]
    EI = c["modulus"] * math.pi / 64 * (do ** 4 - di ** 4)
    m = c["density"] * math.pi / 4 * (do ** 2 - di ** 2) * 1.35                       # kg/mm with bosses
    end = 0.45
    k = 3 * EI / L ** 3                                                                # N/mm
    return math.sqrt(k * 1e3 / (end + 0.2427 * m * L)) / 2 / math.pi * 0.8             # the flange gives a little


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    p = load()
    code = run(p).finish("hardware/test_engine/gas.py", "docs/test-engine-gas.md", "write" if a.write else "check" if a.check else None)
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
