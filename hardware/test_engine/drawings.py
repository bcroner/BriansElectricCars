#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drawing set TE-100 to TE-150: out/test_engine_drawings.pdf, from the solids in parts.py, housing.py and head.py."""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts  # noqa: E402  (puts ../common on the path)
import housing  # noqa: E402
import head as head_parts  # noqa: E402
import head_sheets  # noqa: E402
import joint_sheets  # noqa: E402
import fluids_sheets  # noqa: E402
import gas_sheets  # noqa: E402
import stand_sheets  # noqa: E402
import housing_sheets  # noqa: E402
from sheet import Sheet  # noqa: E402

X, Y, Z, NY, NX = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0), (-1, 0, 0)


def mass(v, rho=parts.STEEL):
    return v.Volume() * rho


def piston(p):
    v, Q, g, P = parts.piston(p).val(), p["fea"]["piston"], p["eng"]["geometry"], p["piston"]
    S = Sheet("TE-101", "Piston", P["material"], "Crown: 0.3 plasma-sprayed zirconia over bond coat. Skirt: graphite coating", 1.5, "2 (1 spare)", mass(v), issue="B")
    s, a, b, top = 1.5, (95, 185), (262, 185), g["compression_height"]
    S.section(v, a, (0, 0, 0), NY, X, "Section A-A, along the pin", drop=16)
    S.section(v, b, (0, 0, 0), X, Y, "Section B-B, across the pin")
    S.view(v, (358, 112), (0, 0, -1), X, hidden=False, label="From below", scale=1.0)
    R, Rt = (g["bore"] - P["cold_skirt_clearance"]) / 2, (g["bore"] - P["cold_crown_clearance"]) / 2
    ytop = a[1] + s * top
    S.dim((a[0] - s * Rt, ytop), (a[0] + s * Rt, ytop), ytop + 24, f"Ø{2 * Rt:.2f} 0/-0.03 at crown")
    S.dim((a[0] - s * Q["bowl_radius"], ytop), (a[0] + s * Q["bowl_radius"], ytop), ytop + 13, f"Ø{2 * Q['bowl_radius']:.0f} ±0.1")
    depth = parts.cylinder.chamber(p["cyl"])["bowl"] * 1e3 / (math.pi * Q["bowl_radius"] ** 2)
    S.dim((a[0] - s * R, a[1]), (a[0] - s * R, ytop), a[0] - s * R - 9, f"{top:.0f} ±0.02")
    S.dim((a[0] + s * R, ytop), (a[0] + s * R, ytop - s * Q["skirt_length"]), a[0] + s * R + 12, f"{Q['skirt_length']:.0f}")
    d = p["cyl"]["piston"]["pin_diameter"]
    w = p["cyl"]["piston"]["small_end_width"] + 1
    zb = a[1] + s * (-Q["boss_half_height"] + 4)
    S.dim((a[0] - s * w / 2, zb), (a[0] + s * w / 2, zb), zb - 8, f"{w:.0f} +0.1/0", size=6.4)
    S.note((a[0] + s * 24, a[1] + s * d / 2), (a[0] + 78, a[1] - 34), f"Ø{d:.0f} G6 (+0.020/+0.007), Ra 0.2,\nboth bosses in line within 0.005")
    clip = p["pin"]["length"] / 2 + 0.15
    S.note((a[0] - s * (clip + 0.6), a[1] - s * d / 2), (a[0] - 70, a[1] - 46), f"circlip grooves Ø{d + 2:.0f} H12 x 1.3,\n{2 * clip:.1f} ±0.05 between inner faces", ha="left")
    r0, r1, z0, z1 = Q["gallery"]
    yb = b[1] + s * top
    S.note((b[0] + s * (r0 + r1) / 2, yb + s * (z0 + z1) / 2), (b[0] + 62, yb + 20), f"oil gallery, all round:\nØ{2 * r0:.1f} to Ø{2 * r1:.1f}, {-z1:.1f} to {-z0:.1f}\nbelow the crown, corners R{Q['gallery_fillet']:.1f}")
    S.note((b[0] - s * 10, yb - s * depth), (b[0] - 40, yb + 20), f"bowl {depth:.2f} deep, set to\n{parts.cylinder.chamber(p['cyl'])['bowl']:.1f} ±0.1 cm³ before coating", ha="right")
    S.note((b[0], yb - s * (depth + Q["bowl_floor"])), (b[0] - 30, b[1] - 38), f"{Q['bowl_floor']:.1f} ±0.15 metal under bowl", ha="right")
    for i, (z, h) in enumerate(Q["grooves"]):
        S.note((b[0] + s * (R - 1), yb + s * (z - h / 2)), (b[0] + s * R + 12, yb - 3 - 7 * i), ["ring 1", "ring 2", "oil ring"][i] + f": {-z:.1f} down, {h:.1f} +0.03/+0.01", size=6)
    S.notes((14, 78), [
        "Make in two forgings, joined by friction welding or laser at the gallery. Inspect the joint by ultrasound, 100 %.",
        f"Skirt Ø{2 * R:.2f} is the largest cold size, across the pin, 12 below the pin axis. Skirt wall {Q['skirt_wall']:.1f}.",
        "The skirt's barrel and oval shape and the ring clearances must be set by the piston and ring maker for these",
        f"   temperatures: crown edge 476 °C, top groove 262 °C, skirt about 130 °C.",
        f"Ring groove bottoms Ø{2 * (g['bore'] / 2 - 0.05 - Q['groove_depth']):.1f} -0.1. Groove sides Ra 0.4, square to the skirt axis within 0.02.",
        "Gallery wall to bowl is 1.2 at its thinnest. Reject below 1.0 after machining, by ultrasound.",
        "Gallery feed and drain: 2 x Ø6, one at x 19, y 28, one at x -19, y -28 (x along the pin, from the piston's axis), position 0.1.",
        "   The one at x 19, y 28 goes over the cooling jet, TE-132. Mark that side of the crown: it goes to the rear and the intake side.",
        f"Two pistons and pins must match within 2 g."], 6.2)
    return S


def pin(p):
    v, q, d = parts.pin(p).val(), p["pin"], p["cyl"]["piston"]["pin_diameter"]
    S = Sheet("TE-102", "Piston pin", q["material"], "Superfinish, then DLC coating 2 to 3 µm on the outside", 2.5, "2 (1 spare)", mass(v))
    s, a = 2.5, (150, 175)
    S.section(v, a, (0, 0, 0), NY, X, "Section"); S.view(v, (300, 175), X, Y, label="End")
    h, r = s * q["length"] / 2, s * d / 2
    S.center((a[0] - h - 8, a[1]), (a[0] + h + 8, a[1]))
    S.dim((a[0] - h, a[1] + r), (a[0] + h, a[1] + r), a[1] + r + 16, f"{q['length']:.0f} 0/-0.1")
    S.dim((a[0] - h, a[1] - r), (a[0] - h, a[1] + r), a[0] - h - 14, f"Ø{d:.0f} 0/-0.005 after coating")
    S.dim((a[0] + h, a[1] - s * q["bore"] / 2), (a[0] + h, a[1] + s * q["bore"] / 2), a[0] + h + 12, f"Ø{q['bore']:.0f} ±0.1")
    S.note((a[0] + h - 1, a[1] + r - 1), (a[0] + h + 14, a[1] + r + 10), "R0.8, both ends, polished")
    S.frame((a[0] - 20, a[1] + r + 26), "cylindricity", "0.002")
    S.notes((14, 78), ["Outside Ra 0.04 before coating. Bore Ra 0.8, no tool marks across the axis.", "Case 0.6 to 0.9 deep after grinding, outside and bore. Etch check for grinding burn.",
                       "Magnetic particle inspection, 100 %. No indications allowed.", "Pin floats in the rod bush and the piston. Clearance in the bush 0.012 to 0.022."])
    return S


def liner(p):
    v, q, B = parts.liner(p).val(), p["liner"], p["eng"]["geometry"]["bore"]
    S = Sheet("TE-103", "Cylinder liner", q["material"], "Plateau honed", 1.0, "2 (1 spare)", mass(v, parts.IRON), issue="B")
    a = (120, 262)
    S.section(v, a, (0, 0, 0), NY, X, "Section")
    L, Rf, Ro = q["length"], q["flange_diameter"] / 2, B / 2 + q["wall"]
    S.center((a[0], a[1] + 6), (a[0], a[1] - L - 4))
    S.dim((a[0] - Rf, a[1]), (a[0] + Rf, a[1]), a[1] + 14, f"Ø{2 * Rf:.0f} h6 (0/-0.022)")
    S.dim((a[0] - B / 2, a[1] - 90), (a[0] + B / 2, a[1] - 90), a[1] - 78, f"Ø{B:.0f} +0.015/0, honed")
    S.dim((a[0] - Ro, a[1] - 60), (a[0] + Ro, a[1] - 60), a[1] - 48, f"Ø{2 * Ro:.0f} ±0.05")
    S.dim((a[0] - Rf, a[1]), (a[0] - Ro, a[1] - L), a[0] - Rf - 26, f"{L:.0f} ±0.2", along="y")
    S.dim((a[0] - Rf, a[1]), (a[0] - Rf, a[1] - q["flange_height"]), a[0] - Rf - 12, f"{q['flange_height']:.0f} ±0.01", along="y")
    Rs = q["seal_land"] / 2
    S.note((a[0] + Rs, a[1] - L + 10), (a[0] + 78, a[1] - L + 4), f"seal land Ø{2 * Rs:.0f} f7 (-0.036/-0.071), Ra 0.8")
    for i, (z, w) in enumerate(q["seal_grooves"]):
        S.note((a[0] + Rs - 1.5, a[1] - z - w / 2), (a[0] + 78, a[1] - z + 8 - 5 * i), f"O-ring groove {i + 1}: {z:.0f} down, {w:.1f} +0.2/0 wide, bottom Ø{2 * (Rs - q['seal_groove_depth']):.1f} 0/-0.1")
    S.note((a[0] + Ro, a[1] - q["flange_height"]), (a[0] + 78, a[1] - 24), f"undercut R{q['undercut']:.0f} x 0.3 deep, rolled")
    S.note((a[0] + B / 2 + 1, a[1] - L + 1.5), (a[0] + 78, a[1] - L - 5), "lead-in 2 x 27°, polished")
    S.datum((a[0] - Rf + 3, a[1] - q["flange_height"]), (a[0] - Rf - 4, a[1] - 24), "A")
    S.frame((300, 240), "cylindricity", "0.008"); S.ax.text(298, 242.4, "bore, free state:", ha="right", va="center", fontsize=6.8)
    S.frame((300, 231), "perpendicular", "0.01", "A"); S.ax.text(298, 233.4, "bore to the flange's seat:", ha="right", va="center", fontsize=6.8)
    S.frame((300, 222), "parallel", "0.005", "A"); S.ax.text(298, 224.4, "top face to the flange's seat:", ha="right", va="center", fontsize=6.8)
    S.notes((14, 78), ["Bore after honing: Rk 0.4 to 0.7, Rpk below 0.2, Rvk 0.8 to 1.5 µm; cross-hatch 45 to 55°.",
                       "Fit the liner in the block and torque a plate in place of the head before the final hone.",
                       "Top face stands 0.05 to 0.08 above the block. Shim or grind the flange to suit.",
                       "Pressure test at 200 bar in a fixture. Magnetic particle inspection, 100 %."])
    return S


def rod(p):
    q, g = p["rod"], p["eng"]["geometry"]
    v = parts.rod(p).val()
    S = Sheet("TE-104", "Connecting rod with cap", q["material"], "Shot peen all over, 0.2 to 0.3 mm A, except bores and joint; then hone", 1.0, "2 (1 spare)", mass(v))
    L, dp, house = g["rod"], p["cyl"]["piston"]["pin_diameter"], g["pin_diameter"] + 2 * q["shell"]
    a, b = (88, 104), (190, 104)
    S.view(v, a, X, Y, label="Front", drop=9); S.section(v, b, (0, 0, 0), NY, X, "Section A-A", drop=18)
    S.section(v, (300, 230), (0, 0, 85), Z, X, "Section B-B, 85 above the big end", scale=2, behind=False)
    S.center((a[0] - 48, a[1]), (a[0] + 48, a[1])); S.center((a[0] - 26, a[1] + L), (a[0] + 26, a[1] + L)); S.center((a[0], a[1] - 50), (a[0], a[1] + L + 26))
    S.dim((a[0] - 26, a[1]), (a[0] - 26, a[1] + L), a[0] - 62, f"{L:.0f} ±0.02")
    S.note((a[0] + house / 2 * 0.71, a[1] + house / 2 * 0.71), (a[0] + 34, a[1] + 58), f"Ø{house:.0f} +0.013/0 with cap\nbolted up, Ra 0.6", ha="left")
    S.note((a[0] - 9.5, a[1] + L + 9.5), (a[0] - 26, a[1] + L + 27), f"Ø{dp + 2 * q['bush']:.0f} H6 for bush;\nbush honed to Ø{dp:.0f} +0.017/+0.012", ha="right")
    S.note((a[0] + q["small_od"] / 2 * 0.8, a[1] + L + q["small_od"] / 2 * 0.6), (a[0] + 28, a[1] + L + 20), f"Ø{q['small_od']:.0f} ±0.1")
    S.dim((a[0] - q["bolt_x"], a[1] - 20), (a[0] + q["bolt_x"], a[1] - 20), a[1] - 56, f"{2 * q['bolt_x']:.0f} ±0.03, bolts")
    S.dim((a[0] - q["half_width_max"], a[1]), (a[0] + q["half_width_max"], a[1]), a[1] - 65, f"{2 * q['half_width_max']:.0f} max: passes up through the bore")
    S.dim((b[0] - q["width_small"] / 2, b[1] + L + q["small_od"] / 2), (b[0] + q["width_small"] / 2, b[1] + L + q["small_od"] / 2), b[1] + L + q["small_od"] / 2 + 9, f"{q['width_small']:.1f} 0/-0.1", size=6.2)
    zc = b[1] - house / 2 - q["cap"]
    S.dim((b[0] - q["width_big"] / 2, zc), (b[0] + q["width_big"] / 2, zc), zc - 9, f"{q['width_big']:.1f} 0/-0.05", size=6.2)
    S.dim((b[0] + q["width_big"] / 2, zc), (b[0] + q["width_big"] / 2, zc + q["cap"]), b[0] + 24, f"{q['cap']:.1f}", along="y")
    c, D = (300, 230), q["depth_bottom"] + (q["depth_top"] - q["depth_bottom"]) * (85 - house / 2 - 4) / (L - q["small_od"] / 2 + 3 - house / 2 - 4)
    S.dim((c[0] - q["width_shank"], c[1] + D), (c[0] + q["width_shank"], c[1] + D), c[1] + D + 9, f"{q['width_shank']:.0f} ±0.1")
    S.dim((c[0] + q["width_shank"], c[1] - D), (c[0] + q["width_shank"], c[1] - D + 2 * q["flange"]), c[0] + 32, f"{q['flange']:.1f} ±0.1", along="y")
    S.note((c[0] + q["web"], c[1]), (c[0] + 34, c[1] + 4), f"web {q['web']:.1f} ±0.1")
    S.frame((262, 176), "parallel", "0.02 / 100", "A"); S.ax.text(260, 178.4, "small end to big end, bend:", ha="right", va="center", fontsize=6.8)
    S.frame((262, 168), "parallel", "0.04 / 100", "A"); S.ax.text(260, 170.4, "and twist:", ha="right", va="center", fontsize=6.8)
    S.frame((262, 160), "cylindricity", "0.005"); S.ax.text(260, 162.4, "big-end bore:", ha="right", va="center", fontsize=6.8)
    S.ax.text(300, 162.4, "A = big-end bore axis", va="center", fontsize=6.8)
    S.notes((226, 148), [
        f"H-section tapers from {q['depth_bottom']:.0f} deep at the big end to {q['depth_top']:.0f} at the small end. Pocket corners R3.",
        "All changes of section R4 minimum and polished along the rod. The model shows some sharp; the drawing rules.",
        f"Bolts: 2 x M8x1, 2,000 MPa class rod bolts. Holes Ø{q['bolt_hole']:.1f}, in the cap; threads in the rod M8x1-5H, full depth.",
        "   Tighten by measured stretch to 36 kN. Record each bolt. Use once for running.",
        "   Dowel sleeves or fitted shanks locate the cap: joint must repeat within 0.005.",
        f"Cap parts on the big-end center line. Mark rod and cap as a pair.",
        f"Bush: lead bronze, {q['bush']:.1f} wall, pressed 0.04 to 0.07, two oil holes lined up with the rod's.",
        f"Shells: {q['shell']:.1f} wall, coated for 80 MPa. Running clearance 0.045 to 0.065.",
        "Magnetic particle inspection after peening. Weigh each end; match pair within 1 g."], 6.0)
    return S


def crank(p):
    q, g = p["crank"], p["eng"]["geometry"]
    v = parts.crank(p).val()
    Dm, Dp, r = p["cyl"]["test_engine"]["main_diameter"], g["pin_diameter"], g["stroke"] / 2
    S = Sheet("TE-105", "Crankshaft", q["material"], "Nitride journals and fillets, then grind and polish journals", 1.0, "1", mass(v), issue="B")
    a, b = (128, 190), (330, 190)
    S.view(v, a, NY, X, label="Side"); S.view(v, b, NX, NY, hidden=False, label="From the front (nose) end", drop=8)
    pl, w, ml = q["pin_length"] / 2, q["web"], q["main_length"]
    e = pl + w + ml
    S.center((a[0] - e - q["nose_length"] - 1, a[1]), (a[0] + e + q["flange"] + 12, a[1])); S.center((a[0] - pl - 4, a[1] + r), (a[0] + pl + 4, a[1] + r))
    yb = a[1] - q["counterweight_radius"]
    base = yb - 17
    for x0, x1, t in ((-pl, pl, f"{2 * pl:.1f} +0.1/0"), (-pl - w, -pl, f"{w:.0f} ±0.1"), (pl, pl + w, f"{w:.0f} ±0.1"), (-e, -pl - w, f"{ml:.0f} ±0.1"), (pl + w, e, f"{ml:.0f} ±0.05"), (e, e + q["flange"], f"{q['flange']:.0f}"), (-e - q["nose_length"], -e, f"{q['nose_length']:.0f}")):
        S.dim((a[0] + x0, yb), (a[0] + x1, yb), base, t, size=6)
    S.dim((a[0] - e - q["nose_length"], yb), (a[0] + e + q["flange"], yb), base - 10, f"{2 * e + q['nose_length'] + q['flange']:.0f}")
    S.dim((a[0], a[1]), (a[0], a[1] + r), a[0] + pl + w + 14, f"{r:.0f} ±0.03", along="y")
    S.note((a[0] - 4, a[1] + r + Dp / 2), (a[0] - 34, a[1] + r + Dp / 2 + 22), f"pin Ø{Dp:.0f} h5 (0/-0.013), Ra 0.1", ha="right")
    S.note((a[0] - pl - w - 24, a[1] + Dm / 2), (a[0] - 74, a[1] + 55), f"2 mains Ø{Dm:.0f} h5 (0/-0.013), Ra 0.1", ha="center")
    S.note((a[0] - e - 20, a[1] + q["nose_diameter"] / 2), (a[0] - 92, a[1] + 40), f"nose Ø{q['nose_diameter']:.0f} h6;\nM16 x 30 deep in the end;\nkeyway 14 P9 x 5.5, toward the throw", ha="center")
    S.note((a[0] + pl - 0.8, a[1] + r + Dp / 2 + 0.8), (a[0] + 36, a[1] + r + Dp / 2 + 22), f"fillets R{q['fillet']:.0f} ±0.2 at pin and mains,\ndeep rolled before nitriding, Ra 0.2")
    S.note((a[0] + e + 9, a[1] + q["flange_diameter"] / 2), (a[0] + 86, a[1] + 74), f"flange Ø{q['flange_diameter']:.0f} ±0.1")
    S.note((a[0] + e + q["flange"] + 5, a[1] - q["spigot"] / 2), (a[0] + e + 16, a[1] - 58), f"spigot Ø{q['spigot']:.0f}\nh6 x 5", ha="center")
    S.note((a[0] - pl - w - 19, a[1] - 8), (a[0] - 88, a[1] - 52), f"oil way Ø{q['oil_hole']:.0f}, straight, front main to pin;\nleaves the pin {q['oil_exit_deg']:.0f}° ahead of the throw.\nMouths R2, polished", ha="center")
    ang, R = parts.balance(p), q["counterweight_radius"]
    S.note((b[0] + R * math.sin(math.radians(30)), b[1] - R * math.cos(math.radians(30))), (b[0] + 40, b[1] - 92), f"counterweights R{R:.0f},\n±{ang:.1f}° each side of the throw line", ha="center")
    S.note((b[0], b[1] + r + (Dp + 26) / 2 - 1), (b[0] + 14, b[1] + r + 50), f"cheeks R{(Dp + 26) / 2:.0f}, center {r - 1:.0f} up")
    S.frame((22, 262), "runout", "0.01", "A-B"); S.ax.text(20, 270, "Mains A and B, on centers. Nose, flange and spigot to A-B:", va="center", fontsize=6.6)
    S.frame((22, 250), "parallel", "0.01", "A-B"); S.ax.text(56, 252.4, "pin to A-B", va="center", fontsize=6.6)
    S.notes((14, 70), [
        f"Flange: {q['flange_bolts']} x {q['flange_bolt']} through, equally spaced on Ø{q['flange_bolt_circle']:.0f}, position 0.1; one dowel Ø10 m6 reamed with the flywheel.",
        "   Bolts 10.9, 60 kN each. Joint face flat within 0.01, dry.",
        f"Thrust faces on both sides of the rear main, Ø{q['thrust_diameter']:.0f}, Ra 0.2. End float 0.10 to 0.20 there; front main 0.5 clear.",
        "Turns clockwise seen from the front. The oil way leaves the pin on the side that leads.",
        "Balance with a ring on the pin equal to the rod's rotating mass, weighed. Leave below 30 g mm at each main.",
        "   Correct only on the counterweights' rims.",
        "Billet: vacuum arc remelted, ultrasonic tested. Magnetic particle inspection before and after nitriding.",
        "Journals: round within 0.003, straight within 0.004. Running clearance: mains 0.050 to 0.075."], 6.0)
    return S


def shaft(p, which, number, title):
    q, k = p[which], p["shafts"]
    v = parts.shaft(p, which).val()
    S = Sheet(number, title, k["material"], "Bearing seats ground", 1.4, "2", mass(v), issue="B")
    s, a, b = 1.4, (130, 185), (344, 185)
    S.view(v, a, NY, X, label="Side"); S.view(v, b, X, Y, hidden=False, label="From the drive end")
    e, w = q["span"] / 2 + q["bearing_width"] / 2, parts.shaft_width(p, which)
    dl = k["drive_end"] - e
    sh = q["span"] / 2 - q["bearing_width"] / 2
    S.center((a[0] - s * e - 8, a[1]), (a[0] + s * (e + dl) + 8, a[1]))
    y0 = a[1] - s * q["radius"]
    S.dim((a[0] - s * w / 2, y0), (a[0] + s * w / 2, y0), y0 - 12, f"{w:.1f} ±0.05")
    S.dim((a[0] - s * sh, a[1] - s * q["body"] / 2), (a[0] + s * sh, a[1] - s * q["body"] / 2), y0 - 24, f"{2 * sh:.0f} ±0.1 between shoulders")
    S.dim((a[0] + s * sh, a[1] - s * q["bearing_bore"] / 2), (a[0] + s * e, a[1] - s * q["bearing_bore"] / 2), y0 - 12, f"{q['bearing_width']:.0f}")
    S.dim((a[0] - s * e, a[1] - s * 9), (a[0] + s * (e + dl), a[1] - s * 9), y0 - 35, f"{2 * e + dl:.0f}")
    S.note((a[0] - s * (e - 6), a[1] + s * q["bearing_bore"] / 2), (a[0] - 60, a[1] + 60), f"2 seats Ø{q['bearing_bore']:.0f} k5 (+0.011/+0.002)\nfor {q['bearing']}, Ra 0.4", ha="center")
    S.note((a[0] - s * 30, a[1] + s * q["body"] / 2), (a[0] - 6, a[1] + 48), f"Ø{q['body']:.0f}")
    S.note((a[0] + s * (e + 12), a[1] - s * k["drive_diameter"] / 2), (a[0] + 108, a[1] - 40), f"drive seat Ø{k['drive_diameter']:.0f} k6,\nkeyway 6 P9 x 3.5 deep,\nM6 x 16 in each end", ha="center")
    S.note((b[0] + s * q["radius"] * 0.6, b[1] - s * q["radius"] * 0.8), (b[0] + 24, b[1] - s * q["radius"] - 14), f"half disc R{q['radius']:.0f} ±0.05,\nflat through the axis ±0.05", ha="center")
    S.frame((22, 262), "runout", "0.01", "A-B"); S.ax.text(20, 270, "Drive seat and shoulders to the two bearing seats A-B:", va="center", fontsize=6.6)
    M = parts.shaft_moment(p, which) * 1e3
    n = 7000 if which == "shaft_first" else 14000
    S.notes((14, 78), [
        f"Mass times radius must be {M:,.0f} g mm ±0.5 %. Trim on the weight's width and record.",
        "The keyway is opposite the weight, on its center line within 0.5°. It sets the timing: do not move it.",
        f"Turns at up to {n:,} rpm. Shoulder fillets R1 at the bearing seats, polished; R3 where the weight meets the shaft.",
        "Magnetic particle inspection, 100 %. No stamped marks on the shaft body or the weight's flanks.",
        "The model shows the shoulders sharp; the drawing rules."])
    return S


def flywheel(p):
    q, k = p["flywheel"], p["crank"]
    v = parts.flywheel(p).val()
    S = Sheet("TE-108", "Flywheel", q["material"], "Machined all over", 0.4, "1", mass(v))
    s, a, b = 0.4, (100, 182), (240, 182)
    S.section(v, a, (0, 0, 0), NY, X, "Section"); S.view(v, b, X, Y, hidden=False, label="From the dynamometer side")
    R, w = s * q["diameter"] / 2, s * q["width"]
    S.dim((a[0], a[1] - R), (a[0], a[1] + R), a[0] - 22, f"Ø{q['diameter']:.0f} ±0.2", along="y")
    S.dim((a[0], a[1] + R), (a[0] + w, a[1] + R), a[1] + R + 7, f"{q['width']:.0f} ±0.1", along="x")
    S.dim((a[0] + w, a[1] - s * 75), (a[0] + w, a[1] + s * 75), a[0] + w + 14, "Ø150 H8", along="y")
    S.note((a[0] + s * 9, a[1] + s * q["bore"] / 2), (a[0] - 6, a[1] + 50), f"Ø{q['bore']:.0f} H7", ha="right")
    S.note((a[0] + s * k["flange"] / 2, a[1] - s * 44), (a[0] - 6, a[1] - 60), f"{k['flange']:.0f} ±0.05 thick here", ha="right")
    S.note((b[0] + s * 40.6, b[1] + s * 16.8), (b[0] + 84, b[1] + 78), f"{k['flange_bolts']} x Ø12.5 on Ø{k['flange_bolt_circle']:.0f}, position 0.1;\ndowel Ø10 H7 reamed with the crank")
    S.note((b[0] + s * 70.7, b[1] - s * 70.7), (b[0] + 84, b[1] - 74), "8 x M12 x 24 deep on Ø200,\nfor the dynamometer coupling")
    S.notes((14, 72), [
        "SAFETY: this stores about 240 kJ at 7,000 rpm. Run it only inside the enclosure TE-143,",
        "   proven by a burst test and accepted by the test house.",
        "Ultrasonic test the forging and magnetic particle inspect the finished part. No cracks, no weld repair.",
        "Balance alone to G2.5 at 7,000 rpm, by drilling the rim face only, at most Ø12 x 15 deep.",
        "Mounting face runout 0.02 and rim runout 0.05, to the bore.",
        "Spin test at 9,250 rpm for 3 minutes before use, in a spin pit. Bore growth afterward: below 0.01."], 6.2)
    return S


def main() -> int:
    from matplotlib.backends.backend_pdf import PdfPages
    p = head_parts.load()
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    with PdfPages(os.path.join(out, "test_engine_drawings.pdf"), metadata={"CreationDate": None, "Title": "Open V8 test engine drawings"}) as pdf:
        for fn in (housing_sheets.assembly, piston, pin, liner, rod, crank, lambda q: shaft(q, "shaft_first", "TE-106", "First-order balance shaft"), lambda q: shaft(q, "shaft_second", "TE-107", "Second-order balance shaft"), flywheel, *housing_sheets.SHEETS, *head_sheets.SHEETS, *joint_sheets.SHEETS, *fluids_sheets.SHEETS, *gas_sheets.SHEETS, *stand_sheets.SHEETS):
            fn(p).save(pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
