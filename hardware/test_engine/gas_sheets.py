# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drawing sheets TE-135 to TE-141: intake, exhaust and back-pressure valve."""
from __future__ import annotations

import math

import cadquery as cq

import gas as G
import head as M
import housing as H
from fluids_sheets import box, line, tag
from housing_sheets import comp, table
from sheet import Sheet

X, Y, Z, NY, NX, NZ = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0), (-1, 0, 0), (0, 0, -1)
AIR, HOT, COOL, WATER = "#2f7d4f", "#b03a20", "#8a6a5a", "#2468a8"
VEC = lambda *q: cq.Vector(*q)


def _p(p):
    """The gas data, and the operating points, once."""
    if "g" not in p:
        q = G.load()
        p["g"] = q["g"]
    if "gas_run" not in p:
        p["gas_run"] = G.run(p, full=False)
    return p["gas_run"]


def arrangement(p):
    _p(p)
    s = 0.15
    S = Sheet("TE-135", "Intake and exhaust on the engine", "", "", 0.15, "1", None)
    parts, E, f = G.placed(p), G.engine_parts(p), p["fire"]
    a, b = (98, 104), (272, 112)
    S.view(comp([E[k] for k in ("head", "cam carrier", "cam lid", "block", "crankcase", "front cover", "injector")] + list(parts.values())), a, NX, NY, hidden=False, scale=s)
    S.view(comp([E["head"], E["cam carrier"], E["cam lid"], E["block"]] + list(parts.values())), b, Z, NY, hidden=False, scale=s)
    P = lambda y, z: (a[0] - s * y, a[1] + s * z)
    T = lambda x, y: (b[0] - s * y, b[1] + s * x)
    S.ax.text(a[0] + 10, 17, "From the front", ha="center", fontsize=7.5, weight="bold")
    S.ax.text(b[0] + 40, 70, "From above, flywheel end at the top", ha="center", fontsize=7.5, weight="bold")
    low = P(0, -f)[1]
    S.ax.plot([22, 214], [low, low], lw=0.35, color="#444", ls=(0, (12, 2, 2, 2))); S.ax.text(24, low - 3, "crank's axis", fontsize=5.8, va="center")
    at, tc, w = G.exhaust_tank_at(p), G.tank_center(p), G.exhaust_way(p)
    t = p["g"]["exhaust_tank"]
    foot = at["top"] - t["straight"]
    for txt, tip, q in (("intake tank, TE-138", P(tc[0] + 20, tc[1] + 90), (24, 170)), ("intake adapter, TE-137", P(125, 92), (52, 160)), ("collector, TE-139", P(-170, 92), (110, 160)), ("bellows, bought", P(-300, 150), (110, 170)),
                        ("exhaust tank, TE-140", P(at["y"] + 60, 480), (92, 198)), ("back-pressure valve, TE-141", P(at["y"] + 30, at["top"] + 150), (86, 214))):
        S.note(tip, q, txt, size=6.2, ha="left" if q[0] < 60 else "center")
    S.dim(P(tc[0], tc[1]), P(0, tc[1]), P(0, 262)[1], f"{tc[0]:.0f}", along="x", size=6); S.dim(P(0, -f - 20), P(at["y"], -f - 20), P(0, -f - 60)[1], f"{-at['y']:.0f}", along="x", size=6)
    S.dim(P(tc[0] + 130, -f), P(tc[0] + 130, tc[1]), P(tc[0] + 170, 0)[0], f"{tc[1] + f:.0f}", along="y", size=6); S.dim(P(at["y"] - 170, -f), P(at["y"] - 200, foot), P(at["y"] - 225, 0)[0], f"{foot + f:.0f} to the feet", along="y", size=5.6)
    S.dim(T(0, at["y"] - 160), T(at["x"], at["y"] - 160), T(0, at["y"] - 240)[0], f"{-at['x']:.0f}", along="y", size=6)
    S.dim(T(G.p_front(p), tc[0]), T(0, tc[0]), T(0, tc[0] + 180)[0], f"{-G.p_front(p):.0f}", along="y", size=6)
    S.notes((226, 284), ["Heights are above the crank's axis. Intake on the left, exhaust on the right, seen from the front.", "Both tanks stand on the test stand's frame, not on the engine.",
                         "The intake neck slides in an O-ring. The bellows takes up the exhaust's movement.", "Wrap the collector in 12 mm of ceramic fiber under steel sheet, but not its flange. Leave the bellows", "   bare, behind a guard.",
                         "Keep fuel, oil hoses, belt and wiring 100 mm from the hot parts, or behind a shield."], 6.0)
    return S


def circuit(p):
    r = _p(p)
    g, P = p["g"], r.points
    S = Sheet("TE-136", "Air and exhaust circuit", "See the parts' own sheets", "Air pipes clean, dry and free of oil", 0, "1", None)
    big = "#eef4ef"
    y = 236
    xs = [14, 52, 88, 124, 164, 206]
    tx = [f"shop air\n{p['cyl']['test_engine']['air_supply_bar']:.1f} bar abs", "shutoff valve,\ncloses without\npower", "filter 1 µm,\ndryer", f"heater 5 kW,\n{g['supply']['air_c']:.0f} °C", "air mass meter,\nCoriolis,\n0.2 %", "pressure\ncontrol valve"]
    ws = [30, 28, 28, 32, 34, 30]
    for x, t, w in zip(xs, tx, ws):
        box(S, x, y, w, 18, t, big)
    for (x, w), n in zip(zip(xs, ws), xs[1:] + [250]):
        line(S, [(x + w, y + 9), (n, y + 9)], AIR)
    box(S, 250, y - 4, 46, 26, f"intake tank, TE-138\n{G.litres(p)['intake']:.0f} L", big)
    box(S, 266, y + 34, 30, 11, f"relief valve\n{g['intake_tank']['relief_bar']:.1f} bar gauge", big, 5.6); line(S, [(281, y + 22), (281, y + 34)], AIR, lw=1.0)
    line(S, [(296, y + 9), (330, y + 9)], AIR); box(S, 330, y - 8, 66, 34, "one-cylinder engine", "#fafafa", 7)
    e = 176
    line(S, [(363, y - 8), (363, e + 22)], HOT); box(S, 338, e, 50, 22, "collector, TE-139:\nthree thermocouples", "#f8ece8")
    box(S, 284, e + 2, 32, 18, "bellows,\nbought", "#f8ece8"); line(S, [(338, e + 11), (316, e + 11)], HOT); line(S, [(284, e + 11), (262, e + 11)], HOT)
    box(S, 206, e - 4, 56, 30, f"exhaust tank, TE-140\n{G.litres(p)['exhaust']:.0f} L, water jacket", "#f8ece8")
    box(S, 146, e + 1, 38, 20, "back-pressure\nvalve, TE-141,\nopens without power", "#f3eeea", 5.8); line(S, [(206, e + 11), (184, e + 11)], COOL)
    box(S, 84, e + 1, 38, 20, "silencer, then duct\nto outside, fan in\nthe room running", "#f3eeea", 5.8); line(S, [(146, e + 11), (122, e + 11)], COOL)
    box(S, 214, e + 36, 40, 10, "burst disc DN 80, 3 bar", "#ffffff", 5.4); line(S, [(234, e + 26), (234, e + 36)], HOT, lw=1.0)
    line(S, [(196, e - 16), (220, e - 16), (220, e - 4)], WATER, f"{g['exhaust_tank']['water_l_min']:.0f} L/min, {g['exhaust_tank']['water_c']:.0f} °C", (180, e - 16)); line(S, [(248, e - 4), (248, e - 16), (276, e - 16)], WATER, f"to a {1.5 * max(b['cool']['heat'] for b in P) / 1e3:.0f} kW cooler", (292, e - 16))
    for x, yy, t in ((181, y + 24, "F1"), (257, y - 10, "P1"), (289, y - 10, "T1"), (313, y + 15, "P2"), (393, e + 11, "T2"), (348, e - 6, "P3"), (212, e + 32, "P4"), (198, e + 17, "O1"), (195, e + 5, "T3"), (264, e - 22, "T4")):
        tag(S, x, yy, t)
    hot = max(b["t_pipe"] for b in P) - 273
    rows = [("tag", "measures", "stops the engine")] + [("F1", "air mass", ""), ("P1, T1", "intake tank, pressure and temperature", "P1 over 2.5 bar abs, T1 over 80 °C"), ("P2", "intake pipe, fast sensor", ""), ("T2", f"exhaust gas, three thermocouples type N, up to {hot:,.0f} °C here", f"mean over {round(hot, -1) + 30:,.0f} °C, or any one lost"),
            ("P3", "exhaust pipe, fast sensor on a cooled adapter", ""), ("P4", "exhaust tank", "over 2.2 bar abs"), ("O1", "oxygen sensor", "leaner than 1.05 or no signal"), ("T3", "gas to the valve", "over 780 °C"), ("T4", "water out of the exhaust tank", "over 98 °C, or flow under 45 L/min")]
    table(S, (14, 142), (20, 84, 74), rows, 6.0, 4.8)
    rows = [("rpm", "P1, bar abs", "P4, bar abs", "valve, °", "T2, °C")] + [(f"{b['q']['rpm']:,.0f}", f"{b['p_tank'] / 1e5:.2f}", f"{b['q']['p_ex'] / 1e5:.2f}", f"{b['angle']:.0f}", f"{b['t_pipe'] - 273:,.0f}") for b in P]
    table(S, (212, 142), (24, 28, 28, 24, 24), rows, 6.0, 4.8)
    S.ax.text(212, 93, "Full load, calculated. Set the pressures by hand first, then by controller.\nThe valve's angles are a first guess.", fontsize=6, va="top")
    S.notes((14, 88), ["Before every start: valve wide open, air through the exhaust for 60 seconds, then spark, then fuel.",
                       "A stop cuts fuel first, spark 2 seconds later, opens the back-pressure valve and closes the shop air.",
                       "After any misfire that lasts over 10 cycles: stop, and blow the exhaust through for 60 seconds before the next start.",
                       "The burst disc and relief valve blow into a pipe to outside, never into the room. Carbon monoxide alarm in the room.",
                       "Hold P1 and P4, not the valves' angles: the engine model is written for steady pressure there.",
                       "Keep the exhaust tank's water at 75 °C or more, so that acid water does not form on its wall. Drain it daily."], 6.0)
    return S


def _local(p, solid, n):
    """A part on the head's face, moved so that the face is y = 0."""
    return solid.translate((0, -M.SIDES[n] * p["hd"]["head"]["half_width"], 0))


def adapter_sheet(p):
    _p(p)
    a, w, x = p["g"]["adapter"], G.adapter_way(p), p["vx"]["intake"]
    v = _local(p, G.adapter(p), "intake").val()
    S = Sheet("TE-137", "Intake adapter and its gasket", a["material"], "Machined faces as noted; bores blasted and flow-polished", 1.0, "1 + 1 gasket", v.Volume() * a["density"])
    W = p["hd"]["head"]["half_width"]
    A, B = (130, 154), (300, 154)
    S.section(v, A, (x, 0, 0), NX, NY, None)
    S.ax.text(A[0] - 40, A[1] + 10, "Section through one bore, from the front", ha="center", fontsize=7.5, weight="bold")
    S.view(v, B, NY, X, hidden=False, label="From the head", drop=5); S.view(v, (108, 46), Y, NX, hidden=False, label="From outside", drop=5)
    f = w["face"][1]
    Q = lambda y, z: (A[0] - (y - W), A[1] + z)
    S.dim(Q(W, a["flange"][1]), Q(W, a["flange"][2]), A[0] + 12, f"{a['flange'][2] - a['flange'][1]:.0f}", along="y"); S.dim(Q(W, a["flange"][1]), Q(W, f), A[0] + 24, f"{f - a['flange'][1]:.1f} ±0.1", along="y")
    S.dim(Q(W + a["flange"][3], a["flange"][1]), Q(W, a["flange"][1]), A[1] + 16, f"{a['flange'][3]:.0f}", along="x")
    S.dim(Q(w["bend"][0], w["bend"][1]), Q(W, f), A[1] + 122, f"{w['bend'][0] - W:.2f}", along="x"); S.dim(Q(w["end"][0], w["end"][1]), Q(W, f), A[1] + 132, f"{w['end'][0] - W:.2f}", along="x"); S.dim(Q(w["end"][0], w["end"][1]), Q(w["end"][0], f), Q(w["end"][0] + 24, 0)[0], f"{w['end'][1] - f:.2f}", along="y")
    S.note(Q(w["bend"][0] + 14, w["bend"][1] + 2), (A[0] - 86, A[1] + 34), f"two bores Ø{M.port_bore(p, 'intake'):.1f}, wall {a['wall']:.1f};\n{p['hd']['ports']['intake_deg']:.0f}° up at the head, then {a['turn_deg']:.0f}°", ha="center")
    S.dim((B[0] - 46, B[1] + 36), (B[0] + 46, B[1] + 36), B[1] + 16, "92 ±0.1"); S.dim((B[0] - 56, B[1] + 50), (B[0] + 56, B[1] + 50), B[1] + 124, "112"); S.dim((B[0] - x, B[1] + f), (B[0] + x, B[1] + f), B[1] + 114, f"{2 * x:.0f} ±0.1")
    S.dim((B[0] + 46, B[1] + 36), (B[0] + 46, B[1] + 65), B[0] + 70, "29 ±0.1", along="y"); S.note((B[0] + 48, B[1] + 68), (B[0] + 66, B[1] + 96), "4 x Ø8.6")
    D = M.port_bore(p, "intake") + 2 * a["wall"]
    S.note((B[0] - 2, B[1] + 40), (B[0] - 78, B[1] + 30), "room for the injector,\n1.5 all round", ha="center")
    rows = [("neck, oval, for the tank's O-ring", ""), ("size", f"{2 * x + D:.1f} x {D:.1f} h9, ends round"), ("length", f"{a['neck']:.0f} from the end, Ra 0.8"), ("end's edges", "R1 outside, R1 inside, polished")]
    table(S, (232, 142), (54, 78), rows, 6.0, 4.8)
    S.notes((232, 116), ["Face to the head flat within 0.05, Ra 1.6. Bore edges may not stand inside the head's ports.", "4 screws M8 x 25, class 8.8, washers under low heads: 20 Nm, dry.",
                         f"Gasket: {a['gasket']:.1f} spring steel coated with FKM rubber, one bead 0.25 high round each port;", "   outline of the flange, port holes Ø33.5. New at every fitting.", "Fast pressure sensor M5x0.5 on the rear tube; Ø3 to the bore.",
                         f"The injector may reach {p['g']['injector']['top'][0]:.0f} from its tip, Ø{p['g']['injector']['body'][1]:.1f} up to {p['g']['injector']['body'][0]:.0f}, then", f"   Ø{p['g']['injector']['top'][1]:.0f}. Check the one you buy. Pressure test: 6 bar, water."], 5.8)
    return S


def tank_sheet(p):
    _p(p)
    t, a = p["g"]["intake_tank"], p["g"]["adapter"]
    y, z = G.tank_center(p)
    v = G.intake_tank(p).translate((0, -y, -z)).val()
    w = G.adapter_way(p)
    S = Sheet("TE-138", "Intake tank", t["material"], "Welds ground smooth inside; clean and dry", 0.25, "1", v.Volume() * t["density"])
    s, A, B = 0.25, (64, 222), (330, 222)
    S.section(v, A, (0, 0, 0), NY, X, "Section along the axis, inlet at the right", drop=19); S.view(v, B, NX, NY, hidden=False, label="From the front", drop=8)
    s2, C_ = 1.0, (300, 118)
    tip = (w["end"][0] - y, w["end"][1] - z)
    x0, L = t["from_x"], t["length"]
    R = t["outside"] / 2
    S.dim((A[0] + s * x0, A[1] - s * R), (A[0] + s * (x0 + L), A[1] - s * R), A[1] - 48, f"{L:.0f}"); S.dim((A[0] + s * x0, A[1] + s * R), (A[0], A[1] + s * R), A[1] + 44, f"{-x0:.0f}")
    S.dim((A[0] + s * x0, A[1] - s * R), (A[0] + s * x0, A[1] + s * R), A[0] - 40, f"Ø{t['outside']:.0f} x {t['wall']:.0f}", along="y")
    for (xx, ang, d), n in zip(G.tank_ports(p), ("G1, relief valve", "G1/4, pressure", "G1/2, temperature", "G1/4, drain")):
        u = 1 if ang > 0 else -1
        S.note((A[0] + s * xx, A[1] + u * s * (R + 14)), (A[0] + s * xx + (0 if u > 0 else 20), A[1] + u * (s * R + (14 if u > 0 else 8) + (8 if "temp" in n else 0))), f"{n}, x {xx:.0f}", size=6, ha="center")
    S.note((A[0] + s * (x0 + L), A[1] + 4), (A[0] + s * (x0 + L) + 14, A[1] + 22), "G1 1/2,\nair in", ha="left")
    # neck socket, 1:1, cut square to x
    vv = v.rotate(VEC(0, 0, 0), VEC(1, 0, 0), 0)
    small = cq.Workplane(obj=vv).intersect(G.box(-70, 70, tip[0] - 45, tip[0] + 22, tip[1] - 48, tip[1] + 34)).val()
    c = (92, 108)
    S.section(small.translate(VEC(0, -tip[0], -tip[1])), c, (0, 0, 0), NX, NY, None, scale=1.0)
    S.ax.text(c[0] + 6, c[1] - 52, "Socket for the adapter's neck, 1:1", ha="center", va="top", fontsize=7.5, weight="bold")
    D = M.port_bore(p, "intake") + 2 * a["wall"]
    wd = 2 * p["vx"]["intake"] + D
    S.note((c[0] + 7, c[1] - 24), (c[0] + 44, c[1] - 34), f"groove {t['groove'][0]:.1f} x {t['groove'][1]:.1f} deep,\nO-ring cord {t['cord']:.2f}, FKM 75,\nvulcanized to length", ha="left")
    rows = [("socket", ""), ("opening", f"{wd + 2 * t['fit']:.1f} x {D + 2 * t['fit']:.1f} H10, ends round"), ("depth", f"{t['socket_length']:.0f}, square to the neck's 30° axis"), ("where", f"{-x0:.0f} from the front end; points at the tank's axis, 30° under level"), ("inner edge", "R3, polished: the air turns in here"), ("lead-in", "2 x 15°, no sharp edge")]
    table(S, (214, 158), (34, 96), rows, 6.0, 4.8)
    S.notes((214, 124), [f"Design pressure {t['design_bar']:.0f} bar gauge, 80 °C. Built, tested at {1.5 * t['design_bar']:.0f} bar with water and stamped by a", "   shop certified for pressure vessels, to the rules where it will run.", f"Ends {t['end']:.0f} thick, welded through. 100 % of the seams examined.",
                         f"Relief valve: opens at {t['relief_bar']:.1f} bar gauge, passes 150 g/s. It protects the engine too.", "Two saddles under the tank, on the stand, slotted ±5 to line up the neck.", "   The neck must slide by hand with the O-ring greased."], 5.8)
    return S


def collector_sheet(p):
    _p(p)
    c, w = p["g"]["collector"], G.way(p, "exhaust")
    v = _local(p, G.collector(p), "exhaust").val()
    S = Sheet("TE-139", "Exhaust collector and its gasket", c["material"], "Joint faces machined; bores blasted", 0.75, "1 + 1 gasket", v.Volume() * c["density"])
    s, A, B = 0.75, (44, 168), (332, 168)
    S.section(v, A, (0, 0, 0), NX, NY, "Section between the ports, from the front", drop=6)
    S.view(v, B, Y, NX, hidden=False, label="From the head", drop=5)
    W = p["hd"]["head"]["half_width"]
    tilt = math.degrees(math.atan2(w["d"][1], -w["d"][0]))
    f, L = w["face"][1], c["merge"] + c["straight"]
    flat = v.translate(VEC(0, 0, -f)).rotate(VEC(0, 0, 0), VEC(1, 0, 0), tilt)
    D_ = (44, 92)
    S.view(flat, D_, Z, NY, hidden=True, label="Along the pipe, from above", drop=13)
    Q = lambda y, z: (A[0] - s * y, A[1] + s * z)
    e = G.go((0, f), w["d"], L)
    S.dim(Q(0, f), Q(*e), A[1] + 112, f"{-e[0]:.1f}", along="x"); S.dim(Q(e[0] - 2, f), Q(*e), Q(e[0] - 30, 0)[0], f"{e[1] - f:.1f}", along="y"); S.note(Q(*G.go((0, f), w["d"], 40)), (A[0] + 34, A[1] + 92), f"{p['hd']['ports']['exhaust_deg']:.0f}° up")
    S.dim((D_[0], D_[1] + s * 34), (D_[0] + s * c["merge"], D_[1] + s * 34), D_[1] + 42, f"{c['merge']:.0f}"); S.dim((D_[0], D_[1] - s * 34), (D_[0] + s * L, D_[1] - s * 34), D_[1] - 44, f"{L:.0f}")
    for q in c["sensors"]:
        S.dim((D_[0], D_[1] + s * 40), (D_[0] + s * q, D_[1] + s * 40), D_[1] + (52 if q < 130 else 61), f"{q:.0f}")
    S.note((D_[0] + s * (L - 2), D_[1] - s * 28), (D_[0] + s * L + 16, D_[1] - 40), f"Ø{c['vband'][0]:.0f} x {c['vband'][1]:.0f}, V-band flange 20°,\nbore Ø{c['bore']:.0f}", ha="left"); S.note((D_[0] + s * 8, D_[1] + s * 16), (D_[0] + 34, D_[1] + 30), f"2 x Ø{M.port_bore(p, 'exhaust'):.1f}", ha="left")
    P = lambda x, z: (B[0] - s * x, B[1] + s * z)
    S.dim(P(42, 32), P(-42, 32), B[1] + s * 21 - 14, "84 ±0.1", along="x"); S.dim(P(-42, 32), P(-42, 65), P(-66, 0)[0], "33 ±0.1", along="y"); S.dim(P(42, 32), P(42, f), P(64, 0)[0], f"{f - 32:.1f}", along="y"); S.note(P(40, 67), (B[0] - 66, B[1] + 76), "4 x Ø9.0", ha="center")
    S.dim(P(16.5, f), P(-16.5, f), B[1] + 100, "33 ±0.1", along="x"); S.note(P(-26, 70.5), (B[0] + 48, B[1] + 92), "notch 62 wide, down to 70.5\nabove the head's joint face", ha="center")
    rows = [("holes for sensors", "at", "thread"), ("3 thermocouples type N, Ø1.5, tip in the middle", "118: top, 120° each way", "M10x1, Ø4 through"), ("fast pressure sensor, cooled adapter", "150: top", "M10x1, Ø4 through"), ("spare; plug it", "150: side", "M10x1, Ø6 through")]
    table(S, (228, 138), (66, 46, 42), rows, 5.8, 4.8)
    S.notes((228, 112), [f"Walls {c['wall']:.0f} ±0.3. Inside free of loose powder: endoscope, then X-ray or CT.", "Print, relieve stress, hot press, then machine. Leak test at 6 bar.", "Face to the head flat within 0.05. Do not wrap the first 15 at the flange.",
                         f"Gasket {1.5:.1f}: mica between steel sheets, 1,000 °C, port holes Ø28.", "Screws M8 x 45, nickel alloy N07080, with 20 long spacer sleeves and", "   nickel paste: 9 Nm, again after the first hot run. They go into aluminum:", "   never with a power tool.",
                         "Runs near 1,050 °C under its wrap: it glows. Guard it."], 5.8)
    return S


def exhaust_tank_sheet(p):
    _p(p)
    t, c = p["g"]["exhaust_tank"], p["g"]["collector"]
    v = G.exhaust_tank(p).val()
    at = G.exhaust_tank_at(p)
    S = Sheet("TE-140", "Exhaust tank", t["material"], "Pickled and passivated", 0.2, "1", v.Volume() * t["density"])
    s, A, B, C_ = 0.2, (66, 232), (182, 232), (318, 236)
    S.section(v, A, (0, 0, 0), X, Y, "Section through the middle", drop=18); S.view(v, B, Y, NX, hidden=False, label="From the engine", drop=18); S.view(v, C_, Z, NX, hidden=False, label="From above", drop=6)
    H_ = t["straight"]
    P = lambda y, z: (A[0] + s * y, A[1] + s * z)
    jo = t["jacket_outside"] / 2
    ent = at["enter"][1] - at["top"]
    S.dim(P(-jo - 44, 0), P(-jo - 44, -H_), A[0] - 52, f"{H_:.0f} straight", along="y"); S.dim(P(0, 0), P(0, jo / 2 + 60), P(-jo - 60, 0)[0], f"{jo / 2 + 60:.1f}", along="y")
    S.dim(P(-jo, -H_ - 40), P(jo, -H_ - 40), P(0, -H_ - 160)[1], f"Ø{t['jacket_outside']:.0f} x {t['jacket_wall']:.0f}; inside Ø{t['outside']:.0f} x {t['wall']:.0f}", along="x")
    ends = G.go((G.exhaust_way(p)["bellows"][0] - at["y"], G.exhaust_way(p)["bellows"][1] - at["top"]), (0, 0), 0)
    S.dim(P(jo + 10, -H_), P(ends[0], ends[1]), P(jo + 80, 0)[0], f"{ends[1] + H_:.1f}", along="y")
    S.note(P(0, jo / 2 + 58), (A[0] + 26, A[1] + 42), "outlet: flange Ø96 x 14,\nbore Ø50, 4 x M8 on Ø74", ha="left")
    F = lambda x, z: (B[0] - s * x, B[1] + s * z)
    S.note(F(-at["x"], ends[1]), (B[0] - 56, B[1] - 64), "inlet, 17° up into\nthe tank, V-band Ø64", ha="center"); S.note(F(60 + G.BURST, 40 + G.BURST), (B[0] - 34, B[1] + 48), "burst disc, DN 80,\nneck at 45°", ha="center")
    T = lambda x, y: (C_[0] - s * x, C_[1] - s * y)
    S.dim(T(-at["x"], 0), T(0, 0), C_[1] + 44, f"{-at['x']:.0f}", along="x"); S.note(T(0, -jo - 14), (C_[0] + 46, C_[1] + 44), "water: G1, in low, out high", ha="center"); S.note(T(-75, 0), (C_[0] + 62, C_[1] - 14), "oxygen sensor,\nM18x1.5", ha="center")
    # the inlet's sleeve, larger
    rows = [("nozzle", "how"), ("inlet and outlet sleeves", "1.4845, 2.5 thick, welded only at the outer end;"), ("", "3 to 4 of air between sleeve and nozzle"), ("inlet's height, feet to its middle", f"{ends[1] + H_:.0f}, {ends[0]:.0f} from the axis"), ("feet", f"3: toward the engine, and 120° each way; Ø13.5 on R{jo + 27:.0f}"), ("drain", "G1/4 at the bottom, with a valve")]
    table(S, (236, 170), (52, 84), rows, 5.8, 4.8)
    S.notes((236, 134), ["Pressure vessel: 3 bar gauge at 120 °C, water side 3 bar. Made, examined and tested", "   by a certified shop. Inside tested at 25 bar with water: it must hold an explosion", "   of unburned mixture, 14 bar gauge, even with the burst disc shut.",
                         f"Burst disc {t['burst_disc']}; pipe it to outside, short and straight.", "All of the inside wall has water behind it. Fill and bleed before the first start:", "   no water, no fire. A flow switch stops the engine.",
                         "The gas enters off center and runs round the wall. Nothing may stand in its way.", "Bellows: DN 50, alloy 625, two plies, inner sleeve, 110 long, ±12 along, ±5 sideways,", "   burst over 40 bar, V-bands. Fit it pulled out by 3. Not on the engine's screws:", "   hang collector and bellows free before you tighten."], 5.8)
    return S


def valve_sheet(p):
    _p(p)
    v = p["g"]["valve"]
    b, d, q = G.valve_body(p).val(), G.valve_disc(p).val(), G.valve_shaft(p).val()
    S = Sheet("TE-141", "Back-pressure valve", f"Body, disc: {v['material']}", "Bore and shaft ground", 1.0, "1", b.Volume() * v["density"])
    A, B, C_, E = (92, 226), (260, 226), (92, 128), (92, 92)
    D, L = v["body"]
    S.section(b, A, (0, 0, 0), NY, X, "Body, section through the shaft", drop=8); S.view(b, B, Z, X, hidden=False, label="Body, from above", drop=18)
    S.view(q, C_, Z, X, hidden=True); S.view(q, E, NY, X, hidden=False)
    S.ax.text(C_[0] + 14, C_[1] + 11, "Shaft", fontsize=7.5, weight="bold", ha="center")
    S.dim((A[0] - v["bore"] / 2, A[1] - L / 2), (A[0] + v["bore"] / 2, A[1] - L / 2), A[1] + 0, f"Ø{v['bore']:.0f} H7"); S.dim((A[0] - D / 2, A[1] - L / 2), (A[0] - D / 2, A[1] + L / 2), A[0] - 68, f"{L:.0f}", along="y"); S.dim((A[0] - D / 2 - 14, A[1] + 14), (A[0] + D / 2 + 26, A[1] + 14), A[1] + 38, f"{D + 40:.0f}")
    i, o, n = v["bushing"]
    S.note((A[0] + D / 2 + 14, A[1] + o / 2), (A[0] + 66, A[1] + 32), f"3 bushings, 2 here and 1 at the blind end,\nseats Ø{o:.0f} H7: {i:.2f} x {o:.0f} x {n:.0f}, {v['bushing_material']}", ha="center"); S.note((A[0] - D / 2 - 11, A[1] - 6), (A[0] - 54, A[1] - 34), "blind end: weld a cap on\nafter the bushings are in", ha="center")
    S.dim((B[0] - 26.2, B[1] - 26.2), (B[0] + 26.2, B[1] - 26.2), B[1] - 58, f"4 x Ø9 on Ø{v['bolt_circle']:.0f}", along="x"); S.note((B[0] + 33, B[1] + 33), (B[0] + 56, B[1] + 44), f"Ø{D:.0f}")
    S.note((B[0] + D / 2 + 26, B[1] + 10), (B[0] + 96, B[1] + 24), "2 x M5 x 10,\nactuator's bracket", ha="left")
    e0, e1 = -D / 2 - 4, D / 2 + 34
    S.dim((C_[0] + e0, C_[1] - 5), (C_[0] + e1, C_[1] - 5), C_[1] - 14, f"{e1 - e0:.0f}"); dd = v["disc"]
    S.dim((E[0] - dd[0] / 2 - 0.3, E[1] - 5), (E[0] + dd[0] / 2 + 0.3, E[1] - 5), E[1] - 12, f"{dd[0] + 0.6:.1f}"); S.note((E[0] + 40, E[1] + 5), (E[0] + 54, E[1] + 13), f"Ø{v['shaft']:.0f} f7, Ra 0.2"); S.note((E[0] - 4, E[1] - 2), (E[0] - 34, E[1] - 16), f"flat, {v['shaft'] / 2 - dd[1] / 2:.0f} thick\nis left", ha="right")
    S.view(d, (40, 48), Z, X, hidden=False); S.ax.text(40, 26, "Disc", fontsize=7.5, weight="bold", ha="center"); S.note((40 + 12, 48 + 12), (66, 66), f"Ø{dd[0]:.1f} ±0.02 x {dd[1]:.0f}"); S.note((49, 48), (66, 50), "2 x Ø4.3 for M4 screws, N07080,\nheads tack-welded", ha="left")
    r = p["gas_run"]
    rows = [("in use", ""), ("angle, from closed", f"{min(x['angle'] for x in r.points):.0f}° to {max(x['angle'] for x in r.points):.0f}° at full load"), ("gas", f"up to {max(x['cool']['out'] for x in r.points) - 273:.0f} °C"), ("wide open", f"tank at {max(x['open'] / x['q']['p_ex'] for x in r.points) * 100:.0f} % of its set pressure or less"),
            ("stem to the actuator", f"steel tube Ø{v['stem'][0]:.0f} x {v['stem'][1]:.0f}, {v['stem'][2]:.0f} long, ceramic coupling"), ("actuator", "electric, 4 Nm, 90° in 0.15 s, 0.1° steps"), ("spring", f"{v['spring_nm']:.1f} Nm, on the shaft's cool end: opens the valve in 0.3 s")]
    table(S, (226, 150), (40, 96), rows, 5.8, 4.8)
    S.notes((226, 112), [f"Shaft: {v['shaft_material']}. Disc free all round by 0.25 cold: it must never touch or seal.", "It leaks a little when closed. That is intended.", "Turns freely by hand at room temperature and at 700 °C in a furnace, before use.", "Loss of power, or a stop: the spring opens it. Test this before every run.",
                         "Bolts M8, N07080, spiral-wound gaskets with graphite-free filler, both sides.", "Stem and actuator stay outside the wrap, in moving air."], 5.8)
    return S


SHEETS = (arrangement, circuit, adapter_sheet, tank_sheet, collector_sheet, exhaust_tank_sheet, valve_sheet)
