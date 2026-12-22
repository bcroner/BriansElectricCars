#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check a body module description against the Body Mount Interface Standard.

    python3 bmis_check.py BODY.toml [--bmis hardware/bmis/hardpoints.toml]

A body module description (TOML) declares the module's panels by BMIS mount
group, its lamps, wheels, outer dimensions, aerodynamics and active-aero
power. The checker reports every violation of the BMIS limits:

  * the BMIS version, and every required mount group covered
  * mass per group, total mass, the module's center of gravity, and the
    center of gravity of the finished vehicle
  * per-mount loads in every BMIS load case against the fastener allowables
  * lamp functions present, inside their height zones, at the right end of
    the car, paired lamps symmetric and outboard enough, and each lamp's
    rated power within its lamp-connector budget
  * wheels and tires inside the wheel envelope
  * overhangs, width and height
  * active-aero power
  * for the hybrid base: cooling-inlet open area, and the heat ratings of
    the hood outer and the exhaust finishers

and estimates the finished vehicle's electric and fuel range at a steady
65 mph. Exit status 0
when the module conforms, 1 when it does not.

Mount loads are a first-order check: each group's mass times the load case's
acceleration, shared over the group's fasteners with the BMIS uneven-share
factor. Detailed analysis (stiffness, panel dynamics, fatigue) is the brand
partner's work and is not replaced by this check.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib
from dataclasses import dataclass, field

G = 9.80665
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BMIS = os.path.normpath(os.path.join(HERE, "..", "..", "hardware", "bmis", "hardpoints.toml"))


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def check(self, ok: bool, msg: str) -> None:
        if not ok:
            self.errors.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def _in(v: float, lo_hi: list[float]) -> bool:
    return lo_hi[0] <= v <= lo_hi[1]


def road_load_w(bmis: dict, body_mass: float, cda: float, crr: float, payload_kg: float = 150.0,
                speed_mph: float = 65.0) -> float:
    """Power at the wheels at a steady speed: aero drag plus rolling resistance."""
    v = speed_mph * 0.44704
    mass = bmis["base"]["curb_mass_kg"] + body_mass + payload_kg
    return 0.5 * 1.204 * cda * v ** 3 + crr * mass * G * v


def range_miles(bmis: dict, body_mass: float, cda: float, crr: float, payload_kg: float = 150.0,
                speed_mph: float = 65.0) -> float:
    """Electric range at a steady speed, on the traction battery alone."""
    b = bmis["base"]
    p_batt = road_load_w(bmis, body_mass, cda, crr, payload_kg, speed_mph) / b["drivetrain_efficiency"] + b["accessory_power_w"]
    return b["usable_energy_kwh"] * 1000.0 / p_batt * speed_mph


def fuel_range_miles(bmis: dict, body_mass: float, cda: float, crr: float, payload_kg: float = 150.0,
                     speed_mph: float = 65.0) -> float:
    """Range on a full fuel tank at a steady speed (engine driving, battery sustained)."""
    b = bmis["base"]
    p_wheel = road_load_w(bmis, body_mass, cda, crr, payload_kg, speed_mph)
    p_fuel = (p_wheel / b["drivetrain_efficiency"] + b["accessory_power_w"]) / b["engine_cruise_efficiency"]
    return b["fuel_tank_l"] * b["fuel_energy_kwh_per_l"] * 1000.0 / p_fuel * speed_mph


def check(body: dict, bmis: dict) -> Report:
    r = Report()
    lim = bmis["limits"]
    wb = bmis["base"]["wheelbase"]

    # version
    accepts = bmis.get("accepts", [bmis["bmis_version"]])
    r.check(str(body.get("bmis_version")) in accepts,
            f"designed for BMIS {body.get('bmis_version')!r}; a BMIS {bmis['bmis_version']} base accepts {accepts}")

    # groups, mass and center of gravity
    groups = {g["name"]: g for g in bmis["group"]}
    panels = body.get("panel", [])
    covered = set()
    total = 0.0
    moment = [0.0, 0.0, 0.0]
    for p in panels:
        name, m = p["group"], float(p["mass_kg"])
        if name not in groups:
            r.errors.append(f"panel {p.get('name', name)!r}: no BMIS mount group {name!r}")
            continue
        r.check(name not in covered, f"mount group {name!r} used by more than one panel")
        covered.add(name)
        r.check(m <= groups[name]["mass_max_kg"],
                f"{name}: {m:.1f} kg exceeds the group limit of {groups[name]['mass_max_kg']:.1f} kg")
        cog = p.get("cog") or [sum(c[i] for c in groups[name]["points"]) / len(groups[name]["points"]) for i in range(3)]
        total += m
        for i in range(3):
            moment[i] += m * cog[i]
    for name, g in groups.items():
        r.check(not g["required"] or name in covered, f"required mount group {name!r} has no panel")
    for extra in body.get("other_mass", []):          # lamps, trim, aero devices not on a mount group
        total += float(extra["mass_kg"])
        for i in range(3):
            moment[i] += float(extra["mass_kg"]) * extra["cog"][i]
    r.check(total <= lim["body_mass_max_kg"], f"body module mass {total:.1f} kg exceeds {lim['body_mass_max_kg']:.0f} kg")
    if total > 0:
        cog = [moment[i] / total for i in range(3)]
        r.check(_in(cog[0], lim["body_cog_x"]), f"body center of gravity x = {cog[0]:.0f} mm outside {lim['body_cog_x']}")
        r.check(abs(cog[1]) <= lim["body_cog_y_abs_max"], f"body center of gravity y = {cog[1]:.0f} mm off center")
        r.check(cog[2] <= lim["body_cog_z_max"], f"body center of gravity z = {cog[2]:.0f} mm above {lim['body_cog_z_max']:.0f}")
        bm, bc = bmis["base"]["curb_mass_kg"], bmis["base"]["cog"]
        vz = (bm * bc[2] + total * cog[2]) / (bm + total)
        r.check(vz <= lim["vehicle_cog_z_max"], f"vehicle center of gravity height {vz:.0f} mm exceeds {lim['vehicle_cog_z_max']:.0f}")
        r.notes.append(f"body module {total:.1f} kg, center of gravity ({cog[0]:.0f}, {cog[1]:.0f}, {cog[2]:.0f}) mm; "
                       f"vehicle center of gravity height {vz:.0f} mm")

    # mount loads
    share = lim["uneven_share_factor"]
    worst = 0.0
    for p in panels:
        g = groups.get(p["group"])
        if not g:
            continue
        f = bmis["fasteners"][g["fastener"]]
        n = len(g["points"])
        for lc in bmis["load_case"]:
            ax, ay, az = (abs(a) for a in lc["accel"])
            m = float(p["mass_kg"])
            shear = m * G * math.hypot(ax, ay) / n * share
            tension = m * G * az / n * share
            kind = lc["kind"]
            s_lim, t_lim = f[f"{kind}_shear"], f[f"{kind}_tension"]
            # combined use: (shear/allowable)^2 + (tension/allowable)^2 <= 1
            use = (shear / s_lim) ** 2 + (tension / t_lim) ** 2
            worst = max(worst, use)
            r.check(use <= 1.0, f"{g['name']} ({g['fastener']} x{n}), {lc['name']}: mount use {use:.2f} > 1 "
                                f"(shear {shear:.0f} N, tension {tension:.0f} N per mount)")
    r.notes.append(f"highest mount use over all groups and load cases: {worst:.2f} (limit 1.00)")

    # lamps
    zones = {k: v for k, v in bmis["lamps"].items() if isinstance(v, dict)}
    lamps = body.get("lamp", [])
    half_width = float(body.get("width_mm", 0)) / 2
    front_x = -float(body.get("front_overhang_mm", 0))
    rear_x = wb + float(body.get("rear_overhang_mm", 0))
    for fn, z in zones.items():
        found = [l for l in lamps if l["function"] == fn]
        need = 2 if z["paired"] else 1
        if z.get("required", True) or found:
            r.check(len(found) >= need, f"lamp {fn}: {len(found)} found, {need} required")
        budget = bmis.get("lamp_connector", {}).get("power_max_w", {}).get(fn)
        for l in found:
            x, y, h = l["center"]
            if budget is not None:
                pw = l.get("rated_power_w")
                if pw is None:
                    r.errors.append(f"lamp {fn} at {l['center']}: no rated_power_w declared")
                else:
                    r.check(pw <= budget, f"lamp {fn}: rated power {pw} W exceeds the {budget:.0f} W connector budget")
            r.check(_in(h, z["height"]), f"lamp {fn} at height {h:.0f} mm outside {z['height']}")
            if z["end"] == "front":
                r.check(x <= front_x + 600, f"lamp {fn} at x = {x:.0f} mm is not at the front of the car")
            else:
                r.check(x >= rear_x - 600, f"lamp {fn} at x = {x:.0f} mm is not at the rear of the car")
            if z["paired"] and half_width:
                edge = abs(y) + float(l.get("half_width_mm", 0))
                r.check(half_width - edge <= bmis["lamps"]["outboard_max_from_side"],
                        f"lamp {fn} outer edge {half_width - edge:.0f} mm in from the side (max {bmis['lamps']['outboard_max_from_side']:.0f})")
        if z["paired"] and len(found) >= 2:
            left = [l for l in found if l["center"][1] < 0]
            right = [l for l in found if l["center"][1] > 0]
            if not left or not right:
                r.errors.append(f"lamp {fn}: needs one on each side")
            else:
                a, b = left[0]["center"], right[0]["center"]
                d = max(abs(a[0] - b[0]), abs(a[1] + b[1]), abs(a[2] - b[2]))
                r.check(d <= bmis["lamps"]["pair_symmetry_mm"], f"lamp {fn}: left and right differ by {d:.0f} mm")

    # wheels
    w = body.get("wheels", {})
    env = bmis["wheels"]
    if w:
        r.check(_in(w["rim_diameter_in"], env["rim_diameter_in"]), f"rim {w['rim_diameter_in']} in outside {env['rim_diameter_in']}")
        r.check(w.get("bolt_pattern") == env["bolt_pattern"], f"bolt pattern {w.get('bolt_pattern')} is not {env['bolt_pattern']}")
        r.check(w["tire_od_mm"] <= env["tire_od_max_mm"], f"tire diameter {w['tire_od_mm']} mm exceeds {env['tire_od_max_mm']:.0f}")
        for axle in ("front", "rear"):
            r.check(w[f"tire_width_{axle}_mm"] <= env["tire_width_max_mm"][axle],
                    f"{axle} tire width {w[f'tire_width_{axle}_mm']} mm exceeds {env['tire_width_max_mm'][axle]:.0f}")
    else:
        r.errors.append("no wheels declared")

    # dimensions
    fo, ro = float(body.get("front_overhang_mm", 0)), float(body.get("rear_overhang_mm", 0))
    r.check(_in(fo, lim["front_overhang"]), f"front overhang {fo:.0f} mm outside {lim['front_overhang']}")
    r.check(_in(ro, lim["rear_overhang"]), f"rear overhang {ro:.0f} mm outside {lim['rear_overhang']}")
    r.check(float(body.get("width_mm", 0)) <= lim["width_max"], f"width {body.get('width_mm')} mm exceeds {lim['width_max']:.0f}")
    r.check(float(body.get("height_mm", 0)) <= lim["height_max"], f"height {body.get('height_mm')} mm exceeds {lim['height_max']:.0f}")
    r.notes.append(f"overall length {fo + wb + ro:.0f} mm")

    # active aero
    r.check(float(body.get("active_aero_power_w", 0)) <= lim["active_aero_power_max_w"],
            f"active aero {body.get('active_aero_power_w')} W exceeds {lim['active_aero_power_max_w']:.0f} W")

    # hybrid: cooling air, engine-bay and exhaust heat
    if "cooling_inlet_open_area_min_m2" in lim:
        area = float(body.get("cooling_inlet_open_area_m2", 0))
        r.check(area >= lim["cooling_inlet_open_area_min_m2"],
                f"cooling inlet open area {area:.2f} m² is below the {lim['cooling_inlet_open_area_min_m2']:.2f} m² minimum")
    if "hood_material_temp_min_c" in lim:
        t = float(body.get("hood_material_temp_c", 0))
        r.check(t >= lim["hood_material_temp_min_c"],
                f"hood outer rated to {t:.0f} °C; engine-bay heat needs {lim['hood_material_temp_min_c']:.0f} °C")
    if "exhaust_finisher_temp_min_c" in lim:
        t = float(body.get("exhaust_finisher_temp_c", 0))
        r.check(t >= lim["exhaust_finisher_temp_min_c"],
                f"exhaust finishers rated to {t:.0f} °C; the exhaust zone needs {lim['exhaust_finisher_temp_min_c']:.0f} °C")

    # road load: emissions and fuel-economy certification hold only up to this drag area
    if "cda_max_m2" in lim:
        r.check("cda_m2" in body, "no drag area (cda_m2) declared")
        if "cda_m2" in body:
            r.check(float(body["cda_m2"]) <= lim["cda_max_m2"],
                    f"drag area {float(body['cda_m2']):.2f} m² exceeds {lim['cda_max_m2']:.2f} m² (certified road-load range)")

    # range
    if "cda_m2" in body and total > 0:
        cda, crr = float(body["cda_m2"]), float(body.get("tire_crr", 0.008))
        miles = range_miles(bmis, total, cda, crr)
        r.notes.append(f"estimated electric range at a steady 65 mph, driver and passenger aboard: {miles:.0f} miles")
        if bmis["base"].get("fuel_tank_l"):
            fuel = fuel_range_miles(bmis, total, cda, crr)
            r.notes.append(f"estimated range on a full tank at a steady 65 mph: {fuel:.0f} miles "
                           f"(combined with the battery: {fuel + miles:.0f} miles)")
    return r


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("body", help="body module description (TOML)")
    ap.add_argument("--bmis", default=DEFAULT_BMIS, help="BMIS hardpoints file")
    a = ap.parse_args(argv)
    with open(a.bmis, "rb") as f:
        bmis = tomllib.load(f)
    with open(a.body, "rb") as f:
        body = tomllib.load(f)
    rep = check(body, bmis)
    print(f"{body.get('name', a.body)}: {'CONFORMS to' if rep.ok else 'does NOT conform to'} BMIS {bmis['bmis_version']}")
    for e in rep.errors:
        print(f"  error: {e}")
    for n in rep.notes:
        print(f"  {n}")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
