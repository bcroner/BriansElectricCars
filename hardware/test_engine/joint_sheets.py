# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drawing sheets TE-128 to TE-130: head studs, nuts and sleeves, head gasket, lid gasket."""
from __future__ import annotations

import joint as J
import head as M
from housing_sheets import table
from sheet import Sheet

X, Y, Z, NY, NX = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0), (-1, 0, 0)


def studs(p):
    j, H, t, T = p["j"], J.heights(p), J.thread(p), J.torque(p)
    s0, n, w = j["stud"], j["nut"], j["washer"]
    F = p["j"]["stud"]["clamp_kn"]
    k = J.stiffness(p)["stud"] / 1e3
    S = Sheet("TE-128", "Head stud, nut, sleeve", "See each part", "Phosphated and oiled; no electroplating", 1.5, "4 + 4 spare", None)
    s, a = 1.5, (30, 246)
    v = J.stud(p)
    S.view(v.val(), a, NY, Z, hidden=False, label=f"Stud: {s0['material']}, {v.val().Volume() * J.STEEL:.3f} kg", drop=22)
    L, r = H["length"], s0["thread"] / 2
    S.center((a[0] - 6, a[1]), (a[0] + s * L + 6, a[1]))
    S.dim((a[0], a[1] - s * r), (a[0] + s * L, a[1] - s * r), a[1] - 21, f"{L:.1f} ±0.2")
    S.dim((a[0], a[1] + s * r), (a[0] + s * s0["lower_thread"], a[1] + s * r), a[1] + 17, f"{s0['lower_thread']:.0f} +1/0"); S.dim((a[0] + s * (L - s0["upper_thread"]), a[1] + s * r), (a[0] + s * L, a[1] + s * r), a[1] + 17, f"{s0['upper_thread']:.0f} +1/0")
    S.note((a[0] + s * 8, a[1] + s * r), (a[0] + 46, a[1] + 27), f"M{s0['thread']:.0f}x{s0['pitch']:.2f}-6g, both ends, rolled after heat treatment"); S.note((a[0] + s * 120, a[1] + s * s0["shank"] / 2), (a[0] + 200, a[1] + 14), f"Ø{s0['shank']:.1f} 0/-0.05, ground lengthwise, Ra 0.4; R3 into the threads")
    S.note((a[0] + s * L, a[1]), (a[0] + s * L + 9, a[1] - 12), "ends flat,\nRa 0.8", ha="left", size=6)
    b, c, d = (50, 166), (104, 166), (168, 166)
    N, W = J.nut(p), J.washer(p)
    S.view(N.val(), b, Z, X, hidden=False, label=None, scale=2); S.section(N.val(), (c[0], c[1] - 14), (0, 0, 0), NY, X, None, scale=2)
    S.ax.text(76, c[1] - 24, f"Nut: {n['material']}", ha="center", va="top", fontsize=7.5, weight="bold")
    S.note((b[0], b[1] + 2 * n["flats"] / 2), (b[0] - 14, b[1] + 27), f"12-point, {n['flats']:.0f} across flats", ha="center")
    S.dim((c[0] + 2 * n["flange"] / 2, c[1] - 14), (c[0] + 2 * n["flats"] / 2, c[1] - 14 + 2 * n["height"]), c[0] + 27, f"{n['height']:.0f}", along="y"); S.dim((c[0] - 2 * n["flange"] / 2, c[1] - 14), (c[0] + 2 * n["flange"] / 2, c[1] - 14), c[1] + 24, f"Ø{n['flange']:.0f}")
    S.section(W.val(), (d[0], d[1] - 20), (0, 0, 0), NY, X, None, scale=2)
    S.ax.text(d[0] + 2, c[1] - 24, f"Sleeve: {w['material']}", ha="center", va="top", fontsize=7.5, weight="bold")
    wo = p["hd"]["head"]["washer"]
    S.dim((d[0] - wo, d[1] + 20), (d[0] + wo, d[1] + 20), d[1] + 28, f"Ø{wo:.0f} 0/-0.1"); S.dim((d[0] + wo, d[1] - 20), (d[0] + wo, d[1] + 20), d[0] + wo + 9, f"{w['thickness']:.0f} ±0.02", along="y")
    S.note((d[0] + w["inside"], d[1]), (d[0] + 48, d[1] - 12), f"Ø{w['inside']:.1f} +0.1/0\n0.5 x 45° both ends")
    gr = w["ring_groove"]
    S.note((d[0] + gr[0], d[1] - 20 + 2 * (gr[1] + gr[2] / 2)), (d[0] + 48, d[1] - 24), f"groove Ø{gr[0]:.1f} +0.05/0, {gr[2]:.1f} wide, {gr[1]:.1f} from the lower\nface, for O-ring 9 x 2.5, fluorocarbon")
    S.frame((206, 176), "parallel", "0.01"); S.ax.text(232, 178.4, "sleeve's faces, Ra 0.8", va="center", fontsize=6.4)
    rows = [("for tightening", ""), ("clamping force", f"{F:.0f} kN ±{100 * s0['scatter']:.0f} %, cold"), ("stretch at that force", f"{F / k:.3f} ±{F / k * s0['scatter']:.3f}, as change of the whole length"), ("free length", f"{H['free']:.1f} under the nut, {H['joint'] - H['bottom']:.0f} in the crankcase"),
            ("torque to expect", f"{T['total'] / 1e3:.0f} Nm; stop and look for the cause outside {T['total'] / 1e3 * .8:.0f} to {T['total'] / 1e3 * 1.2:.0f}"), ("throw a stud away", "after 5 uses, or 0.05 longer than new")]
    table(S, (286, 200), (30, 92), rows, 6.0, 4.8)
    S.notes((14, 126), [
        "Studs: vacuum remelted bar. Magnetic particle inspection, 100 %. Hardness 39 to 43 HRC. Bake after any pickling.",
        "Clean the threads in the crankcase, 22 full depth. Screw the studs in by hand to the bottom, back a quarter turn; medium thread sealant.",
        "Order: gasket dry on clean faces, tab to the front and the exhaust side; head; sleeves; nuts. A thin film of anaerobic sealant under",
        "   each sleeve and the O-ring inside it keep the head's oil out of the stud holes. Molybdenum paste on nut face and thread.",
        "   Cover the stud's thread with a thin cap while the sleeve goes on, or it cuts the O-ring.",
        "Measure each stud's length by ultrasound, loose. Tighten crosswise to a third, two thirds and all of the stretch.",
        "Loosen all four, one turn, and repeat once: the joints bed in the first time. Wait 30 minutes and measure again.",
        "Measure again cold after the first hour at full power and after 10 hours. Below 46 kN, tighten again; twice below, stop and find out why.",
        "Calibrate stretch against force on two studs of each batch in a load cell.",
        "Do not use hexagon nuts or thin washers in place of these: the sleeve makes the stud longer, so it follows the hot head."], 6.0)
    return S


def head_gasket(p):
    g, b = p["j"]["gasket"], p["h"]["block"]
    v = J.gasket(p).val()
    S = Sheet("TE-129", "Head gasket", g["material"], "To the gasket maker's process", 1.0, "10", v.Volume() * J.STEEL)
    s, a = 1.0, (118, 196)
    S.view(v, a, Z, X, hidden=False, label="From above, front on the left", drop=20)
    w, h = b["size"][0] - 2, b["size"][1] - 2
    S.center((a[0] - w / 2 - 6, a[1]), (a[0] + w / 2 + 6, a[1])); S.center((a[0], a[1] - h / 2 - 4), (a[0], a[1] + h / 2 + 4))
    sx, sy = p["h"]["studs"]
    S.dim((a[0] - w / 2, a[1] - h / 2), (a[0] + w / 2, a[1] - h / 2), a[1] - h / 2 - 15, f"{w:.0f} ±0.2"); S.dim((a[0] + w / 2, a[1] - h / 2), (a[0] + w / 2, a[1] + h / 2), a[0] + w / 2 + 26, f"{h:.0f} ±0.2", along="y")
    S.dim((a[0] - sx, a[1] + sy), (a[0] + sx, a[1] + sy), a[1] + h / 2 + 8, f"{2 * sx:.0f} ±0.1"); S.dim((a[0] + sx, a[1] - sy), (a[0] + sx, a[1] + sy), a[0] + w / 2 + 14, f"{2 * sy:.0f} ±0.1", along="y")
    S.note((a[0] + 43.5 * 0.71, a[1] + 43.5 * 0.71), (a[0] + 6, a[1] + 8), f"Ø{g['bore']:.0f} +0.2/0", ha="center"); S.note((a[0] - 48 * 0.71, a[1] - 48 * 0.71), (a[0] - 8, a[1] - 12), f"sealing ring to Ø{2 * g['ring_to']:.0f}", ha="center")
    S.note((a[0] + sx + 4, a[1] + sy + 5), (a[0] + 106, a[1] + 72), f"4 x Ø{g['stud_hole']:.0f}"); dx, dy = b["dowels"][0]
    S.note((a[0] + dx + 3, a[1] + dy - 3), (a[0] + 106, a[1] - 40), f"2 x Ø{g['dowel_hole']:.1f} +0.1/0\nx {dx:.0f}, y {dy:.0f}\nand x {-dx:.0f}, y {-dy:.0f}")
    S.note((a[0] - w / 2 - 4, a[1] - 55), (a[0] - 88, a[1] - 88), "tab: front,\nexhaust side", ha="center")
    # the layers, not to scale in height
    x0, y0, k, kz = 262, 196, 7.0, 22.0
    from matplotlib.patches import Rectangle
    r0, r1 = g["bore"] / 2, g["ring_to"]
    px = lambda r: x0 + k * (r - r0)
    end = r1 + 9.0
    lay = [(0.0, 0.2, r0, end, "#c9d3de"), (0.2, 0.2, r0, r1, "#e5b27a"), (0.4, 0.4, r0, end, "#eef1f5"), (0.8, 0.2, r0, end, "#c9d3de")]
    import numpy as np
    for z, th, ra, rb, col in lay:
        drop = lambda r: 0.0 if z == 0 else -0.2 * min(max((r - r1) / 1.5, 0), 1)
        rr = [ra, r1, r1 + 1.5, rb] if rb > r1 else [ra, rb]
        lo, hi = [y0 + kz * (z + drop(r)) for r in rr], [y0 + kz * (z + th + drop(r)) for r in rr]
        S.ax.fill([px(r) for r in rr] + [px(r) for r in rr[::-1]], lo + hi[::-1], fc=col, ec="k", lw=0.5, zorder=3)
    S.dim((px(r0), y0), (px(r1), y0), y0 - 10, f"{r1 - r0:.1f} ±0.1"); S.dim((px(r0), y0), (px(r0), y0 + kz * g["ring_thickness"]), px(r0) - 9, f"{g['ring_thickness']:.2f} ±0.02", along="y"); S.dim((px(end), y0), (px(end), y0 + kz * g["body_thickness"]), px(end) + 9, f"{g['body_thickness']:.2f} ±0.02", along="y")
    S.note((px(r0 + 2), y0 + kz * 0.3), (px(r0 + 5), y0 + 38), "stopper 0.20, welded on", ha="left"); S.note((px(r1 + 5), y0 + kz * 0.4), (px(r1 + 3), y0 + 30), "carrier 0.40", ha="left"); S.note((px(r1 + 7), y0 + 2), (px(r1 + 1), y0 - 18), "2 beaded layers 0.20", ha="center")
    S.ax.text((px(r0) + px(end)) / 2, y0 - 25, "Edge at the bore, clamped. Bore on the left.\nHeights 22:1, widths 7:1; beads pressed flat", ha="center", va="top", fontsize=7.5, weight="bold")
    S.ax.text(248, 278, "FOR A GASKET MAKER TO DETAIL: bead shape and hardness are theirs.", fontsize=7.2, weight="bold", color="#a02020")
    q = J.stiffness(p)
    rows = [("the maker must prove", ""), ("seals", f"{p['fea']['load']['peak_bar']:.0f} bar peak, 200 bar static, at -30 to 200 °C"), ("pressure on the ring", "95 to 230 MPa while running; must not crush at 260"), ("ring's stiffness clamped", f"at least {g['stiffness']:,.0f} N/mm³: it follows the head"),
            ("clamping force, all studs", f"{4 * p['j']['stud']['clamp_kn']:.0f} kN cold, up to 280 kN warming up")]
    table(S, (248, 144), (40, 100), rows, 6.0, 4.8)
    S.notes((14, 82), ["Two outer layers with a full bead round the bore on the stopper, and a half bead round each stud hole and the outline.",
                       "No bead rests on the edge of the liner: Ø86 to Ø104. The liner stands 0.05 to 0.08 above the deck.",
                       "Only the ring round the bore carries force. The rest must stay thinner, or the head's rim lands on it and the ring loses pressure.",
                       "Rubber coating on the outer layers, 25 µm each side, not on the ring's inner 2 mm. Heat resistant to 250 °C.",
                       "Water and oil don't cross this joint: head and block have separate circuits.",
                       "Use each gasket once. Before the first firing, clamp one with pressure film and check the ring all round."], 6.0)
    return S


def cover_gasket(p):
    g, q, c = p["j"]["lid_gasket"], p["hd"]["head"], p["hd"]["carrier"]
    v = J.lid_gasket(p).val()
    S = Sheet("TE-130", "Lid gasket, and what seals each joint", "Aluminum core 0.5, foamed nitrile rubber both sides, 1.0 in all", "Water-jet or die cut", 0.9, "4", v.Volume() * 1.7e-6)
    s, a = 0.9, (120, 208)
    S.view(v, a, Z, Y, hidden=False, label="From above, front at the top", drop=16)
    W, L, y = q["half_width_top"], q["half_length"], q["half_width_top"] - 6.5
    S.dim((a[0] - s * W, a[1] + s * L), (a[0] + s * W, a[1] + s * L), a[1] + s * L + 9, f"{2 * W:.0f}"); S.dim((a[0] + s * W, a[1] - s * L), (a[0] + s * W, a[1] + s * L), a[0] + s * W + 9, f"{2 * L:.0f}", along="y")
    S.note((a[0] - s * 60, a[1] + s * (L - g["land"])), (a[0] - 30, a[1] + 34), f"{g['land']:.0f} wide at the ends,\n{W - c['side_inner']:.0f} at the sides", ha="center")
    S.note((a[0] + s * 28, a[1] - s * 61), (a[0] + 10, a[1] - 34), "16 x Ø7, as the lid, TE-124;\nopen to the edge at the ends", ha="center")
    rows = [("joint", "sealed by"), ("head to block", "TE-129; combustion gas only"), ("stud holes, top", "anaerobic sealant under the sleeves, an O-ring 9 x 2.5 in each"), ("stud holes, bottom", "thread sealant in the crankcase"),
            ("block to crankcase", "anaerobic sealant on the joint face, inside and round the stud holes"), ("liner to block", "2 fluorocarbon O-rings 90 x 3 below; metal seat above, thin sealant"), ("cam carrier to head", "anaerobic sealant"), ("lid to cam carrier", "this gasket"),
            ("end plates to cam carrier", "anaerobic sealant; seals 30 x 42 x 7 on the front"), ("plug tube", "pressed with retaining compound; O-ring in the lid"), ("front and rear covers, sump", "anaerobic sealant; crank seals 55 x 72 x 8 and 115 x 140 x 12"), ("rear bearing housings", "O-rings"),
            ("ports' flanges", "drawn with intake and exhaust")]
    table(S, (248, 280), (42, 104), rows, 6.2, 5.6)
    S.notes((14, 118), ["Lid bolts: 12 x M6, 5 Nm, crosswise from the middle; then the four M6 x 85 through to the head, 10 Nm.",
                        "Beside the six sunk M8 heads only 2 of the carrier's top is left outside: put a 1.5 bead of silicone there before the gasket.",
                        "Anaerobic sealant: for rigid machined joints up to 0.1, 150 °C. A thin even film on one face. Clean both with solvent first.",
                        "Leak test the finished engine with air at 0.3 bar inside, 2 minutes, soap on every joint, before any oil goes in."], 6.2)
    return S


SHEETS = (studs, head_gasket, cover_gasket)
