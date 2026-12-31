# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sheets TE-100 and TE-109 to TE-117, from the solids in housing.py. drawings.py calls them."""
from __future__ import annotations

import math

import housing as H
import parts
from sheet import THIN, Sheet

X, Y, Z, NY, NX, NZ = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0), (-1, 0, 0), (0, 0, -1)


def table(S, at, widths, rows, size=5.8, step=4.1):
    """First row is the heading."""
    x0, y = at
    for j, row in enumerate(rows):
        x = x0
        for w, t in zip(widths, row):
            S.ax.text(x + 1, y - step / 2, t, fontsize=size, va="center", weight="bold" if j == 0 else "normal", zorder=8)
            x += w
        S.ax.plot([x0, x0 + sum(widths)], [y - step] * 2, lw=THIN, color="#999999", zorder=7)
        y -= step
    return y


def comp(solids):
    import cadquery as cq
    return cq.Compound.makeCompound([s.val() if hasattr(s, "val") else s for s in solids])


def assembly(p):
    import head as M
    h, g = p["h"], p["eng"]["geometry"]
    S = Sheet("TE-100", "General arrangement and parts list", "", "", 1 / 3, "", None, issue="F")
    r, k = g["stroke"] / 2, p["crank"]
    t = h["train"]
    put = lambda s, x=0.0, y=0.0, z=0.0: s.translate((x, y, z))
    pinz, f = r + g["rod"], p["fire"]
    e = k["pin_length"] / 2 + k["web"] + k["main_length"]
    s, a, b = 1 / 3, (84, 116), (218, 126)
    middle = [H.case(p), put(H.cap(p), 56), put(H.cap(p), -56), H.block(p), put(parts.liner(p), 0, 0, h["deck"]), parts.crank(p), put(parts.rod(p), 0, 0, r), put(parts.piston(p), 0, 0, pinz), put(parts.pin(p), 0, 0, pinz),
              H.front_cover(p), H.rear_cover(p), H.sump(p), M.crank_pulley(p), H.gear(p, "crank"), put(parts.flywheel(p), e + k["flange"])] + [put(q, 0, 0, f) for q in (M.head(p), M.carrier(p), M.lid(p), M.plug_tube(p))]
    for v in middle:
        S.section(v.val(), a, (0, 0, 0), NY, X, scale=s, behind=False)
    S.center((a[0] - 60, a[1]), (a[0] + 60, a[1])); S.center((a[0], a[1] - 60), (a[0], a[1] + 146))
    S.ax.text(a[0], a[1] - 86, "Section along the crank, piston at the top", ha="center", fontsize=7.5, weight="bold")
    cams = M.V.cams_at(p)
    front = [H.case(p), H.block(p), H.front_cover(p), H.sump(p)] + [put(q, 0, 0, f) for q in (M.head(p), M.carrier(p), M.lid(p))] + [put(M.end_plate(p, n), 0, *cams[n]) for n in cams]
    S.view(comp(front + [M.tensioner_bracket(p), M.crank_pulley(p)] + [put(M.cam_pulley(p).union(M.cam_hub(p)), 0, *cams[n]) for n in cams]), b, NX, NY, hidden=False, scale=s)
    B = M.V.belt(p)
    P = lambda q: (b[0] - s * q[0], b[1] + s * q[1])
    for _, _, q0, q1 in B["strands"]:
        S.ax.plot(*zip(P(q0), P(q1)), lw=1.6, color="#a05a20", zorder=9)
    S.ax.text(b[0], b[1] - 63.5, "From the front, without belt guard and flywheel", ha="center", fontsize=7.5, weight="bold")
    tall = f + p["hd"]["carrier"]["top"] + 10
    S.dim((a[0] - 48, a[1] - s * 170), (a[0] - 24, a[1] + s * tall), 22, f"{tall + 170:.0f}", along="y", size=6)
    S.dim((a[0] - s * 141, a[1] - 60), (a[0] + s * 139, a[1] - 66), a[1] - 76, "280 over the flywheel", size=6); S.dim((b[0] - 190 * s, b[1] + 40), (b[0] + 190 * s, b[1] + 40), b[1] + 48, "380", size=6)
    rows = [("no.", "part", "qty")] + [("TE-101", "piston", "1"), ("TE-102", "piston pin", "1"), ("TE-103", "cylinder liner", "1"), ("TE-104", "connecting rod", "1"), ("TE-105", "crankshaft", "1"), ("TE-106", "first-order balance shaft", "2"), ("TE-107", "second-order balance shaft", "2"), ("TE-108", "flywheel", "1"), ("TE-109", "crankcase", "1"),
             ("TE-110", "main bearing cap", "2"), ("TE-111", "cylinder block", "1"), ("TE-112", "balance shaft gears", "8"), ("TE-113", "spindles, spacers, thrust washers", "set"), ("TE-114", "front cover", "1"), ("TE-115", "rear cover", "1"), ("TE-116", "rear bearing housings", "2 + 2"), ("TE-117", "sump", "1"),
             ("TE-118", "cylinder head", "1"), ("TE-119", "valves", "2 + 2"), ("TE-120", "guides, springs, retainers, keepers", "4 each"), ("TE-121", "roller finger follower", "4"), ("TE-122", "camshafts", "1 + 1"), ("TE-123", "cam carrier", "1"), ("TE-124", "cam lid, end plates, plug tube", "set"), ("TE-125", "crank pulley", "1"), ("TE-126", "cam pulley and hub", "2"), ("TE-127", "belt drive, tensioner bracket", "1"), ("TE-128", "head studs, nuts, sleeves", "4 each"), ("TE-129", "head gasket", "1"), ("TE-130", "lid gasket; what seals each joint", "1"), ("TE-131", "oil circuit", "1"), ("TE-132", "piston cooling jet", "1"), ("TE-133", "oil manifold", "1"), ("TE-134", "water circuits", "1"), ("TE-135, 136", "intake and exhaust: layout, circuit", "1"), ("TE-137", "intake adapter", "1"), ("TE-138", "intake tank", "1"), ("TE-139", "exhaust collector", "1"), ("TE-140", "exhaust tank", "1"), ("TE-141", "back-pressure valve", "1"),
             ("TE-142", "test stand, arrangement", "1"), ("TE-143, 144", "flywheel enclosure: ring, plates", "set"), ("TE-145", "engine brackets", "1 + 1"), ("TE-146", "belt guard", "set"), ("TE-147", "shaft to the dynamometer, guard", "1"), ("TE-148", "stand and saddles for the tanks", "1 + 2"), ("TE-149", "encoder bracket", "1"), ("TE-150", "sensors and stop chain", "1")]
    table(S, (308, 288), (18, 62, 14), rows, 5.3, 3.75)
    S.notes((308, 92), ["Bought-in parts: see docs/test-engine.md.", "Flywheel enclosure: not proven yet, TE-143.",
                         "Sides are named as seen from the front.", "   The crank turns clockwise from there."], 6.2)
    return S


def case_front(p):
    h = p["h"]; c, t, bf = h["case"], h["train"], h["bearing_fit"]
    v = H.case(p).val()
    S = Sheet("TE-109", "Crankcase, sheet 1 of 2", c["material"], "Machined at joints and bores; seal and paint the rest", 0.5, "1", v.Volume() * c["density"], issue="B")
    s, a, b, d = 0.5, (122, 186), (276, 186), (366, 186)
    S.view(v, a, NX, NY, hidden=False, label="From the front", drop=22)
    S.section(v, b, (0, 0, 0), NY, X, "Section along the crank", drop=22); S.section(v, d, (0, 122.0, 0), NY, X, "Section, first-order shaft, left", drop=22)
    lo, hi = a[1] + s * c["bottom"], a[1] + s * c["top"]
    S.center((a[0] - 99, a[1]), (a[0] + 99, a[1])); S.center((a[0], lo - 3), (a[0], hi + 3))
    S.dim((a[0] - s * c["half_width"], lo), (a[0] + s * c["half_width"], lo), lo - 16, f"{2 * c['half_width']:.0f}")
    S.dim((a[0] - s * c["slot"] / 2, lo), (a[0] + s * c["slot"] / 2, lo), lo - 7, f"{c['slot']:.0f} H7 for the caps")
    S.dim((a[0] - 95, a[1]), (a[0] - 95, hi), a[0] - 104, f"{c['top']:.0f} ±0.02", along="y")
    S.dim((a[0] - 95, lo), (a[0] - 95, a[1]), a[0] - 104, f"{-c['bottom']:.0f}", along="y")
    S.note((a[0] + s * 25, a[1] + s * 24.5), (a[0] + 14, hi + 22), f"Ø{c['main_housing']:.0f} H6 (+0.019/0), caps bolted up")
    y, z = t["first_left"]["at"]
    S.note((a[0] - s * y - 9, a[1] + s * z + 9), (a[0] - 62, hi + 14), f"2 x Ø{bf['first_outer']:.0f} K6, first-order", ha="center")
    y, z = t["second_left"]["at"]
    S.note((a[0] - s * y, a[1] + s * z + 11.5), (a[0] - 48, hi + 22), f"2 x Ø{bf['second_outer']:.0f} K6, second-order", ha="center")
    y, z = t["idler_right"]["at"]
    S.note((a[0] - s * y + 3, a[1] + s * z + 4), (a[0] + 62, hi + 14), "3 x Ø20 H7 x 10, M10 x 20 below", ha="center")
    X1, I = c["half_length"], c["inner"]
    S.dim((b[0] - s * X1, lo), (b[0] + s * X1, lo), lo - 16, f"{2 * X1:.0f} ±0.05")
    S.dim((b[0] - s * I, lo), (b[0] + s * I, lo), lo - 7, f"{2 * I:.0f}")
    S.dim((b[0] - s * c["spigot"] / 2, hi), (b[0] + s * c["spigot"] / 2, hi), hi + 9, f"Ø{c['spigot']:.0f} H7")
    S.dim((d[0] - s * X1, lo), (d[0] - s * c["boss_inner"], lo), lo - 7, "36")
    S.note((d[0] + s * 54, a[1] + s * (-58 + 46)), (d[0] + 4, hi + 9), "Ø92 H7 through", ha="center")
    rows = [("bore", "y", "z", "from the front wall", "rear wall")]
    for n, lab in (("first_left", "first, left"), ("first_right", "first, right"), ("second_left", "second, left"), ("second_right", "second, right")):
        w = n.split("_")[0]; q = p[f"shaft_{w}"]; yy, zz = t[n]["at"]
        dep = c["half_length"] - (q["span"] / 2 - q["bearing_width"] / 2)
        rows.append((lab, f"{yy:.3f}", f"{zz:.3f}", f"Ø{bf[w + '_outer']:.0f} K6 x {dep:.1f}, then Ø{bf[w + '_lip']:.0f}", f"Ø{h['rear_housing'][w + '_body']:.0f} H7 through"))
    for n, lab in (("idler_right", "spindle, right"), ("idler_left_1", "spindle 1, left"), ("idler_left_2", "spindle 2, left")):
        yy, zz = t[n]["at"]; rows.append((lab, f"{yy:.3f}", f"{zz:.3f}", "Ø20 H7 x 10, M10 x 20", ""))
    y0 = table(S, (14, 93), (28, 20, 18, 56, 30), rows)
    S.ax.text(14, 95, "Bores, from the crank's axis: position 0.02 to the main bearing axis A, axis parallel to A within 0.01 / 100", fontsize=6.2, weight="bold")
    S.notes((14, y0 - 3), ["Bore both walls in one setting, caps bolted to their final clamp. Main axis A: both bores in line within 0.01.",
                           "Snap ring grooves DIN 472 outside each front bearing. Main bores Ra 0.8, shaft bores Ra 1.6.",
                           "Stress relieve after roughing. Leak test with the covers on: 0.5 bar air, 10 minutes."], 5.8)
    S.frame((228, 78), "cylindricity", "0.006"); S.ax.text(226, 80.4, "main bores:", ha="right", va="center", fontsize=6.2)
    S.frame((228, 70), "perpendicular", "0.02", "A"); S.ax.text(226, 72.4, "end faces:", ha="right", va="center", fontsize=6.2)
    S.frame((318, 78), "parallel", "0.02", "A"); S.ax.text(316, 80.4, "top face, flat within 0.02:", ha="right", va="center", fontsize=6.2)
    S.frame((318, 70), "perpendicular", "0.02", "A"); S.ax.text(316, 72.4, "Ø114 bore:", ha="right", va="center", fontsize=6.2)
    return S


def case_back(p):
    h = p["h"]; c = h["case"]
    v = H.case(p).val()
    S = Sheet("TE-109", "Crankcase, sheet 2 of 2: holes", c["material"], "See sheet 1", 0.5, "1", v.Volume() * c["density"], issue="B")
    a, b, d = (112, 214), (314, 240), (314, 140)
    S.view(v, a, X, Y, hidden=False, label="From the rear"); S.view(v, b, Z, Y, hidden=False, label="From above, front at the top"); S.view(v, d, NZ, NY, hidden=False, label="From below")
    pm = lambda q: ", ".join(q)
    studs, pt = h["studs"], c["oil_port"]
    fb, sb, rb = H.front_bolts(h), H.sump_bolts(h), H.rear_bolts(h)
    m8 = sorted({(abs(y), z) for y, z, k in fb if k == "M8"}); m6 = sorted({(abs(y), z) for y, z, k in fb if k == "M6"})
    f = lambda q: "; ".join(f"±{y:g}, {z:g}" if y else f"0, {z:g}" for y, z in q)
    rows = [("face", "holes", "at, from the crank's axis and the cylinder's center plane"),
            ("inside, up", f"4 x {h['cap']['bolt']} x {h['cap']['bolt_thread']:.0f}, main bearing caps", f"x ±56, y ±{h['cap']['bolt_y']:.0f}"),
            ("top", f"4 x {h['block']['stud']} x {c['stud_depth'] - 4:.0f}, drill {c['stud_depth']:.0f}, head studs", f"x ±{studs[0]:.0f}, y ±{studs[1]:.0f}"),
            ("top", "2 x G1/4 x 12, oil to the mains; Ø8 beyond", f"x ±56, y {pt[0]:.0f}; aim at y {c['oil_to'][0]:.0f}, z {c['oil_to'][1]:.0f}"),
            ("top", "G3/4 through, breather", "x 0, y -130"),
            ("top", "Ø16.5 through, piston cooling jet; from inside Ø3 H7 x 5, its pin", "x {:g}, y {:g} ±0.05; x {:g}, y {:g}".format(*p["fl"]["jet"]["at"], *p["fl"]["jet"]["pin"])),
            ("front", f"{sum(k == 'M8' for *_, k in fb)} x M8 x 14, cover", "y, z: " + f(m8)),
            ("front", f"{sum(k == 'M6' for *_, k in fb)} x M6 x 10, cover", "y, z: " + f(m6)),
            ("rear", f"{len(rb)} x M5 x 12, rear cover", "y, z: " + f(sorted({(abs(y), z) for y, z in rb}))),
            ("rear", "10 x M6 x 14, bearing housings: 5 on Ø106, 5 on Ø88", "each side; from the bore's axis outward: 0, ±60, ±120°"),
            ("bottom", f"{len(sb)} x M8 x 14, sump", "x, y: ±56, ±85; ±56, ±155; ±56, ±180.5; 0, ±180.5"),
            ("both sides", "6 each x M12 x 16, engine mounts", "x ±56; z 80, 5, -95")]
    y0 = table(S, (14, 134), (20, 82, 92), rows, 5.6, 4.4)
    S.notes((14, y0 - 4), ["Thread depths are full thread. Position of threaded holes 0.2, of the head studs 0.1 to the Ø114 bore.",
                           "Mains' oil drilling: enters each bore above the joint and meets the shell's groove. Deburr R0.5.",
                           "Flush every drilling at 3 bar, then check with a borescope. Paint nothing inside."], 6.0)
    S.ax.text(14, y0 - 28, "x: + toward the flywheel. y: + to the left seen from the front. z: up.", fontsize=6.6, weight="bold")
    return S


def main_cap(p):
    h = p["h"]; q, c, t = h["cap"], h["case"], h["thrust"]
    v = H.cap(p).val()
    S = Sheet("TE-110", "Main bearing cap", c["material"], "Machined all over", 1.0, "2 (1 front, 1 rear)", v.Volume() * c["density"])
    a, b, w = (120, 200), (255, 200), c["half_length"] - c["inner"]
    S.view(v, a, NX, NY, label="Front"); S.section(v, b, (0, q["bolt_y"], 0), NY, X, "Section through a bolt"); S.view(v, (340, 200), Z, Y, hidden=False, label="Joint face")
    S.dim((a[0] - 62, a[1]), (a[0] + 62, a[1]), a[1] + 24, f"{c['slot']:.0f} +0.020/+0.005, presses into the case")
    S.dim((a[0] - q["bolt_y"], a[1]), (a[0] + q["bolt_y"], a[1]), a[1] + 13, f"{2 * q['bolt_y']:.0f} ±0.05")
    S.dim((a[0] + 62, a[1]), (a[0] + 20, a[1] - q["height"]), a[0] + 74, f"{q['height']:.0f}", along="y")
    S.note((a[0] - 25, a[1] - 24.5), (a[0] - 74, a[1] - 60), f"Ø{c['main_housing']:.0f} H6 with the case\n(+0.019/0), Ra 0.8", ha="center")
    S.note((b[0] + 7.2, b[1] - 30), (b[0] + 28, b[1] - 24), "Ø14.5"); S.note((b[0] + 13, b[1] - 60), (b[0] + 28, b[1] - 50), "Ø26 x 16 deep, square to the hole")
    S.dim((b[0] - w / 2, b[1]), (b[0] + w / 2, b[1]), b[1] + 13, f"{w:.0f} -0.02/-0.04")
    S.frame((320, 262), "flatness", "0.005"); S.ax.text(318, 264.4, "joint face:", ha="right", va="center", fontsize=6.8)
    S.notes((14, 100), ["Bore together with the crankcase, caps bolted to their final clamp. Stamp the case's number, F or R, and an arrow to the front.",
                        f"Bolts {q['bolt']}, class 10.9, hardened washers. Tighten to {q['bolt_clamp'] / 1e3:.0f} kN each, measured by stretch or by torque and angle.",
                        "Fit by cooling the cap or by light press. Never file it. The sides hold it: no dowels.",
                        "Bearing shells: 65 journal, 70 housing, 30 wide, lower shell plain, upper grooved. Running clearance 0.050 to 0.075.",
                        f"Rear main only: thrust half washers (TE-113) on both sides of case and cap, {t['thickness']:.2f} thick; end float 0.10 to 0.20."], 6.4)
    return S


def block(p):
    h, li = p["h"], p["liner"]; b, c, deck = h["block"], h["case"], h["deck"]
    v = H.block(p).val()
    S = Sheet("TE-111", "Cylinder block", c["material"], "Machined at joints and bores; coolant space as cast", 1.0, "1", v.Volume() * c["density"], issue="C")
    a, d, z = (105, 40), (280, 193), lambda q: 40 + q - 0.0
    S.section(v, a, (0, 0, 0), X, Y, None); S.view(v, d, Z, X, hidden=False, label="From above", drop=4)
    od, seat = p["eng"]["geometry"]["bore"] + 2 * li["wall"], deck - li["flange_height"]
    top = z(deck)
    S.center((a[0], z(82)), (a[0], top + 5))
    S.ax.text(a[0], z(84), "Section across the engine", ha="center", va="top", fontsize=7.5, weight="bold")
    S.dim((a[0] - 52, top), (a[0] + 52, top), top + 7, f"Ø{li['flange_diameter']:.0f} H7 (+0.035/0)")
    S.dim((a[0] - od / 2, z(210)), (a[0] + od / 2, z(210)), z(197), f"Ø{od + 0.1:.1f} H7 through the ledge")
    S.dim((a[0] - b["jacket"] / 2, z(165)), (a[0] + b["jacket"] / 2, z(165)), z(170), f"Ø{b['jacket']:.0f} coolant space")
    S.dim((a[0] - li["seal_land"] / 2, z(100)), (a[0] + li["seal_land"] / 2, z(100)), z(107), f"Ø{li['seal_land']:.0f} H7, Ra 0.8")
    S.dim((a[0] - c["spigot"] / 2, z(88)), (a[0] + c["spigot"] / 2, z(88)), z(94), f"Ø{c['spigot']:.0f} g6")
    S.dim((a[0] + 78, z(c["top"])), (a[0] + 78, top), a[0] + 92, f"{deck - c['top']:.2f} ±0.02", along="y")
    S.note((a[0] - 49.5, z(seat)), (a[0] - 66, top + 10), f"seat {li['flange_height'] - 0.065:.3f} ±0.01 deep", ha="center")
    S.dim((a[0] - 57, z(88)), (a[0] - 78, z(118)), a[0] - 86, f"{b['spigot_length']:.0f}", along="y")
    S.note((a[0] - 70, z(b["jacket_from"] + 12)), (a[0] - 88, z(150)), "G1/2,\ncoolant in", ha="center")
    S.note((a[0] + 70, z(seat - b["ledge"] - 11)), (a[0] + 66, z(128)), "G1/2,\ncoolant out", ha="center")
    S.dim((d[0] - 65, d[1] + 78), (d[0] + 65, d[1] + 78), d[1] + 86, f"{b['size'][0]:.0f}"); S.dim((d[0] + 65, d[1] - 78), (d[0] + 65, d[1] + 78), d[0] + 80, f"{b['size'][1]:.0f}", along="y")
    sx, sy = h["studs"]
    S.dim((d[0] - sx, d[1] - sy), (d[0] + sx, d[1] - sy), d[1] - sy - 8, f"{2 * sx:.0f} ±0.1"); S.dim((d[0] - sx, d[1] - sy), (d[0] - sx, d[1] + sy), d[0] - 78, f"{2 * sy:.0f} ±0.1", along="y")
    S.note((d[0] + sx + 4, d[1] + sy + 4), (d[0] + 84, d[1] + 66), f"4 x Ø{b['stud_hole']:.0f}\nthrough")
    S.frame((262, 88), "perpendicular", "0.015", "A"); S.ax.text(260, 90.4, "bores to the lower joint face A:", ha="right", va="center", fontsize=6.2)
    S.frame((262, 80), "parallel", "0.015", "A"); S.ax.text(260, 82.4, "deck and liner seat, Ra 0.8:", ha="right", va="center", fontsize=6.2)
    S.frame((262, 72), "coaxial", "0.02"); S.ax.text(260, 74.4, "the four bores and the spigot:", ha="right", va="center", fontsize=6.2)
    S.notes((14, 64), ["The liner must stand 0.05 to 0.08 above the deck when seated. Measure it at four places.",
                       "Leak test the coolant space at 6 bar for 10 minutes, liner fitted, both plugs in.",
                       f"Four {b['stud']} studs, class 12.9, run through head and block into the crankcase: {p['j']['stud']['clamp_kn']:.0f} kN each, see TE-128.",
                       "With the head off, hold the block down by a plate before turning the crank.",
                       "Front face: 4 x M8 x 14 at y ±35, 145 and 195 above the crank's axis, for the belt tensioner (TE-127).",
                       "Deck: 2 x Ø8 H7 x 12 for dowels to the head, at x 58, y -20 and x -58, y 20, position 0.02 to the liner's bore.",
                       "Coolant goes through this block and the head on separate circuits, so each one's heat can be measured."], 6.0)
    return S


def gears(p):
    h = p["h"]; G, t = h["gears"], h["train"]
    S = Sheet("TE-112", "Balance shaft gears", G["material"], "Tooth flanks ground after hardening, Ra 0.4", 1.0, "1 set of 8", None, issue="B")
    spots = {"crank": (56, 236), "idler_right": (148, 236), "first_right": (240, 236), "idler_left_1": (320, 236), "second_right": (384, 236)}
    lab = {"crank": "crank gear, 40", "idler_right": "idler, 40", "first_right": "first-order gears, 40", "idler_left_1": "idlers, 30", "second_right": "second-order gears, 20"}
    for n, at in spots.items():
        S.view(H.gear(p, n).val(), at, NX, NY, hidden=False, label=lab[n])
    bore = {"crank": "Ø45 H6, keyway 14 JS9 x 3.8", "idler": "Ø37 N6, two 61904 bearings", "shaft": "Ø18 H6, keyway 6 JS9 x 2.8"}
    rows = [("mark", "gear", "qty", "teeth", "bore", "width", "tooth center from keyway center")]
    f = lambda n: (lambda d: f"{abs(d):.2f}° ±0.1° " + ("clockwise" if d > 0 else "counterclockwise") if abs(d) > 0.005 else "0.00° ±0.1°")(H.key_angle(t, n))
    rows += [("C", "crank", "1", "40", bore["crank"], "15", f("crank")), ("IR", "idler, right", "1", "40", bore["idler"], "15, hub 18", "none"), ("IL", "idlers, left", "2", "30", bore["idler"], "15, hub 18", "none"),
             ("1R", "first-order, right", "1", "40", bore["shaft"], "15", f("first_right")), ("1L", "first-order, left", "1", "40", bore["shaft"], "15", f("first_left")),
             ("2R", "second-order, right", "1", "20", bore["shaft"], "15", f("second_right")), ("2L", "second-order, left", "1", "20", bore["shaft"], "15", f("second_left"))]
    S.ax.text(14, 180, "Angles are seen from the front, on the marked face. Every keyway points up with the piston at top dead center.", fontsize=6.6, weight="bold")
    table(S, (14, 177), (12, 36, 10, 12, 54, 22, 60), rows, 6.2, 5.0)
    data = [("tooth data", ""), ("module", f"{G['module']:.0f}, straight teeth"), ("pressure angle", f"{G['pressure_angle']:.0f}°"), ("profile shift", "none"), ("quality", "ISO 1328 class 5"), ("tip relief", "0.010 to 0.015, last 1 mm"),
            ("backlash, each mesh", f"{G['backlash'] - 0.03:.2f} to {G['backlash'] + 0.03:.2f}"), ("root", "R0.6 minimum, not ground"), ("crowning", "0.005 across the width")]
    table(S, (268, 177), (36, 60), data, 6.2, 5.0)
    S.notes((14, 128), ["Cut the teeth from the tooth data, by hobbing or generating. The model's shape near the roots is only close.", "Mark each gear, its front face and its number on the front. Mark the teeth that meet at top dead center, after a trial build with a dial gauge.",
                        "The keyway angle sets the balance. A 1° error on one first-order shaft leaves about 195 N of shaking force at 7,000 rpm.",
                        "Bores round within 0.004. Side faces square to the bore within 0.01. Runout of the teeth to the bore: 0.015.",
                        "Each tooth's flanks inspected for grinding burn (nital etch). Magnetic particle inspection, 100 %.",
                        "Each mesh gets an oil jet from the front cover, TE-114.",
                        "Mirror pairs do not swap sides: 1L and 1R, and 2L and 2R, have different keyway angles.",
                        "The crank pulley (TE-125) and its M16 screw hold the crank gear; a countersunk M6 screw and a 4 mm washer hold each",
                        "   shaft gear. A screw with a raised head would touch the front cover."], 6.2)
    return S


def small(p):
    h = p["h"]; G, t = h["gears"], h["thrust"]
    S = Sheet("TE-113", "Idler spindle, spacers, thrust washers", "42CrMo4, 900 MPa; washers steel with bearing metal", "Spindle nitrided, then ground", 1.5, "see each part", None, issue="B")
    s = 1.5
    sp, tw = H.spindle(p).val().translate(_v(-H_x(p))), H.washer(p).val()
    a, d = (110, 220), (290, 200)
    S.section(sp, a, (0, 0, 0), NY, X, "Idler spindle, 3 needed", drop=22); S.center((a[0] - 38, a[1]), (a[0] + 24, a[1]))
    S.note((a[0] - s * 10, a[1] + s * 10), (a[0] - 30, a[1] + 36), "Ø20 h5, Ra 0.4", ha="center"); S.note((a[0] + s * 5, a[1] + s * 10), (a[0] + 34, a[1] + 30), "Ø20 h6, into the case")
    S.note((a[0] - s * 1, a[1] + s * 13), (a[0] + 8, a[1] + 42), "Ø26 x 2.00 ±0.01"); S.note((a[0] - s * 8, a[1] - s * 5.25), (a[0] - 36, a[1] - 30), "Ø10.5", ha="center")
    S.dim((a[0] - s * 19.9, a[1] - s * 10), (a[0] - s * 2, a[1] - s * 13), a[1] - 34, "17.9 ±0.02", size=6); S.dim((a[0], a[1] - s * 10), (a[0] + s * 9.8, a[1] - s * 10), a[1] - 27, "9.8", size=6)
    S.view(tw, d, X, Y, hidden=False, label="Thrust half washer, 4 needed")
    S.dim((d[0] - s * t["outside"] / 2, d[1]), (d[0] + s * t["outside"] / 2, d[1]), d[1] + s * 45 + 8, f"Ø{t['outside']:.0f} -0.2/-0.4"); S.dim((d[0] - s * t["inside"] / 2, d[1]), (d[0] + s * t["inside"] / 2, d[1]), d[1] + 18, f"Ø{t['inside']:.0f} +0.3/0")
    S.ax.text(d[0], d[1] - 14, f"{t['thickness']:.2f} ±0.01 thick; bearing metal on the crank's side, two oil grooves;\npinned to the case by one Ø3 pin, 1.5 below the surface", ha="center", va="top", fontsize=6.4)
    rows = [("part", "qty", "inside", "outside", "length"), ]
    for n, lb in (("first", "spacer, first-order"), ("second", "spacer, second-order")):
        q = p[f"shaft_{n}"]; x = q["span"] / 2 + q["bearing_width"] / 2
        rows.append((lb, "2", "Ø18 F7", f"Ø{q['bearing_bore'] + 5:.0f}", f"{-x - G['face'][1]:.1f} ±0.02".replace("-", "")))
    rows.append(("spindle washer", "3", "M10 countersunk", "Ø26", "4"))
    table(S, (14, 134), (44, 12, 34, 22, 34), rows, 6.4, 5.2)
    S.ax.text(14, 137, "Plain turned parts, steel 42CrMo4, end faces parallel within 0.005", fontsize=6.6, weight="bold")
    S.notes((14, 100), ["Idlers: two 61904 bearings side by side in each gear, C3 clearance, brass or polyamide cage rated for 9,400 rpm.",
                        "Spindle screws: M10 countersunk, class 10.9, 45 Nm with thread locker, through the washer.",
                        "Spindle: the Ø26 collar sits on the case; square to the spindle within 0.005.",
                        "Spacers go between the front bearing's inner ring and the shaft gear."], 6.4)
    return S


def _v(x):
    import cadquery as cq
    return cq.Vector(x, 0, 0)


def H_x(p):
    return -p["h"]["case"]["half_length"]


def front_cover(p):
    h = p["h"]; c, f = h["case"], h["front_cover"]
    v = H.front_cover(p).val()
    S = Sheet("TE-114", "Front cover, sheet 1 of 2", f["material"], "Machined all over, clear anodized", 0.5, "1", v.Volume() * H.ALUMINUM, issue="B")
    a, b = (125, 190), (330, 190)
    S.view(v, a, X, Y, hidden=False, label="Inside, from the rear", drop=14); S.section(v, b, (0, 0, 0), NY, X, None)
    S.ax.text(b[0] - 45, b[1] - 75, "Section", ha="center", va="top", fontsize=7.5, weight="bold")
    s = 0.5; lo, hi = a[1] + s * c["bottom"], a[1] + s * c["top"]; x0, x1 = b[0] + s * f["end"], b[0] - s * c["half_length"]
    S.dim((a[0] - 95, lo), (a[0] + 95, lo), lo - 8, f"{2 * c['half_width']:.0f}"); S.dim((a[0] - 95, lo), (a[0] - 95, hi), a[0] - 104, f"{c['top'] - c['bottom']:.0f}", along="y")
    S.dim((x0, hi), (x1, hi), hi + 8, f"{-f['end'] - c['half_length']:.0f} ±0.05", along="x"); S.note((x0 + 2.5, b[1] - 38), (x0 - 16, b[1] - 48), f"floor {f['floor']:.0f}", ha="right")
    S.note((x0 + 2, b[1] + s * 36), (x0 - 16, b[1] + 36), f"Ø{f['seal'][1]:.0f} H8 x {f['seal'][2]:.0f},\nseal {f['seal'][0]:.0f} x {f['seal'][1]:.0f} x {f['seal'][2]:.0f}", ha="right")
    S.notes((14, 96), ["Bolt places: TE-109 sheet 2. Ø9 for M8, Ø6.6 for M6.", "Joint face flat within 0.05, Ra 1.6, sealed with anaerobic sealant.",
                       "Center the seal's bore on the crank with a mandrel within 0.05, then drill and pin the cover to the case with two Ø6 dowels.",
                       "Leave 1.5 mm to every gear. Check with modeling clay at the first build."], 6.4)
    return S


def rear_cover(p):
    h = p["h"]; c, r = h["case"], h["rear_cover"]
    v = H.rear_cover(p).val()
    S = Sheet("TE-115", "Rear cover", "Aluminum EN AW-6082-T6 plate", "Machined all over, clear anodized", 1.0, "1", v.Volume() * H.ALUMINUM)
    a, b = (110, 190), (160, 190)
    S.view(v, a, X, Y, hidden=False, label="From the rear", drop=10); S.section(v, b, (0, 0, 0), NY, X, None)
    S.ax.text(b[0] + 79, 66, "Section", ha="center", va="top", fontsize=7.5, weight="bold")
    lo = a[1] + c["bottom"]
    S.dim((a[0] - 74, lo), (a[0] + 74, lo), lo - 6, "148"); S.dim((a[0] - 60, a[1] + 86), (a[0] + 60, a[1] + 86), a[1] + 94, "120")
    S.dim((a[0] - 74, lo), (a[0] - 74, a[1]), a[0] - 84, "120 0/-0.05", along="y"); S.dim((a[0] - 60, a[1] + 86), (a[0] - 74, a[1]), a[0] - 84, "86", along="y")
    x1 = b[0] + c["half_length"] + r["thickness"]
    S.dim((x1 - r["thickness"], a[1] + 86), (x1, a[1] + 86), a[1] + 94, f"{r['thickness']:.0f}")
    S.note((x1 - 5, a[1] + 70), (x1 + 14, a[1] + 62), f"Ø{r['seal'][1]:.0f} H8 x {r['seal'][2]:.0f},\nseal {r['seal'][0]:.0f} x {r['seal'][1]:.0f} x {r['seal'][2]:.0f}")
    S.note((x1 - 13, a[1] - 60.5), (x1 + 14, a[1] - 50), f"Ø{r['seal'][0] + 6:.0f}"); S.note((a[0] + 53, a[1] + 53), (a[0] + 72, a[1] + 74), f"R{r['radius']:.0f}")
    S.notes((262, 112), ["Bolts M5: 7 x Ø5.5, head recess Ø9.5 x 5.5 deep, at y ±68, z -45 and -100; y ±48, z 72; y 0, z 80.",
                         "Closes the gap under the rear bearing cap: seal the whole face with anaerobic sealant.",
                         "The lower edge ends flush with the crankcase, for the sump's joint.",
                         "Center the seal's bore on the crank's flange within 0.05, then pin with two Ø5 dowels.",
                         "Flange speed 42 m/s at 7,000 rpm: use a PTFE lip seal rated for it."], 6.0)
    return S


def rear_housings(p):
    h = p["h"]; r, bf = h["rear_housing"], h["bearing_fit"]
    S = Sheet("TE-116", "Rear bearing housings", r["material"], "Machined all over", 1.0, "2 of each", None)
    X1, bi = h["case"]["half_length"], h["case"]["boss_inner"]
    for w, a, b, nm in (("first", (90, 205), (120, 205), "First-order housing"), ("second", (270, 205), (305, 205), "Second-order housing")):
        v = H.rear_housing(p, w).val(); q = p[f"shaft_{w}"]; m = v.Volume() * parts.STEEL
        a = (a[0] - 5, a[1])
        S.view(v, a, X, Y, hidden=False, label=f"{nm}, left side; mirror for right", drop=6)
        S.section(v, b, (0, 0, 0), NY, X, f"Section, {m:.2f} kg", drop=6)
        B, F, o = r[f"{w}_body"], r[f"{w}_flange"], bf[f"{w}_outer"]
        xo = q["span"] / 2 + q["bearing_width"] / 2 + 0.1
        S.dim((b[0] + X1, b[1] + F / 2), (b[0] + X1 + 8, b[1] + F / 2), b[1] + F / 2 + 7, "8"); S.dim((b[0] + bi, b[1] - B / 2), (b[0] + X1, b[1] - B / 2), b[1] - F / 2 - 16, f"{X1 - bi:.0f}")
        S.dim((b[0] + xo, b[1] + o / 2), (b[0] + X1, b[1] + o / 2), b[1] + F / 2 + 7, f"{X1 - xo:.1f} ±0.05", size=5.6)
        S.note((b[0] + 50, b[1] + B / 2), (b[0] + 28, b[1] + F / 2 + 20), f"Ø{B:.0f} g6; O-ring groove Ø{B - 4.4:.1f} x 3.6", ha="center")
        S.note((b[0] + 46, b[1] - o / 2), (b[0] + 24, b[1] - F / 2 - 26), f"Ø{o:.0f} K6 for the bearing,\nsnap ring DIN 472 inside", ha="center")
        S.ax.text(a[0], b[1] + F / 2 + 12, f"flange Ø{F:.0f}; 5 x Ø6.6 on Ø{r[f'{w}_bolt_circle']:.0f}\nat 0, ±60 and ±120° from the outer side", ha="center", fontsize=6.4)
    cut = h["shafts"]["first"][0] - r["flat_y"]
    S.notes((14, 96), ["Bearing seat to body: coaxial within 0.008. Flange square to the body within 0.01.",
                       f"First-order flange: cut flat {cut:.1f} from the axis on the inner side, to clear the rear cover.",
                       "Rear bearings: NU type, inner ring free to slide, so the shaft can grow. The front bearings hold the shaft lengthwise.",
                       "To take a shaft out: gear and front snap ring off, then this housing, then the shaft goes out to the rear, before the flywheel is fitted.",
                       "Two M6 jacking holes in each flange, at ±90°."], 6.4)
    return S


def sump(p):
    h = p["h"]; c, q = h["case"], h["sump"]
    v = H.sump(p).val()
    S = Sheet("TE-117", "Sump", "Aluminum EN AW-6082-T6", "Machined all over, clear anodized", 0.5, "1", v.Volume() * H.ALUMINUM, issue="B")
    u = p["fl"]["sump_ports"]
    a, b = (130, 220), (130, 210)
    S.view(v, a, Z, Y, hidden=False, label="From above, front at the top"); S.section(v, b, (0, 0, 0), X, Y, "Section across", drop=16)
    lo, hi = b[1] + 0.5 * (c["bottom"] - q["depth"]), b[1] + 0.5 * c["bottom"]
    S.dim((a[0] - 95, a[1] + 43), (a[0] + 95, a[1] + 43), a[1] + 51, "380"); S.dim((a[0] - 95, a[1] - 43), (a[0] - 95, a[1] + 43), a[0] - 104, "172", along="y")
    S.dim((b[0] - 95, lo), (b[0] - 95, hi), b[0] - 104, "50", along="y"); S.dim((b[0] - 85.5, lo), (b[0] + 85.5, lo), lo - 8, "342 inside")
    S.note((b[0] + 90, lo + 14), (b[0] + 112, lo + 24), f"G1, x {u['scavenge'][0]:.0f}, {u['scavenge'][1] - c['bottom'] + q['depth']:.0f} above the bottom:\noil out to the scavenge pump")
    S.note((b[0] - 90, lo + 12), (b[0] - 60, lo - 20), f"2 x G1/2, x ±{u['returns'][1][0]:.0f}, {u['returns'][0][1] - c['bottom'] + q['depth']:.0f} above the bottom:\noil back from the head", ha="left")
    S.notes((250, 262), ["14 x Ø9 for M8, head recess Ø15 from below. Places: TE-109 sheet 2.",
                         "Joint face flat within 0.05. Seal with RTV where case, covers and sump meet.",
                         "Dry sump: the outside pump must move at least twice the oil that comes in.",
                         "The flywheel reaches 35 below the sump. The stand must clear it."], 6.4)
    return S


def cover_oil(p):
    from fluids import gear_jets
    g, f = p["fl"]["gear_oil"], p["h"]["front_cover"]
    v = H.front_cover(p).val()
    S = Sheet("TE-114", "Front cover, sheet 2 of 2: oil for the gears", f["material"], "See sheet 1", 0.75, "1", None, issue="B")
    s, a = 0.75, (160, 196)
    S.section(v, a, (g["x"], 0, 0), X, Y, "Section through the floor's middle, from the rear", scale=s, behind=False, drop=6)
    P = lambda q: (a[0] + s * q[0], a[1] + s * q[1])
    J = gear_jets(p)
    for i, m in enumerate(J, 1):
        q = P(m["start"])
        S.ax.plot(*q, "o", ms=3.4, color="#a02020", zorder=9); S.ax.text(q[0] + (3.5 if m["at"][0] < 0 else -3.5), q[1] + 3.5, str(i), color="#a02020", fontsize=7, weight="bold", ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.4), zorder=10)
    for (q, t) in zip(g["feeds"], ("right", "left")):
        S.note(P(q), (P(q)[0] + 24, P(q)[1] - 22), "G1/8 x 10 from\nthe front, oil in", ha="center")
    rows = [("line", "starts at the edge, y, z", "ends at y, z", "")] + [(str(i), "{:.1f}, {:.1f}".format(*A), "{:.1f}, {:.1f}".format(*B), t) for i, ((A, B), t) in enumerate(zip(g["lines"], ("right, level", "right, down", "left", "left, down")), 1)]
    y0 = table(S, (14, 92), (12, 44, 34, 40), rows, 6.0, 4.6)
    rows = [("jet", "gears", "starts at y, z", "aims at y, z, 13 behind", "angle")] + [(str(i), " to ".join(n.replace("_", " ") for n in m["name"]), "{:.1f}, {:.1f}".format(*m["start"]), "{:.1f}, {:.1f}".format(*m["to"]), f"{m['angle']:.0f}°") for i, m in enumerate(J, 1)]
    table(S, (14, y0 - 6), (10, 54, 32, 42, 14), rows, 6.0, 4.6)
    S.notes((322, 262), [f"Drillings Ø{g['hole']:.0f}, {g['x'] - f['end']:.0f} behind the front face:", f"   in the middle of the {f['floor']:.0f} thick floor, ±0.5.", "Close all four at the edge with pressed", "   steel sealing plugs Ø5, 100 bar.", f"Jets Ø{g['jet']:.1f} +0.05/0, seven, from the inside", "   face into a drilling, by EDM.", "Each jet strikes the front of the gears", "   just before the teeth meet.", "Test before fitting: 5 bar of oil, every", "   jet solid and on its mark on a plate", "   13 behind the drillings.", "Pressure test at 20 bar, jets plugged."], 6.0)
    return S


SHEETS = (case_front, case_back, main_cap, block, gears, small, front_cover, cover_oil, rear_cover, rear_housings, sump)
