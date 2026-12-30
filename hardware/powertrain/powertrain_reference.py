#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""PTIS reference CAD: the space for the powertrain, checked against the base.

    pip install cadquery
    python3 powertrain_reference.py [--out DIR]

Writes the engine, gearbox and front-drive volumes and the mounts as STEP, then
fails unless the powertrain envelopes clear the BMIS wheel envelopes, the hood
inner and the space kept for the front drive and steering.
"""
from __future__ import annotations

import argparse
import os
import sys
import tomllib

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "base_cad"))
import base_reference as base  # noqa: E402

WHEEL_CLEARANCE_MM, HOOD_CLEARANCE_MM = 25.0, 40.0


def boxes(zones):
    out = None
    for z in zones:
        b = base.box(z["min"][0], z["max"][0], z["min"][1], z["max"][1], z["min"][2], z["max"][2])
        out = b if out is None else out.union(b)
    return out


def hood_underside(x):      # base_reference.base_structure: the hood inner slab, 100 mm thick
    return 815 + (x + 800) * (1085 - 915) / 1270


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    with open(os.path.join(HERE, "interface.toml"), "rb") as f:
        ptis = tomllib.load(f)
    with open(base.BMIS, "rb") as f:
        bmis = tomllib.load(f)
    os.makedirs(a.out, exist_ok=True)
    keep = boxes(ptis["engine_keepout"])
    parts = {"engine_envelope": (boxes(ptis["engine_envelope"]).cut(keep), (0.2, 0.45, 0.85, 0.5)),
             "gearbox_envelope": (boxes(ptis["gearbox_envelope"]), (0.2, 0.7, 0.3, 0.5)),
             "front_drive_keepout": (keep, (0.85, 0.2, 0.2, 0.6))}
    mounts = None
    for m in ptis["mount"]:
        s = cq.Workplane("XY").sphere(35).translate(tuple(m["point"]))
        mounts = s if mounts is None else mounts.add(s)
    parts["mounts"] = (cq.Workplane(obj=cq.Compound.makeCompound(mounts.vals())), (0.95, 0.65, 0.1, 1.0))
    asm = cq.Assembly(name="ptis_reference")
    for name, (wp, rgba) in parts.items():
        cq.exporters.export(wp, os.path.join(a.out, f"{name}.step"))
        asm.add(wp, name=name, color=cq.Color(*rgba))
    asm.export(os.path.join(a.out, "ptis_reference_assembly.step"))

    problems = []
    w = bmis["clearance"]["wheel"]
    wheels = base.wheel_envelopes(w).val()
    for name in ("engine_envelope", "gearbox_envelope"):
        d = parts[name][0].val().distance(wheels)
        print(f"{name}: {d:.0f} mm from the wheel envelopes")
        if d < WHEEL_CLEARANCE_MM:
            problems.append(f"{name} is {d:.0f} mm from a wheel envelope")
    hit = parts["gearbox_envelope"][0].intersect(keep).val()
    if hit is not None and hit.Volume() > 1:
        problems.append("the gearbox envelope enters the front-drive keep-out")
    for z in ptis["engine_envelope"] + ptis["gearbox_envelope"][:1]:
        gap = hood_underside(z["min"][0]) - z["max"][2]          # the hood is lowest at the front of each box
        print(f"{z['name']}: {gap:.0f} mm below the hood inner")
        if gap < HOOD_CLEARANCE_MM:
            problems.append(f"{z['name']} is {gap:.0f} mm below the hood inner")

    for p in problems:
        print("error:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
