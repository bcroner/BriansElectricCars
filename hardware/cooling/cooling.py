#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Size the base's radiators: does the engine get its coolant back cool enough?

Air side: louvered fins, heat transfer after Chang and Wang (1997) and friction
after Chang et al. (2000), both roughly +-15 % on their own test data. Coolant
side: Gnielinski in flat tubes. Exchangers: cross flow, both sides unmixed. The
air flow is where ram pressure plus fans equal the losses through opening, core
and exit. No recirculation of hot air, and even flow over each core.

    python3 cooling.py [--write | --check]
"""
from __future__ import annotations

import argparse
import copy
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
from report import Report  # noqa: E402


def load() -> dict:
    with open(os.path.join(HERE, "cooling.toml"), "rb") as f:
        c = tomllib.load(f)
    with open(os.path.join(HERE, "..", "engine_v8", "open_v8.toml"), "rb") as f:
        c["engine"] = tomllib.load(f)
    with open(os.path.join(HERE, "..", "powertrain", "interface.toml"), "rb") as f:
        c["interface"] = tomllib.load(f)["thermal"]
    return c


def zero(fn, lo: float, hi: float) -> float:
    """Root of a function that falls from plus to minus between lo and hi."""
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def effectiveness(ntu: float, ratio: float) -> float:
    """Cross flow, both fluids unmixed."""
    return 1 - math.exp(ntu ** 0.22 / ratio * (math.exp(-ratio * ntu ** 0.78) - 1))


class Core:
    """One radiator core: width along the tubes, height across them, depth along the air."""

    def __init__(self, c: dict, width: float, height: float, depth: float, liquid: str, passes: int = 1):
        self.passes = passes
        self.c, self.W, self.H, self.D, self.liq = c, width, height, depth, c[liquid]
        f, t = c["fin"], c["tube"]
        self.Tp = f["height"] + t["height"]
        self.tubes = int(height / self.Tp)
        self.face = width * height
        self.sigma = f["height"] * (f["pitch"] - f["thickness"]) / (self.Tp * f["pitch"])
        self.fins = 2 * depth * f["height"] / (f["pitch"] * self.Tp)         # air-side area per face area
        self.bare = 2 * depth * (f["pitch"] - f["thickness"]) / (f["pitch"] * self.Tp)

    def air(self, V: float, rho: float) -> tuple[float, float]:
        """Face speed to (heat transfer coefficient, pressure loss)."""
        a, f, t = self.c["air"], self.c["fin"], self.c["tube"]
        Lp, Fp, Fl, d, th = f["louver_pitch"], f["pitch"], f["height"], f["thickness"], f["louver_angle_deg"]
        Ll = f["louver_length_share"] * Fl
        Vc = V / self.sigma
        Re = max(rho * Vc * Lp / a["viscosity"], 100.0)
        j = Re ** -0.49 * (th / 90) ** 0.27 * (Fp / Lp) ** -0.14 * (Fl / Lp) ** -0.29 * (self.D / Lp) ** -0.23 * (Ll / Lp) ** 0.68 * (self.Tp / Lp) ** -0.28 * (d / Lp) ** -0.05
        h = j * rho * Vc * a["cp"] * a["prandtl"] ** (-2 / 3)
        Dh = 4 * Fl * (Fp - d) / (2 * (Fl + Fp - d))
        R = max(Re, 150.0)
        f1 = 4.97 * R ** (0.6049 - 1.064 / th ** 0.2) * math.log((d / Fp) ** 0.5 + 0.9) ** -0.527
        f2 = (Dh / Lp * math.log(0.3 * R)) ** -2.966 * (Fp / Ll) ** (-0.7931 * self.Tp / (self.Tp - t["height"]))
        f3 = (self.Tp / t["height"]) ** -0.0446 * math.log(1.2 + (Lp / Fp) ** 1.4) ** -3.553 * th ** -0.477
        self.f, self.j, self.Re = f1 * f2 * f3, j, Re
        return h, 0.5 * rho * Vc ** 2 * (self.f * (self.fins + self.bare) / self.sigma + 0.5)

    def liquid(self, q: float) -> tuple[float, float]:
        """Coolant flow, m3/s, to (heat transfer coefficient, pressure loss)."""
        w, t = self.liq, self.c["tube"]
        gap = t["height"] - 2 * t["wall"]
        area = self.tubes / self.passes * gap * (self.D - t["height"])
        v, Dh = q / area, 2 * gap
        Re, Pr = w["density"] * v * Dh / w["viscosity"], w["viscosity"] * w["cp"] / w["conductivity"]

        def turbulent(R):
            fd = (0.79 * math.log(R) - 1.64) ** -2
            return (fd / 8) * (R - 1000) * Pr / (1 + 12.7 * math.sqrt(fd / 8) * (Pr ** (2 / 3) - 1)), fd
        if Re < 2300:
            Nu, fd = 7.5, 90 / max(Re, 1)
        elif Re < 4000:                                       # between the two
            s = (Re - 2300) / 1700
            Nu, fd = 7.5 * (1 - s) + turbulent(4000)[0] * s, 90 / 2300 * (1 - s) + turbulent(4000)[1] * s
        else:
            Nu, fd = turbulent(Re)
        self.v = v
        return Nu * w["conductivity"] / Dh, (fd * self.W / Dh + 2.5) * self.passes * 0.5 * w["density"] * v ** 2

    def exchange(self, V: float, rho: float, q: float) -> tuple[float, float, float]:
        """Heat per degree between incoming coolant and incoming air (W/K), and both capacity rates."""
        f, t = self.c["fin"], self.c["tube"]
        ha, _ = self.air(V, rho)
        hw, _ = self.liquid(q)
        m = math.sqrt(2 * ha / (f["conductivity"] * f["thickness"])) * f["height"] / 2
        eta = 1 - self.fins / (self.fins + self.bare) * (1 - math.tanh(m) / m)
        wet = 2 * (self.D - t["height"]) / self.Tp            # coolant-side area per face area
        UA = self.face / (1 / (eta * ha * (self.fins + self.bare)) + t["wall"] / (t["conductivity"] * wet) + 1 / (hw * wet))
        Ca, Cw = rho * V * self.face * self.c["air"]["cp"], q * self.liq["density"] * self.liq["cp"]
        lo, hi = min(Ca, Cw), max(Ca, Cw)
        return lo * effectiveness(UA / lo, lo / hi), Ca, Cw


class ChargeCore(Core):
    """Air-to-air charge-air cooler: the same louvered fins outside, finned tubes inside."""

    def __init__(self, c: dict, width: float, height: float, depth: float):
        c = copy.deepcopy(c)
        c["tube"] = dict(c["charge_tube"])
        super().__init__(c, width, height, depth, "coolant")

    def inside(self, kg_s: float, celsius: float) -> tuple[float, float]:
        """Charge flow to (conductance per degree over the whole core, W/K; pressure loss, Pa)."""
        t, a = self.c["tube"], self.c["air"]
        gap = t["height"] - 2 * t["wall"]
        rho = self.c["engine_needs"]["charge_pressure_pa"] / (287.05 * (celsius + 273.15))
        Dh = 4 * gap * t["fin_pitch"] / (2 * (gap + t["fin_pitch"]))
        area = self.tubes * gap * self.D * 0.95
        v = kg_s / rho / area
        Re = rho * v * Dh / 2.15e-5
        h = 0.023 * Re ** 0.8 * a["prandtl"] ** 0.4 * 0.030 / Dh * t["turbulator_factor"]
        m = math.sqrt(2 * h / (t["conductivity"] * t["fin_thickness"])) * gap / 2
        surface = self.tubes * self.W * 2 * self.D * (1 + gap / t["fin_pitch"] * math.tanh(m) / m)
        return h * surface, (0.316 * Re ** -0.25 * t["turbulator_factor"] ** 1.5 * self.W / Dh + 2.5) * 0.5 * rho * v ** 2

    def cool(self, V: float, rho: float, kg_s: float, hot: float) -> tuple[float, float, float]:
        """(heat per degree between incoming charge and incoming air, air capacity rate, charge pressure loss)."""
        f = self.c["fin"]
        ha, _ = self.air(V, rho)
        m = math.sqrt(2 * ha / (f["conductivity"] * f["thickness"])) * f["height"] / 2
        eta = 1 - self.fins / (self.fins + self.bare) * (1 - math.tanh(m) / m)
        hin, dp = self.inside(kg_s, 0.6 * hot + 20)
        UA = 1 / (1 / (eta * ha * (self.fins + self.bare) * self.face) + 1 / hin)
        Ca, Cc = rho * V * self.face * 1007.0, kg_s * 1010.0
        lo, hi = min(Ca, Cc), max(Ca, Cc)
        return lo * effectiveness(UA / lo, lo / hi), Ca, dp


def density(c: dict, celsius: float) -> float:
    return c["air"]["pressure"] / (287.05 * (celsius + 273.15))


def cores(c: dict, u: dict) -> list:
    size = u["width"], u["height"]
    make = {"engine": lambda d: Core(c, *size, d, "coolant", u["passes"]), "aux": lambda d: Core(c, *size, d, "coolant"), "charge": lambda d: ChargeCore(c, *size, d)}
    return [(k, make[k](u[f"depth_{k}"])) for k in u["layers"]]


def face_speed(c: dict, u: dict, kmh: float, ambient: float, rise: float = 45.0) -> float:
    """Air speed at the core's face. rise: mean heating of the air on its way through."""
    fr, rho = c["front"], density(c, ambient)
    hot = density(c, ambient + rise)
    ram = 0.5 * rho * (kmh / 3.6) ** 2 * (fr["inlet_pressure_share"] - fr["exit_pressure_share"])
    opening = fr["open_area_min_m2"] * u["open_area_share"]
    stack = cores(c, u)
    face = stack[0][1].face

    def spare(V):
        Vo, flow = V * face / opening, V * face
        fan = u["fan_pa"] * max(0.0, 1 - (flow / u["fan_m3_s"]) ** 2)     # beyond its free flow the fan gives nothing; ram flaps open
        core = sum(k.air(V, (rho + hot) / 2)[1] for _, k in stack) * rho / ((rho + hot) / 2) * rho / ((rho + hot) / 2)
        return ram + fan - core - 0.5 * rho * Vo ** 2 * (fr["inlet_loss"] + fr["turn_loss"])
    return zero(spare, 0.05, 40.0)


def split(c: dict, total: float) -> list:
    """Coolant flow through each engine radiator, fed side by side, m3/s, and the pressure they share."""
    units = [(u, dict(cores(c, u))["engine"]) for u in c["unit"]]

    def flow(k, dp):
        return zero(lambda q: dp - k.liquid(q)[1], 1e-6, 0.03)
    dp = zero(lambda p: total - sum(u["count"] * flow(k, p) for u, k in units), 10.0, 5e5)
    return [flow(k, dp) for _, k in units], dp


def engine_heat(c: dict, case: dict) -> float:
    """kW to the engine's coolant."""
    if "engine_share" in case:
        return c["engine"]["coolant_heat_kw"] * case["engine_share"]
    v, car = case["kmh"] / 3.6, c["car"]
    force = car["gross_kg"] * 9.81 * (case["grade"] + car["rolling"]) + 0.5 * density(c, case["ambient_c"]) * car["cda_m2"] * v ** 2
    return force * v / 1e3 / car["driveline_efficiency"] * car["heat_per_brake_kw_part_load"]


def solve(c: dict, case: dict) -> dict:
    Ta, Q = case["ambient_c"], engine_heat(c, case) * 1e3
    rho = density(c, Ta)
    share = min(1.0, Q / 1e3 / c["engine"]["coolant_heat_kw"])
    qs, dp = split(c, c["engine_needs"]["coolant_l_min"] / 6e4)
    e, even = c["engine_needs"], c["front"]["evenness"]
    chargers = sum(u["count"] for u in c["unit"] if "charge" in u["layers"])
    hot = e["charge_air_hot_c"] + (Ta - 25.0) * 1.3
    out = {}
    total = warm = air = 0.0
    for u, q in zip(c["unit"], qs):
        V, T_in, stack = face_speed(c, u, case["kmh"], Ta), Ta, dict(cores(c, u))
        flow = V * stack["engine"].face * rho
        if "charge" in stack:
            m = e["charge_air_kg_s"] * share / chargers
            G, Ca, dpc = stack["charge"].cool(V, rho, m, hot)
            Qc = G * even * (hot - Ta)
            T_in += Qc / Ca
            out.update(charge_air=hot - Qc / (m * 1010.0), charge_kw=Qc * chargers / 1e3, charge_dp_kpa=dpc / 1e3)
        if "aux" in stack:
            T_in += case["aux_kw"] * 1e3 / (flow * c["air"]["cp"])
        k = stack["engine"]
        g = k.exchange(V, rho, q)[0] * even
        total += u["count"] * g
        warm += u["count"] * g * T_in
        air += u["count"] * flow
        out[u["name"]] = dict(V=V, G=g, T_in=T_in, q=q, v=k.v)
    T_out = (Q + warm) / total                                # engine outlet: sum of G (T_out - T_in) = Q
    w = c["coolant"]
    back = T_out - Q / (e["coolant_l_min"] / 6e4 * w["density"] * w["cp"])
    out.update(heat_kw=Q / 1e3, outlet=T_out, back=back, air_kg_s=air, dp_kpa=dp / 1e3, ua=total)
    return out


def footprint(u: dict) -> tuple[float, float, float]:
    """Space one unit takes with tanks and fan, mm: along the car, across it, upright."""
    stack = sum(u[f"depth_{k}"] for k in u["layers"]) + u["depth_fan"] + 0.010
    a = math.radians(u["turn_deg"])
    if a:                                                     # tubes upright, turned about a vertical line
        w = u["height"]
        return 1e3 * (w * math.sin(a) + stack * math.cos(a)), 1e3 * (w * math.cos(a) + stack * math.sin(a)), 1e3 * (u["width"] + 2 * u["tank"])
    return 1e3 * stack, 1e3 * (u["width"] + 2 * u["tank"]), 1e3 * u["height"]


def fan_watts(c: dict, r: dict) -> float:
    total = 0.0
    for u in c["unit"]:
        flow = r[u["name"]]["V"] * cores(c, u)[0][1].face
        total += u["count"] * flow * u["fan_pa"] * max(0.0, 1 - (flow / u["fan_m3_s"]) ** 2)
    return total / c["fans"]["efficiency"]


def metal_kg(c: dict) -> float:
    """Aluminum in the cores, without tanks and fans."""
    f, m = c["fin"], 0.0
    for u in c["unit"]:
        for _, k in cores(c, u):
            t = k.c["tube"]
            solid = (f["height"] * f["thickness"] / f["pitch"] + 2 * t["wall"]) / k.Tp
            if "fin_pitch" in t:
                solid += (t["height"] - 2 * t["wall"]) * t["fin_thickness"] / t["fin_pitch"] / k.Tp
            m += u["count"] * k.face * k.D * solid * 2700
    return m


def held_share(c: dict, case: dict) -> float:
    """Share of full engine power whose heat still lets the coolant return cool enough."""
    case = copy.deepcopy(case)

    def spare(s):
        case["engine_share"] = s
        return c["interface"]["coolant_return_max_c"] - solve(c, case)["back"]
    return zero(spare, 0.1, 2.0)


def draw(c: dict, path: str) -> None:
    """Layout from above and from the front."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Rectangle
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.1), gridspec_kw={"width_ratios": [1, 1.55]})
    colors = {"engine": "#c8553d", "charge": "#4a90c2", "aux": "#8fb26a", "fan": "#b5b9c0"}
    names = {"engine": "engine coolant", "charge": "charge air", "aux": "air conditioning, motor", "fan": "fans"}
    for u in c["unit"]:
        an = math.radians(u["turn_deg"])
        for side in ((1,) if u["count"] == 1 else (1, -1)):
            lo, hi = u["box_min"], u["box_max"]
            cx, cy = (lo[0] + hi[0]) / 2, side * (lo[1] + hi[1]) / 2
            span = 1e3 * (u["height"] if an else u["width"])
            parts = [(k, 1e3 * u[f"depth_{k}"]) for k in u["layers"]] + [("fan", 1e3 * u["depth_fan"])]
            d = -sum(x for _, x in parts) / 2
            for k, t in parts:
                pts = []
                for s, w in ((d, -span / 2), (d + t, -span / 2), (d + t, span / 2), (d, span / 2)):
                    x, y = s * math.cos(an) - w * math.sin(an), s * math.sin(an) + w * math.cos(an)
                    pts.append((side * (cy * side + y), cx + x))
                a.add_patch(Polygon(pts, facecolor=colors[k], edgecolor="white", lw=0.5))
                d += t
            wide = (hi[1] - lo[1]) if an else span
            tall = 1e3 * (u["width"] if an else u["height"])
            zc = (lo[2] + hi[2]) / 2
            b.add_patch(Rectangle((cy - wide / 2, zc - tall / 2), wide, tall, facecolor=colors["charge" if an else "engine"], edgecolor="none"))
    gray = dict(facecolor="none", edgecolor="#444444", lw=1.2)
    a.add_patch(Rectangle((-760, -880), 1520, 80, **gray)); a.text(0, -840, "bumper beam", ha="center", va="center", fontsize=8)
    a.add_patch(Rectangle((-355, -470), 710, 170, **gray)); a.text(0, -385, "engine", ha="center", va="center", fontsize=8)
    for s in (1, -1):
        a.add_patch(Rectangle((s * 377 - 45, -800), 90, 500, **gray))
        b.add_patch(Rectangle((s * 377 - 45, 395), 90, 115, **gray))
        b.text(s * 377, 452, "rail", ha="center", va="center", fontsize=8)
    b.add_patch(Rectangle((-700, 300), 1400, 460, facecolor="none", edgecolor="#444444", lw=1, ls="--"))
    b.text(0, 772, "zone for the body's cooling openings", ha="center", va="bottom", fontsize=8)
    for k in names:
        a.plot([], [], "s", color=colors[k], label=names[k])
    a.set(xlim=(-800, 800), ylim=(-280, -900), aspect="equal", title="From above, front at the top")
    b.set(xlim=(-800, 800), ylim=(200, 820), aspect="equal", title="From the front")
    for ax in (a, b):
        ax.set_axis_off(); ax.title.set_fontsize(10)
    fig.legend(*a.get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, -0.04), ncols=4, frameon=False, fontsize=9)
    fig.savefig(path, dpi=160, bbox_inches="tight"); plt.close(fig)


def run(c: dict) -> Report:
    r = Report("Cooling: engine radiators and charge-air coolers")
    e = c["engine_needs"]
    rows, res = [], {}
    for case in c["case"]:
        x = res[case["name"]] = solve(c, case)
        if not case.get("brief"):
            r.limit(f"{case['name']}: coolant back to the engine", x["back"], c["interface"]["coolant_return_max_c"], "°C")
        if case.get("charge_check"):
            r.limit(f"{case['name']}: charge air", x["charge_air"], e["intake_air_c"], "°C")
        rows.append([case["name"], f"{x['heat_kw']:.0f}", f"{x['back']:.0f}", f"{x['outlet']:.0f}", f"{x['charge_air']:.0f}", f"{x['air_kg_s']:.1f}", f"{fan_watts(c, x):,.0f}"])
    any_ = next(iter(res.values()))
    r.limit("Coolant pressure loss, radiators and hoses", any_["dp_kpa"] + c["coolant"]["hoses_kpa"], c["interface"]["coolant_external_drop_kpa"], "kPa")
    r.limit("Charge-air pressure loss in the coolers", max(x["charge_dp_kpa"] for x in res.values()), e["charge_drop_max_kpa"], "kPa", "max", ".1f")
    r.limit("Electric power for the fans", max(fan_watts(c, x) for x in res.values()), c["fans"]["power_max_w"], "W")
    with open(os.path.join(HERE, "..", "bmis", "hardpoints.toml"), "rb") as f:
        bmis = tomllib.load(f)
    zone, asked = bmis["cooling_inlet"], bmis["limits"]["cooling_inlet_open_area_min_m2"]
    r.limit("Open area used here, of what BMIS asks of the body", c["front"]["open_area_min_m2"], asked, "m²", "max", ".2f")
    beam = c["front"]["beam_height_mm"]
    free = 2 * zone["y_abs_max"] * (zone["z"][1] - zone["z"][0] - beam) / 1e6
    r.limit("Room in the opening zone above and below the bumper beam", free, asked, "m²", "min", ".2f")
    for u in c["unit"]:
        for name, need, k in zip(("length", "width", "height"), footprint(u), range(3)):
            r.limit(f"{u['name'].capitalize()} unit: {name}, with fan and tanks", need, u["box_max"][k] - u["box_min"][k], "mm")
    r.table(["case", "engine heat, kW", "coolant back, °C", "coolant out, °C", "charge air, °C", "cooling air, kg/s", "fans, W"], rows)
    hold = next(q for q in c["case"] if q.get("engine_share") == 1.0 and q.get("brief"))
    r.table(["also computed", "value"], [[f"Share of full engine power that can be held at {hold['kmh']:.0f} km/h, {hold['ambient_c']:.0f} °C", f"{min(1.0, held_share(c, hold)) * 100:.0f} %"],
                                         ["Aluminum in all the cores", f"{metal_kg(c):.0f} kg"]])
    worst = max((q for q in c["case"] if not q.get("brief")), key=lambda q: res[q["name"]]["back"])

    def what_if(change):
        d = copy.deepcopy(c); change(d)
        return f"{solve(d, worst)['back']:.0f} °C"
    r.table([f"what could go wrong ({worst['name'].split(',')[0].lower()})", "coolant back"], [
        ["as designed", f"{res[worst['name']]['back']:.0f} °C"],
        ["radiators move 15 % less heat", what_if(lambda d: d["front"].update(evenness=d["front"]["evenness"] * 0.85))],
        ["duct losses twice as high", what_if(lambda d: d["front"].update(turn_loss=2 * d["front"]["turn_loss"], inlet_loss=2 * d["front"]["inlet_loss"]))],
        ["opening of 0.26 m², as BMIS asked before", what_if(lambda d: d["front"].update(open_area_min_m2=0.26))],
        ["fans off", what_if(lambda d: [u.update(fan_pa=0.0) for u in d["unit"]])],
        ["engine at 75 % of its full heat instead of 65 %", what_if(lambda d: worst.update(engine_share=0.75))]])
    worst["engine_share"] = 0.65
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="refresh the document and the picture")
    ap.add_argument("--check", action="store_true", help="fail if the document is out of date")
    a = ap.parse_args()
    c = load()
    if a.write:
        draw(c, os.path.join(HERE, "out", "cooling_layout.png"))
    return run(c).finish("hardware/cooling/cooling.py", "docs/cooling.md", "write" if a.write else "check" if a.check else None)


if __name__ == "__main__":
    sys.exit(main())
