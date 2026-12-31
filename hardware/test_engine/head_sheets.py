# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sheets TE-118 to TE-127, from the solids in head.py. drawings.py calls them."""
from __future__ import annotations

import math

import head as M
import valvetrain as V
from housing import ALUMINUM
from housing_sheets import NX, NY, NZ, X, Y, Z, comp, table
from parts import STEEL, cylx
from sheet import Sheet

SIDE = {"intake": "+", "exhaust": "-"}


def _in(p):
    return p["hd"]


def head_outside(p):
    h = _in(p); q = h["head"]
    v = M.head(p).val()
    S = Sheet("TE-118", "Cylinder head, sheet 1 of 3: outside", "Printed Al-Fe-Zr (AA8A61.50). NOT before the alloy samples pass", "Aged 4 h at 400 °C; machined at joints, bores, threads", 0.75, "1", v.Volume() * ALUMINUM, issue="C")
    s = 0.75
    a, b, c, d = (96, 182), (96, 118), (238, 182), (350, 182)
    S.view(v, a, NX, NY, hidden=False, label="From the front", drop=9); S.view(v, b, Z, Y, hidden=False, label="From above, front at the top", drop=3)
    S.view(v, c, NY, X, hidden=False, label="Exhaust side", drop=9); S.view(v, d, Y, NX, hidden=False, label="Intake side", drop=9)
    T, z1 = q["half_width_top"], q["shoulder"][1]
    S.dim((a[0] - s * T, a[1] + s * z1), (a[0] + s * T, a[1] + s * z1), a[1] + s * z1 + 8, f"{2 * T:.0f}")
    S.dim((a[0] - s * q["half_width"], a[1]), (a[0] + s * q["half_width"], a[1]), a[1] - 6, f"{2 * q['half_width']:.0f}")
    S.dim((a[0] + s * T, a[1]), (a[0] + s * T, a[1] + s * z1), a[0] + s * T + 8, f"{z1:.0f} ±0.05", along="y")
    S.dim((c[0] - s * 65, a[1] + s * z1), (c[0] + s * 65, a[1] + s * z1), a[1] + s * z1 + 8, "130")
    S.notes((186, 158), ["Build with the gasket face down on supports, or as the printing service proposes. No supports inside",
                         "   the water passages. Leave 1.0 to machine on joints and bores, 0.5 on the chamber's roof.",
                         "Remove all powder, then CT scan: no trapped powder, no pore above 0.2 within 1 of any surface.",
                         "The four Ø3.5 water passages must measure Ø3.3 or more everywhere. Their thinnest wall is 1.6 by design.",
                         "Leak test water at 10 bar and oil at 6 bar, 10 minutes each. Helium leak test water to ports.",
                         "Chamber roof polished to Ra 0.8, all edges R0.5. Ports as printed, blasted, Ra 6.3 or better.",
                         "Gasket face flat within 0.03, Ra 0.8. Top face parallel to it within 0.03.",
                         "Print two tensile bars and one fatigue bar with every head. Test them at 175 °C before the head is used."], 5.8)
    S.ax.text(14, 24, "Do not make this part until the samples in docs/head-alloy-tests.md have passed.", fontsize=8.2, weight="bold", color="#a02020")
    return S


def head_sections(p):
    h = _in(p); q, g, sp, ad = h["head"], h["guide"], h["spring"], h["adjuster"]
    v = M.head(p).val()
    S = Sheet("TE-118", "Cylinder head, sheet 2 of 3: sections", "See sheet 1", "See sheet 1", 0.9, "1", v.Volume() * ALUMINUM, issue="C")
    s, a, b = 0.9, (104, 156), (308, 156)
    S.section(v, a, (18.0, 0, 0), X, Y, "Section 18 behind the center, through the valves", drop=8)
    S.section(v, b, (0, 0, 0), X, Y, "Section on the center, through plug and injector", drop=17)
    al = math.degrees(p["roof"])
    for n in M.SIDES:
        c0, c1 = M.at(p, n, 0, -14), M.at(p, n, 0, 125)
        S.center((a[0] + s * c0[0], a[1] + s * c0[1]), (a[0] + s * c1[0], a[1] + s * c1[1]))
        e0, e1 = M.at(p, n, 34, ad["bottom"] - 4), M.at(p, n, 34, 128)
        S.center((a[0] + s * e0[0], a[1] + s * e0[1]), (a[0] + s * e1[0], a[1] + s * e1[1]))
    P = lambda o, t: (o[0] + s * t[0], o[1] + s * t[1])
    S.note(P(a, M.at(p, "intake", 0, 119)), (a[0] + 24, 276), f"valve axis {al:.0f}° ±0.05°, both sides", ha="center")
    S.note(P(a, M.at(p, "intake", 5.5, 60)), (a[0] + 6, 268), f"4 x Ø{g['outside']:.0f} H7 for the guides", ha="center")
    S.note(P(a, M.at(p, "exhaust", 15.5, 80)), (a[0] - 70, 276), f"4 x Ø{sp['pocket']:.0f}, floor {sp['seat_w']:.0f} ±0.05 above the seat", ha="center")
    S.note(P(a, M.at(p, "exhaust", 40, 96)), (a[0] - 62, 268), f"4 x Ø{ad['diameter']:.0f} H7, floor {ad['bottom']:.0f} above the seat", ha="center")
    S.note(P(a, (62, 50)), (a[0] + 60, a[1] - 14), "ports: Ø31.3 at 20° (intake),\nØ26.3 at 17° (exhaust)", ha="center")
    S.note(P(b, (0, 41)), (b[0] - 44, 276), f"M12x1.25 through; seat Ø{q['plug_socket']:.1f} at {q['plug_seat']:.0f} ±0.1", ha="center")
    S.note(P(b, (13, 66)), (b[0] + 50, 276), f"Ø{q['plug_tube']:.0f} H8 for the plug tube, to 60", ha="center")
    i = h["injector"]
    t = M.injector_axis(p, 9)
    S.note(P(b, t[1:]), (b[0] + 18, a[1] - 14), f"Ø{i['tip_bore']:.0f} H8 x {i['tip_length']:.0f}, then Ø{i['body_bore']:.1f};\n{i['angle_deg']:.0f}° to the gasket face", ha="left")
    u = lambda n: M.at(p, n, 0, 0)
    rows = [("in the plane of a valve pair", "x", "y", "z at the seat"), ("intake seats", "±19.00", f"{u('intake')[0]:.3f}", f"{u('intake')[1]:.3f}"), ("exhaust seats", "±16.50", f"{u('exhaust')[0]:.3f}", f"{u('exhaust')[1]:.3f}"),
            ("lash adjusters", "as the valve", "34.00 outward", "square to the valve axis")]
    table(S, (14, 128), (50, 24, 26, 36), rows, 6.2, 4.6)
    S.notes((14, 104), ["Finish the seats, guide bores and spring floors in one setting from the gasket face and two Ø8 dowels.",
                        "Guides pressed in with the head at 120 °C, interference 0.030 to 0.045; ream after fitting.",
                        "The roof is 5.5 thick from chamber to water. Machine no more than 0.5 from it.",
                        "Injector bores: match to the injector that is bought before printing. Seal and clamp to its maker's rules.",
                        "Cylinder pressure is measured by a spark plug with a built-in sensor: there is no room for a separate bore.",
                        "Fit thermocouples Ø1.0 to 2 from the chamber, between the exhaust valves and between intake and exhaust."], 6.0)
    S.frame((262, 128), "position", "0.02", "A", "B"); S.ax.text(260, 130.4, "seats and guides:", ha="right", va="center", fontsize=6.2)
    S.frame((262, 120), "coaxial", "0.015"); S.ax.text(260, 122.4, "guide to its seat:", ha="right", va="center", fontsize=6.2)
    S.frame((262, 112), "perpendicular", "0.02", "A"); S.ax.text(260, 114.4, "plug tube bore:", ha="right", va="center", fontsize=6.2)
    S.ax.text(262, 107, "A: gasket face.  B: the two dowels.", fontsize=6.2, va="top")
    return S


def head_water(p):
    import cadquery as cq
    h = _in(p); W, q, st = h["water"], h["head"], h["seat"]
    F = p["fea"]["head"]
    v = M.water(p).val()
    fl = M.water_flow(p)
    S = Sheet("TE-118", "Cylinder head, sheet 3 of 3: water, seats, holes", "See sheet 1", "See sheet 1", 0.75, "1", None, issue="C")
    s, a, b = 0.75, (72, 222), (182, 200)
    S.view(v, a, NZ, X, hidden=False, label="Water space from below", drop=4); S.view(v, b, NX, NY, hidden=False, label="Water space from the front", drop=5)
    yi, zi, d = W["inlet"]
    S.note((b[0] - s * yi, b[1] + s * zi), (b[0] + 34, b[1] - 12), f"in: Ø{d:.1f}, front", ha="center")
    yo, zo, do = W["outer_outlet"]
    S.note((b[0] - s * yo, b[1] + s * zo), (b[0] - 40, b[1] - 12), f"outer out: Ø{do:.1f}, front", ha="center")
    o = min(fl["outer"].values(), key=lambda x: x["speed"])
    S.note((b[0] - s * W["outlet_y"], b[1] + s * W["outlet_z"]), (b[0] + 14, b[1] + 50), f"inner out: Ø{W['outlet']:.0f}, front and rear", ha="center")
    S.ax.text(130, 172, f"Water enters at the front on the exhaust side. A wall beside it sends the water under the exhaust ports, round the rear and out at the front on the intake side:\n"
              f"keep {W['outer_flow']:.0f} L/min there, {o['speed']:.1f} m/s or more. Another {fl['litres']:.0f} L/min crosses the four Ø{F['passage_diameter']:.1f} passages to the space round the plug, at {W['speed']:.0f} m/s, and leaves at the top.\n"
              f"Throttle the outer outlet until its pressure is {fl['drop']:.0f} kPa above the inner outlets'. The water warms by {fl['rise']:.1f} °C. Do not run the engine without both flows.", fontsize=6.0, ha="center", va="top")
    # seat detail
    R = M.D(p, "exhaust") / 2
    y, z = p["seat"]["exhaust"]
    x = p["vx"]["exhaust"]
    local = M.head(p).translate((-x, -y, -z)).rotate((0, 0, 0), (0, 0, 1), 180).rotate((0, 0, 0), (1, 0, 0), math.degrees(p["roof"]))
    piece = local.intersect(M.box(0.0, 40, 8.0, 21.0, -5.0, 9.0))
    k, c = 5.0, (268, 214)
    S.section(piece.val(), c, (0.01, 0, 0), X, Y, None, scale=k, behind=False)
    S.ax.text(c[0] + k * 14.5, c[1] - 26, "Seat before cladding, 5:1 (exhaust; intake alike)", ha="center", va="top", fontsize=7.5, weight="bold")
    e = R + st["clad_over"]
    S.note((c[0] + k * (e - 1.2), c[1] + k * 1.2), (c[0] + k * 21 + 12, c[1] + 18), f"45° groove {st['clad_depth']:.1f} deep,\nØ{2 * e:.1f}; intake Ø{M.D(p, 'intake') + 2 * st['clad_over']:.1f}")
    S.ax.text(248, 178, "Fill by laser with a copper-nickel-silicon seat alloy, 3 passes, then machine: 45° seat 1.4 wide, 30° above, 60° below.\nPressed-in seat rings would cut into the water passages. Prove the cladding on samples of this alloy first.", fontsize=6.0, va="top")
    f = lambda n: "; ".join(f"{'±' if x else ''}{abs(x):g}, {z:g}" for x, z in sorted({(abs(x), z) for x, z in M.FLANGE[n]}))
    y2 = {n: M.at(p, n, 34, 95) for n in M.SIDES}
    rows = [("face", "holes", "at, from the bore's axis and the gasket face"),
            ("bottom to top", f"4 x Ø{p['h']['block']['stud_hole']:.0f} through, Ø{q['washer'] + 1:.0f} spotface at z {q['cavity_floor']:.0f}", f"x ±{p['h']['studs'][0]:.0f}, y ±{p['h']['studs'][1]:.0f}"),
            ("bottom", "2 x Ø8 H7 x 12, dowels to the block", "x 58, y -20; x -58, y 20"),
            ("top", "6 x M8 x 20, cam carrier; 4 x M6 x 16", f"x 0, ±33, y ±{h['carrier']['bolt_y']:.1f}; x ±61, y ±28"),
            ("intake side", "4 x M8 x 14, intake flange", "x, z: " + f("intake") + "; face flat up to z 76"), ("intake side", "2 x M6 x 14, injector clamp", "x ±19, z 13"),
            ("exhaust side", "4 x M8 x 14, exhaust flange", "x, z: " + f("exhaust")),
            ("front", f"water in and outer out, 2 x G1/2 x 13, Ø{d:.1f} beyond", f"y {yi:.0f}, z {zi:.0f}; y {yo:.0f}, z {zo:.0f}"), ("front, rear", f"inner water out, G1/4 x 13, Ø{W['outlet']:.0f} beyond", f"y {W['outlet_y']:.1f}, z {W['outlet_z']:.0f}"),
            ("front", "2 x G1/8 x 10, Ø5 beyond, oil to the lash adjusters", "; ".join(f"y {yy:.1f}, z {zz:.1f}" for yy, zz in y2.values())),
            ("rear", "2 x G1/2 x 12, oil back to the sump", f"y ±32, z {q['cavity_floor'] + 9.8:.1f}")]
    y0 = table(S, (14, 156), (26, 84, 84), rows, 5.8, 4.4)
    S.notes((14, y0 - 4), ["Thread inserts of stainless steel in every M6 and M8 thread. Depths are full thread, insert included.",
                           "Two Ø1.5 vents join outer and inner water space at the top, x ±40. Do not close them: steam collects there.",
                           "Bleed the water at the highest outlet before every start."], 6.0)
    return S


def valves(p):
    h = _in(p); q = h["valve"]
    S = Sheet("TE-119", "Intake and exhaust valves", "See the notes", "Stem ground Ra 0.2, chromed 3 to 7 µm", 2.0, "2 of each + spares", None)
    s = 2.0
    for n, y in (("intake", 232), ("exhaust", 146)):
        v = M.valve(p, n).val(); a = (40, y); D = M.D(p, n); T = q["length"]
        S.section(v, a, (0, 0, 0), NY, Z, None)
        S.center((a[0] - 6, y), (a[0] + s * T + 6, y))
        S.ax.text(a[0] + s * T / 2, y + 12, f"{n.capitalize()} valve, {V.valve_mass(p, n):.0f} g" + (" without sodium" if n == "exhaust" else ""), ha="center", fontsize=7.8, weight="bold")
        S.dim((a[0], y - s * D / 2), (a[0], y + s * D / 2), a[0] - 12, f"Ø{D:.1f} ±0.05", along="y")
        S.dim((a[0], y - s * D / 2), (a[0] + s * T, y - s * 3), y - s * D / 2 - 8, f"{T:.0f} ±0.05")
        S.dim((a[0] + s * (T - q["groove"]), y - s * 3), (a[0] + s * T, y - s * 3), y - 18, f"{q['groove']:.0f} ±0.05", size=6)
        cl = h["guide"]["clearance" if n == "intake" else "clearance_exhaust"]
        S.note((a[0] + s * 70, y + s * 3), (a[0] + s * 84, y + 22), f"Ø{q['stem']:.0f} -{0.010 if n == 'intake' else 0.025:.3f}/-{0.018 if n == 'intake' else 0.033:.3f}")
        S.note((a[0] + s * 2.2, y + s * (D / 2 - 1)), (a[0] + 26, y + s * D / 2 + 4), f"45° +0.25°/0 face, {q['margin']:.1f} margin")
        S.note((a[0] + s * 13, y - s * 5), (a[0] + 44, y - 28), f"R{q['tulip']:.0f}, polished")
        if n == "exhaust":
            S.note((a[0] + s * 50, y - s * 1.2), (a[0] + s * 62, y - 14), f"Ø{q['sodium_bore']:.1f} hollow, sealed by a friction-welded stem end")
    k, g = 5.0, (362, 226)
    tip = M.valve(p, "intake").translate((0, 0, -q["length"])).intersect(M.box(-10, 10, -10, 10, -12, 1))
    S.section(tip.val(), g, (0, 0, 0), NY, Z, None, scale=k)
    S.ax.text(g[0] - 30, g[1] - 24, "Stem end, 5:1", ha="center", fontsize=7.5, weight="bold")
    S.dim((g[0] - k * 8, g[1] + k * 2.4), (g[0] - k * 6, g[1] + k * 2.4), g[1] + 24, "2.0 +0.05/0", size=6)
    S.note((g[0] - k * 7, g[1] - k * 2.4), (g[0] - 14, g[1] - 18), "Ø4.8, R0.3 in the corners")
    S.note((g[0], g[1]), (g[0] + 16, g[1] + 14), "tip: 55 HRC,\nRa 0.2, square\nwithin 0.01")
    S.notes((14, 96), [f"Intake: {q['intake_material']}.", f"Exhaust: {q['exhaust_material']}.",
                       "Exhaust valves: buy from a maker who fills sodium valves to this envelope. Never cut or machine a filled valve: sodium burns in water.",
                       "Seat face to stem: runout 0.02. Stem straight within 0.01, round within 0.005.",
                       "Eddy current inspect every stem and fillet. Leak check each valve on its own seat: no drop from 0.5 bar in 30 s.",
                       "Clearance in the guide: intake 0.025 to 0.045, exhaust 0.040 to 0.060."], 6.2)
    return S


def spring_parts(p):
    h = _in(p); s0, g, v = h["spring"], h["guide"], h["valve"]
    S = Sheet("TE-120", "Valve guide, spring, spring seat, retainer, keepers", "See each part", "See each part", 2.5, "4 of each + spares", None)
    s = 2.5
    a = (60, 228)
    gd = M.guide(p).translate((0, 0, -g["bottom"]))
    S.section(gd.val(), a, (0, 0, 0), NY, Z, "Guide: aluminum-nickel bronze CuAl10Ni5Fe4", drop=22)
    L = g["top"] - g["bottom"]
    S.center((a[0] - 6, a[1]), (a[0] + s * L + 6, a[1]))
    S.dim((a[0], a[1] - s * 5.5), (a[0] + s * L, a[1] - s * 5.5), a[1] - 26, f"{L:.0f} ±0.1")
    S.note((a[0] + s * 20, a[1] + s * 5.5), (a[0] + 60, a[1] + 28), f"Ø{g['outside']:.0f} +0.048/+0.040"); S.note((a[0] + s * 12, a[1] + s * 3), (a[0] + 14, a[1] + 30), "Ø6.015 +0.012/0, after fitting", ha="center")
    z = s0["seat_w"] + s0["washer"] + s0["installed"]
    b = (210, 214)
    S.section(M.retainer(p).translate((0, 0, -z)).val(), b, (0, 0, 0), NY, X, "Retainer: titanium Ti-6Al-4V", drop=12)
    S.dim((b[0] - s * 14, b[1]), (b[0] + s * 14, b[1]), b[1] + 22, "Ø28.0 ±0.1"); S.dim((b[0] - s * 9, b[1] - s * 2), (b[0] + s * 9, b[1] - s * 2), b[1] - 14, "Ø18.0 0/-0.1")
    S.note((b[0] + s * 4.6, b[1] + 2), (b[0] + 42, b[1] + 32), f"cone Ø8.6 to Ø10.8 over 8,\n{2 * math.degrees(math.atan(1.1 / 8)):.1f}° included")
    c = (330, 214)
    S.section(M.keepers(p).translate((0, 0, -z)).val(), c, (0, 0, 0), NY, X, "Keepers: a pair, 16MnCr5, 0.3 case hardened", drop=16)
    S.note((c[0] - s * 3, c[1] + 6), (c[0] - 24, c[1] + 28), "Ø6.0 +0.03/0; bead fits\nthe valve's groove", ha="center"); S.note((c[0] + s * 4.8, c[1] + 4), (c[0] + 24, c[1] + 26), "cone as the retainer;\ncut in two, 0.8 gaps")
    d = (84, 138)
    S.section(M.spring_seat(p).translate((0, 0, -s0["seat_w"])).val(), d, (0, 0, 0), NY, X, "Spring seat: steel C75S, 45 HRC", drop=14)
    S.dim((d[0] - s * 15.2, d[1]), (d[0] + s * 15.2, d[1]), d[1] - 8, "Ø30.4 ±0.1"); S.dim((d[0] + s * 15.2, d[1]), (d[0] + s * 15.2, d[1] + s * s0["washer"]), d[0] + 50, f"{s0['washer']:.1f} ±0.03", along="y")
    S.note((d[0] + s * 10, d[1] + s * 4), (d[0] + 26, d[1] + 22), f"Ø{s0['mean'] - s0['wire'] - 0.4:.1f} guides the spring")
    Q, k = V.spring(p), p["cyl"]["valvetrain"]
    lift = p["cyl"]["cam"]["intake_lift"]
    rows = [("spring, bought to this data", ""), ("wire", f"Ø{s0['wire']:.1f}, SiCrV valve spring wire, {s0['tensile']:.0f} MPa, nitrided, shot peened"), ("mean diameter", f"{s0['mean']:.1f}; outside {s0['mean'] + s0['wire']:.1f}"), ("coils", f"{s0['active']:.0f} active, {s0['active'] + 1.8:.1f} in all, ends ground"),
            ("free length", f"{s0['installed'] + k['spring_seat_n'] / k['spring_rate_n_mm']:.1f}"), ("fitted", f"{s0['installed']:.1f} long, {k['spring_seat_n']:.0f} ±10 N"), ("valve fully open", f"{s0['installed'] - lift:.1f} long, {Q['force']:.0f} ±20 N"), ("coils touch at", f"{Q['solid']:.1f}"), ("rate", f"{k['spring_rate_n_mm']:.0f} N/mm ±3 %"),
            ("preset", "pressed solid 3 times, 24 h at 180 °C at the open length: loses under 3 %")]
    table(S, (180, 160), (44, 100), rows, 6.4, 5.4)
    S.notes((14, 96), ["Set each spring to its fitted length with shims under the seat. Record the force.",
                       "Valve stem seals: fluorocarbon, for a Ø6 stem and a Ø11 guide, on all four guides.",
                       "Retainer: no sharp edges, Ra 0.8, coated against wear where the spring sits. Magnetic particles don't work on titanium: use dye.",
                       "Fatigue test six springs for 20 million cycles between the two lengths before the engine runs."], 6.2)
    return S


def follower(p):
    h = _in(p); f, a0 = h["follower"], h["adjuster"]
    T = h["valve"]["length"]
    v = M.follower(p).translate((0, 0, -T))
    m = v.val().Volume() * STEEL * 1e3
    S = Sheet("TE-121", "Roller finger follower", "42CrMo4, 1000 to 1100 MPa; pad and socket nitrided 0.3", "Machined all over, shot peened, then pad and socket finished", 3.0, "4 + 2 spares", m / 1e3)
    s, a, b = 3.0, (90, 205), (270, 215)
    S.section(v.val(), a, (0, 0, 0), X, Y, "Section on the middle", drop=20); S.view(v.val(), b, Z, Y, hidden=False, label="From above (pivot at the right)")
    pu, pw = f["pivot"]; ru, rw = f["roller_u"], f["roller_w"]
    y = lambda w: a[1] + s * (w - T)
    x = lambda u: a[0] + s * u
    S.dim((x(0), y(T)), (x(pu), y(pw) - 4), a[1] - 26, f"{pu:.2f} ±0.02 to the ball's center"); S.dim((x(0), y(T)), (x(ru), y(rw) - 8), a[1] - 15, f"{ru:.2f} ±0.02")
    S.dim((x(0), y(T)), (x(pu), y(pw)), x(pu) + 34, f"{pw - T:.2f} ±0.02", along="y"); S.dim((x(0), y(T)), (x(ru), y(rw)), x(-5) - 10, f"{rw - T:.2f} ±0.02", along="y")
    S.note((x(0.5), y(T) + 0.5), (x(-6), y(T) - 24), f"pad R{f['pad_radius']:.0f}, 9 wide,\nRa 0.2, crowned 0.005", ha="center")
    S.note((x(pu), y(pw) + s * 3.9), (x(pu) + 14, y(pw) + 36), "ball socket SR4.00 +0.02/0, Ra 0.2;\nØ1.6 hole oils the roller"); S.note((x(ru), y(rw)), (x(ru) - 26, y(rw) + 34), "Ø6 H7 for the roller's pin", ha="center")
    S.dim((b[0] - 1, b[1] + s * 7.5), (b[0] - 1, b[1] - s * 7.5), b[0] - 26, f"{f['width']:.0f} -0.05/-0.10", along="y"); S.note((b[0] + s * ru, b[1] + s * 4.3), (b[0] + 60, b[1] + 38), f"slot {f['roller_width'] + 0.6:.1f} for the roller")
    rows = [("goes with it, bought in", ""), ("roller", f"Ø{2 * f['roller_radius']:.0f} x {f['roller_width']:.0f}, bearing steel 60 HRC, ends relieved, on needles Ø2"), ("pin", "Ø6 m6 x 14.6, 60 HRC, staked at both ends"),
            ("lash adjuster", f"hydraulic, Ø{a0['diameter']:.0f}, ball SR4, body {a0['top'] - a0['bottom']:.0f} long, {f['pivot_load_max']:.0f} N or more")]
    table(S, (214, 158), (36, 120), rows, 6.4, 5.4)
    S.notes((14, 132), ["The three points (pad, roller, ball) set the valve's lift. Measure all three on every piece and match in sets of four.",
                        f"Body {m:.0f} g. Match within 1 g.", "Fillets R1.5 or more, no tool marks across the arms. Magnetic particle inspection, 100 %.",
                        "Check by hand on the first build: the roller stays within the lobe's width by 1 mm on both sides through a full turn.",
                        "The follower must stay on the adjuster's ball by itself: fit a spring clip if the adjuster's maker offers one."], 6.4)
    return S


def camshafts(p):
    import numpy as np
    h = _in(p); k, c, q = h["camshaft"], h["carrier"], h["head"]
    v = M.camshaft(p, "intake").val()
    S = Sheet("TE-122", "Camshafts, intake and exhaust", k["material"], "Ground: lobes and journals Ra 0.2, then polished", 1.0, "1 of each", v.Volume() * STEEL)
    a, b = (156, 226), (262, 226)
    S.view(v, a, NY, X, label="Intake camshaft. The exhaust one differs in its lobes", drop=20); S.center((a[0] - 142, a[1]), (a[0] + 70, a[1]))
    L = q["half_length"]
    r = k["journal"] / 2
    yb = a[1] - r - 8
    for x0, x1, t in ((k["end"], k["hub_seat_from"], "26"), (k["hub_seat_from"], -L, "47"), (-L, -c["end_block"], "24.9"), (c["end_block"], L, "24.9"), (-7, 7, "14")):
        S.dim((a[0] + x0, a[1] - 12), (a[0] + x1, a[1] - 12), yb, t, size=6)
    S.dim((a[0] - L, a[1] - 12), (a[0] + L, a[1] - 12), yb - 7, "129.85 0/-0.05 between end faces")
    S.note((a[0] - 58, a[1] + r), (a[0] - 74, a[1] + 40), f"3 journals Ø{k['journal']:.0f} -0.040/-0.051", ha="center"); S.note((a[0] - 90, a[1] + 15), (a[0] - 104, a[1] + 32), f"Ø{k['nose']:.0f} h8 for the seal, Ra 0.3", ha="center")
    S.note((a[0] - 125, a[1] + 12.5), (a[0] - 128, a[1] + 42), f"Ø{k['hub_seat']:.0f} k6, keyway 8 P9 x 4;\nM12 x 26 in the end", ha="center"); S.note((a[0], a[1] + 21), (a[0] + 14, a[1] + 40), "Ø3 to each journal, from the\nØ10 bore open at the rear")
    s = 1.6
    for n, o in (("intake", (290, 226)), ("exhaust", (364, 226))):
        S.view(M.lobe(p, n, 0.0).val(), o, NX, NY, hidden=False, scale=s, label=f"{n.capitalize()} lobe, 1.6:1", drop=6)
        S.center((o[0] - 30, o[1]), (o[0] + 30, o[1])); S.center((o[0], o[1] - 28), (o[0], o[1] + 40))
    S.ax.text(327, 272, "Both from the front. Lobe center and keyway in line, up.\nThe shafts turn clockwise.", ha="center", fontsize=6.4)
    T = {n: V.polar(V.profile(p, n)) for n in M.SIDES}
    ang = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70]
    g = lambda n, t: f"{np.interp(t, T[n][0], T[n][1]):.3f}"
    rows = [("angle from the lobe's center", "intake, opening", "intake, closing", "exhaust, opening", "exhaust, closing")] + [(f"{t}°", g("intake", t), g("intake", -t), g("exhaust", t), g("exhaust", -t)) for t in ang]
    S.ax.text(14, 170, "Lobe radius. Grind from the full table, every degree: hardware/test_engine/out/cam_lobes.csv", fontsize=6.6, weight="bold")
    table(S, (14, 167), (44, 28, 28, 28, 28), rows, 6.0, 4.2)
    x = {n: p["vx"][n] for n in M.SIDES}
    ck = p["cyl"]["cam"]
    mid = {n: (ck[f"{n}_open"] + ck[f"{n}_close"]) / 2 for n in M.SIDES}
    tr = min(-V.profile(p, n)["radius"][V.profile(p, n)["radius"] < 0].max() for n in M.SIDES)
    S.notes((186, 166), [f"Lobes {k['lobe_width']:.0f} wide, centered at x ±{x['intake']:.1f} (intake) and ±{x['exhaust']:.1f} (exhaust) from the middle journal's center.",
                         f"The flanks are hollow, down to {tr:.0f} radius. Use a grinding wheel of 60 diameter or less.",
                         "Profile within 0.010 of the table; no waves above 0.003 in any 10°. Lobe center to keyway: ±0.25°.",
                         "The opening and closing sides differ. The table is for rotation clockwise from the front: do not turn the shaft end for end.",
                         f"Full lift: intake {mid['intake']:.0f}°, exhaust {mid['exhaust']:.0f}° of crank angle after firing top dead center, at base timing.",
                         "Journals to each other: runout 0.010. Harden, then straighten within 0.02 before grinding.",
                         "Etch every lobe for grinding burn. Oil or phosphate before storing. Clean the bore and cross holes.",
                         "Slide the shaft in from the front. The journals are larger than the lobes for this reason."], 6.2)
    return S


def carrier_sheet(p):
    h = _in(p); c, q, k = h["carrier"], h["head"], h["camshaft"]
    v = M.carrier(p).val()
    S = Sheet("TE-123", "Cam carrier", c["material"], "Machined all over; bores not anodized", 0.75, "1", v.Volume() * 2.8e-6, issue="B")
    s, z0 = 0.75, q["shoulder"][1]
    a, b, d = (98, 206 - s * z0), (98, 138), (236, 206 - s * z0)
    S.view(v, a, NX, NY, hidden=False, label="From the front", drop=3); S.view(v, b, Z, Y, hidden=False, label="From above, front at the top", drop=3)
    yc, zc = M.cam_z(p, "intake"); ye, ze = M.cam_z(p, "exhaust")
    S.section(v, d, (0, ye, 0), NY, X, "Section, exhaust cam", drop=3)
    zt = a[1] + s * c["top"]
    T = q["half_width_top"]
    S.dim((a[0] - s * T, zt), (a[0] + s * T, zt), zt + 8, f"{2 * T:.0f}"); S.dim((a[0] + s * T, a[1] + s * z0), (a[0] + s * T, zt), a[0] + s * T + 8, f"{c['top'] - z0:.0f} ±0.05", along="y")
    S.dim((a[0] - s * yc, a[1] + s * zc), (a[0] - s * ye, a[1] + s * ze), zt + 16, f"{yc - ye:.3f} ±0.02", along="x")
    S.dim((d[0] - s * 65, zt), (d[0] + s * 65, zt), zt + 8, "130 -0.05/-0.08"); S.note((d[0] - s * 52, a[1] + s * (ze + 21)), (d[0] + 12, zt + 17), f"3 bores each Ø{k['journal']:.0f} H7, line bored", ha="center")
    rows = [("bore or hole", "x", "y", f"z above the lower face"), ("intake cam bore", "through", f"{yc:.3f}", f"{zc - z0:.3f} ±0.02"), ("exhaust cam bore", "through", f"{ye:.3f}", f"{ze - z0:.3f} ±0.02"),
            ("6 x Ø9, to the head; Ø15 x 9 from the top", "0, ±33", f"±{c['bolt_y']:.1f}", "through"), ("4 x Ø6.6, to the head", "±61", "±28", "through"), ("12 x M6 x 14, lid", "±16, ±46; ±61", f"±{T - 6.5:.1f}; ±10", "top"),
            ("16 x M6 x 14, end plates", "front, rear", "4 on Ø54 round each cam", "at 35, 145, 215, 325°")]
    y0 = table(S, (190, 184), (56, 24, 38, 36), rows, 5.8, 4.4)
    S.notes((14, 72), ["Bore both cam lines bolted to a flat plate with the final bolts. Then keep carrier and bolts together.",
                       "Fit only after the head's four studs are tight: it covers them.", "Two Ø6 dowels to the head at x 61, y 45 and x -61, y -45, reamed together.",
                       "Center bearing walls are 14 thick: followers pass them with 2 to spare.", "Bolts to the head: 6 x M8 x 70 10.9, 25 Nm, heads below the top face; 4 x M6 x 85 10.9 through lid and carrier, 10 Nm. Lower face sealed with anaerobic sealant."], 6.0)
    S.frame((240, 142), "coaxial", "0.010"); S.ax.text(238, 144.4, "three bores of a line:", ha="right", va="center", fontsize=6.2)
    S.frame((240, 134), "parallel", "0.02", "A"); S.ax.text(238, 136.4, "lines to the lower face A:", ha="right", va="center", fontsize=6.2)
    return S


def covers(p):
    h = _in(p); q, c, k = h["head"], h["carrier"], h["camshaft"]
    S = Sheet("TE-124", "Cam lid, end plates, plug tube", "Aluminum EN AW-6082-T6; tube 1.4301", "Clear anodized", 0.75, "see each part", None, issue="B")
    s, L = 0.75, q["half_length"]
    ld = M.lid(p)
    a = (98, 226)
    S.view(ld.val(), a, Z, Y, hidden=False, label=f"Lid, 1 needed, {ld.val().Volume() * ALUMINUM:.2f} kg. From above, front at the top", drop=8)
    T = q["half_width_top"]
    S.dim((a[0] - s * T, a[1] + 49), (a[0] + s * T, a[1] + 49), a[1] + 57, f"{2 * T:.0f}"); S.dim((a[0] + s * T, a[1] - 49), (a[0] + s * T, a[1] + 49), a[0] + s * T + 9, "130", along="y")
    S.ax.text(a[0], a[1] - 66, "10 thick. 16 x Ø6.6: 12 for the lid, 4 at x ±61, y ±28 through to the head. Ø26.2 with O-ring groove Ø30.6 x 3.6 for the plug tube,\nx 0, y -1. G3/4 at x 30, y ±50: oil filler (left), breather (right).", ha="center", va="top", fontsize=6.4)
    f = M.end_plate(p, "intake"); r = M.end_plate(p, "intake", False)
    b, d = (236, 230), (296, 230)
    S.view(f.val(), b, NX, NY, hidden=False, scale=1.0, label="Front plate, 1 each side", drop=8); S.section(f.val().translate(_x(L + 5)), d, (0, 0, 0), NY, X, None, scale=1.0)
    S.ax.text(d[0], d[1] - 36, "Section", ha="center", va="top", fontsize=7.5, weight="bold")
    S.note((d[0] - 3, d[1] + 21), (d[0] - 14, d[1] + 40), "Ø42 H8 x 7,\nseal 30 x 42 x 7", ha="center"); S.note((d[0] + 4, d[1] - 17), (d[0] + 14, d[1] - 26), "Ø34")
    S.dim((d[0] - 5, d[1] + 28), (d[0] + 5, d[1] + 28), d[1] + 33, "10", size=6)
    e = (344, 230)
    S.section(r.val().translate(_x(-L - 6)), e, (0, 0, 0), NY, X, "Rear plate, 1 each side", scale=1.0, drop=8)
    S.note((e[0] + 2, e[1] + 3), (e[0] + 14, e[1] + 24), "G1/8, oil in;\nØ4, then Ø10"); S.dim((e[0] - 6, e[1] + 28), (e[0] + 6, e[1] + 28), e[1] + 34, "12", size=6)
    t = M.plug_tube(p); g = (30, 128)
    S.section(t.translate((0, 1.0, -60.0)).val(), g, (0, 0, 0), NY, Z, None, scale=1.0)
    n = c["top"] + 14 - 60
    S.dim((g[0], g[1] - 13), (g[0] + n, g[1] - 13), g[1] - 20, f"{n:.0f} ±0.2"); S.note((g[0] + 40, g[1] + 13), (g[0] + 54, g[1] + 20), "Ø26 k6 at the lower 12, h8 above; Ø22 inside")
    S.ax.text(g[0] + n / 2, g[1] - 25, "Plug tube, 1 needed. Press into the head with retaining compound", ha="center", va="top", fontsize=7.5, weight="bold")
    S.notes((196, 148), ["End plates: 55 x 56 with 33 radius corners, 4 x Ø6.6 on Ø54 at 35, 145, 215 and 325°.",
                         "The end plates hold the camshaft lengthwise: end float 0.10 to 0.20. Shim or grind to suit.",
                         "Rear plates feed oil through the camshaft's bore to its three bearings: 3 to 5 bar, filtered to 10 µm.",
                         "Joint faces flat within 0.05, Ra 1.6; lid on a 1 mm rubber-coated gasket, end plates on anaerobic sealant.",
                         "Put the breather through an oil separator to the outside air, not to the intake."], 6.2)
    return S


def _x(x):
    import cadquery as cq
    return cq.Vector(x, 0, 0)


def crank_pulley(p):
    h = _in(p); d, k = h["cam_drive"], p["crank"]
    v = M.crank_pulley(p); m = v.val().Volume() * STEEL
    S = Sheet("TE-125", "Crank pulley with seal seat", "42CrMo4, 900 to 1100 MPa", "Nitrided 0.3, seal seat ground", 2.0, "1", m)
    s, x0 = 2.0, -115.0
    a, b = (110, 190), (290, 190)
    S.section(v.translate((-x0, 0, 0)).val(), a, (0, 0, 0), NY, X, "Section", drop=24); S.view(v.val(), b, NX, NY, hidden=False, label="From the front", drop=8); S.center((a[0] - 62, a[1]), (a[0] + 60, a[1]))
    X_ = lambda x: a[0] + s * (x - x0)
    pl, pw = d["plane"], d["pulley_width"]
    S.dim((X_(pl - pw / 2 - 2), a[1] - 70), (X_(-90), a[1] - 55), a[1] - 88, f"{90 - (pl - pw / 2 - 2) * -1:.0f}".replace("-", "") + " ±0.05")
    S.dim((X_(-118), a[1] - 45), (X_(-90), a[1] - 55), a[1] - 79, "28 +0.05/0"); S.dim((X_(pl - pw / 2), a[1] + 62), (X_(pl + pw / 2 - 1), a[1] + 62), a[1] + 82, f"{pw - 1:.0f} between flanges")
    S.note((X_(-100), a[1] + s * 27.5), (X_(-100) + 24, a[1] + 72), "Ø55 h9, Ra 0.2 to 0.4,\nno spiral marks"); S.note((X_(-98), a[1] - s * 22.5), (X_(-98) + 30, a[1] - 24), "Ø45 G6")
    S.note((X_(-128), a[1] + s * 8.5), (X_(-128) - 24, a[1] + 14), "Ø17", ha="right"); S.note((X_(-136), a[1] - s * 16), (X_(-136) - 14, a[1] - 24), "Ø32", ha="right"); S.note((X_(-140), a[1] + s * 35), (X_(-140) - 10, a[1] + 80), "flanges Ø70", ha="right")
    S.notes((14, 88), [f"Teeth: {d['crank_teeth']}, for the 8 mm pitch belt that is bought (TE-127). Use that maker's tooth form: the drawing shows plain grooves.",
                       "Slides on the crank's nose against its gear. One M16 x 50 screw, class 10.9, hardened washer: 200 Nm with oiled threads.",
                       "The nose ends 1 short of the pulley's floor, so the screw clamps the gear. Check this gap on assembly.",
                       "Teeth and seal seat to the bore: runout 0.02. End faces square within 0.01. Balance within 5 g mm.",
                       "Mark top dead center on the front flange, after finding it with a dial gauge on the piston."], 6.4)
    return S


def cam_pulley(p):
    h = _in(p); d, k = h["cam_drive"], h["camshaft"]
    w, u = M.cam_pulley(p), M.cam_hub(p)
    S = Sheet("TE-126", "Cam pulley and hub", "Pulley EN AW-7075-T6; hub 42CrMo4", "Pulley hard anodized; hub nitrided", 1.0, "2 of each", w.val().Volume() * ALUMINUM + u.val().Volume() * STEEL)
    a, b, e = (86, 205), (190, 205), (300, 205)
    S.view(w.val(), a, NX, NY, hidden=False, label=f"Pulley, {w.val().Volume() * ALUMINUM:.2f} kg", drop=6)
    pl = d["plane"]
    S.section(w.translate((-pl, 0, 0)).val(), b, (0, 0, 0), NY, X, "Pulley, section", drop=14); S.section(u.translate((-pl, 0, 0)).val(), e, (0, 0, 0), NY, X, f"Hub, section, {u.val().Volume() * STEEL:.2f} kg", drop=22)
    S.center((b[0] - 24, b[1]), (b[0] + 24, b[1])); S.center((e[0] - 24, e[1]), (e[0] + 30, e[1]))
    S.note((a[0] + 38 * math.sin(math.radians(60)), a[1] + 19), (a[0] + 20, a[1] + 72), f"6 slots 6.6 wide on Ø76, ±{d['adjust_deg']:.0f}°"); S.note((b[0] + 5, b[1] + 28), (b[0] + 22, b[1] + 44), "Ø56 H7")
    S.dim((b[0] - 13, b[1] + 61), (b[0] + 13, b[1] + 61), b[1] + 68, "26"); S.note((b[0] - 8, b[1] + 49), (b[0] - 18, b[1] + 72), "Ø98", ha="center")
    S.note((e[0] + 5, e[1] + 28), (e[0] - 14, e[1] + 44), "Ø56 g6", ha="center"); S.note((e[0] + 12, e[1] + 48), (e[0] + 26, e[1] + 56), "Ø96")
    S.note((e[0] + 5, e[1] + 12.5), (e[0] + 36, e[1] + 26), f"Ø{k['hub_seat']:.0f} H6, keyway 8 JS9 x 3.3"); S.note((e[0] - 12, e[1] - 6.5), (e[0] - 24, e[1] - 22), "Ø13", ha="right"); S.note((e[0] + 12, e[1] - 38), (e[0] + 34, e[1] - 48), "6 x M6 on Ø76")
    S.notes((14, 116), [f"Teeth: {d['cam_teeth']}, same tooth form as TE-125. Runout of the teeth to the Ø56 bore: 0.03.",
                        f"The pulley turns on the hub by ±{d['adjust_deg']:.0f}° at the cam, ±{2 * d['adjust_deg']:.0f}° of crank angle, to try valve timings. Engrave a scale: 1 mark for each cam degree.",
                        "Clamp with 6 x M6 screws, class 10.9, 10 Nm, and washers. Mark them with paint after every change.",
                        "Hub to camshaft: M12 x 35, class 10.9, 80 Nm, 3 mm washer.",
                        "After every change of timing, turn the engine twice by hand before starting. Even with the slots at their end and the belt",
                        "   one tooth wrong, the valves clear the piston by about 1 mm in the model. Two teeth wrong would bend valves."], 6.4)
    return S


def belt_layout(p):
    from matplotlib.patches import Circle
    h = _in(p); d = h["cam_drive"]; B = V.belt(p)
    v = M.tensioner_bracket(p)
    S = Sheet("TE-127", "Belt drive and tensioner bracket", "Bracket: EN AW-7075-T7351", "Bracket clear anodized", 0.5, "1", v.val().Volume() * 2.8e-6)
    s, o = 0.5, (92, 58)
    P = lambda q: (o[0] - s * q[0], o[1] + s * q[1])                       # from the front: + y is at the left
    ax = S.ax
    for (c, r), t in zip(B["wheels"], ("crank pulley, 24", "tensioner", "intake cam, 48", "exhaust cam, 48")):
        ax.add_patch(Circle(P(c), s * abs(r), fill=False, lw=0.9)); S.center((P(c)[0] - s * abs(r) - 3, P(c)[1]), (P(c)[0] + s * abs(r) + 3, P(c)[1]))
        ax.text(P(c)[0], P(c)[1] + 2.5, t, ha="center", fontsize=6)
    for t, L, a, b in B["strands"]:
        ax.plot(*zip(P(a), P(b)), lw=1.6, color="#333333")
    ci, ce, tn = B["wheels"][2][0], B["wheels"][3][0], B["tensioner"]
    S.dim(P((0, 0)), P(ce), o[0] + 72, f"{ce[1]:.2f}", along="y"); S.dim(P((0, 0)), P(ci), o[0] - 70, f"{ci[1]:.2f}", along="y")
    S.dim(P((0, 0)), P(ci), P(ci)[1] + 40, f"{ci[0]:.2f}", along="x"); S.dim(P((0, 0)), P(ce), P(ce)[1] + 40, f"{-ce[0]:.2f}", along="x")
    S.ax.text(o[0], 36, "Belt seen from the front, 1:2. The crank turns clockwise:\nthe right strand pulls, the tensioner sits on the slack one.", ha="center", va="top", fontsize=6.8, weight="bold")
    a, b = (252, 236 - 0.75 * 170), (398, 236 - 0.75 * 170)
    S.view(v.val(), a, NX, NY, hidden=False, scale=0.75); S.view(v.val(), b, NY, X, hidden=False, scale=0.75)
    ax.text(a[0], a[1] + 0.75 * 126, "Bracket from the front, 3:4", ha="center", va="top", fontsize=7.5, weight="bold"); ax.text(b[0] - 68, a[1] + 0.75 * 126, "From its right side", ha="center", va="top", fontsize=7.5, weight="bold")
    S.dim((a[0] - 46.5, a[1] + 0.75 * 208), (a[0] + 36, a[1] + 0.75 * 208), a[1] + 0.75 * 208 + 7, "110"); S.dim((a[0] + 36, a[1] + 99), (a[0] + 36, a[1] + 156), a[0] + 44, "76", along="y")
    X0 = -p["h"]["block"]["size"][0] / 2
    S.dim((b[0] + 0.75 * (d["plane"] + 14), a[1] + 128), (b[0] + 0.75 * X0, a[1] + 156), a[1] + 0.75 * 208 + 7, f"{X0 - d['plane'] - 14:.0f} ±0.1", along="x")
    rows = [("belt and tensioner, bought in", ""), ("belt", f"{d['belt_teeth']} teeth, 8 mm pitch, {d['belt_width']:.0f} wide, glass cord, curved teeth"), ("length", f"{B['length']:.0f} at the pitch line"), ("each strand, engine cold", f"{d['pretension']:.0f} N, by frequency gauge"),
            ("tensioner", f"smooth roller Ø{2 * d['tensioner_radius']:.0f}, 24 wide, on an eccentric, 6 of travel"), ("its place", f"y {tn[0]:.1f}, z {tn[1]:.0f} above the crank; M10 x 24 in the boss")]
    table(S, (190, 184), (42, 92), rows, 6.0, 4.6)
    S.notes((190, 150), ["Bracket holes: 4 x Ø9, recess Ø15 x 6 from the front, at y ±35, z 145 and 195 above the crank.",
                         "All four pulleys in one plane within 0.3. Check with a straightedge.",
                         "Set timing with the piston at top dead center after firing: full lift comes 250° later at the exhaust and 472° later at the intake.",
                         "Renew the belt every 200 hours of running, or at once if oil has touched it.",
                         "Fit a closed guard before the engine turns under power. It isn't drawn yet.",
                         "If the belt fails, valves held open can meet the piston. Stop the engine at once on loss of cam signal."], 6.0)
    return S


SHEETS = (head_outside, head_sections, head_water, valves, spring_parts, follower, camshafts, carrier_sheet, covers, crank_pulley, cam_pulley, belt_layout)
