# SPDX-License-Identifier: AGPL-3.0-or-later
"""Motion and forces of one valve's roller finger follower, the cam profile that gives the wanted lift, and the belt.

Everything in the valve's own plane: u outward, w up the stem. The cam turns with the crank's sense; seen in this
plane that is counterclockwise for the intake side and clockwise for the exhaust side, which is a mirror image."""
from __future__ import annotations

import math

import numpy as np


def follower(h: dict, lift):
    """Follower's turn (rad) and the roller center for a valve lift. The pad is a cylinder on the flat valve tip."""
    f, T = h["follower"], h["valve"]["length"]
    pu, pw = f["pivot"]
    au, aw = -pu, T + f["pad_radius"] - pw                       # pivot to pad center, valve closed
    r, a0 = math.hypot(au, aw), math.atan2(aw, -au)               # angle above the inward direction
    turn = a0 - np.arcsin(np.clip((aw - np.asarray(lift, float)) / r, -1, 1))
    bu, bw = f["roller_u"] - pu, f["roller_w"] - pw
    c, s = np.cos(turn), np.sin(turn)                             # opening: the inner end goes down, counterclockwise in (u, w)
    return turn, pu + bu * c - bw * s, pw + bu * s + bw * c, -r * np.cos(a0 - turn)    # last: pad center's u from the pivot


def cam_center(h: dict):
    f, k = h["follower"], h["camshaft"]
    return f["roller_u"], f["roller_w"] + f["roller_radius"] + k["base_radius"]


def motion(p: dict, valve: str, n=1440) -> dict:
    """Over one cam turn; b = cam angle from full lift, radians."""
    import cylinder as cy
    h, k = p["hd"], p["cyl"]["cam"]
    half = math.radians((k[f"{valve}_close"] - k[f"{valve}_open"]) / 4)
    b = np.linspace(-math.pi, math.pi, n, endpoint=False)
    x = b / half
    inside = np.abs(x) < 1
    L = k[f"{valve}_lift"]
    y = np.array([cy.lift(q) for q in x]) * L
    acc = np.where(inside, cy.lift_accel(np.clip(x, -1, 1)) * L / half ** 2, 0.0)      # mm per cam radian squared
    vel = np.gradient(y, b)
    return dict(b=b, y=y, vel=vel, acc=acc, half=half)


def profile(p: dict, valve: str, n=1440) -> dict:
    """Cam outline in the cam's own frame, full lift pointing at angle 0 = where the roller stands then."""
    h = p["hd"]
    m = motion(p, valve, n)
    sense = 1 if valve == "intake" else -1
    turn, ru, rw, pad = follower(h, m["y"])
    cu, cw = cam_center(h)
    ang = np.arctan2(rw - cw, ru - cu) - sense * m["b"]           # the roller's place seen from the turning cam
    d = np.hypot(ru - cu, rw - cw)
    P = np.stack([d * np.cos(ang), d * np.sin(ang)], 1)
    dP = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2
    ddP = np.roll(P, -1, 0) - 2 * P + np.roll(P, 1, 0)
    N = np.stack([dP[:, 1], -dP[:, 0]], 1) * (-sense)             # outward normal of the roller center's path
    N /= np.linalg.norm(N, axis=1)[:, None]
    if (N * P).sum() < 0:
        N = -N
    R = h["follower"]["roller_radius"]
    outline = P - R * N
    s = np.linalg.norm(dP, axis=1)
    curv = np.abs(dP[:, 0] * ddP[:, 1] - dP[:, 1] * ddP[:, 0]) / s ** 3
    sign = np.sign(-(ddP * N).sum(1))                             # + convex
    pitch_radius = np.where(curv > 1e-9, sign / np.maximum(curv, 1e-9), 1e9)
    radius = pitch_radius - R                                     # convex: cam radius; concave: negative
    # force direction on the roller, and the lever it has about the pivot
    a_now = np.arctan2(N[:, 1], N[:, 0]) + sense * m["b"]         # back to the engine's frame
    fu, fw = np.cos(a_now), np.sin(a_now)                         # cam pushes the roller along the outward normal
    pu, pw = h["follower"]["pivot"]
    arm = (ru - pu) * fw - (rw - pw) * fu                         # counterclockwise moment per N
    base = math.atan2(h["follower"]["roller_w"] - cw, h["follower"]["roller_u"] - cu)
    return dict(m, turn=turn, ru=ru, rw=rw, pad=pad, outline=outline, radius=radius, arm=arm, fu=fu, fw=fw, base=base, sense=sense)


def polar(q: dict, step=1.0):
    """Cam radius against angle from the lobe's center, positive toward the side that opens the valve."""
    full = q["base"] if False else math.atan2(q["outline"][len(q["b"]) // 2][1], q["outline"][len(q["b"]) // 2][0])
    a = np.arctan2(q["outline"][:, 1], q["outline"][:, 0]) - full
    a = (a * q["sense"] + math.pi) % (2 * math.pi) - math.pi
    r = np.hypot(*q["outline"].T)
    o = np.argsort(a)
    g = np.radians(np.arange(-180, 180 + step / 2, step))
    return np.degrees(g), np.interp(g, a[o], r[o], period=2 * math.pi)


def loads(p: dict, valve: str, rpm: float, q: dict | None = None) -> dict:
    """Forces over the cam turn at an engine speed: on the valve tip, between cam and roller, at the pivot, and the cam's torque."""
    h, v = p["hd"], p["cyl"]["valvetrain"]
    q = q or profile(p, valve)
    w = rpm * math.pi / 60                                        # cam, rad/s
    mass = moving_mass(p, valve) / 1e3
    spring = v["spring_seat_n"] + v["spring_rate_n_mm"] * q["y"]
    tip = np.where(q["y"] > 1e-4, spring + mass * q["acc"] * 1e-3 * w * w, 0.0)
    cam = tip * np.abs(q["pad"]) / np.abs(q["arm"])
    R = h["follower"]["roller_radius"]
    inv = 1 / R + 1 / q["radius"]
    width = h["follower"]["roller_width"] - 1.0                   # ends relieved
    hertz = 0.418 * np.sqrt(np.maximum(cam, 0) * 206000.0 * np.maximum(inv, 0) / width)
    torque = tip * q["vel"] / 1e3 * 1.0                           # Nm, against the turn while the valve opens
    pivot = np.hypot(cam * q["fu"], cam * q["fw"] + tip)
    return dict(tip=tip, cam=cam, hertz=hertz, torque=torque, pivot=pivot, need=np.where(q["y"] > 1e-4, -mass * q["acc"] * 1e-3 * w * w, 0), spring=spring)


def valve_mass(p: dict, valve: str) -> float:
    """Grams, from the solid."""
    import head
    return head.valve(p, valve).val().Volume() * p["hd"]["valve"]["density"] * 1e3


def moving_mass(p: dict, valve: str) -> float:
    """Grams at the valve: valve, retainer, a third of the spring, follower."""
    f = p["hd"]["follower"]
    if valve not in p.setdefault("_mass", {}):
        p["_mass"][valve] = valve_mass(p, valve)
    return p["_mass"][valve] + f["retainer_g"] + f["mass_at_valve_g"] + spring(p)["mass"] / 3


def spring(p: dict) -> dict:
    s, v, k = p["hd"]["spring"], p["cyl"]["valvetrain"], p["cyl"]["cam"]
    d, D, n = s["wire"], s["mean"], s["active"]
    lift = max(k["intake_lift"], k["exhaust_lift"])
    F = v["spring_seat_n"] + v["spring_rate_n_mm"] * lift
    c = D / d
    K = (4 * c - 1) / (4 * c - 4) + 0.615 / c
    tau = lambda f: 8 * f * D * K / (math.pi * d ** 3)
    G = s["shear_modulus"]
    return dict(rate=G * d ** 4 / (8 * D ** 3 * n), solid=(n + 1.8) * d, open=s["installed"] - lift, force=F, tau_max=tau(F), tau_min=tau(v["spring_seat_n"]),
                mass=math.pi * D * (n + 1.8) * math.pi / 4 * d * d * 7.85e-3, freq=d / (2 * math.pi * D * D * n) * math.sqrt(G * 1e6 / 2 / 7850) * 1e3)


# ---------------------------------------------------------------- belt

def cams_at(p: dict) -> dict:
    """Camshaft centers from the crank's axis: (y, z). Intake side positive."""
    h = p["hd"]
    u, w = cam_center(h)
    out = {}
    for n, s in (("intake", 1), ("exhaust", -1)):
        y, z = p["seat"][n]
        a = p["roof"]
        out[n] = (s * (abs(y) + u * math.cos(a) + w * math.sin(a)), p["fire"] + z - u * math.sin(a) + w * math.cos(a))
    return out


def belt(p: dict) -> dict:
    """Path crank, intake cam, exhaust cam and a smooth tensioner on the back of the strand between crank and intake cam."""
    d = p["hd"]["cam_drive"]
    rk, rc = d["pitch"] * d["crank_teeth"] / 2 / math.pi, d["pitch"] * d["cam_teeth"] / 2 / math.pi
    c = cams_at(p)
    want = d["pitch"] * d["belt_teeth"]
    rt = d["tensioner_radius"] + 1.4                              # belt's pitch line runs that far outside a smooth roller

    def path(yt):
        """Loop, counterclockwise seen in the y-z plane from +x... each wheel (center, signed radius)."""
        wheels = [((0.0, 0.0), rk), ((yt, d["tensioner_z"]), -rt), (c["intake"], rc), (c["exhaust"], rc)]
        T, L = [], 0.0
        for i in range(4):
            (a, ra), (b, rb) = wheels[i], wheels[(i + 1) % 4]
            dx, dy = b[0] - a[0], b[1] - a[1]
            D = math.hypot(dx, dy)
            t = math.atan2(dy, dx) + math.asin((ra - rb) / D)     # direction of travel
            n = (math.sin(t), -math.cos(t))                       # outward: wheels lie to the left
            T.append((t, math.sqrt(D * D - (rb - ra) ** 2), (a[0] + ra * n[0], a[1] + ra * n[1]), (b[0] + rb * n[0], b[1] + rb * n[1])))
            L += T[-1][1]
        wrap = []
        for i in range(4):
            r = wheels[i][1]
            turn = (T[i][0] - T[i - 1][0] + math.pi) % (2 * math.pi) - math.pi
            if r > 0 and turn < 0:
                turn += 2 * math.pi
            wrap.append(turn)
            L += turn * r
        return L, wrap, T, wheels
    lo, hi = 0.0, 106.0                                          # moving the roller out shortens the path
    for _ in range(60):
        mid = (lo + hi) / 2
        if path(mid)[0] > want:
            lo = mid
        else:
            hi = mid
    L, wrap, T, wheels = path(mid)
    square = max(max(abs(math.sin(t) * (b[1] - w[1]) + math.cos(t) * (b[0] - w[0])) for b, w in ((s0, wheels[i][0]), (s1, wheels[(i + 1) % 4][0]))) for i, (t, _, s0, s1) in enumerate(T))
    joined = max(abs(math.dist(s0, s1) - n) + abs((s1[0] - s0[0]) - n * math.cos(t)) + abs((s1[1] - s0[1]) - n * math.sin(t)) for t, n, s0, s1 in T)
    return dict(length=L, off_tangent=max(square, joined), wrap=wrap, strands=T, wheels=wheels, tensioner=(mid, d["tensioner_z"]), rk=rk, rc=rc)
