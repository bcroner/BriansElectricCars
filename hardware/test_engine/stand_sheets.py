# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drawing sheets TE-142 to TE-150: stand, flywheel enclosure, belt guard, sensors."""
from __future__ import annotations

import math

import head as M
import stand as T
from fluids_sheets import box, line
from housing_sheets import comp, table
from sheet import Sheet

X, Y, Z, NY, NX, NZ = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0), (-1, 0, 0), (0, 0, -1)
STEEL = 7.85e-6


def _p(p):
    """Stand data and its results, once."""
    if "s" not in p:
        q = T.load()
        p["s"], p["fly_x"] = q["s"], q["fly_x"]
        p.setdefault("g", q["g"])
    if "stand" not in p:
        p["stand"] = dict(placed=T.placed(p), others=T.others(p), burst=T.burst(p))
    return p["stand"]


def kg(v, d=STEEL):
    return sum(x.Volume() for x in v.solids().vals()) * d


def arrangement(p):
    q, s = _p(p), 0.075
    S = Sheet("TE-142", "Test stand, arrangement", "", "", s, "1", None)
    P, O, b, w = q["placed"], q["others"], p["s"]["bed"], p["s"]["shaft"]
    a, c, d = (82, 192), (258, 240), (258, 131)
    skip = ("tensioner", "crank pulley", "tensioner bracket", "belt")
    every = [v for k, v in O.items() if k not in skip] + list(P.values()) + [T.bed(p)]
    S.view(comp(every), a, NX, NY, hidden=False); S.view(comp([v for k, v in every_named(P, O, skip) if "exhaust" not in k or "cam" in k] + [T.bed(p)]), c, NY, X, hidden=False); S.view(comp(every), d, Z, X, hidden=False)
    for at, t, dy in ((a, "From the front", -59), (c, "From the exhaust side, without exhaust and its tank", -52)):
        S.ax.text(at[0] + (0 if at is a else 50), at[1] + dy, t, ha="center", fontsize=7.5, weight="bold")
    S.ax.text(206, 131, "From above", ha="center", fontsize=7.5, weight="bold")
    F, G_ = lambda y, z: (a[0] - s * y, a[1] + s * z), lambda x, z: (c[0] + s * x, c[1] + s * z)
    H_ = lambda x, y: (d[0] + s * x, d[1] + s * y)
    B, e = b["top"], T.exhaust_at(p)
    ty, tz = T.tank_axis(p)
    S.dim(F(-640, 0), F(-640, B), F(-790, 0)[0], f"{-B:.0f}", along="y", size=6); S.dim(F(0, B), F(e["y"], B), F(0, B - 300)[1], f"{-e['y']:.0f}", along="x", size=6); S.dim(F(ty, B), F(0, B), F(0, B - 300)[1], f"{ty:.0f}", along="x", size=6)
    S.dim(G_(0, -380), G_(w["dyno"][0][0], -380), G_(0, -500)[1], f"{w['dyno'][0][0]:.0f} to the dynamometer", along="x", size=6)
    S.dim(H_(b["x0"], -875), H_(b["x0"] + b["size"][0], -875), 60.5, f"{b['size'][0]:,.0f}", along="x", size=6)
    for t, tip, at, ha in (("exhaust tank\non its stand, TE-148", F(e["y"] - 100, 500), (18, 280), "left"), ("belt guard, TE-146", F(-20, 440), (76, 254), "center"), ("enclosure, TE-143", F(-250, -120), (142, 206), "left"), ("engine brackets, TE-145", F(-330, -350), (142, 176), "left")):
        S.note(tip, at, t, size=6.2, ha=ha)
    for t, tip, at in (("intake tank on two saddles, TE-148", G_(560, 440), (300, 286)), ("dynamometer, bought:\nspace kept for it", G_(1100, 200), (372, 276)), ("shaft guard, TE-147", G_(500, 130), (332, 270)), ("encoder, TE-149", G_(-180, 0), (206, 256)), ("bed: cast iron,\nT-slots, on air\nsprings", G_(-420, B - 200), (200, 212))):
        S.note(tip, at, t, size=6.2, ha="center")
    r = p["s"]["ring"]
    S.notes((14, 128), ["Order: bed level, exhaust tank and saddles off. Front plate of the enclosure onto the bed, loose.",
                        "Engine without flywheel, on its brackets, from the front into the plate. Bolt it down.", "Ring onto its lower spacers, then the flywheel, then rear plate and tie rods.",
                        "Shaft and guard, then the dynamometer. Line it up within 0.1 and 0.02° to the crank, engine at 80 °C.", "Tanks, exhaust, belt, belt guard, encoder.", f"Slots along the crank every {b['slot_pitch']:.0f}, one under it. M16 8.8 T-bolts, {b['bolt_kn']:.0f} kN each.",
                        f"Bed about {b['mass_kg']:,.0f} kg, on air springs at {b['air_spring_hz']:.1f} Hz. All pipes to the room are hoses.", "Lift the engine by the crankcase brackets and the head's front and rear, never by the tanks.",
                        "NOBODY in the cell while the engine turns. Door switch stops it. Walls and window rated", "   by the test house. Fire system, gas alarm for CO and fuel, fan on before fuel.", "Not approved for use. The test house has to accept this layout and the enclosure."], 6.0)
    return S


def every_named(P, O, skip):
    return [(k, v) for k, v in list(O.items()) + list(P.items()) if k not in skip and k not in ("collector", "back-pressure valve", "valve", "bellows")]


def enclosure(p):
    q, r, a_ = _p(p), p["s"]["ring"], p["s"]["plates"]
    v, B, P = T.ring(p), q["burst"], q["placed"]
    S = Sheet("TE-143", "Flywheel enclosure: ring and assembly", r["material"], "Machined all over, oiled", 0.2, "1", kg(v))
    s, a, b = 0.2, (72, 208), (212, 208)
    parts = [P[k] for k in ("containment ring", "enclosure front plate", "enclosure rear plate", "tie rods")] + [q["others"]["flywheel"]]
    for x in parts:
        for y in x.solids().vals():
            S.section(y, (a[0] - s * 120, a[1]), (0, 0, 0), NY, X, behind=False)
    S.view(comp([P["containment ring"], P["tie rods"], q["others"]["flywheel"], P["enclosure front plate"]]), b, X, Y, hidden=False, label="From the dynamometer, rear plate off", drop=4)
    S.ax.text(a[0], a[1] - 84, "Section along the crank", ha="center", fontsize=7.5, weight="bold")
    W, ri, t = lambda x, z: (a[0] + s * (x - 120), a[1] + s * z), r["inside"] / 2, r["wall"]
    S.dim(W(r["x"][0], ri), W(r["x"][1], ri), W(0, 372)[1], f"{r['x'][1] - r['x'][0]:.0f} -0.1/-0.2", along="x"); S.dim(W(174, -ri), W(174, ri), W(300, 0)[0], f"Ø{r['inside']:.0f}", along="y"); S.dim(W(74, -ri - t), W(74, ri + t), W(-30, 0)[0], f"Ø{r['inside'] + 2 * t:.0f}", along="y")
    S.note(W(120, ri + 20), (a[0] + 34, a[1] + 72), "ring: one piece,\nno weld, no hole", ha="left")
    Q = lambda y, z: (b[0] + s * y, b[1] + s * z)
    c = a_["rod_circle"]
    i = T.rods(p)
    S.note(Q(*i[0]), (b[0] + 76, b[1] + 32), f"{len(i)} tie rods M{a_['rod']:.0f}, 8.8, on R{c:.1f},\nin spacer tubes Ø{a_['spacer']:.0f} x {a_['rear'][0] - a_['front'][1]:.1f}", ha="left")
    S.note(Q(100, -170), (b[0] + 84, b[1] - 40), "flywheel, TE-108", ha="left")
    S.note(Q(*i[6]), (b[0] + 84, b[1] - 60), "ring lies on the lower\nspacers, loose", ha="left")
    rows = [("tie rod, angle from +y toward up", "y", "z")] + [(f"{g:.0f}°", f"{y:.1f}", f"{z:.1f}") for g, (y, z) in zip(a_["rod_deg"], i)]
    table(S, (330, 284), (34, 22, 22), rows, 5.6, 4.2)
    rows = [("sized for", "")] + [("burst speed", f"{B['rpm']:,.0f} rpm, 3 equal pieces"), ("energy", f"{B['total'] / 1e3:.0f} kJ in all"), ("each piece", f"{B['piece']:.1f} kg at {B['speed']:.0f} m/s")]
    table(S, (330, 234), (28, 50), rows, 5.6, 4.2)
    S.notes((14, 112), ["The ring catches a burst by stretching. So it must stay free to slide, stretch and turn: nothing may be welded,", "   bolted or drilled into it, and the rods stand outside. 0.4 clear in all between the plates.",
                        "Forged and rolled without a seam, normalized: tensile 490 to 630 MPa, yield at least 315, elongation at least 21 %,", "   impact energy at least 40 J at -20 °C, taken round the ring. Certificate EN 10204 3.1. Do NOT use a harder or stronger", "   steel: it would crack instead of stretch.",
                        "Ultrasonic test all of it, magnetic particle test the finished surface. No cracks, no weld repair.", "After any burst or rub: scrap the ring, plates and rods.",
                        "NOT PROVEN. Sized by hand formulas and by NASA's burst tests on steel rings. Before the first run above 3,000 rpm:", "   a burst test in a spin pit with this flywheel and ring, or an impact simulation checked by a specialist.",
                        "It guards against the flywheel only. A broken rod or crankcase is the cell's job."], 6.0)
    return S


def plates(p):
    _p(p)
    q, b = p["s"]["plates"], p["s"]["bed"]
    f, r = T.front_plate(p), T.rear_plate(p)
    S = Sheet("TE-144", "Flywheel enclosure: front and rear plate", q["material"], "Blast, prime and paint; faces to the ring bare", 0.2, "1 + 1", kg(f) + kg(r))
    s, A, B_, C_ = 0.2, (84, 208), (246, 208), (372, 208)
    S.view(f, A, X, Y, hidden=False, label="Front plate, from the dynamometer", drop=12); S.view(r, B_, X, Y, hidden=False, label="Rear plate, from the dynamometer", drop=12); S.view(r, (C_[0] - s * 200, C_[1]), NY, X, hidden=False, label="Rear plate, side", drop=12)
    P, Q = lambda y, z: (A[0] + s * y, A[1] + s * z), lambda y, z: (B_[0] + s * y, B_[1] + s * z)
    m, c = p["s"]["mount"], p["h"]["case"]
    W = c["half_width"] + 3
    S.dim(P(-W, -173), P(W, -173), P(0, -210)[1], f"{2 * W:.0f}", along="x"); S.dim(P(-W - 23, 60), P(W + 23, 60), P(0, 135)[1] + 0, f"{2 * (c['half_width'] + m['plate'] + 6):.0f}", along="x")
    S.dim(P(-106, 290), P(106, 290), P(0, 335)[1], "212", along="x"); S.dim(P(-81, 180), P(81, 180), P(0, 200)[1], f"{p['h']['block']['size'][1] + 6:.0f}", along="x")
    S.dim(P(0, 0), P(0, b["top"]), P(-346, 0)[0], f"{-b['top']:.0f}", along="y")
    for z in (-173, m["upper_from"] - 3, c["top"] + 3, p["fire"] - 2):
        S.dim(P(0, 0), P(200, z), P({-173: 352, m["upper_from"] - 3: 376}.get(z, 352 if z < 150 else 376), 0)[0], f"{abs(z):.0f}", along="y", size=6)
    S.note(P(-q["radius"] * 0.77, q["radius"] * 0.64), (A[0] - 60, A[1] + 74), f"R{q['radius']:.0f}, {q['front'][1] - q['front'][0]:.0f} thick", ha="center"); S.note(Q(-q["radius"] * 0.77, q["radius"] * 0.64), (B_[0] - 50, B_[1] + 76), f"R{q['radius']:.0f}, {q['rear'][1] - q['rear'][0]:.0f} thick", ha="center")
    y, z = T.tank_axis(p)
    rt = p["g"]["intake_tank"]["outside"] / 2 + q["tank_gap"]
    S.note(Q(y - rt * math.cos(math.radians(50)) , z - rt * math.sin(math.radians(50))), (B_[0] + 46, B_[1] + 75), f"R{rt:.1f} round the intake tank\nat y {y:.1f}, z {z:.1f}; both", ha="center")
    S.dim(Q(-q["hole"] / 2, 0), Q(q["hole"] / 2, 0), Q(0, -20)[1], f"Ø{q['hole']:.0f}", along="x"); S.note(Q(150 * math.cos(math.radians(-67.5)), 150 * math.sin(math.radians(-67.5))), (B_[0] + 14, B_[1] - 46), "8 x Ø8.5 on Ø300, shaft guard", ha="center")
    S.dim(Q(-q["leg_half_width"], b["top"]), Q(q["leg_half_width"], b["top"]), Q(0, b["top"] - 40)[1] + 3, f"{2 * q['leg_half_width']:.0f}", along="x")
    S.notes((14, 112), [f"Tie rod holes: {len(q['rod_deg'])} x Ø{q['rod'] + 1:.0f} on R{q['rod_circle']}, angles on TE-143, position 0.5, both plates drilled together.", f"Foot: {q['foot'][0] - 1:.0f} x {q['foot'][1]:.0f} plate, three ribs 10 thick, 48 high; weld all round, throat 6. Then machine the foot's underside",
                        "   and the face to the ring: flat 0.2, square 0.2.", "Foot bolts: 4 x Ø17.5 at y ±125 and ±250, M16 8.8.", "The front plate goes round crankcase, brackets, block and head with 3 clear. Close what is left, and the gap over the head,",
                        "   with 3 mm sheet angles screwed to this plate: no opening over 6 in the end.", "The rear plate's hole is smaller than the flywheel. If the crank breaks, the wheel can't leave rearward.", "Plates hold the ring from the sides. They don't stop the pieces: the ring does."], 6.0)
    return S


def mounts(p):
    _p(p)
    m, b = p["s"]["mount"], p["s"]["bed"]
    v = T.mount(p)
    S = Sheet("TE-145", "Engine bracket", m["material"], "Blast, prime and paint; faces bare", 1 / 3, "1 + 1 mirrored", kg(v))
    s, A, B, C_ = 1 / 3, (78, 232), (150, 232), (340, 232)
    y0 = p["h"]["case"]["half_width"]
    S.view(v, A, Y, NX, hidden=False, label="From outside", drop=16); S.section(v.val(), (B[0] - s * y0, B[1]), (-m["rib_x"], 0, 0), NX if False else X, Y, "Section through a rib", drop=16); S.view(v, (C_[0], C_[1] - s * 300), Z, X, hidden=False, label="From above", drop=8)
    P = lambda x, z: (A[0] - s * x, A[1] + s * z)
    Q = lambda y, z: (B[0] + s * (y - y0), B[1] + s * z)
    U = lambda x, y: (C_[0] + s * x, C_[1] + s * (y - 300))
    S.dim(P(m["upper_half_x"], 100), P(-m["upper_half_x"], 100), P(0, 125)[1], f"{2 * m['upper_half_x']:.0f}", along="x"); S.dim(P(m["half_x"], b["top"]), P(-m["half_x"], b["top"]), P(0, b["top"] - 22)[1], f"{2 * m['half_x']:.0f}", along="x"); S.dim(P(56, 80), P(-56, 80), P(0, 48)[1], "112 ±0.2", along="x")
    for z, o in ((80, 92), (5, 108), (-95, 124), (100, 140)):
        S.dim(P(-64, b["top"]), P(-56, z), P(-o, 0)[0], f"{z - b['top']:.0f}", along="y", size=6)
    S.note(P(0, sum(m["window"]) / 2), (A[0] - 44, A[1] - 74), f"window {2 * m['rib_x'] - m['rib']:.0f} x {m['window'][1] - m['window'][0]:.0f},\n{m['window'][0] - b['top']:.0f} above the bed", ha="center")
    S.dim(Q(y0, b["top"]), Q(m["base"][1], b["top"]), Q(0, b["top"] - 22)[1], f"{m['base'][1] - y0:.0f}", along="x"); S.dim(Q(y0, 100), Q(y0 + m["plate"], 100), Q(0, 125)[1], f"{m['plate']:.0f}", along="x"); S.dim(Q(m["base"][1], b["top"]), Q(m["base"][1], b["top"] + m["base"][0]), Q(m["base"][1] + 26, 0)[0], f"{m['base'][0]:.0f}", along="y")
    S.dim(Q(m["rib_top"][1], m["rib_top"][0]), Q(m["base"][1], b["top"]), Q(m["base"][1] + 60, 0)[0], f"{m['rib_top'][0] - b['top']:.0f}", along="y"); S.note(Q(y0 + 1, -200), (B[0] + 40, B[1] + 8), f"{m['relief']:.0f} deep relief below\nthe crankcase: the sump\ncarries no load", ha="left")
    S.note(U(-m["rib_x"], 330), (C_[0] - 46, C_[1] + 44), f"2 ribs, {m['rib']:.0f} thick,\n{2 * m['rib_x']:.0f} apart", ha="center"); S.note(U(-22, 375), (C_[0] + 30, C_[1] + 48), "3 x Ø17.5, M16 8.8:\nat y 250 in the middle,\nat y 375, 22 each way", ha="center")
    f = T.mount_hz(p)
    S.notes((14, 82), ["Drawn: the intake side. The other is its mirror image.", "6 x Ø13 for M12 x 35, 8.8, 80 Nm: 15 deep in the crankcase. Spot face or relieve the ribs with Ø25", "   round each, to 1 above the plate.",
                       "Plate to base and ribs to both: full penetration welds. Stress relieve at 580 °C, then machine", "   base and face in one setting: square within 0.05 / 100, both brackets the same height within 0.05."], 6.0)
    S.notes((256, 160), [f"Calculated: the engine sways at about {f:.0f} Hz on both brackets, with half of the stiffness taken", "   off for joints and bed. Twice crank speed is 233 Hz at 7,000 rpm.",
                         "Before firing: tap test with a hammer and an accelerometer. If the first frequency is under 250 Hz,", "   tie the crankcase's top to the bed with two braces.", "Screws grip by friction. Faces clean and dry. Retighten after the first hot run."], 6.0)
    return S


def belt_guard(p):
    q, g = _p(p), p["s"]["guard"]
    h, k = T.guard_hood(p), T.guard_back(p)
    S = Sheet("TE-146", "Belt guard: hood and back plate", g["material"], "Deburr all edges; yellow paint outside", 0.25, "1 + 1", kg(h) + kg(k))
    s, A, B, C_ = 0.25, (68, 158), (178, 158), (272, 158)
    S.view(h, A, NX, NY, hidden=False, label="Hood, from the front", drop=10); S.view(k, B, NX, NY, hidden=False, label="Back plate, from the front", drop=22)
    m = [q["placed"]["belt guard hood"], q["placed"]["belt guard back"]]
    for x in m:
        for y in x.solids().vals():
            S.section(y, (C_[0] + s * 130, C_[1]), (0, 0, 0), NY, X, behind=False)
    S.view(comp([q["others"][n] for n in ("crank pulley", "intake cam hub")]), (C_[0] + s * 130, C_[1]), NY, X, hidden=False)
    S.ax.text(C_[0], C_[1] - 26, "Section in the middle", ha="center", fontsize=7.5, weight="bold")
    P, Q, W = lambda y, z: (A[0] - s * y, A[1] + s * z), lambda y, z: (B[0] - s * y, B[1] + s * z), lambda x, z: (C_[0] + s * (x + 130), C_[1] + s * z)
    c = T.guard_circles(p)
    S.dim(W(g["front"], 300), W(g["back"][0], 300), W(0, 490)[1], f"{g['back'][0] - g['front']:.1f}", along="x"); S.note(P(0, 0), (A[0] + 36, A[1] - 12), f"Ø{g['nose_hole']:.0f}, crank nose\nand encoder", ha="left")
    S.dim(P(0, 0), P(0, c[1][1] + g["cam_r"]), P(210, 0)[0], f"{c[1][1] + g['cam_r']:.0f}", along="y"); S.note(P(c[1][0] + 40, c[1][1] + 70), (A[0] - 34, A[1] + 128), f"R{g['cam_r']:.0f} round each cam", ha="center"); S.note(P(-42, -42), (A[0] + 38, A[1] - 26), f"R{g['crank_r']:.0f}", ha="left")
    S.note(Q(c[1][0], c[1][1] + g["hub_hole"] / 2), (B[0] - 26, B[1] + 128), f"2 x Ø{g['hub_hole']:.0f}", ha="center"); S.note(Q(10, 170), (B[0] + 44, B[1] + 20), "window for the\ntensioner's bracket", ha="left"); S.note(Q(-120, 111), (B[0] + 46, B[1] + 6), "tabs under two of the\nencoder bracket's posts", ha="left"); S.note(Q(0, 412), (B[0] + 36, B[1] + 126), "tab behind, under the cam lid's\ntwo front screws", ha="left")
    rows = [("circle in the outline", "y", "z", "R")] + [(n, f"{y:.1f}", f"{z:.1f}", f"{r:.0f}") for n, (y, z, r) in zip(("crank", "intake cam", "exhaust cam", "tensioner"), c)]
    table(S, (314, 284), (38, 18, 18, 14), rows, 5.8, 4.4)
    rows = [("hood's M5 screws", "y", "z")] + [(str(j + 1), f"{y:.1f}", f"{z:.1f}") for j, (y, z) in enumerate(T.guard_screws(p))]
    table(S, (314, 254), (38, 18, 18), rows, 5.6, 4.0)
    S.notes((14, 122 - 14), [f"Hood: {g['sheet']} sheet, front plate and bent rim welded all round; lip {g['lip']:.0f} wide for the screws.", f"Back plate: {g['back'][1] - g['back'][0]:.0f} thick, press nuts M5 at each screw. Outline: hood's plus {g['lip']:.0f}.",
                            "24 air holes Ø8. A finger reaches 10 at most through them: the pulleys are 19 behind.", "Opens only with a tool. The stop chain checks it: a coded switch on the back plate, TE-150.", "Gap to the hubs is 3: turn the engine twice by hand after fitting.", "The hood ends open against the front cover, below z 121. Trim it to touch, gap under 4."], 6.0)
    return S


def shaft(p):
    _p(p)
    q, a_ = p["s"]["shaft"], p["s"]["plates"]
    v = T.shaft_guard(p)
    f, te = T.shaft_hz(p), p["cyl"]["test_engine"]
    S = Sheet("TE-147", "Shaft to the dynamometer and its guard", f"Guard: steel tube S355 {q['guard'][0]:.0f} x {q['guard'][1]:.0f}", "Guard painted yellow", 0.25, "1", kg(v))
    s, A, B = 0.25, (120, 222), (330, 222)
    x0 = p["fly_x"] + p["flywheel"]["width"]
    O = (A[0] - s * 450, A[1])
    S.section(v.val(), O, (0, 0, 0), NY, X, behind=False); S.section(T.PARTS["enclosure_rear_plate"](p).intersect(M.box(0, 400, -400, 400, -200, 200)).val(), O, (0, 0, 0), NY, X, behind=False)
    S.view(T.shaft_line(p), O, NY, X, hidden=False); S.view(v, B, X, Y, hidden=False, label="Guard, from the dynamometer", drop=6)
    P = lambda x, z: (O[0] + s * x, O[1] + s * z)
    S.center(P(100, 0), P(800, 0)); S.ax.text(A[0], A[1] - 62, "Section along the crank. The shaft is a space model, not a part drawing", ha="center", fontsize=7.5, weight="bold")
    S.dim(P(x0, -100), P(q["dyno"][0][0], -100), P(0, -205)[1], f"{q['dyno'][0][0] - x0:.0f} flange to flange", along="x"); S.dim(P(a_["rear"][1], 137), P(q["dyno"][0][0] - 6, 137), P(0, 190)[1], f"{q['dyno'][0][0] - 6 - a_['rear'][1]:.0f}", along="x")
    S.note(P(x0 + 7, 100), (A[0] - 60, A[1] + 60), "adapter to the flywheel:\n8 x M12, 10.9, 120 Nm, on Ø200", size=6.2, ha="center"); S.note(P(x0 + 65, 80), (A[0] - 14, A[1] + 58), "rubber elements", ha="center"); S.note(P(450, 45), (A[0] + 40, A[1] + 60), f"tube Ø{q['outside']:.0f} x {q['wall']:.0f}", ha="center")
    rows = [("buy the shaft to this", "")] + [("torque", f"{te['dyno_nm']:.0f} Nm steady, {4 * te['dyno_nm']:.0f} Nm short peaks"), ("speed", "7,400 rpm, tested at 9,250 in a spin pit"), ("stiffness in twist", f"{q['stiffness']:.0f} Nm per radian, whole line, warm, ±15 %"), ("damping", "relative damping at least 0.8"), ("dynamometer and half the shaft", f"{q['dyno_inertia']:.2f} kg m² at most"), ("misalignment", "0.5 sideways, 1 along, 0.3°"), ("balance", "G2.5 at 7,000 rpm, as one unit"), ("if the rubber fails", "steel stops keep it centered; it may slip, not fly")]
    table(S, (14, 146), (56, 90), rows, 6.0, 4.8)
    rows = [("calculated", ""), ("twisting frequency", f"{f['twist']:.1f} Hz"), ("the engine excites it at", f"{f['twist'] * 120:,.0f} rpm, half order"), ("", f"{f['twist'] * 60:,.0f} rpm, first order"), ("bending, critical speed", f"{f['whirl'] * 60:,.0f} rpm, tube on stiff ends"), ("twist at full torque", f"{f['wind']:.0f}°")]
    table(S, (222, 146), (48, 66), rows, 6.0, 4.8)
    S.notes((14, 96), ["The resonance lies below the lowest test speed, 1,500 rpm. Every start and stop passes", f"   through it: motor the engine quickly through 300 to {f['twist'] * 145:,.0f} rpm, without fuel. Never stay or fire there.",
                       "The maker must repeat the vibration calculation with the real dynamometer's inertia.", "Guard: flange 330 x 8, 8 x M8 to the rear plate; steady it on the dynamometer's frame.", "   Opening over 4 not allowed. Coded switch in the stop chain.",
                       "Vent holes for the rubber: 12 x Ø8 near each end, underneath."], 6.0)
    return S


def tanks(p):
    _p(p)
    q, e, b, sd = p["s"]["exhaust_stand"], T.exhaust_at(p), p["s"]["bed"], p["s"]["saddle"]
    v, w = T.exhaust_stand(p).translate((-e["x"], -e["y"], 0)), T.saddle(p).translate((-sd["x"][0], 0, 0))
    S = Sheet("TE-148", "Stand for the exhaust tank; saddles for the intake tank", "Steel S355J2, tubes and plate, welded", "Blast, prime and paint", 0.2, "1; 2", kg(v))
    s, A, B, C_, D = 0.2, (84, 220), (190, 206), (262, 206), (346, 206)
    S.view(v, A, NY, X, hidden=False, label="Stand, from the exhaust side", drop=16); S.view(v, B, Z, X, hidden=False, label="Stand, from above", drop=16)
    ty, tz = T.tank_axis(p)
    c0 = (D[0] + s * ty, D[1])
    S.view(w, c0, NX, NY, hidden=False, label="Saddle, from the front", drop=16); S.view(w, C_, NY, X, hidden=False, label="Saddle, side", drop=16)
    P = lambda x, z: (A[0] + s * x, A[1] + s * z); Q = lambda x, y: (B[0] + s * x, B[1] + s * y); R = lambda y, z: (c0[0] - s * y, c0[1] + s * z)
    H_ = q["half"]
    row = round(e["y"] / b["slot_pitch"]) * b["slot_pitch"] - e["y"]
    S.dim(P(-200, e["z"]), P(-200, b["top"]), P(-330, 0)[0], f"{e['z'] - b['top']:.1f} ±1", along="y"); S.dim(P(-H_, b["top"]), P(H_, b["top"]), P(0, b["top"] - 45)[1], f"{2 * H_:.0f}", along="x"); S.note(P(H_ - 30, 0), (A[0], A[1] + 12), f"4 legs, tube\n{q['tube']:.0f} x {q['tube']:.0f} x {q['tube_wall']:.0f}", ha="center")
    S.dim(Q(H_ + 62, row - q["row"]), Q(H_ + 62, row + q["row"]), Q(320, 0)[0], f"{2 * q['row']:.0f}", along="y"); S.note(Q(-180, 180), (B[0] - 30, B[1] + 66), f"ring Ø{q['ring'][0]:.0f} / Ø{q['ring'][1]:.0f} x {q['ring'][2]:.0f}", ha="center"); S.note(Q(100, 200), (B[0] + 34, B[1] + 62), "cut off at 194:\nenclosure", ha="center")
    S.dim(R(ty, tz), R(ty, b["top"]), R(ty - 240, 0)[0], f"{tz - b['top']:.1f} ±1", along="y"); rr = p["g"]["intake_tank"]["outside"] / 2 + 3
    S.note(R(ty + rr * math.sin(0.6), tz - rr * math.cos(0.6)), (D[0] - 34, D[1] + 76), f"R{rr:.1f}: 3 rubber\nunder the tank", ha="center"); S.dim(R(3 * b["slot_pitch"], b["top"]), R(b["slot_pitch"], b["top"]), R(0, b["top"] - 45)[1], f"{2 * b['slot_pitch']:.0f}, slots 28 long", along="x")
    S.note((C_[0], C_[1] - s * 100), (C_[0] + 4, C_[1] + 74), f"tube {sd['column']:.0f} x {sd['column']:.0f} x {sd['column_wall']:.0f}", ha="center")
    S.notes((14, 104), ["Stand: 3 x M12 through the ring for the tank's feet. Screws must not come out below: one sits over a leg. The feet's Ø13.5 leave room to", "   line the tank up. Its bellows must sit within 1 sideways, pulled out by 3 (TE-140).",
        "Notch the ring 36 wide where the lower water connection passes. Leave the drain valve reachable from below.", f"Saddles: 2, {sd['width']:.0f} wide, at {sd['x'][0]:.0f} and {sd['x'][1]:.0f} behind the crank pin's middle. Hold the tank with a 40 wide steel strap over rubber.",
        "   Straps let it slide along the crank by hand when loose: that is how the adapter's neck goes in and out.", "Each foot plate: 12 thick, holes Ø17.5 for M16.", "Weld all round, throat 4. Machine or shim the top ring flat within 0.5.",
        "The exhaust side runs hot: no paint within 100 of the collector, no hoses on this stand."], 6.0)
    return S


def encoder(p):
    _p(p)
    e = p["s"]["encoder"]
    v, k = T.encoder_bracket(p), T.encoder_posts(p)
    S = Sheet("TE-149", "Crank angle encoder's bracket", e["material"], "Anodized; seats masked", 0.4, "1", kg(v, 2.7e-6))
    s, A, B = 0.4, (108, 200), (262, 200)
    S.view(v, A, NX, NY, hidden=False, label="From the front", drop=6); S.view(comp([v, k]), (B[0] + s * 150, B[1]), NY, X, hidden=False, label="With its posts, side", drop=20)
    P = lambda y, z: (A[0] - s * y, A[1] + s * z); Q = lambda x, z: (B[0] + s * (x + 150), B[1] + s * z)
    S.center(P(-60, 0), P(60, 0)); S.center(P(0, -60), P(0, 60))
    S.dim(P(120, 111), P(-120, 111), P(0, 170)[1], "240 ±0.2", along="x"); S.dim(P(182, -80), P(-182, -80), P(0, -150)[1], "364 ±0.2", along="x"); S.dim(P(0, 0), P(-120, 111), P(-235, 0)[0], "111", along="y"); S.dim(P(0, 0), P(-182, -80), P(-235, 0)[0], "80", along="y")
    S.note(P(21, 21), (A[0] - 66, A[1] + 40), f"Ø{e['bore']:.0f} H7", ha="center"); S.note(P(28, -28), (A[0] - 22, A[1] - 44), "4 x M5 x 12 on Ø80", ha="center"); S.note(P(-120, 111 + 7), (A[0] + 78, A[1] + 72), "4 x Ø8.4, Ø15 x 9 deep", ha="center"); S.note(P(-60, 75), (A[0] + 66, A[1] + 12), f"arms {e['arm']:.0f} wide", ha="left")
    S.dim(Q(e["x"][0], 140), Q(e["x"][1], 140), Q(0, 165)[1], f"{e['x'][1] - e['x'][0]:.0f}", along="x"); S.dim(Q(e["x"][1], -120), Q(-108, -120), Q(0, -136)[1], f"{-108 - e['x'][1]:.0f}", along="x")
    S.note(Q(-135, 118), (B[0] + 44, B[1] + 50), f"posts Ø{e['post']:.0f}, steel C45, M8 stud\nthrough; the upper two {-110 - e['x'][1]:.0f} long", ha="left")
    S.notes((14, 118), ["Posts: long M8 studs, 10.9, in place of four of the front cover's screws, through posts and bracket. 25 Nm, with threadlocker.", "   The upper two also clamp the belt guard's back plate.", "Bore to post holes: position 0.1. Face runout to the bore 0.03.",
                        "Encoder: optical, 720 pulses a turn and one zero pulse, interpolated to 0.1°; for 8,000 rpm and 60 g or more; 0.5 kg at most.", "   It couples to the crank pulley's screw through a stiff bellows coupling, Ø30 at most, that fits the guard's Ø50 hole.",
                        f"Calculated: the bracket vibrates at about {T.bracket_hz(p):.0f} Hz or more; twice crank speed is 233 Hz at 7,000 rpm.", "Find top dead center with a capacitive probe through the plug hole, motored and warm, to 0.05°. An error of 0.1° changes the",
                        "   measured mean pressure by about 1 %. Repeat it after every belt or encoder change.", "The crank pulley's nose needs an adapter for the encoder's coupling. Make it to the encoder you buy."], 6.0)
    return S


STOPS = (("speed", "two separate pickups on the flywheel's coupling bolts", "7,400 rpm, by hardware", "0"), ("dynamometer load lost", "torque sensor and dynamometer's own fault signal", "torque under 20 % of set for 50 ms", "0"),
         ("doors, guards", "coded switches: cell door, belt guard, shaft guard", "any open", "0"), ("stop buttons", "desk, cell door outside, cell inside", "any pressed", "0"), ("fire, CO, fuel gas", "cell's alarm system", "any", "0"),
         ("knock", "cylinder pressure, ringing over 5 kHz", "one cycle over 20 bar, or 3 of 100 over 10 bar", "1"), ("peak pressure", "cylinder pressure", "3 cycles over 145 % of the point's mean", "1"), ("misfire", "work of each cycle", "10 in a row", "1"),
         ("oil, water, air, exhaust", "tags on TE-131, TE-134 and TE-136", "limits on those sheets", "1"), ("shaking", "accelerometers: crankcase, dynamometer, bed", "over twice the mapped level", "1"), ("metal temperatures", "head bridge 2, liner 4, main bearing caps 2", "head 240 °C, liner 195 °C, caps 130 °C", "2"), ("crankcase pressure", "blow-by meter and pressure", "over 30 mbar, or flow doubles", "1"))


def sensors(p):
    _p(p)
    S = Sheet("TE-150", "Sensors and stop chain", "Signals on this sheet are requirements", "", 0, "1", None)
    red, blue, gr = "#f8ece8", "#e9f0f7", "#eef4ef"
    y = 252
    box(S, 14, y, 60, 26, "level 0: hard-wired\nspeed, load lost, doors,\nbuttons, fire, gas", red, 6.0); box(S, 14, y - 32, 60, 26, "levels 1 and 2: controller\nlimits checked every\n10 ms or every cycle", blue, 6.0)
    box(S, 96, y, 48, 26, "safety relay, two\nchannels, needs\na reset by hand", red); line(S, [(74, y + 13), (96, y + 13)], "#b03a20"); box(S, 96, y - 32, 48, 26, "test controller;\nwatchdog feeds\nthe relay", blue); line(S, [(74, y - 19), (96, y - 19)], "#2468a8"); line(S, [(120, y - 6), (120, y)], "#2468a8")
    acts = ("fuel: pump relay and valve, closed without power", "spark off, 2 s later", "back-pressure valve opens, shop air shuts", "dynamometer brakes to 1,000 rpm, then to rest", "oil, water and cell fan keep running 10 min")
    for i, t in enumerate(acts):
        yy = y + 18 - i * 11
        box(S, 170, yy, 72, 9, t, gr, 5.6); line(S, [(144, y + 13), (157, y + 13), (157, yy + 4.5), (170, yy + 4.5)], "#666", lw=1.0)
    s = p["s"]
    R = p["stand"]["burst"]
    up = p["cyl"]["test_engine"]["dyno_nm"] / (R["J"] + 0.05) * 30 / math.pi
    S.notes((252, 284), [f"Level 0 cuts fuel by itself, without software, in under {s['trip']['reaction_s'] * 1e3:.0f} ms. That is what keeps the wheel safe:", f"   if the load is lost at full torque, the engine gains about {up:,.0f} rpm each second.", "Level 1: same actions, called by the controller. Level 2: load down to a quarter, then stop",
                        "   unless the reading comes back within 5 s.", "A sensor that is lost, stuck or out of range counts as over its limit.", "Before every run: test each level 0 input, the overspeed trip at 1,000 rpm with a test limit,", "   and both fuel shutoffs one at a time. Write it down.",
                        "The performance level (ISO 13849) and the cell's risk assessment are the test house's to set and sign."], 6.0)
    S.ax.text(14, 203, "What stops the engine", fontsize=7.6, weight="bold")
    table(S, (14, 201), (40, 80, 66, 12), [("what", "measured by", "stops at", "level")] + list(STOPS), 5.8, 4.6)
    rows = [("for the test itself", "where", "how good, how often"), ("cylinder pressure", "spark plug with sensor, 250 bar", "±1 % after correction, every 0.1°"), ("crank angle", "encoder, TE-149", "0.1°; zero found to 0.05°"), ("intake and exhaust pipe pressure", "P2, P3 on TE-136", "every 0.5°"), ("torque, speed", "flange on the dynamometer", "±0.2 % of 200 Nm, 10 a second"),
            ("fuel", "Coriolis meter, 0 to 25 kg/h, cooled fuel", "±0.2 %; density and temperature"), ("air", "F1 on TE-136", "±0.2 %; checks oxygen and fuel"), ("oxygen", "O1; and a gas analyzer: CO2, CO, HC, NOx, O2", "±1 % of the mixture"), ("head bridge", "2 x Ø1 type K, 2 from the chamber", "±2 °C, 10 a second"), ("liner", "4 x Ø1 type K, 1.5 from the bore: top ring at rest", "±2 °C: two sides, two heights"),
            ("piston", "temperature plugs, read after one steady run", "±10 °C, one value a run"), ("main bearings", "2 x Ø1.5 in the caps", "±2 °C"), ("shaking", "3 accelerometers, 3 axes each", "to 10 kHz")]
    table(S, (216, 201), (44, 74, 66), rows, 5.8, 4.6)
    S.notes((14, 134), ["Wires: sensors in shielded pairs, 300 away from ignition and dynamometer cables. One ground point, on the bed.", "Thermocouples in the turning or moving parts: none. The liner's go in from the block's water space through soldered sleeves: leak test at 6 bar.",
                        "Knock and peak pressure limits are first values. Lower them once the engine's normal spread is known.", "Calculated temperatures: docs/piston-and-head.md, docs/test-engine-fluids.md. The liner has only 1 °C of room in the calculation at full load:", "   approach full load in steps of 5 %, and compare measured with calculated at each.",
                        "First runs: motored to 7,000 rpm in steps of 500; then fired at 1,500 to 3,000 rpm and a quarter load; then up.", "   Look for shaking peaks at each step and mark speeds not to stay at.",
                        "Fuel in the cell: under 1 L in the pipes, steel or armored hose, shutoff valve outside the cell, spill tray under the engine."], 6.0)
    return S


SHEETS = (arrangement, enclosure, plates, mounts, belt_guard, shaft, tanks, encoder, sensors)
