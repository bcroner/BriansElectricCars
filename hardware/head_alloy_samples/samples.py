#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Head alloy samples: solids, drawings SA-101 to SA-105 and the order list.

    python3 samples.py          writes out/
"""
from __future__ import annotations

import csv
import math
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))


def load() -> dict:
    with open(os.path.join(HERE, "samples.toml"), "rb") as f:
        c = tomllib.load(f)
    with open(os.path.join(HERE, "..", "engine_v8", "fea.toml"), "rb") as f:
        c["need"] = tomllib.load(f)["head_printed"]
    return c


def needed(c: dict, what: str, celsius: float) -> float:
    """What the head's stress analysis takes for granted: 'yield' or 'fatigue', MPa."""
    x, y = c["need"]["strength_c"], c["need"][what]
    for i in range(len(x) - 1):
        if x[i] <= celsius <= x[i + 1]:
            return y[i] + (y[i + 1] - y[i]) * (celsius - x[i]) / (x[i + 1] - x[i])
    raise ValueError(celsius)


def waisted(s: dict, end_d: float):
    """Round sample along z, centered: parallel length, tangent radius, ends. Returns (solid, total length, blend length)."""
    import cadquery as cq
    a, R, b = s["diameter"] / 2, s["radius"], s.get("end_core", end_d) / 2
    dz = math.sqrt(R * R - (R - (b - a)) ** 2)
    z1, z2 = s["parallel"] / 2, s["parallel"] / 2 + dz
    z3 = z2 + s["end"]
    mid = math.asin(dz / R) / 2
    m = (a + R * (1 - math.cos(mid)), z1 + R * math.sin(mid))
    w = cq.Workplane("XZ").moveTo(0, 0).lineTo(a, 0).lineTo(a, z1).threePointArc(m, (b, z2))
    if end_d / 2 > b + 1e-6:
        w = w.lineTo(end_d / 2, z2 + (end_d / 2 - b))                       # up to the thread's outside diameter
    w = w.lineTo(end_d / 2, z3 - 1).lineTo(end_d / 2 - 1, z3).lineTo(0, z3).close()
    h = w.revolve(360, (0, 0, 0), (0, 1, 0))
    return h.union(h.mirror("XY")).val(), 2 * z3, dz


def block(c):
    import cadquery as cq
    b = c["block"]
    L, W, H = b["size"]
    s = cq.Workplane("XY").box(L, W, H)
    d = b["passage"]
    y1 = W / 2 - 9.0

    def bore(p, q, dia=d):
        p, q = cq.Vector(*p), cq.Vector(*q)
        return cq.Workplane(cq.Plane(origin=p, normal=q - p)).circle(dia / 2).extrude((q - p).Length)
    s = s.cut(bore((-L, y1, 0), (L, y1, 0)))                                        # level, end to end
    t, up = math.tan(math.radians(b["bent_angle_deg"])), b["bend_height"]
    s = s.cut(bore((-L / 2 - 1, 0, up - (L / 2 + 1) * t), (0, 0, up))).cut(bore((0, 0, up), (L / 2 + 1, 0, up - (L / 2 + 1) * t))).cut(cq.Workplane("XY").sphere(d / 2).translate((0, 0, up)))
    s = s.cut(bore((-L, -y1, 0), (L, -y1, 0)))
    s = s.cut(cq.Workplane("XY").box(60, 20, H + 2).translate((0, -y1 - d / 2 - b["wall"] - 10, 0)))    # thin wall beside the third passage
    for y, z in ((y1, 0), (0, up - (L / 2) * t), (-y1, 0)):
        for sx in (1, -1):
            s = s.cut(bore((sx * (L / 2 + 1), y, z), (sx * (L / 2 - 9), y, z), 8.8))
    return s.val()


def drawings(c: dict) -> None:
    import cadquery as cq
    from matplotlib.backends.backend_pdf import PdfPages
    from sheet import Sheet
    out = os.path.join(HERE, "out")
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    pj, mat = "Head alloy samples, stage T0", c["print"]["alloy"] + ", printed"
    count = lambda *ids: sum(t["count"] for t in c["test"] if t["id"][0] in ids)
    how = "Print, age, heat 500 h at 250 °C where listed, then machine"
    common = ["Print direction upright: sample axis along the build direction. Flat: axis level. Mark the build number, place on the",
              "   plate and direction on one end face. Keep the mark through every step.",
              f"Blanks Ø{c['print']['blank_diameter']:.0f} x {c['print']['blank_length']:.0f}, printed with the same settings, layer and powder lot as a head would be.",
              f"In this order: age {c['print']['aging']}; where the test list says so, heat {c['print']['exposure']}; then machine.",
              "Give the powder's chemistry and size, machine, settings and density with the blanks."]
    solids = {}
    rows = list(csv.reader(open(os.path.join(out, "test_list.csv"), encoding="utf-8")))
    with PdfPages(os.path.join(out, "head_alloy_sample_drawings.pdf"), metadata={"CreationDate": None, "Title": "Head alloy sample drawings"}) as pdf:
        S = Sheet("SA-100", "Request and test list", mat, "See the sheets", 1.0, "see list", None, project_name=pj)
        T = lambda x, y, t, **k: S.ax.text(x, y, t, **{"fontsize": 7.4, "va": "top", **k})
        T(18, 278, "Request: print, treat, machine and test samples of a cylinder head alloy", fontsize=12, fontweight="bold")
        for i, t in enumerate([
                f"Alloy: {c['print']['alloy']}, laser powder bed fusion. It is for the head of an open-source engine whose metal reaches about 250 °C. No published strength",
                "between 150 and 250 °C was found, so no head will be made until these tests pass. Please quote sets A to E together or separately, with time and any set you cannot do.",
                f"In parallel, if you can print it: the same list in the reserve alloy, {c['print']['reserve']}."]):
            T(18, 267 - 5.4 * i, t)
        xs = (18, 32, 104, 172, 192, 222, 248, 268, 292)
        heads = ("set", "test", "method", "°C", "500 h at 250 °C", "direction", "samples", "drawing", "must reach")
        for j, row in enumerate([heads] + rows[1:]):
            y = 243 - 8.0 * j
            for x, t in zip(xs, row):
                T(x, y, t.replace("250 C", "250 °C"), fontsize=6.6, fontweight="bold" if j == 0 else "normal")
            S.ax.plot([16, 404], [y - 5.4] * 2, color="#9aa1aa", lw=0.3)
        S.notes((14, 126), [
            f"Yield is judged by a lower bound: at least {c['accept']['share']:.0%} of the metal above it, with {c['accept']['confidence']:.0%} confidence. For 10 samples: mean less 2.355",
            "   standard deviations; for 5: mean less 3.407.",
            "Fatigue staircase B1: start at 105 MPa, step 8 MPa, stop at 10 million cycles. Any test speed that keeps the sample at 175 ±3 °C.",
            "B2: 85 MPa, stop at 100 million cycles. Photograph and describe where each broken sample started to crack.",
            "Soak each hot test 30 minutes at temperature before loading.",
            "Print all sets in one build or note which build each sample came from. Put spares and offcuts aside; do not discard broken samples.",
            "If hot isostatic pressing is proposed, quote it as a second full set. Do not mix treated and untreated samples.",
            "Report every sample, also failed or excluded ones, with raw data files and calibration dates. Results will be published openly.",
            "Tell us before changing the alloy, heat treatment, print settings or a drawing."], 6.2)
        S.save(pdf)
        for num, key, title, end_d, ids, fin, extra in (
                ("SA-101", "tensile", "Tensile sample", c["tensile"]["thread_diameter"], "A", "Ra 0.8 on the parallel length", [f"Gauge length {c['tensile']['gauge']:.0f} (5 diameters). No undercut where the radius meets the parallel length.", "The parallel length may taper toward its middle by up to 0.05. Report yield at 0.2 %, tensile strength, elongation, full curves."]),
                ("SA-102", "fatigue", "Fatigue sample", c["fatigue"]["end_diameter"], "B", "Polish along the axis, Ra 0.2", ["Last 0.5 by light turning cuts of 0.1 or less, then polish along the axis. No marks across it at 20x.", "Parallel length and both ends in line within 0.01. Store clean, dry and untouched."]),
                ("SA-103", "strain", "Strain-cycling sample", c["strain"]["end_diameter"], "C", "Polish along the axis, Ra 0.2", ["As SA-102 for machining and polishing.", f"Total strain range {c['accept']['strain_range_percent']:.2f} %, held 60 s in compression each cycle. Stop at a 25 % load drop."])):
            s = c[key]
            v, L, dz = waisted(s, end_d)
            solids[f"{key}_sample"] = v
            S = Sheet(num, title, mat, fin, 2.0, f"{count(ids)} + 2 spare", None, project_name=pj)
            k, a = 2.0, (170, 190)
            S.view(v, a, (0, -1, 0), Z, label=None); S.view(v, (345, 190), Z, X, hidden=False, label="End")
            S.center((a[0] - k * L / 2 - 6, a[1]), (a[0] + k * L / 2 + 6, a[1]))
            r, p2, z2 = k * s["diameter"] / 2, k * s["parallel"] / 2, k * (s["parallel"] / 2 + dz)
            S.dim((a[0] - p2, a[1] - r), (a[0] + p2, a[1] - r), a[1] - 32, f"{s['parallel']:.0f} ±0.2 parallel")
            S.dim((a[0] - k * L / 2, a[1] - k * end_d / 2), (a[0] + k * L / 2, a[1] - k * end_d / 2), a[1] - 46, f"{L:.1f} ±0.3")
            S.dim((a[0] + z2, a[1] - k * end_d / 2), (a[0] + k * L / 2, a[1] - k * end_d / 2), a[1] - 32, f"{s['end']:.0f}")
            S.note((a[0], a[1] + r), (a[0] + 14, a[1] + 34), f"Ø{s['diameter']:.2f} ±0.02")
            S.note((a[0] - p2 - k * dz * 0.45, a[1] + r + k * 0.5), (a[0] - 52, a[1] + 34), f"R{s['radius']:.0f} ±0.5,\nblends smoothly", ha="center")
            S.note((a[0] + k * (L / 2 - 6), a[1] + k * end_d / 2), (a[0] + k * L / 2 - 8, a[1] + 34), f"{s['thread']}-6g, both ends" if "thread" in s else f"Ø{end_d:.0f} h6, both ends", ha="center")
            S.frame((22, 262), "runout", "0.02", "A-B"); S.ax.text(20, 270, "Parallel length to the two ends A-B:", va="center", fontsize=6.6)
            S.notes((14, 100), common + extra, 6.2)
            S.save(pdf)
        d, r = c["disc"], c["rod"]
        disc = cq.Workplane("XY").circle(d["diameter"] / 2).extrude(d["thickness"]).val()
        bar = cq.Workplane("XY").circle(r["diameter"] / 2).extrude(r["length"]).val()
        solids.update(conduction_disc=disc, expansion_rod=bar)
        S = Sheet("SA-104", "Heat conduction disc and expansion rod", mat, "Faces ground, Ra 0.8", 4.0, "6 discs, 4 rods", None, project_name=pj)
        S.view(disc, (90, 200), Z, X, hidden=False, label="Disc"); S.view(disc, (160, 200), (0, -1, 0), Z, label="Side")
        S.dim((160, 200 + 2 * d["diameter"]), (160 + 4 * d["thickness"], 200 + 2 * d["diameter"]), 236, f"{d['thickness']:.2f} ±0.02")
        S.dim((90 - 2 * d["diameter"], 200), (90 + 2 * d["diameter"], 200), 240, f"Ø{d['diameter']:.1f} 0/-0.1", along="x")
        S.view(bar, (230, 200), (0, -1, 0), Z, label="Rod")
        S.dim((230, 200 - 12), (230 + 4 * r["length"], 200 - 12), 172, f"{r['length']:.2f} ±0.05, ends flat and parallel 0.02")
        S.dim((230, 200 - 2 * r["diameter"]), (230, 200 + 2 * r["diameter"]), 218, f"Ø{r['diameter']:.0f} ±0.05", along="y")
        S.ax.text(20, 266, "Disc: faces parallel within 0.01.", fontsize=6.8)
        S.notes((14, 100), common + ["Half of the discs and rods upright, half flat. Heat flows through the disc's thickness, along its print direction mark.",
                                     "Conduction = diffusivity x heat capacity x density, each measured on this metal."], 6.2)
        S.save(pdf)
        b = c["block"]
        v = block(c)
        solids["passage_block"] = v
        L, W, H = b["size"]
        S = Sheet("SA-105", "Passage block", mat, "As printed inside. Machine only the ends and ports", 1.5, "2", v.Volume() * 2.7e-6, project_name=pj)
        k, a, e = 1.5, (110, 205), (110, 138)
        S.view(v, a, Z, X, label="From above"); S.section(v, e, (0, 0, 0), (0, -1, 0), X, "Section through the bent passage"); S.view(v, (270, 205), X, Y, label="End")
        S.dim((a[0] - k * L / 2, a[1] + k * W / 2), (a[0] + k * L / 2, a[1] + k * W / 2), a[1] + k * W / 2 + 12, f"{L:.0f}")
        S.dim((270 + k * W / 2, 205 - k * H / 2), (270 + k * W / 2, 205 + k * H / 2), 270 + k * W / 2 + 12, f"{H:.0f}", along="y")
        S.dim((270 - k * W / 2, 205 + k * H / 2), (270 + k * W / 2, 205 + k * H / 2), 205 + k * H / 2 + 12, f"{W:.0f}")
        S.note((a[0] - 20, a[1] + k * (W / 2 - 9)), (a[0] + 88, a[1] + 40), f"3 passages Ø{b['passage']:.1f}, as printed", ha="left")
        S.note((a[0] + 12, a[1] - k * (W / 2 - 9 + b["passage"] / 2 + b["wall"] / 2)), (a[0] + 88, a[1] - 34), f"wall {b['wall']:.1f} beside this passage")
        S.note((a[0] - k * L / 2 + 4, a[1]), (a[0] - k * L / 2 - 6, a[1] + 34), f"6 ports {b['port']} x 9", ha="center")
        S.notes((14, 100), ["Print in the same position as the head. No supports inside the passages.",
                            "Remove the powder, then CT scan the block: no trapped powder, no pore above 0.2 within 1 of a passage.",
                            "Measure each passage's size and roughness from the scan: Ø3.3 minimum everywhere.",
                            "Flow each passage with water at 50 kPa and record the flow. The two straight ones must agree within 10 %.",
                            "Hold each passage at 20 bar for 10 minutes: no leak. Then raise to 100 bar: no crack in the thin wall.",
                            "Cut one block in two and photograph the passages."], 6.2)
        S.save(pdf)
    for n, v in solids.items():
        cq.exporters.export(cq.Workplane(obj=v), os.path.join(out, f"{n}.step"))


def order(c: dict) -> None:
    with open(os.path.join(HERE, "out", "test_list.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["set", "test", "method", "temperature_c", "500 h at 250 C first", "print direction", "samples", "drawing", "must reach"])
        a = c["accept"]
        for t in c["test"]:
            k, T = t["id"], t["temperature"]
            goal = {"A": f"yield {needed(c, 'yield', T):.0f} MPa as a lower bound", "B": f"{needed(c, 'fatigue', T):.0f} MPa", "C": f"{a['strain_cycles_min']} cycles at {a['strain_range_percent']} % range",
                    "D": f"{a['conductivity_min']:.0f} W/mK or more, 100 to 250 C", "E": "notes on SA-105"}[k[0]]
            if k == "A5":
                goal = "for comparison"
            if k == "B2":
                goal = f"all unbroken at {a['fatigue_level_factor'] * needed(c, 'fatigue', T):.0f} MPa"
            if k == "D2":
                goal = "report"
            w.writerow([k, t["what"], t["method"], T, "yes" if t["exposed"] else "no", t["direction"], t["count"], {"A": "SA-101", "B": "SA-102", "C": "SA-103", "D": "SA-104", "E": "SA-105"}[k[0]], goal])


if __name__ == "__main__":
    c = load()
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    order(c)
    drawings(c)
