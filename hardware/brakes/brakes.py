#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Open brakes: torque, balance, heat, backup and packaging checks.

    python3 brakes.py [--write | --check] [--cad]

Discs are lumped masses with convection and radiation. Real discs have hot
spots, so a dynamometer test has to confirm every temperature here.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
from report import Report  # noqa: E402

G = 9.80665


def r_eff(a: dict) -> float:
    ro = a["disc_od"] / 2 - 1
    ri = ro - a["pad_height"]
    return 2 / 3 * (ro ** 3 - ri ** 3) / (ro ** 2 - ri ** 2)


def piston_area(a: dict) -> float:
    return sum(math.pi / 4 * d * d for d in a["pistons_per_side"])


def ring_mass(a: dict, mat: dict) -> float:
    ro, ri = a["disc_od"] / 2, a["disc_od"] / 2 - a["pad_height"] - 6
    return math.pi * (ro ** 2 - ri ** 2) * a["disc_thickness"] * (1 - a["vent_share"]) * 1e-9 * mat["density"]


def torque(a: dict, bar: float, mu: float) -> float:
    """Nm at one wheel."""
    return 2 * mu * bar * 0.1 * piston_area(a) * r_eff(a) / 1000


def axle_loads(v: dict, g: float) -> tuple[float, float]:
    W, L = v["mass_kg"] * G, v["wheelbase_mm"]
    shift = W * g * v["cog_z_mm"] / L
    return W * (1 - v["cog_x_mm"] / L) + shift, W * v["cog_x_mm"] / L - shift


def heat_run(c: dict, axle: str, mat: dict, share: float, stops: list[tuple[float, float, float]], T: float = 60.0) -> float:
    """Peak bulk temperature of one disc over (from km/h, to km/h, seconds until the next stop)."""
    a, v = c[axle], c["vehicle"]
    m = ring_mass(a, mat)
    ro, ri = a["disc_od"] / 2000, a["disc_od"] / 2000 - a["pad_height"] / 1000
    face, vents = 2 * math.pi * (ro ** 2 - ri ** 2), 4 * math.pi * (ro ** 2 - ri ** 2)
    peak = T
    for v0, v1, gap in stops:
        hot = 0.5 * v["mass_kg"] * ((v0 / 3.6) ** 2 - (v1 / 3.6) ** 2)
        # part of the stop is done by drag, by the motor and by the tires' rolling
        t = (v0 - v1) / 3.6 / (0.9 * G)
        vm = (v0 + v1) / 7.2
        hot -= 0.5 * 1.2 * v["cda_m2"] * vm ** 3 * t + min(v["regen_power_kw"] * 1e3, v["regen_g"] * G * v["mass_kg"] * vm) * t * 0.8
        T += max(hot, 0) * share / 2 / (m * mat["heat_capacity"])
        peak = max(peak, T)
        for _ in range(int(gap)):
            h = 28 + 5.5 * (vm ** 0.8)                     # turning, ducted disc
            loss = h * (face + vents) * (T - 25) + 0.8 * 5.67e-8 * face * ((T + 273) ** 4 - 298 ** 4)
            T -= loss / (m * mat["heat_capacity"])
    return peak


def run(c: dict) -> Report:
    r = Report("Open brakes, first-order checks")
    v, s, t = c["vehicle"], c["system"], c["target"]
    mu, F, R = c["friction"]["pad_mu"], c["front"], c["rear"]
    rt = v["tire_radius_mm"] / 1000
    g = t["decel_g"]
    zf, zr = axle_loads(v, g)
    need_f, need_r = zf * g * rt / 2, zr * g * rt / 2
    pf = need_f / torque(F, 1, mu)
    pr = need_r / torque(R, 1, mu)
    r.limit(f"Front pressure for {g:.2f} g at gross weight", pf, s["pressure_max_bar"], "bar")
    r.limit("Rear pressure for the same stop", pr, s["pressure_max_bar"], "bar")
    r.limit("Front pressure with hot pads", need_f / torque(F, 1, c["friction"]["pad_mu_hot"]), s["pressure_max_bar"], "bar")

    v0 = 100 / 3.6
    stop = v0 * 0.25 + v0 ** 2 / (2 * min(g, v["tire_grip"]) * G)
    r.limit("Stop from 100 km/h", stop, t["stop_100_kmh_m"], "m", "max", ".1f")
    grip = 0.9                                             # conservative road for a failed circuit
    W, L, x, h = v["mass_kg"] * G, v["wheelbase_mm"], v["cog_x_mm"], v["cog_z_mm"]
    rear_only = grip * (x / L) / (1 + grip * h / L)
    rear_only = min(rear_only, 2 * torque(R, s["pressure_max_bar"], mu) / rt / W)
    r.limit("Stop from 100 km/h on the rear circuit alone", v0 * 0.25 + v0 ** 2 / (2 * rear_only * G), t["stop_partial_m"], "m", "max", ".1f")
    bar = s["backup_pedal_n"] * s["pedal_ratio"] / (math.pi / 4 * s["master_cylinder_mm"] ** 2) * 10
    back = 2 * (torque(F, bar, mu) + torque(R, bar, mu)) / rt / W
    r.limit(f"Deceleration with no electric boost ({s['backup_pedal_n']:.0f} N on the pedal)", back, t["backup_decel_g"], "g", "min", ".2f")
    hold = 2 * 2 * 0.35 * s["parking_clamp_kn"] * r_eff(R) / 1000 / rt
    slope = math.sin(math.atan(t["grade_percent"] / 100)) * W / 1000
    r.limit("Parking force on a 20 % grade", hold, slope, "kN", "min", ".1f")

    share = need_f / (need_f + need_r)
    top = v["top_speed_mph"] * 1.609344
    rows = []
    for name in ("ceramic", "iron"):
        mat = c[name]
        one = heat_run(c, "front", mat, share, [(top, 0, 0)])
        oner = heat_run(c, "rear", mat, 1 - share, [(top, 0, 0)])
        fade = heat_run(c, "front", mat, share, [(200, 100, 25)] * int(t["fade_stops"]))
        r.limit(f"{name.capitalize()} front disc after one stop from {v['top_speed_mph']:.0f} mph", one, mat["max_c"], "°C")
        r.limit(f"{name.capitalize()} front disc after ten 200 to 100 km/h stops", fade, mat["max_c"], "°C")
        m = 2 * (ring_mass(F, mat) + ring_mass(R, mat))
        rows.append([name, f"{ring_mass(F, mat):.1f} kg", f"{ring_mass(R, mat):.1f} kg", f"{m:.0f} kg", f"{one:.0f} °C", f"{oner:.0f} °C", f"{fade:.0f} °C"])
    for n, a in (("Front", F), ("Rear", R)):
        r.limit(f"{n} caliper inside a {s.get('wheel_in', 22)} inch wheel", a["disc_od"] / 2 + a["bridge_mm"] + s["running_clearance_mm"], s["rim_inner_radius_mm"], "mm radius")
    r.limit("Front pad pressure", pf * 0.1 * piston_area(F) / (F["pad_height"] * F["pad_length"] * 0.9), 5.0, "MPa", "max", ".1f")
    r.table(["disc", "front ring", "rear ring", "all four", f"front, {v['top_speed_mph']:.0f} mph stop", f"rear, {v['top_speed_mph']:.0f} mph stop", "front, ten stops"], rows)
    r.table(["result", "value"], [["Front share of braking at the target", f"{share * 100:.0f} %"], ["Front effective radius", f"{r_eff(F):.0f} mm"],
                                  ["Piston area per side, front and rear", f"{piston_area(F):.0f} and {piston_area(R):.0f} mm²"]])
    return r


def cad(c: dict, out: str) -> None:
    import cadquery as cq
    asm = cq.Assembly(name="open_brakes")
    for k, n in enumerate(("front", "rear")):
        a = c[n]
        ro, ri, t = a["disc_od"] / 2, a["disc_od"] / 2 - a["pad_height"] - 6, a["disc_thickness"]
        plate = t * (1 - a["vent_share"]) / 2 * 0.82
        disc = cq.Workplane("XY").circle(ro).circle(ri).extrude(plate).union(cq.Workplane("XY").workplane(offset=t - plate).circle(ro).circle(ri).extrude(plate))
        vane = cq.Workplane("XY").box(ro - ri - 6, 7, t - 2 * plate, centered=(False, True, False)).translate((ri + 3, 0, plate))
        disc = disc.union(cq.Workplane(obj=cq.Compound.makeCompound([vane.val().rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), i * 360 / 48) for i in range(48)])))
        hat = cq.Workplane("XY").circle(ri + 4).circle(84).extrude(8).union(cq.Workplane("XY").circle(92).circle(84).extrude(50)).union(cq.Workplane("XY").workplane(offset=42).circle(92).circle(36).extrude(8))
        hat = hat.cut(cq.Workplane("XY").polarArray(60, 0, 360, 5).circle(7.5).extrude(60)).translate((0, 0, t / 2 - 4))
        half = math.degrees(a["pad_length"] / 2 / r_eff(a)) + 5
        d = 46.0
        body = (cq.Workplane("XZ").center((ri + 6 + ro + a["bridge_mm"]) / 2, t / 2).rect(ro + a["bridge_mm"] - ri - 6, t + 2 * d).revolve(2 * half, (-(ri + 6 + ro + a["bridge_mm"]) / 2, 0, 0), (-(ri + 6 + ro + a["bridge_mm"]) / 2, 1, 0)))
        gap = cq.Workplane("XY").workplane(offset=-14).circle(ro + 3).circle(ri - 40).extrude(t + 28)
        body = body.cut(gap).rotate((0, 0, 0), (0, 0, 1), -half)
        n_p = len(a["pistons_per_side"])
        for i, dia in enumerate(a["pistons_per_side"]):
            ang = math.radians((i - (n_p - 1) / 2) * 2 * half * 0.84 / n_p)
            x, y = r_eff(a) * math.cos(ang), r_eff(a) * math.sin(ang)
            body = body.cut(cq.Workplane("XY").workplane(offset=-14 - 26).center(x, y).circle(dia / 2).extrude(26)).cut(cq.Workplane("XY").workplane(offset=t + 14).center(x, y).circle(dia / 2).extrude(26))
        off = cq.Location(cq.Vector(k * 560, 0, 0))
        asm.add(disc, name=f"{n}_disc", loc=off, color=cq.Color(.35, .36, .38)); asm.add(hat, name=f"{n}_hat", loc=off, color=cq.Color(.72, .74, .77))
        asm.add(body, name=f"{n}_caliper", loc=off, color=cq.Color(.8, .15, .1))
        gapmm = body.val().distance(disc.val())
        print(f"{n}: caliper body to disc {gapmm:.1f} mm; caliper {body.val().Volume() * 2.75e-6:.1f} kg in aluminium")
    os.makedirs(out, exist_ok=True)
    asm.export(os.path.join(out, "open_brakes.step"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cad", action="store_true")
    a = ap.parse_args()
    with open(os.path.join(HERE, "brakes.toml"), "rb") as f:
        c = tomllib.load(f)
    if a.cad:
        cad(c, os.path.join(HERE, "out"))
    return run(c).finish("hardware/brakes/brakes.py", "docs/brakes.md", "write" if a.write else "check" if a.check else None)


if __name__ == "__main__":
    sys.exit(main())
