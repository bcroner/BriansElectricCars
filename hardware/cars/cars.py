#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The sports sedan and the hybrid supercar: do their parts fit, and how fast, safe and cool are they?

    python3 cars.py [--write | --check] [--cad]

Both cars run through the SUV base's own calculators for the crash structure,
brakes, suspension and cooling, with their own sizes and masses. The launch
model is first tried on two production cars whose times are published.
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
HW = os.path.join(HERE, "..")
for d in ("common", "brakes", "cooling", "gearbox", "safety_cell", "suspension"):
    sys.path.insert(0, os.path.join(HW, d))
import brakes  # noqa: E402
import cooling  # noqa: E402
import gearbox  # noqa: E402
import safety_cell  # noqa: E402
import suspension  # noqa: E402
from report import Report  # noqa: E402

G, RHO, MPH = 9.80665, 1.2, 0.44704


def toml(*path) -> dict:
    with open(os.path.join(*path), "rb") as f:
        return tomllib.load(f)


def engine_curve() -> tuple[list, list]:
    """The V8's torque curve, read from the results in docs/engine.md."""
    rpm, nm = [], []
    with open(os.path.join(HW, "..", "docs", "engine.md"), encoding="utf-8") as f:
        for line in f:
            x = [s.strip().replace(",", "") for s in line.strip().strip("|").split("|")]
            if len(x) == 10 and x[0].isdigit():
                rpm.append(float(x[0])); nm.append(float(x[1]))
    return rpm + [7000.0], nm + [nm[-1] * 0.88]


def radius(t: list) -> float:
    """Tire radius, m: width, height share, rim inches."""
    return (t[2] * 25.4 / 2 + t[0] * t[1]) / 1000


def load(name: str) -> dict:
    c = toml(HERE, f"{name}.toml")
    c["key"], c["cellmodel"] = name, toml(HERE, c["cell"])
    c["cellreport"] = safety_cell.run(c["cellmodel"])
    for m in c["mass"]:
        if not m["kg"]:
            m["kg"] = round(c["cellreport"].values["mass"])
    c["curb"] = sum(m["kg"] for m in c["mass"])
    c["cog"] = [sum(m["kg"] * m[k] for m in c["mass"]) / c["curb"] for k in "xz"]
    k, x, z = c["load"]["driver"]
    c["m"] = c["curb"] + k
    c["cx"], c["cz"] = (c["curb"] * c["cog"][0] + k * x) / c["m"], (c["curb"] * c["cog"][1] + k * z) / c["m"]
    c["curve"] = engine_curve()
    d = c["drive"]
    if d["kind"] == "coupled":
        gears = [g for g in gearbox.run(gearbox.load()).gears if g["ratio"] > 0]
        d["ratios"], d["gear_eff"] = [g["ratio"] for g in gears], [g["efficiency"] for g in gears]
    else:
        d["ratios"] = spread(d["first"], d["last"], d["gears"])
        d["gear_eff"] = [0.985] * d["gears"]
    return c


def spread(first: float, last: float, n: int) -> list:
    """Gear ratios whose steps shrink evenly toward the top."""
    q = np.linspace(1.18, 0.82, n - 1)
    step = np.log(first / last) * q / q.sum()
    return [first * math.exp(-s) for s in np.r_[0, np.cumsum(step)]]


# --- how fast -------------------------------------------------------------------------------------

def push(c: dict, u: float, i: int) -> tuple[float, float]:
    """Force (N) the drive can put on the rear, or on all wheels if coupled, and on the front, in gear i at speed u."""
    d, w = c["drive"], u / radius(c["tire"]["rear"])
    total = d["ratios"][i] * d["final_drive"]
    rpm = w * total * 30 / math.pi
    if rpm > d["rpm_max"]:
        return -1.0, 0.0
    at = max(rpm, d["launch_rpm"])                                    # the clutch slips below this
    wi = at * math.pi / 30
    tq, r = float(np.interp(at, *c["curve"])), radius(c["tire"]["rear"])
    if d["kind"] == "coupled":
        tq = min(tq + min(d["motor_nm"], d["motor_kw"] * 1e3 / max(rpm * math.pi / 30, 1)), d["input_max_nm"], d["combined_max_kw"] * 1e3 / wi)
        return tq * total * d["gear_eff"][i] * d["efficiency"] / r, 0.0
    rf = radius(c["tire"]["front"])
    wm = u / rf * d["front_ratio"]
    spent = min(2 * d["front_motor_nm"] * wm, 2e3 * d["front_motor_kw"], 0.93e3 * c["battery"]["power_kw"])
    front = min(2 * d["front_motor_nm"], spent / max(wm, 1)) * d["front_ratio"] * d["front_efficiency"] / rf
    if wm * 30 / math.pi > d["front_motor_rpm_max"]:
        front = spent = 0.0
    left = max(0.93e3 * c["battery"]["power_kw"] - spent, 0.0)
    tq += min(d["rear_motor_nm"] * d["rear_motor_ratio"], min(d["rear_motor_kw"] * 1e3, left) / wi)
    return min(tq, d["input_max_nm"]) * total * d["gear_eff"][i] * d["efficiency"] / r, front


def run_up(c: dict, stops: list, dt: float = 0.002, limit: float = 80.0) -> dict:
    """Time (s) from standstill to each speed (m/s), and to 402 m, on a level road."""
    d, tire, a = c["drive"], c["tire"], c["air"]
    m, L, h, W = c["m"], c["size"]["wheelbase"], c["cz"], c["m"] * G
    static_f = 1 - c["cx"] / L
    u = t = s = acc = 0.0
    gear, dip, out, todo = 0, -1.0, {}, sorted(stops)
    while (todo or "quarter" not in out) and t < limit:
        opts = [push(c, u, i) for i in range(len(d["ratios"]))]
        best = max(range(len(opts)), key=lambda i: opts[i][0])
        if opts[gear][0] < 0 or (best > gear and opts[best][0] > 1.02 * opts[gear][0]):
            gear, dip = best, t + d["shift_s"]
        rear, front = opts[gear]
        rear *= (0.5 if t < dip else 1.0) * min(1.0, t / d["torque_build_s"] + 0.3)
        lift = 0.5 * RHO * a["cla"] * u * u
        Ff = W * static_f - m * acc * h / L + lift * a["cla_front_share"]
        Fr = W * (1 - static_f) + m * acc * h / L + lift * (1 - a["cla_front_share"])
        if d["kind"] == "coupled":
            f = min(rear, 0.97 * tire["grip"] * (Ff + Fr))
        else:
            f = min(rear, tire["grip"] * Fr) + min(front, tire["grip"] * max(Ff, 0))
        new = (f - 0.5 * RHO * a["cda"] * u * u - tire["rolling"] * (W + lift)) / (m * 1.04)
        acc += (new - acc) * dt / 0.03                                 # the weight moves back over a few hundredths of a second
        if new <= 0:
            break
        u += new * dt; s += u * dt; t += dt
        if "quarter" not in out and s >= 402.336:
            out["quarter"] = (t, u)
        while todo and u >= todo[0]:
            out[todo.pop(0)] = t
    return out


def top_speed(c: dict) -> float:
    """Highest steady speed, m/s, on the engine alone (the battery would run out)."""
    d, r = c["drive"], radius(c["tire"]["rear"])
    best = 0.0
    for i, k in enumerate(d["ratios"]):
        for u in np.arange(40, 130, 0.1):
            rpm = u / r * k * d["final_drive"] * 30 / math.pi
            if rpm > d["rpm_max"]:
                break
            f = np.interp(rpm, *c["curve"]) * k * d["final_drive"] * d["gear_eff"][i] * d["efficiency"] / r
            if f >= 0.5 * RHO * c["air"]["cda"] * u * u + c["tire"]["rolling"] * 1.3 * c["m"] * G:
                best = max(best, float(u))
    return best


def combined_kw(c: dict) -> float:
    d, b = c["drive"], c["battery"]["power_kw"] * 0.93
    engine = max(n * t for n, t in zip(*c["curve"])) * math.pi / 30 / 1e3
    electric = d["motor_kw"] if d["kind"] == "coupled" else 2 * d["front_motor_kw"] + d["rear_motor_kw"]
    if d["kind"] == "coupled":
        top = max(min(np.interp(n, *c["curve"]) + min(d["motor_nm"], d["motor_kw"] * 3e4 / math.pi / n), d["input_max_nm"]) * n * math.pi / 3e4 for n in range(3000, 7000, 50))
        return min(top, d["combined_max_kw"])
    return engine + min(electric, b)


def side_g(c: dict, kmh: float) -> float:
    """Steady cornering, average of both axles, with downforce."""
    u = kmh / 3.6
    return c["tire"]["grip_side"] * (1 + 0.5 * RHO * c["air"]["cla"] * u * u / (c["m"] * G))


def stop_m(c: dict, kmh: float) -> float:
    """Dry stop with the brakes at the tires' limit, from the moment they bite."""
    u, s, dt = kmh / 3.6, 0.0, 0.002
    a, W = c["air"], c["m"] * G
    while u > 0:
        q = 0.5 * RHO * u * u
        u -= (0.95 * c["tire"].get("grip_stop", c["tire"]["grip"]) * (W + q * a["cla"]) + q * a["cda"]) / c["m"] * dt
        s += max(u, 0) * dt
    return s


def electric_miles(c: dict, mph: float = 65.0) -> float:
    u = mph * MPH
    p = (0.5 * RHO * c["air"]["cda"] * u ** 3 + 0.009 * c["m"] * G * u) / 0.86 + 500
    return c["battery"]["usable_kwh"] * 1e3 / p * mph


# --- the SUV base's calculators on these cars -----------------------------------------------------

def brake_setup(c: dict) -> dict:
    b, s, r = toml(HW, "brakes", "brakes.toml"), c["brakes"], radius(c["tire"]["front"])
    gross = c["load"]["gross_kg"]
    b["vehicle"].update(mass_kg=gross, cog_x_mm=c["cx"], cog_z_mm=c["cz"], wheelbase_mm=c["size"]["wheelbase"], tire_radius_mm=max(r, radius(c["tire"]["rear"])) * 1000,
                        top_speed_mph=c["top"] / MPH, cda_m2=c["air"]["cda"], tire_grip=c["tire"]["grip"], regen_power_kw=min(c["battery"]["power_kw"], 160.0))
    b["front"]["disc_od"], b["rear"]["disc_od"] = s["front_disc"], s["rear_disc"]
    b["system"].update(rim_inner_radius_mm=s["rim_inner_radius_mm"], wheel_in=s["wheel_in"])
    b["target"]["decel_g"] = 1.15
    return b


def suspension_setup(c: dict) -> dict:
    s, q = suspension.load(), c["suspension"]
    for n in ("front", "rear"):
        mv = np.array(q[n])
        for link in s[n]["link"].values():
            for p in link:
                p[:] = [float(v) for v in np.array(p) + mv]
        s[n]["wheel_center"] = [float(v) for v in np.array(s[n]["wheel_center"]) + mv]
        s["ride"][f"frequency_{n}_hz"] = q[f"frequency_{n}_hz"]
    s["ride"]["roll_target_deg_per_g"] = q["roll_deg_per_g"]
    s["cell"] = c["cellmodel"]
    s["vehicle"].update(mass_kg=c["m"] + 75, gross_kg=c["load"]["gross_kg"], front_share=1 - c["cx"] / c["size"]["wheelbase"], cog_z_mm=c["cz"], wheelbase_mm=c["size"]["wheelbase"],
                        track_mm=(c["size"]["track_front"] + c["size"]["track_rear"]) / 2, tire_radius_mm=s["front"]["wheel_center"][2])
    return s


def tire_to_rail(c: dict, r: Report) -> float:
    """Closest the front tire comes to the crash rail over all steering and travel, mm."""
    k, (lo, hi) = r.k["front"], suspension.clearance_boxes(c["cellmodel"])["front"]
    R, half = radius(c["tire"]["front"]) * 1000, c["tire"]["front"][0] / 2
    best = 1e9
    for z in (-110, -60, 0, 45, 90):
        for rack in np.linspace(-r.lock, r.lock, 9):
            p = k.reach(z, rack)
            for a in np.radians(np.arange(0, 360, 10)):
                for s in np.linspace(-half, half, 5):
                    for f in (0.8, 1.0):
                        q = p["center"] + p["R"] @ np.array([f * R * math.cos(a), s, f * R * math.sin(a)])
                        best = min(best, float(np.linalg.norm(np.maximum(np.maximum(lo - q, q - hi), 0))))
    return best


def cooling_setup(c: dict) -> dict:
    k = cooling.load()
    k["car"].update(gross_kg=c["load"]["gross_kg"], cda_m2=c["air"]["cda"])
    if "cooling" in c:
        k["unit"] = c["cooling"]["unit"]
        k["coolant"]["hoses_kpa"], k["front"]["open_area_min_m2"] = c["cooling"]["hoses_kpa"], c["cooling"]["open_area_m2"]
    k["case"][0]["kmh"] = c["top"] * 3.6
    k["case"][1]["kmh"] = 170.0 if c["drive"]["kind"] == "split" else 155.0
    return k


# --- the transaxle and what fits where ------------------------------------------------------------

def transaxle(c: dict) -> dict:
    """First sizes of the supercar's 8-speed dual-clutch transaxle, and where they put the engine."""
    d, t, L = c["drive"], c["transaxle"], c["size"]["wheelbase"]
    ring = lambda o, i: t["clutch_faces"] * t["friction"] * t["clutch_pressure_mpa"] * 1e6 * 2 * math.pi / 3 * ((o / 1e3) ** 3 - (i / 1e3) ** 3)
    stress = []
    r = radius(c["tire"]["rear"])
    grip = c["tire"]["grip"] * (c["m"] * G * c["cx"] / L + c["m"] * c["tire"]["grip"] * G * c["cz"] / L) * r        # the most the rear tires can take, Nm
    for i, k in enumerate(d["ratios"]):
        tq = min(d["input_max_nm"], grip / (k * d["final_drive"]))
        d1 = 2 * t["center_distance"] / (1 + k)
        d2 = 2 * t["center_distance"] - d1
        small = min(d1, d2)
        ft = 2000 * tq / d1 * t["dynamic_factor"]
        stress.append((190 * 2.4 * math.sqrt(ft / t["face_width"] * (1 / d1 + 1 / d2)), tq, small))
    crank = c["size"]["ground_clearance"] + t["belly"] + t["bell_radius"]
    flange = L - t["clutch_housing_length"] - t["ring_gear_radius"] - 2 * t["gap"]
    tail = L + t["ring_gear_radius"] + 2 * t["gap"] + t["planes"] * t["face_width"] + t["synchronizers"] * t["synchronizer"] + t["bearings_and_motor_gear"]
    return dict(clutch=min(ring(*t["clutch_outer"]), ring(*t["clutch_inner"])), stress=stress, crank=crank, half=crank + t["half_shaft_drop"], flange=flange, tail=tail,
                need=t["input_shaft_radius"] + t["differential_neck_radius"] + t["gap"], engine_front=flange - ENGINE_LENGTH)


V8 = dict(x0=-276.0, x1=230.0, low=88.0, top=380.0, half=324.0, crank=470.0)      # the open V8's CAD: ends, and heights and half width about the crank line
ENGINE_LENGTH = V8["x1"] - V8["x0"]


def tank_litres(c: dict) -> float:
    f = c["fuel"]
    if "boxes" in f:
        v = sum(np.prod([hi - lo for lo, hi in x]) for x in f["boxes"])
    else:
        p = np.array(f["profile"])
        q = np.roll(p, -1, 0)
        v = abs(np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1])) / 2 * 2 * f["half_width"]
    return v / 1e6 * f["usable_share"]


def package(c: dict, r: Report) -> dict:
    z, b = c["size"], c["battery"]
    vol = sum(np.prod([hi - lo for lo, hi in x]) for x in b["boxes"]) / 1e6
    r.limit("Battery energy for the space it gets", b["gross_kwh"] / vol, b["kwh_per_litre_max"], "kWh per litre", "max", ".2f")
    if c["drive"]["kind"] == "coupled":
        drop = c["drive"]["powertrain_drop"]
        lowest = 215.0 - drop
        r.limit("Sump above the ground", lowest, z["ground_clearance"], "mm", "min")
        cell = c["cellmodel"]["node"]
        r.limit("Roof rail above the floor, front seats", cell["b_top"][2] - z["ground_clearance"] - 30, 1200, "mm", "min")
        r.limit("Trunk: battery's end to the rear bumper beam", cell["rear_rail_end"][0] - b["boxes"][0][0][1], 450, "mm", "min")
        r.limit("Fuel tank space", tank_litres(c), c["fuel"]["litres"], "L", "min")
        return dict(engine=(V8["x0"], V8["x1"]), crank=V8["crank"] - drop)
    t, x, k = c["transaxle"], transaxle(c), c["cabin"]
    r.limit("Transaxle: weaker clutch's torque over the engine's, with margin", x["clutch"] / (t["clutch_margin"] * 820), 1.0, "", "min", ".2f")
    r.limit("Transaxle: tooth contact stress, first gear", x["stress"][0][0], t["contact_limit_first_mpa"], "MPa")
    r.limit("Transaxle: tooth contact stress, other gears", max(s[0] for s in x["stress"][1:]), t["contact_limit_mpa"], "MPa")
    r.limit("Half-shafts above the input shaft, center to center", t["half_shaft_drop"], x["need"], "mm", "min")
    wheel = radius(c["tire"]["rear"]) * 1000 - 5
    span = c["size"]["track_rear"] / 2 - 300
    r.limit("Rear half-shaft angle", math.degrees(math.atan(abs(wheel - x["half"]) / span)), 4.0, "°", "max", ".1f")
    r.limit("Crankshaft's sweep above the dry sump's floor", x["crank"] - V8["low"] - z["ground_clearance"] - t["belly"], 20, "mm", "min")
    hip = k["heel_x"] + k["hip_to_heel"]
    a = math.radians(k["recline_deg"])
    head = (hip + k["torso"] * math.sin(a), k["floor_z"] + k["hip_above_floor"] + k["torso"] * math.cos(a))
    back = head[0] + k["head_radius"]
    r.limit("Engine to the back of the driver's head", x["engine_front"] - back, 60, "mm", "min")
    r.limit("Engine to the fuel tank", x["engine_front"] - max(p[0] for p in c["fuel"]["profile"]), 60, "mm", "min")
    r.limit("Fuel tank space", tank_litres(c), c["fuel"]["litres"], "L", "min")
    r.limit("Helmet to the roof's outside", z["height"] - head[1] - k["head_radius"], 45, "mm", "min")
    rail = c["cellmodel"]["node"]["rear_rail_front"]
    r.limit("Engine to the rear rails, each side", rail[1] - 50 - V8["half"], 25, "mm", "min")
    r.limit("Rear crush space behind the transaxle", z["rear_end"] - x["tail"], c["cellmodel"]["rear_crash"]["crush_mm"], "mm", "min")
    x.update(engine=(x["engine_front"], x["flange"]), head=head, hip=(hip, k["floor_z"] + k["hip_above_floor"]))
    return x


# --- two production cars, to see how far the launch model can be trusted ---------------------------

def rivals(sedan: dict, coupe: dict) -> list:
    p = copy.deepcopy(sedan)                                          # Porsche Panamera Turbo S E-Hybrid
    p.update(m=2365.0 + 75, cx=2950 * 0.51, cz=540.0, curve=([1500, 2300, 4500, 5500, 6000, 6800], [700, 800, 800, 766, 702, 600]))
    p["size"]["wheelbase"] = 2950.0
    p["drive"].update(motor_kw=140.0, input_max_nm=1000.0, combined_max_kw=575.0, efficiency=0.90)
    p["air"].update(cda=0.70, cla=0.1)
    t = copy.deepcopy(coupe)                                          # Lamborghini Temerario
    t.update(m=1690.0 + 120 + 75, cx=2658 * 0.566, cz=440.0, curve=([1500, 3000, 4000, 7000, 9000, 9750, 10000], [350, 650, 730, 730, 624, 576, 540]))
    t["size"]["wheelbase"] = 2658.0
    t["drive"].update(rpm_max=10000.0, final_drive=5.1, front_motor_nm=170.0, rear_motor_nm=0.0, input_max_nm=900.0)
    t["battery"]["power_kw"] = 97.0
    t["air"].update(cda=0.75, cla=0.6)
    f = copy.deepcopy(t)                                              # Ferrari 849 Testarossa
    f.update(m=1570.0 + 120 + 75, cx=2650 * 0.55, curve=([1500, 3000, 4500, 6500, 7500, 8300], [400, 650, 842 * 0.95, 842, 777, 690]))
    f["size"]["wheelbase"] = 2650.0
    f["drive"].update(rpm_max=8300.0, final_drive=4.2, input_max_nm=950.0)
    f["battery"]["power_kw"] = 174.0
    f["air"].update(cla=415 * G / (0.5 * RHO * (250 / 3.6) ** 2))
    v100, v160, v200 = 100 / 3.6, 160 / 3.6, 200 / 3.6
    a, b, e = run_up(p, [v100, v160]), run_up(t, [v100]), run_up(f, [v100, v200])
    return [["Porsche Panamera Turbo S E-Hybrid", "0 to 100 km/h", 2.9, a[v100]], ["Porsche Panamera Turbo S E-Hybrid", "0 to 160 km/h", 6.5, a[v160]],
            ["Lamborghini Temerario", "0 to 100 km/h", 2.7, b[v100]], ["Lamborghini Temerario", "100 to 0 km/h, meters", 32.0, stop_m(t, 100)],
            ["Ferrari 849 Testarossa", "0 to 100 km/h", 2.3, e[v100]], ["Ferrari 849 Testarossa", "0 to 200 km/h", 6.35, e[v200]]]


# --- report ---------------------------------------------------------------------------------------

def study(c: dict) -> Report:
    r = Report(f"{c['name']}, first-order checks")
    t = c["target"]
    c["top"] = top_speed(c)
    go = run_up(c, [60 * MPH, 100 / 3.6, 100 * MPH, 200 / 3.6])
    hp = combined_kw(c) / 0.745700
    share = 1 - c["cx"] / c["size"]["wheelbase"]
    r.limit("Engine and motors together", hp, t["combined_hp"] - 0.5, "hp", "min")
    r.limit("0 to 60 mph", go[60 * MPH], t["mph60_s"], "s", "max", ".2f")
    r.limit("0 to 200 km/h (124 mph)", go[200 / 3.6], t["kmh200_s"], "s", "max", ".1f")
    r.limit("Top speed on the engine alone", c["top"] / MPH, t["top_mph"], "mph", "min")
    r.limit("Stop from 100 km/h, brakes at the tires' limit", stop_m(c, 100), t["stop_100_m"], "m", "max", ".1f")
    r.limit("Electric range at a steady 65 mph", electric_miles(c), t["electric_miles"], "miles", "min")
    r.limit("Curb mass, full tank, with body module", c["curb"], t["curb_kg"], "kg")
    r.limit("Weight on the front wheels, at least", share * 100, t["front_share"][0] * 100, "%", "min", ".1f")
    r.limit("Weight on the front wheels, at most", share * 100, t["front_share"][1] * 100, "%", "max", ".1f")
    c["place"] = package(c, r)

    back = "battery" if c["drive"]["kind"] == "coupled" else "transaxle"
    r.rows += [(a.replace("the battery", f"the {back}").replace("Front: rail behind the engine", "Front: rail behind the crush zone"), *rest) for a, *rest in c["cellreport"].rows]

    s = suspension.run(suspension_setup(c))
    r.rows += [x for x in s.rows if "air spring" not in x[0]]
    c["sus"] = s
    r.limit("Front tire to the crash rail, all steering and travel", tire_to_rail(c, s), 15, "mm", "min")
    r.rows += [x for x in brakes.run(brake_setup(c)).rows if not x[0].startswith("Iron") and x[0] != "Stop from 100 km/h"]

    k = cooling_setup(c)
    for case in k["case"]:
        q = cooling.solve(k, case)
        if not case.get("brief"):
            r.limit(f"{case['name']}: coolant back to the engine", q["back"], k["interface"]["coolant_return_max_c"], "°C")
        if case.get("charge_check"):
            r.limit(f"{case['name']}: charge air", q["charge_air"], k["engine_needs"]["intake_air_c"], "°C")
    r.limit("Coolant pressure loss, radiators and hoses", q["dp_kpa"] + k["coolant"]["hoses_kpa"], k["interface"]["coolant_external_drop_kpa"], "kPa")
    if "cooling" in c:
        for u in k["unit"]:
            for name, need, i in zip(("length", "width", "height"), cooling.footprint(u), range(3)):
                r.limit(f"{u['name'].capitalize()} cooler: {name}, with fan and tanks", need, u["box_max"][i] - u["box_min"][i], "mm")

    r.table(["result", "value"], [
        ["0 to 100 km/h", f"{go[100 / 3.6]:.2f} s"], ["0 to 100 mph", f"{go[100 * MPH]:.1f} s"], ["Quarter mile", f"{go['quarter'][0]:.1f} s at {go['quarter'][1] / MPH:.0f} mph"],
        ["Cornering at 100 and 250 km/h", f"{side_g(c, 100):.2f} g and {side_g(c, 250):.2f} g"], ["Downforce at 250 km/h", f"{0.5 * RHO * c['air']['cla'] * (250 / 3.6) ** 2 / G:.0f} kg"],
        ["Center of gravity, with driver", f"{c['cz']:.0f} mm above the ground, {c['cx']:.0f} mm behind the front axle"],
        ["Mass of the safety cell", f"{c['cellreport'].values['mass']:.0f} kg"], ["Overall gear ratios", ", ".join(f"{x * c['drive']['final_drive']:.2f}" for x in c["drive"]["ratios"])]])
    if c["drive"]["kind"] == "split":
        x = c["place"]
        r.table(["transaxle gear", "ratio", "highest input torque", "contact stress"], [[i + 1, f"{k:.2f}", f"{s[1]:.0f} Nm", f"{s[0]:,.0f} MPa"] for i, (k, s) in enumerate(zip(c["drive"]["ratios"], x["stress"]))])
        r.table(["where things land", "mm"], [["Crank line above the ground (SUV: 470)", f"{x['crank']:.0f}"], ["Half-shaft line above the ground", f"{x['half']:.0f}"], ["Engine, front to back, behind the front axle", f"{x['engine'][0]:.0f} to {x['engine'][1]:.0f}"],
                                              ["End of the transaxle", f"{x['tail']:.0f}"]])
    r.table(["mass", "kg", "behind front axle, mm", "above ground, mm"], [[m["what"], f"{m['kg']:+.0f}" if c["drive"]["kind"] == "coupled" else f"{m['kg']:.0f}", f"{m['x']:.0f}", f"{m['z']:.0f}"] for m in c["mass"]])
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    mode, code, cars = "write" if a.write else "check" if a.check else None, 0, {}
    for n in ("sedan", "supercar"):
        c = cars[n] = load(n)
        r = study(c)
        if n == "supercar":
            r.table(["launch model against a production car", "run", "published", "this model"], [[w, k, f"{p:g}", f"{x:.{2 if p < 20 else 1}f}"] for w, k, p, x in rivals(cars["sedan"], c)])
        code |= r.finish("hardware/cars/cars.py", f"docs/{n}.md", mode)
    if a.cad:
        import layout
        code |= bool(layout.build(cars, os.path.join(HERE, "out")))
    return code


if __name__ == "__main__":
    sys.exit(main())
