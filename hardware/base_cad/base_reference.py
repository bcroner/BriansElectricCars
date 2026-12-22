#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""BriansElectricCars base (high-performance plug-in hybrid SUV): BMIS reference CAD (CadQuery).

    pip install cadquery          # once
    python3 base_reference.py [--out DIR] [--no-svg]

Builds, from hardware/bmis/hardpoints.toml (the single source of truth):

  base_structure    the volume the base occupies (skateboard, crash structures,
                    greenhouse); a body module surrounds it and never enters it
  inserts           the 66 BMIS hardpoint inserts, each on its group's normal
  wheel_envelopes   every tire position over full steering and suspension
                    travel, plus the BMIS margin: the body keeps out
  keepouts          charge-port and fuel-filler door swing, exhaust outlets,
                    radar window, roof sensor bar
  cooling_inlet_zone  where the front fascia's cooling openings must be
  body_envelope     the largest outer box a body module may fill

and writes each as STEP, all of them together as an assembly STEP, STL of the
keep-out volumes, and SVG side, top and front views. It then checks the
hardpoints against the keep-out volumes and exits non-zero if any hardpoint is
inside, or within the bracket clearance of, a keep-out.

This is reference geometry for body-module design, not production CAD: the
structure is a simplified outer volume. Coordinates as in BMIS: mm, x rearward
from the front axle, y right, z up from the ground at normal ride height.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tomllib

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
BMIS = os.path.join(HERE, "..", "bmis", "hardpoints.toml")
BRACKET_CLEARANCE_MM = 20.0       # a hardpoint must be at least this far from a keep-out


def box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def base_structure(b: dict, wheels: cq.Workplane) -> cq.Workplane:
    """Simplified outer volume of the base's structure and greenhouse, with the
    wheelhouses (the wheel envelopes) cut out of it. The engine bay (twin-turbo
    V8 and P2 gearbox), fuel tank and traction battery are inside this volume."""
    def slab(x0, z0, x1, z1, thick, half_w):            # a prism under a sloped top line, in XZ
        return (cq.Workplane("XZ").polyline([(x0, z0), (x1, z1), (x1, z1 - thick), (x0, z0 - thick)])
                .close().extrude(half_w, both=True))
    tub = box(-100, 3100, -920, 920, 190, 560)                 # floor, fuel tank, sills; battery under the load floor
    front = box(-880, -100, -460, 460, 300, 720)               # front crash rails and engine bay
    front_beam = box(-880, -800, -760, 760, 420, 600)          # front bumper beam
    hood_inner = slab(-800, 915, 470, 1085, 100, 620)          # hood inner, sloping up to the cowl
    rear = box(3100, 3980, -460, 460, 300, 760)                # rear crash rails
    rear_beam = box(3900, 3980, -760, 760, 420, 640)           # rear bumper beam
    cowl = box(470, 770, -890, 890, 560, 1080)                 # firewall, cowl, hinge pillars
    body_side = box(470, 3350, -890, 890, 300, 1080)           # door inners and B pillars, below the belt
    rear_side = box(3350, 3980, -860, 860, 420, 900)           # rear quarter inners
    parts = [tub, front, front_beam, hood_inner, rear, rear_beam, cowl, body_side, rear_side]
    for side in (1, -1):
        rail = slab(-800, 827.5, 470, 1018, 120, 42.5).translate((0, side * 862.5, 0))
        parts.append(rail)                                     # upper rails: fender ledge
        y0, y1 = sorted((side * 760, side * 860))
        parts.append(box(-800, -480, y0, y1, 400, 500))        # fender lower bracket
    # greenhouse: SUV side profile with the liftgate, extruded, then tumblehome cuts
    prof = [(350, 1080), (1100, 1640), (2550, 1640), (3600, 1450), (3800, 1150), (3800, 1080)]
    gh = (cq.Workplane("XZ").polyline(prof).close().extrude(800, both=True))
    belt_half, roof_half, zb, zr = 800.0, 650.0, 1080.0, 1640.0
    for side in (1, -1):
        # region outboard of the line from (belt_half, zb) to (roof_half, zr), in the YZ plane
        pts = [(side * belt_half, zb), (side * roof_half, zr), (side * roof_half, 2200.0),
               (side * 2000.0, 2200.0), (side * 2000.0, zb)]
        cutter = cq.Workplane("YZ").workplane(offset=-1000).polyline(pts).close().extrude(6000)
        gh = gh.cut(cutter)
    s = gh
    for p in parts:
        s = s.union(p)
    for w in wheels.val().Solids():
        s = s.cut(cq.Workplane(obj=w))
    return s


def inserts(groups: list) -> cq.Workplane:
    out = None
    for g in groups:
        r = 12.0 if g["fastener"] == "M10" else 10.0
        n = cq.Vector(*g["normal"])
        for p in g["points"]:
            # the insert's face sits on the hardpoint, its body inside the base (against the normal)
            c = cq.Solid.makeCylinder(r, 20.0, cq.Vector(*p) - n * 20.0, n)
            out = c if out is None else out.fuse(c)
    return cq.Workplane(obj=out.clean())


def wheel_envelopes(w: dict) -> cq.Workplane:
    """Space the tires can occupy over full steering and suspension travel, plus margin.

    Built from closed-form shapes (booleans of many nearly coincident cylinders
    are slow and fragile in the kernel), each a superset of the exact sweep:
      front: the tire's side outline swept over the suspension travel, turned
             into a profile of horizontal distance from the steering axis
             (rho <= sqrt(x(z)^2 + (w/2)^2)) and revolved a full turn
      rear:  with only a few degrees of steer, one prism (the travel-swept
             outline extruded across the tire width) widened to cover the
             steered positions
    """
    r = w["tire_od_mm"] / 2 + w["margin_mm"]
    hw = w["tire_width_mm"] / 2 + w["margin_mm"]
    lo, hi = -w["rebound_mm"], w["bump_mm"]              # travel of the wheel center
    solids = []
    # front: revolved profile
    n = 24
    prof = [(0.0, lo - r)]
    for i in range(n + 1):                               # lower arc, then upper arc, of the slot outline
        t = -math.pi / 2 + (math.pi / 2) * i / n
        prof.append((math.hypot(r * math.cos(t), hw), lo + r * math.sin(t)))
    for i in range(n + 1):
        t = (math.pi / 2) * i / n
        prof.append((math.hypot(r * math.cos(t), hw), hi + r * math.sin(t)))
    prof.append((0.0, hi + r))
    fx, fy, fz = w["front_center"]
    for side in (1, -1):
        rev = (cq.Workplane("XZ").polyline(prof).close()
               .revolve(360, (0, 0, 0), (0, 1, 0)))     # about the local vertical axis
        solids.append(rev.val().translate(cq.Vector(fx, side * fy, fz)))
    # rear: widened travel-swept prism
    a = math.radians(w["rear_steer_max_deg"])
    rl = r * math.cos(a) + hw * math.sin(a)              # half length covering the steered positions
    rw = hw * math.cos(a) + r * math.sin(a)              # half width
    rx, ry, rz = w["rear_center"]
    for side in (1, -1):
        slot = (cq.Workplane("XZ").center(0, (lo + hi) / 2).slot2D(2 * rl + (hi - lo), 2 * rl, angle=90)
                .extrude(rw, both=True))
        solids.append(slot.val().translate(cq.Vector(rx, side * ry, rz)))
    return cq.Workplane(obj=cq.Compound.makeCompound(solids))


def keepouts(c: dict) -> cq.Workplane:
    out = None
    for k, sign in (("charge_port", -1), ("fuel_filler", 1)):  # quarter-panel doors and their swing
        (x, y, z), (lx, hz), swing = c[k]["center"], c[k]["opening_mm"], c[k]["swing_mm"]
        y0, y1 = sorted((y + sign * swing, y - sign * 40))
        bx = box(x - lx / 2, x + lx / 2, y0, y1, z - hz / 2, z + hz / 2)
        out = bx if out is None else out.union(bx)
    e = c["exhaust"]
    for side in (1, -1):                                       # tailpipes and their plume
        y0, y1 = sorted((side * e["y_abs"][0], side * e["y_abs"][1]))
        out = out.union(box(e["x"][0], e["x"][1], y0, y1, e["z"][0], e["z"][1]))
    for k in ("radar_window", "lidar_camera"):
        (x, y, z), (dx, dy, dz) = c[k]["center"], c[k]["size_mm"]
        out = out.union(box(x - dx / 2, x + dx / 2, y - dy / 2, y + dy / 2, z - dz / 2, z + dz / 2))
    return out


def cooling_inlet_zone(z: dict) -> cq.Workplane:
    """Where the front fascia's cooling openings must be (a requirement zone, not a keep-out)."""
    return box(z["x"][0], z["x"][1], -z["y_abs_max"], z["y_abs_max"], z["z"][0], z["z"][1])


def body_envelope(lim: dict) -> cq.Workplane:
    wb = 3000.0
    return box(-lim["front_overhang"][1], wb + lim["rear_overhang"][1],
               -lim["width_max"] / 2, lim["width_max"] / 2, 150.0, lim["height_max"])


def check_hardpoints(groups: list, solids: dict[str, cq.Workplane]) -> list[str]:
    """Every hardpoint must be outside every keep-out, with bracket clearance."""
    problems = []
    for name, wp in solids.items():
        for shape in wp.val().Solids():
          for g in groups:
            for p in g["points"]:
                v = cq.Vertex.makeVertex(*p)
                d = shape.distance(v)
                inside = shape.isInside(cq.Vector(*p))
                if inside or d < BRACKET_CLEARANCE_MM:
                    problems.append(f"{g['name']} hardpoint {p} is {'inside' if inside else f'{d:.0f} mm from'} {name}")
    return sorted(set(problems))


def check_inserts_on_structure(groups: list, structure: cq.Workplane, tol: float = 25.0) -> list[str]:
    """Every hardpoint must be on (or within tol of) the base structure."""
    shape = structure.val()
    out = []
    for g in groups:
        for p in g["points"]:
            d = shape.distance(cq.Vertex.makeVertex(*p))
            if d > tol:
                out.append(f"{g['name']} hardpoint {p} is {d:.0f} mm from the base structure")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--no-svg", action="store_true")
    a = ap.parse_args()
    with open(BMIS, "rb") as f:
        bmis = tomllib.load(f)
    os.makedirs(a.out, exist_ok=True)

    wheels = wheel_envelopes(bmis["clearance"]["wheel"])
    parts = {
        "base_structure": (base_structure(bmis["base"], wheels), (0.55, 0.57, 0.60, 1.0)),
        "inserts": (inserts(bmis["group"]), (0.95, 0.65, 0.10, 1.0)),
        "wheel_envelopes": (wheels, (0.85, 0.20, 0.20, 0.35)),
        "keepouts": (keepouts(bmis["clearance"]), (0.85, 0.20, 0.20, 0.35)),
        "cooling_inlet_zone": (cooling_inlet_zone(bmis["cooling_inlet"]), (0.20, 0.70, 0.30, 0.25)),
        "body_envelope": (body_envelope(bmis["limits"]), (0.20, 0.45, 0.85, 0.12)),
    }
    asm = cq.Assembly(name=f"bmis_{bmis['bmis_version']}_reference")
    for name, (wp, rgba) in parts.items():
        cq.exporters.export(wp, os.path.join(a.out, f"{name}.step"))
        asm.add(wp, name=name, color=cq.Color(*rgba))
    asm.save(os.path.join(a.out, "bmis_reference_assembly.step"))
    for name in ("wheel_envelopes", "keepouts"):
        cq.exporters.export(parts[name][0], os.path.join(a.out, f"{name}.stl"), tolerance=1.0, angularTolerance=0.2)

    if not a.no_svg:
        shown = parts["base_structure"][0].union(parts["inserts"][0]).union(parts["wheel_envelopes"][0]).union(parts["keepouts"][0])
        # CadQuery's SVG export draws the model's z axis across the page; these
        # rotations put the car's length horizontal and its front on the left
        views = {"side": (((0, 0, 0), (0, 1, 0), 90), (0, -1, 0)),
                 "top": (((0, 0, 0), (0, 0, 1), 0), (0, 0, 1)),
                 "front": (((0, 0, 0), (1, 0, 0), 90), (-1, 0, 0))}
        for v, (rot, d) in views.items():
            cq.exporters.export(shown.rotate(*rot), os.path.join(a.out, f"view_{v}.svg"),
                                opt={"projectionDir": d, "showAxes": False, "showHidden": False,
                                     "width": 1200, "height": 600, "strokeWidth": 3})

    problems = check_hardpoints(bmis["group"], {"wheel_envelopes": parts["wheel_envelopes"][0],
                                                 "keepouts": parts["keepouts"][0]})
    problems += check_inserts_on_structure(bmis["group"], parts["base_structure"][0])
    for name, (wp, _) in parts.items():
        bb = wp.val().BoundingBox()
        print(f"{name:16s} x {bb.xmin:7.0f}..{bb.xmax:6.0f}  y {bb.ymin:6.0f}..{bb.ymax:5.0f}  z {bb.zmin:5.0f}..{bb.zmax:5.0f}")
    if problems:
        for p in problems:
            print("error:", p)
        return 1
    print(f"all {sum(len(g['points']) for g in bmis['group'])} hardpoints sit on the base structure and clear "
          f"the keep-out volumes by at least {BRACKET_CLEARANCE_MM:.0f} mm")
    return 0


if __name__ == "__main__":
    sys.exit(main())
