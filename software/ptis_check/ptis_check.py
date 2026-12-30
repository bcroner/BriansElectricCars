#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check an engine module description against the Powertrain Interface Standard.

    python3 ptis_check.py ENGINE.toml [--ptis hardware/powertrain/interface.toml]

Reports every violation of the PTIS limits (version, output, mass, space, front
drive keep-outs, mount loads, heat, fuel, exhaust, electrical, control) and
prints what the engine gives the car. Exit status 0 when the module conforms,
1 when it does not.

Mount loads are a first-order rigid-body check with static load sharing. They
don't replace a mount-stiffness, durability or crash analysis.
"""
from __future__ import annotations

import argparse
import itertools
import math
import os
import sys
import tomllib

G = 9.80665
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
DEFAULT_PTIS = os.path.join(ROOT, "hardware", "powertrain", "interface.toml")
DEFAULT_BMIS = os.path.join(ROOT, "hardware", "bmis", "hardpoints.toml")
HIGH_LOAD_EFFICIENCY = 0.90       # engine to wheels at top speed (assumption)


def overlap(a: dict, b: dict) -> bool:
    return all(a["min"][i] < b["max"][i] and b["min"][i] < a["max"][i] for i in range(3))


def covered(box: dict, zones: list[dict]) -> bool:
    """True if the box lies wholly inside the union of the zones (exact, by cells)."""
    cuts = []
    for i in range(3):
        lo, hi = box["min"][i], box["max"][i]
        edges = {lo, hi} | {e for z in zones for e in (z["min"][i], z["max"][i]) if lo < e < hi}
        cuts.append(sorted(edges))
    for cell in itertools.product(*(list(zip(c, c[1:])) for c in cuts)):
        mid = [(lo + hi) / 2 for lo, hi in cell]
        if not any(all(z["min"][i] <= mid[i] <= z["max"][i] for i in range(3)) for z in zones):
            return False
    return True


def mount_loads(ptis: dict, load_cases: list[dict], mass: float, cog_x: float) -> dict[str, float]:
    """Largest resultant (N) on any mount in each load case.

    Vertical load is shared front to rear by the center of gravity's position.
    Longitudinal and lateral loads are shared equally, times the uneven-share
    factor. Service cases add the drive-torque couple on the engine mounts.
    """
    m = {x["name"]: x["point"] for x in ptis["mount"]}
    xf, xr = m["engine_left"][0], m["gearbox"][0]
    span = m["engine_right"][1] - m["engine_left"][1]
    rear = min(1.0, max(0.0, (cog_x - xf) / (xr - xf)))
    lim, perf = ptis["mount_limits"], ptis["performance"]
    couple = perf["combined_torque_nm"] * lim["gearbox_first_ratio_max"] / (span / 1000.0)
    out = {}
    for lc in load_cases:
        ax, ay, az = (abs(a) for a in lc["accel"])
        side = mass * G * math.hypot(ax, ay) / 3 * lim["uneven_share_factor"]
        v_eng = mass * G * az * (1 - rear) / 2 + (couple if lc["kind"] == "service" else 0.0)
        out[lc["name"]] = max(math.hypot(side, v_eng), math.hypot(side, mass * G * az * rear))
    return out


def top_speed_power_kw(mass: float, cda: float, crr: float, mph: float) -> float:
    v = mph * 0.44704
    return (0.5 * 1.204 * cda * v ** 3 + crr * mass * G * v) / HIGH_LOAD_EFFICIENCY / 1000.0


def check(eng: dict, ptis: dict, bmis: dict) -> tuple[list[str], list[str]]:
    err, notes = [], []

    def need(ok, msg):
        if not ok:
            err.append(msg)

    need(str(eng.get("ptis_version")) in ptis["accepts"],
         f"designed for PTIS {eng.get('ptis_version')!r}; the base accepts {ptis['accepts']}")

    p = ptis["performance"]
    kw, nm, rpm = float(eng["power_kw"]), float(eng["torque_nm"]), float(eng["speed_max_rpm"])
    need(kw >= p["engine_power_min_kw"], f"power {kw:.0f} kW is below {p['engine_power_min_kw']:.0f} kW")
    lo, hi = p["engine_torque_nm"]
    need(lo <= nm <= hi, f"torque {nm:.0f} Nm outside {lo:.0f} to {hi:.0f} Nm")
    lo, hi = p["engine_speed_max_rpm"]
    need(lo <= rpm <= hi, f"maximum speed {rpm:.0f} rpm outside {lo:.0f} to {hi:.0f} rpm")

    mass, lim = float(eng["mass_kg"]), ptis["mass"]
    need(mass <= lim["engine_module_max_kg"], f"mass {mass:.0f} kg exceeds {lim['engine_module_max_kg']:.0f} kg")

    parts = eng.get("part", [])
    need(bool(parts), "no parts declared: the space check needs at least one box")
    for b in parts:
        if any(b["min"][i] >= b["max"][i] for i in range(3)):
            err.append(f"part {b['name']!r}: min must be below max on every axis")
            continue
        need(covered(b, ptis["engine_envelope"]), f"part {b['name']!r} leaves the engine envelope")
        for k in ptis["engine_keepout"]:
            need(not overlap(b, k), f"part {b['name']!r} enters the keep-out {k['name']!r}")

    gb = eng.get("gearbox_module", {"mass_kg": lim["gearbox_module_max_kg"], "cog_x": 600.0})
    need(gb["mass_kg"] <= lim["gearbox_module_max_kg"],
         f"gearbox module {gb['mass_kg']:.0f} kg exceeds {lim['gearbox_module_max_kg']:.0f} kg")
    total = mass + gb["mass_kg"]
    cog_x = (mass * eng["cog_x"] + gb["mass_kg"] * gb["cog_x"]) / total
    kinds = {lc["name"]: lc["kind"] for lc in bmis["load_case"]}
    worst = {"service": 0.0, "crash": 0.0}
    for name, load in mount_loads(ptis, bmis["load_case"], total, cog_x).items():
        kind = kinds[name]
        allow = ptis["mount_limits"][f"{kind}_n"]
        worst[kind] = max(worst[kind], load)
        need(load <= allow, f"{name}: {load/1000:.1f} kN on one mount exceeds {allow/1000:.0f} kN")
    notes.append(f"powertrain {total:.0f} kg, center of gravity x = {cog_x:.0f} mm; highest mount load "
                 f"{worst['service']/1000:.1f} kN in service, {worst['crash']/1000:.1f} kN in a crash")

    t = ptis["thermal"]
    need(eng["coolant_heat_kw"] <= t["engine_coolant_heat_max_kw"],
         f"coolant heat {eng['coolant_heat_kw']:.0f} kW exceeds {t['engine_coolant_heat_max_kw']:.0f} kW")
    need(eng["charge_air_heat_kw"] <= t["charge_air_heat_max_kw"],
         f"charge-air heat {eng['charge_air_heat_kw']:.0f} kW exceeds {t['charge_air_heat_max_kw']:.0f} kW")
    need(eng["fuel_flow_l_h"] <= ptis["fuel"]["supply_flow_l_h"],
         f"fuel flow {eng['fuel_flow_l_h']:.0f} L/h exceeds {ptis['fuel']['supply_flow_l_h']:.0f} L/h")
    x = ptis["exhaust"]
    need(eng["exhaust_gas_temp_c"] <= x["gas_temp_max_c"],
         f"exhaust gas {eng['exhaust_gas_temp_c']:.0f} °C at the joint exceeds {x['gas_temp_max_c']:.0f} °C")
    need(eng["backpressure_allowed_kpa"] >= x["backpressure_max_kpa"],
         f"engine allows {eng['backpressure_allowed_kpa']:.0f} kPa of back pressure; the base adds up to {x['backpressure_max_kpa']:.0f} kPa")

    e = ptis["electrical"]
    for volts in ("48v", "12v"):
        amps = eng[f"supply_{volts}_a"]
        need(amps <= e[f"supply_{volts}_max_a"], f"{volts} current {amps:.0f} A exceeds {e[f'supply_{volts}_max_a']:.0f} A")
    for a in eng.get("accessories", []):
        need(a not in e["forbidden_accessories"], f"accessory {a!r}: the base provides this electrically")
    need(eng.get("torque_request_control") is True, "the engine controller must accept PTIS torque requests")
    need(eng.get("enable_wire") is True, "the engine controller must cut fuel from the ENABLE wire")

    combined = min(p["combined_power_kw"], kw + p["motor_power_kw"])
    notes.append(f"combined power {combined:.0f} kW ({combined/0.745700:.0f} hp), with the battery able to supply the motor")
    veh = bmis["base"]["curb_mass_kg"] + bmis["limits"]["body_mass_max_kg"] + 150.0
    for cda, label in ((0.95, "example body"), (bmis["limits"]["cda_max_m2"], "highest BMIS drag")):
        pw = top_speed_power_kw(veh, cda, 0.009, 196.0)
        notes.append(f"196 mph needs about {pw:.0f} kW at CdA {cda:.2f} m² ({label}): "
                     + ("the engine can hold it alone" if kw >= pw else "only while the motor assists"))
    return err, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("engine", help="engine module description (TOML)")
    ap.add_argument("--ptis", default=DEFAULT_PTIS)
    ap.add_argument("--bmis", default=DEFAULT_BMIS)
    a = ap.parse_args(argv)
    docs = []
    for path in (a.engine, a.ptis, a.bmis):
        with open(path, "rb") as f:
            docs.append(tomllib.load(f))
    err, notes = check(*docs)
    print(f"{docs[0].get('name', a.engine)}: {'does NOT conform' if err else 'CONFORMS'} to PTIS {docs[1]['ptis_version']}")
    for e in err:
        print(f"  error: {e}")
    for n in notes:
        print(f"  {n}")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
