# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drawing sheets TE-131 to TE-134: oil circuit, piston cooling jet, oil manifold, water circuit."""
from __future__ import annotations

from matplotlib.patches import Rectangle

import fluids as F
import housing as H
import parts
from housing_sheets import table
from sheet import THIN, Sheet

X, Y, Z, NY, NX = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0), (-1, 0, 0)
OIL, BACK, WATER, WARM = "#b0701a", "#7a6a50", "#2468a8", "#a83a2a"


def box(S, x, y, w, h, text, fc="#ffffff", size=6.2):
    S.ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec="k", lw=0.8, zorder=6))
    S.ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, zorder=7, linespacing=1.2)


def line(S, pts, color, text=None, at=None, lw=1.6, head=True):
    S.ax.plot(*zip(*pts), color=color, lw=lw, zorder=4, solid_joinstyle="round")
    if head:
        S.ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.2", lw=lw, color=color, shrinkA=0, shrinkB=0), zorder=5)
    if text:
        S.ax.text(*at, text, fontsize=5.8, va="center", ha="center", color=color, bbox=dict(fc="white", ec="none", pad=0.6), zorder=8)


def tag(S, x, y, t):
    from matplotlib.patches import Circle
    S.ax.add_patch(Circle((x, y), 4.2, fc="white", ec="k", lw=0.7, zorder=9))
    S.ax.text(x, y, t, ha="center", va="center", fontsize=5.4, zorder=10)


def oil_circuit(p):
    o, q = p["fl"]["oil"], F.oil(p)
    u = q["users"]
    S = Sheet("TE-131", "Oil circuit", "Hoses: PTFE with steel braid, 40 bar, 150 °C", "Flush to ISO 4406 16/14/11 before the first start", 0, "1", None)
    big = "#f3efe6"
    box(S, 16, 196, 34, 26, f"oil tank\n{q['tank']:.0f} L of oil,\nair above;\nheater 3 kW", big)
    box(S, 16, 240, 34, 14, "air separator,\nvented", big)
    box(S, 64, 200, 26, 18, f"pressure pump\n{q['pump']:.0f} L/min,\nown motor", big); box(S, 104, 200, 26, 18, f"cooler\n{1.5 * q['heat']:.0f} kW", big); box(S, 144, 200, 26, 18, "filter 10 µm,\nno bypass", big)
    box(S, 188, 150, 18, 118, "oil\nmanifold\nTE-133", "#ffffff")
    line(S, [(50, 209), (64, 209)], OIL); line(S, [(90, 209), (104, 209)], OIL); line(S, [(130, 209), (144, 209)], OIL); line(S, [(170, 209), (188, 209)], OIL, "bore 14", (179, 214))
    line(S, [(97, 209), (97, 184), (33, 184), (33, 196)], BACK, f"relief valve, opens at {o['pressure'] / 100:.0f} bar", (66, 184))
    rows = [("front main and big end", "crankcase top, front: G1/4", "8"), ("rear main", "crankcase top, rear: G1/4", "8"), ("piston jet", "piston cooling jet TE-132: G1/8", "8"), ("gears, left", "front cover, left: G1/8", "6"), ("gears, right", "front cover, right: G1/8", "6"),
            ("camshafts", "rear end plates: 2 x G1/8", "2 x 6"), ("lash adjusters and rollers", "head's front: 2 x G1/8", "2 x 6")]
    ys = [260, 245, 230, 215, 200, 180, 162]
    for (k, where, bore), y in zip(rows, ys):
        box(S, 286, y - 5.5, 72, 11, f"{k}\n{where}")
        line(S, [(206, y), (286, y)], OIL, f"{u[k]:.1f} L/min, bore {bore}", (246, y))
    line(S, [(358, 260), (374, 260), (374, 140)], BACK, head=False)
    for y in ys[1:5]:
        line(S, [(358, y), (374, y)], BACK, head=False)
    line(S, [(358, 180), (366, 180), (366, 133)], BACK, head=False); line(S, [(358, 162), (366, 162)], BACK, head=False)
    box(S, 286, 112, 60, 12, "sump, TE-117"); line(S, [(374, 140), (374, 118), (346, 118)], BACK, "drips down inside", (385, 128))
    line(S, [(366, 133), (366, 122), (346, 122)], BACK, "2 hoses, bore 16", (352, 134))
    box(S, 150, 109, 30, 18, f"scavenge pump\n{q['scavenge']:.0f} L/min\noil and air", big); box(S, 210, 109, 34, 18, "strainer 0.5 mm,\nmagnetic plug", big)
    line(S, [(286, 118), (244, 118)], BACK, f"G1, bore {o['scavenge_bore']:.0f}", (265, 118)); line(S, [(210, 118), (180, 118)], BACK); line(S, [(150, 118), (8.8 + 3, 118), (8.8 + 3, 247), (16, 247)], BACK); line(S, [(33, 240), (33, 222)], BACK)
    for x, y, t in ((178, 226, "P1"), (197, 142, "P2"), (178, 192, "T1"), (222, 236, "F1"), (234, 236, "P3"), (276, 107, "T2"), (44, 229, "L1")):
        tag(S, x, y, t)
    S.ax.plot([178, 178], [221.8, 209], lw=THIN, color="k"); S.ax.plot([178, 178], [196.2, 209], lw=THIN, color="k"); S.ax.plot([197, 197], [146.2, 150], lw=THIN, color="k")
    table(S, (14, 176), (12, 58, 62), [("tag", "measures", "stops the engine")] + [("P1, P2", "oil pressure before and in the manifold", f"P2 under {o['pressure_min'] / 100:.0f} bar"), ("P3, F1", "pressure and flow to the piston jet", f"F1 under {0.8 * u['piston jet']:.1f} or over {1.3 * u['piston jet']:.1f} L/min"), ("T1", f"oil into the engine, {o['in_c']:.0f} °C", "over 110 °C"), ("T2", "oil out of the sump", "over 135 °C"), ("L1", "level in the tank", "drop of 3 L")], 5.6, 4.4)
    S.notes((14, 100), [f"Oil: {o['name']}. Flows are the most each place takes: loosest clearances, {o['pressure'] / 100:.0f} bar, {p['load']['overspeed_rpm']:,.0f} rpm. Change it after 1 hour, 10 hours, then every 50.",
                        "Order: warm the oil to 60 °C, start both pumps, wait for pressure and jet flow for 30 seconds, then turn the crank.",
                        f"Stop: keep both pumps on for 5 minutes after the engine stands. The crank must not turn under {o['pressure_min'] / 100:.0f} bar.",
                        "Stopping the engine means fuel and spark off, and the dynamometer brakes it. The oil pumps stay on.",
                        "The two hoses from the head must fall all the way to the sump, without a dip.",
                        "Vent the crankcase (G3/4) and the lid (G3/4) through an oil catcher to outside air. Never seal them.",
                        "Hot oil under pressure burns people and catches fire: shield every hose near the exhaust."], 6.0)
    return S


def jet_sheet(p):
    j = p["fl"]["jet"]
    v = F.jet(p).val()
    S = Sheet("TE-132", "Piston cooling jet", j["material"], "Phosphated; bores deburred and flushed", 1.5, "1 + 1 spare", v.Volume() * parts.STEEL)
    s, z0 = 1.5, 104.0
    (x, y), (_, yt) = j["at"], j["aim"]
    a, b, c = (150, 214), (316, 214), (120, 122)
    put = lambda q, at: (at[0] - s * (q[0] - y), at[1] + s * (q[1] - z0))       # seen from the front, y to the left
    S.section(v, a, (x, y, z0), NX, NY, "Section, from the front", drop=8)
    S.view(v.translate(_v(-x, -y, -z0)), b, NY, X, hidden=False, label="From the right", drop=8); S.view(v.translate(_v(-x, -y, 0)), c, (0, 0, -1), NY, hidden=False, label="From below, front at the top", drop=6)
    S.dim(put((yt, 70), a), put((y, 70), a), a[1] - s * 40, f"{y - yt:.1f} ±0.1", along="x")
    P = lambda yy, zz: put((yy, zz), a)
    S.dim(P(y + 12, z0), P(y + 8, j["shank_top"]), a[0] - 34, f"{j['shank_top'] - z0:.0f}", along="y"); S.dim(P(y + 12, z0), P(y + 10, j["root_bottom"]), a[0] - 34, f"{z0 - j['root_bottom']:.0f}", along="y")
    S.dim(P(yt - 4, j["nozzle_top"]), P(yt - 4, z0), a[0] + s * 72 + 14, f"{z0 - j['nozzle_top']:.1f} ±0.1", along="y")
    S.note(P(yt, j["nozzle_top"] - 1), (a[0] + 76, a[1] + 30), f"nozzle Ø{j['nozzle']:.1f} +0.02/0, reamed, sharp edge,\nsquare to the shoulder within 0.05 over 20", ha="left")
    S.note(P(yt + 20, j["bore_z"]), (a[0] + 46, a[1] + 12), f"Ø{j['bore'][0]:.1f} to {y - j['step_y']:.0f} from the shank's axis, then Ø{j['bore'][1]:.1f}", ha="left")
    S.note(P(y + 10, j["bore_z"]), (a[0] - 52, a[1] - 44), "close with a pressed plug Ø5,\nthen pin it", ha="center"); S.note(P(y - 3, j["shank_top"] - 3), (a[0] + 24, a[1] + 52), "G1/8 x 10")
    S.note(P(y + 8, 122), (a[0] - 52, a[1] + 18), "M16x1.5\nto 6 from\nthe shoulder", ha="center")
    S.note((b[0] - s * 5, b[1] - s * 22), (b[0] - 34, b[1] - 40), f"arm {j['arm_x']:.0f} wide", ha="center"); S.note((b[0] + s * 10, b[1] - 2), (b[0] + 38, b[1] - 14), f"Ø{j['shoulder'][0]:.0f} shoulder, Ø3 H7 x 5\nfor its pin, 10 from the axis", ha="left")
    q, g = F.oil(p), dict(F.clashes(p))
    spin, rod = g["counterweights' swing"], g["rod's swing"]
    rows = [("in the engine", ""), ("shank", f"x {x:.0f}, y {y:.0f}, up through the crankcase's roof, Ø{j['shank'] + 0.5:.1f}"), ("aims at", f"x {x:.0f}, y {yt:.0f}: the gallery's inlet in the piston, TE-101"), ("gives", f"{q['jet']['flow']:.1f} L/min at 5 bar, {q['jet']['speed']:.0f} m/s"),
            ("clear of the counterweights", f"{spin:.1f}"), ("clear of rod and piston", f"{rod:.1f} and {g['piston at the bottom']:.1f}"), ("under liner and block", f"{g['liner']:.1f} and {g['block']:.1f}")]
    table(S, (248, 150), (46, 100), rows, 6.0, 4.8)
    S.notes((14, 84), ["Fit from inside before the crank goes in: up through the roof, pin in, O-ring 16 x 2 and a flat nut M16x1.5 (22 across flats) on top, 40 Nm.",
                       "Check every gap with the crank turned by hand, rod and piston in, before the oil goes on. Under 1.0 anywhere: stop.",
                       "Before fitting: spray at 5 bar onto a plate 100 away. The jet must stay solid and land within Ø5, square above the nozzle.",
                       "Measure what gets into the gallery on a bench: jet, a piston held at top, middle and bottom, a cup under the drain. 60 % is assumed.",
                       "This jet keeps the piston alive. Without it the crown overheats within seconds: see the stops on TE-131.",
                       "A 40 µm screen in the hose fitting. Clean it at every oil change."], 6.0)
    return S


def manifold_sheet(p):
    m = p["fl"]["manifold"]
    v = F.manifold(p).val()
    S = Sheet("TE-133", "Oil manifold", m["material"], "Clear anodized", 1.0, "1", v.Volume() * H.ALUMINUM)
    a, b, c = (90, 232), (90, 160), (330, 232)
    L = m["size"][2]
    S.view(v, a, Y, Z, hidden=False, label="Outlet side", drop=14); S.section(v, b, (0, 0, 0), NX, Z, None); S.view(v, c, (0, 0, -1), X, hidden=False, label="End")
    S.ax.text(b[0] + L / 2, b[1] - 27, "Section through the five large outlets", ha="center", va="top", fontsize=7.5, weight="bold")
    S.dim((a[0], a[1] - 20), (a[0] + L, a[1] - 20), a[1] - 28, f"{L:.0f}"); S.dim((c[0] - 20, c[1] - 20), (c[0] - 20, c[1] + 20), c[0] - 30, "40", along="y")
    S.dim((a[0], a[1]), (a[0] + 39, a[1]), a[1] + 28, "39"); S.dim((a[0] + 39, a[1]), (a[0] + 39 + m["pitch"], a[1]), a[1] + 28, f"{m['pitch']:.0f}, 4 times")
    S.note((b[0] + 100, b[1]), (b[0] + 126, b[1] + 34), f"gallery Ø{m['gallery']:.0f}, G1/2 x 13 in both ends: oil in, and P2"); S.note((c[0], c[1]), (c[0] + 24, c[1] + 26), f"Ø{m['gallery']:.0f}")
    rows = [("outlets, from the inlet end", "thread", "to")] + [(f"{39 + i * m['pitch']:.0f}", "G1/4 x 11, Ø7", t) for i, t in enumerate(("front main", "rear main", "piston jet, through flow meter F1", "gears, left", "gears, right"))] + [(f"{53 + i * m['pitch']:.0f}, next side", "G1/8 x 9, Ø5", t) for i, t in enumerate(("camshaft, intake", "camshaft, exhaust", "lash adjusters, intake", "lash adjusters, exhaust"))]
    table(S, (14, 118), (44, 34, 62), rows, 6.0, 4.6)
    S.notes((14, 66), ["Two Ø6.6 holes, 25 from each end, 13 off the middle: to the stand, on rubber mounts, above the crankcase and away from the exhaust.",
                       "Deburr every crossing, R0.5. Flush at 5 bar in both directions; look into each bore.",
                       "Pressure test at 20 bar with oil, 10 minutes. Mark each outlet by engraving."], 6.0)
    return S


def water_circuit(p):
    w, W, fl = p["fl"]["water"], F.water(p), p["hd"]["water"]
    S = Sheet("TE-134", "Water circuits, head and block", "Hoses: EPDM, 6 bar, 125 °C", "Half water, half glycol with inhibitor for aluminum", 0, "1", None)
    big = "#e9eff6"
    box(S, 176, 262, 62, 14, f"header tank, 10 L, air on top at {w['header_abs'] / 100 - 1:.1f} bar,\nrelief valve 1.8 bar", big)
    # head
    S.ax.text(14, 282, "Head", fontsize=9, weight="bold")
    box(S, 16, 214, 32, 18, f"pump\n{W['head_in']:.0f} L/min,\n{W['pump']:.0f} kPa", big); box(S, 16, 246, 32, 18, "cooler 15 kW,\nheater 6 kW", big)
    S.ax.add_patch(Rectangle((92, 196), 100, 58, fc="#fafafa", ec="k", lw=0.9, zorder=2)); S.ax.text(142, 250.5, "cylinder head, TE-118", ha="center", fontsize=6.4, weight="bold", zorder=7)
    box(S, 100, 202, 84, 13, "outer space: under the exhaust ports, round the rear"); box(S, 100, 230, 60, 13, "round the spark plug")
    line(S, [(48, 223), (70, 223), (70, 208.5), (100, 208.5)], WATER, f"bore {w['hose'][0]:.0f}", (59, 227)); line(S, [(120, 215), (120, 230)], WARM, f"4 passages, {W['inner']:.0f} L/min", (142, 222.5))
    line(S, [(184, 208.5), (206, 208.5)], WARM, f"{W['outer']:.0f} L/min", (198, 213)); box(S, 206, 202, 26, 13, f"throttle\nKv {W['throttle_kv']:.1f}", big); line(S, [(232, 208.5), (246, 208.5), (246, 240)], WARM, head=False)
    line(S, [(160, 236.5), (246, 236.5)], WARM, f"2 hoses, bore {w['inner_hose'][0]:.0f}, front and rear", (216, 236.5), head=False); line(S, [(246, 240), (246, 258), (62, 258), (48, 258)], WARM); line(S, [(32, 246), (32, 232)], WATER)
    line(S, [(207, 262), (207, 258)], WATER, lw=1.0)
    # block
    S.ax.text(262, 282, "Block", fontsize=9, weight="bold")
    box(S, 264, 214, 32, 18, f"pump\n{w['block_flow']:.0f} L/min,\n{W['block_pump']:.0f} kPa", big); box(S, 264, 246, 32, 18, "cooler 15 kW,\nheater 3 kW", big)
    box(S, 336, 208, 60, 30, "cylinder block, TE-111:\nin low on the exhaust side,\nround the liner,\nout high on the intake side")
    line(S, [(296, 223), (336, 223)], WATER, f"bore {w['hose'][0]:.0f}", (314, 227)); line(S, [(366, 238), (366, 255), (296, 255)], WARM); line(S, [(280, 246), (280, 232)], WATER); line(S, [(238, 269), (320, 269), (320, 255)], WATER, lw=1.0)
    for x, y, t in ((78, 202, "F1"), (84, 215, "T1"), (190, 219, "P1"), (190, 243, "P2"), (240, 225, "T2"), (304, 215, "F2"), (326, 215, "T3"), (374, 248, "T4"), (170, 247, "T5")):
        tag(S, x, y, t)
    rows = [("tag", "measures", "at full power", "stops the engine"), ("F1", "flow into the head", f"{W['head_in']:.0f} L/min", f"under {0.85 * W['head_in']:.0f}"), ("P1 - P2", "outer less inner space, at the head", f"{M_drop(p):.0f} kPa", f"under {0.75 * M_drop(p):.0f} or over {1.5 * M_drop(p):.0f}"), ("P2", "inner space, absolute", f"{W['inner_abs'] / 100:.1f} bar", f"under {w['abs_min'] / 100:.1f}"),
            ("T1, T2", "head in, head out", f"{w['head_in_c']:.0f} °C, {W['head_rise']:.1f} K more", "T2 over 105 °C"), ("T5", "water leaving the spark plug's space", "under 105 °C", "over 112 °C"), ("F2", "flow through the block", f"{w['block_flow']:.0f} L/min", f"under {0.8 * w['block_flow']:.0f}"), ("T3, T4", "block in, block out", f"{w['block_in_c']:.0f} °C, {W['block_rise']:.1f} K more", "T4 over 95 °C")]
    table(S, (14, 184), (16, 54, 38, 44), rows, 6.0, 4.8)
    S.notes((14, 136), [f"Set the throttle cold with both pumps on: close it until P1 is {M_drop(p):.0f} kPa above P2 at {W['head_in']:.0f} L/min. Seal it. That drives {W['inner']:.0f} L/min through the four small passages.",
                        "If P1 - P2 rises at the same flow, a passage is blocking. If it falls, too little goes through them. Stop at either.",
                        "A 0.5 mm strainer before the head: the passages are Ø3.5. Flush the head for 30 minutes, then clean the strainer, before the engine runs.",
                        "Fill from below, slowly. Bleed at the head's two upper outlets and the block's outlet until no bubble comes, pumps on, then again hot.",
                        "Order: both circuits to 80 °C and at full flow before the first firing. Keep both pumps on for 10 minutes after a stop.",
                        "Heat into the water is flow times warming. The head warms it by under 2 K: measure T1 and T2 as a pair to 0.05 K, or the heat is a guess.",
                        "Each cooler holds its inlet temperature within 1 K with a three-way valve.",
                        "Never open the system hot: 95 °C water under pressure scalds. The cap needs a tool.",
                        "Hoses clear of the belt and 100 from the exhaust, or shielded."], 6.0)
    return S


def M_drop(p):
    import head
    return head.water_flow(p)["drop"]


def _v(*q):
    import cadquery as cq
    return cq.Vector(*q)


SHEETS = (oil_circuit, jet_sheet, manifold_sheet, water_circuit)
