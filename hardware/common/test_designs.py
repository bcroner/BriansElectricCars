# SPDX-License-Identifier: AGPL-3.0-or-later
"""Known-answer tests for the design calculations: python3 -m unittest -v"""
import copy
import math
import os
import sys
import tomllib
import unittest

import numpy as np

HW = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for d in ("cooling", "safety_cell", "engine_v8", "brakes", "gearbox", "suspension", "test_engine", "head_alloy_samples", "cars"):
    sys.path.insert(0, os.path.join(HW, d))
import brakes, cooling, cylinder, engine, evaluate, gearbox, head, head_clash, housing, parts, safety_cell, samples, suspension, valvetrain  # noqa: E402,E401
import joint  # noqa: E402
import fluids  # noqa: E402
import gas  # noqa: E402
import stand  # noqa: E402
import waves  # noqa: E402
import cars  # noqa: E402


def toml(path):
    with open(os.path.join(HW, path), "rb") as f:
        return tomllib.load(f)


class TestCooling(unittest.TestCase):
    def test_effectiveness(self):
        self.assertAlmostEqual(cooling.effectiveness(1.5, 1e-9), 1 - math.exp(-1.5 ** 1.0), places=6)     # one side barely warms: 1 - exp(-NTU)
        self.assertAlmostEqual(cooling.effectiveness(2.0, 1.0), 0.61, delta=0.02)                          # textbook chart, cross flow, both unmixed

    def test_heat_balance(self):
        c = cooling.load()
        case = c["case"][1]
        r = cooling.solve(c, case)
        moved = sum(u["count"] * r[u["name"]]["G"] * (r["outlet"] - r[u["name"]]["T_in"]) for u in c["unit"])
        self.assertAlmostEqual(moved / 1e3, r["heat_kw"], places=6)
        w = c["coolant"]
        self.assertAlmostEqual(400 / 6e4 * w["density"] * w["cp"] * (r["outlet"] - r["back"]) / 1e3, r["heat_kw"], places=6)

    def test_coolant_split_adds_up(self):
        c = cooling.load()
        q, _ = cooling.split(c, 400 / 6e4)
        self.assertAlmostEqual(q[0] + 2 * q[1], 400 / 6e4, places=7)


class TestCell(unittest.TestCase):
    MAT = {"s": {"yield": 100.0, "flow": 100.0, "E": 200000.0, "rho": 7850.0}}

    def frame(self, direction):
        end = [1000.0 * d for d in direction]
        return safety_cell.Frame({"material": self.MAT, "node": {"a": [0, 5000, 0], "b": [end[0], 5000 + end[1], end[2]]},
                                  "member": {"m": ["a", "b", "s", 60, 100, 3]}, "panel": {}})

    def test_cantilever(self):
        for direction, load, inertia in (((1, 0, 0), [0, 0, -500.0], "Iz"), ((1, 0, 0), [0, 500.0, 0], "Iy"), ((0, 0, 1), [0, 500.0, 0], "Iy")):
            f = self.frame(direction)
            u = f.solve({"b": load}, {"a": range(6), "~a": range(6), "~b": range(6)})
            s = f.el[0][3]
            self.assertAlmostEqual(np.linalg.norm(u[6 * f.ix["b"]:6 * f.ix["b"] + 3]), 500 * 1e9 / (3 * 2e5 * getattr(s, inertia)), places=6)

    def test_plastic_use_of_cantilever(self):
        f = self.frame((1, 0, 0))
        s = f.el[0][3]
        u = f.solve({"b": [0, 0, -s.Mpz / 1000]}, {"a": range(6), "~a": range(6), "~b": range(6)})
        self.assertAlmostEqual(f.use(u)[0][0], 1.0, places=6)


class TestEngine(unittest.TestCase):
    def test_motored_cycle_does_no_net_work_without_heat(self):
        c = engine.load()
        c["combustion"].update(fuel_lhv_mj_kg=1e-9, wall_heat_factor=0.0)
        e = engine.Engine(c)
        fired = engine.Engine(engine.load()).cycle(3000, 1.5e5, 15)
        self.assertLess(abs(e.cycle(3000, 1.5e5, 15)["work"]), 0.08 * fired["work"])

    def test_energy_and_knock_trends(self):
        e = engine.Engine(engine.load())
        early, late = e.cycle(3000, 2.5e5, 10), e.cycle(3000, 2.5e5, 25)
        self.assertGreater(early["knock"], late["knock"])
        self.assertGreater(early["pmax"], late["pmax"])
        self.assertLess(late["work"] + late["heat"], late["Q"])

    def test_cross_plane_has_no_free_secondary_force(self):
        self.assertLess(engine.balance(engine.load())[2][0], 1e-9)


class TestCylinder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = cylinder.load()
        cls.cyl = cylinder.Cylinder(cls.c)

    def test_mass_and_energy_balance(self):
        for rpm, p_in, p_ex, ca in ((3000, 2.4e5, 1.8e5, 25), (6500, 2.1e5, 1.9e5, 10)):
            r = self.cyl.run(rpm, p_in, p_ex, ca, cycles=14)
            self.assertAlmostEqual((r["m_in"] + r["fuel"]) / r["m_ex"], 1.0, places=6)
            h = lambda T: (cylinder.CV_A + cylinder.R) * T + cylinder.CV_B / 2 * T * T
            evap = self.c["gas"]["fuel_evaporation_kj_kg"] * 1e3 * self.c["gas"]["evaporation_from_air"]
            into = r["Q"] + r["m_in"] * h(self.c["engine"]["combustion"]["intake_temp_k"]) + r["fuel"] * (cylinder.CV_A * 300 - evap)
            self.assertLess(abs(into - r["m_ex"] * h(r["T_ex"]) - r["work"] - r["heat"]) / r["Q"], 0.01)

    def test_choked_nozzle(self):
        flow = cylinder.nozzle(2e5, 300.0, 1e5, 1e-4)
        self.assertAlmostEqual(flow, 1e-4 * 2e5 * 0.68473 / math.sqrt(cylinder.R * 300.0), places=5)
        self.assertEqual(flow, cylinder.nozzle(2e5, 300.0, 0.5e5, 1e-4))

    def test_cam_curve(self):
        self.assertAlmostEqual(cylinder.lift(0), 1.0)
        self.assertLess(cylinder.lift(0.999), 1e-6)
        x, d = np.linspace(-0.9, 0.9, 19), 1e-4
        slow = np.array([(cylinder.lift(q + d) - 2 * cylinder.lift(q) + cylinder.lift(q - d)) / d ** 2 for q in x])
        np.testing.assert_allclose(cylinder.lift_accel(x), slow, atol=1e-3)

    def test_chamber_volumes_add_up(self):
        ch, g = cylinder.chamber(self.c), self.c["engine"]["geometry"]
        swept = math.pi / 4 * g["bore"] ** 2 * g["stroke"] / 1e3
        self.assertAlmostEqual((swept + ch["roof"] + ch["flat"] + ch["pockets"] + ch["bowl"]) / (ch["roof"] + ch["flat"] + ch["pockets"] + ch["bowl"]), g["compression_ratio"])

    def test_better_fuel_and_cooler_air_help(self):
        a = self.cyl.run(3000, 2.4e5, 1.8e5, 22)["knock"]
        self.assertGreater(self.cyl.run(3000, 2.4e5, 1.8e5, 22, octane=94.0)["knock"], a)
        self.assertGreater(self.cyl.run(3000, 2.4e5, 1.8e5, 22, T_in=333.0)["knock"], a)


class TestGearbox(unittest.TestCase):
    def test_power_and_torque_balance(self):
        c = gearbox.load()
        for g in gearbox.Gearbox(c).gears:
            self.assertAlmostEqual(abs(g["out"]), g["ratio"], places=9)     # lossless: torque ratio equals speed ratio
            for s in c["set"]:                                              # Willis equation
                k = s["teeth"][2] / s["teeth"][0]
                w = [g["speed"][x] for x in s["shafts"]]
                self.assertAlmostEqual(w[0] + k * w[2], (1 + k) * w[1], places=9)

    def test_nesting_test_rejects_a_tangle(self):
        c = gearbox.load()
        self.assertTrue(gearbox.buildable(c))
        for a, b in (("in", "R4"), ("C1", "case"), ("C1", "R4"), ("C3", "out"), ("in", "C3")):
            c["element"].append({"name": a + b, "joins": [a, b]})
        self.assertFalse(gearbox.buildable(c))


class TestBrakes(unittest.TestCase):
    def test_axle_loads(self):
        v = toml("brakes/brakes.toml")["vehicle"]
        for g in (0, 1.1):
            self.assertAlmostEqual(sum(brakes.axle_loads(v, g)), v["mass_kg"] * brakes.G)

    def test_first_stop_energy(self):
        c = toml("brakes/brakes.toml")
        c["vehicle"].update(cda_m2=0.0, regen_g=0.0)
        T = brakes.heat_run(c, "front", c["iron"], 1.0, [(100, 0, 0)])
        m = brakes.ring_mass(c["front"], c["iron"]) * 2 * c["iron"]["heat_capacity"]
        self.assertAlmostEqual((T - 60) * m, 0.5 * c["vehicle"]["mass_kg"] * (100 / 3.6) ** 2, delta=1)


class TestSuspension(unittest.TestCase):
    def test_links_keep_their_length(self):
        c = suspension.load()
        for n, rack in (("front", 60), ("rear", 0)):
            k = suspension.Corner(c[n])
            p = k.reach(70, rack)
            np.testing.assert_allclose(np.linalg.norm(p["outer"] - p["inner"], axis=1), k.L, atol=1e-6)

    def test_parallel_equal_arms(self):
        """Level, parallel, equal wishbones: no camber change, roll center on the ground."""
        ln = {}
        for name, x, z in (("upper_front", -100, 600), ("upper_rear", 100, 600), ("lower_front", -100, 200), ("lower_rear", 100, 200), ("tie_rod", -150, 300)):
            xo = {"tie_rod": -150}.get(name, 0)
            ln[name] = [[x, 400, z], [xo, 800, z]]
        k = suspension.Corner({"wheel_center": [0, 850, 400], "link": ln, "steer": {"upper": "upper_front", "lower": "lower_front", "rod": "tie_rod"}})
        self.assertAlmostEqual(k.pose(40)["camber"], 0, places=6)
        self.assertAlmostEqual(k.roll_center(395), 0, places=3)

    def test_roll_center_from_geometry(self):
        """Double wishbone with a flat inclined pair: compare with the instant-center construction."""
        ln = {"upper_front": [[-100, 400, 560], [0, 800, 600]], "upper_rear": [[100, 400, 560], [0, 800, 600]],
              "lower_front": [[-100, 400, 260], [0, 800, 200]], "lower_rear": [[100, 400, 260], [0, 800, 200]], "tie_rod": [[-150, 400, 335], [-150, 800, 300]]}
        k = suspension.Corner({"wheel_center": [0, 850, 400], "link": ln, "steer": {"upper": "upper_front", "lower": "lower_front", "rod": "tie_rod"}})
        # upper: z = 600 + 0.1 (y - 800); lower: z = 200 - 0.15 (y - 800)
        y = 800 - 400 / 0.25
        z = 600 + 0.1 * (y - 800)
        self.assertAlmostEqual(k.roll_center(395), 850 * (z - 5) / (850 - y), delta=0.5)

    def test_static_equilibrium(self):
        k = suspension.Corner(suspension.load()["front"])
        F, at = np.array([1000.0, -5000, 9000]), k.wc + [0, 0, -395]
        sp, sd = k.outer[3] + [0, -20, 25], np.array([0, 0, -1.0])
        f = k.loads(F, at, sp, sd)
        u = (k.inner - k.outer) / k.L[:, None]
        total = F + f[:5] @ u + f[5] * sd
        moment = np.cross(at - k.wc, F) + sum(f[i] * np.cross(k.outer[i] - k.wc, u[i]) for i in range(5)) + f[5] * np.cross(sp - k.wc, sd)
        self.assertLess(np.abs(total).max(), 1e-6)
        self.assertLess(np.abs(moment).max(), 1e-3)


class TestHeadAlloySamples(unittest.TestCase):
    def test_tolerance_factors(self):
        for n, k in ((5, 3.407), (10, 2.355), (30, 1.777)):                     # published one-sided table, 90 %, 95 %
            self.assertAlmostEqual(evaluate.k_factor(n, 0.90, 0.95), k, delta=0.002)

    def test_staircase_finds_the_strength(self):
        rng = np.random.default_rng(3)
        level, rows = 110.0, []
        for _ in range(400):
            ok = level < rng.normal(100, 8)
            rows.append((level, ok))
            level += 8 if ok else -8
        m, s = evaluate.staircase(rows)
        self.assertAlmostEqual(m, 100, delta=2)
        self.assertAlmostEqual(s, 8, delta=3)

    def results(self, factor):
        c, rng, d = samples.load(), np.random.default_rng(1), {}
        for t in c["test"]:
            k, n = t["id"], t["count"]
            if k[0] == "A":
                d[k] = [(factor * samples.needed(c, "yield", t["temperature"]) * (1.15 + 0.01 * (i % 3 - 1)), False) for i in range(n)]
            elif k == "B1":
                d[k] = [(factor * (104 + 8 * (i % 2)), i % 2 == 0) for i in range(n)]
            elif k == "B2":
                d[k] = [(85.0, factor >= 1)] * n
            elif k == "C1":
                d[k] = [(factor * 15000, False)] * n
            elif k == "D1":
                d[k] = [(factor * 187, False)] * n
        return c, d

    def test_judge(self):
        c, d = self.results(1.0)
        self.assertTrue(all(r[2] is True for r in evaluate.judge(c, d)))
        c, d = self.results(0.6)
        self.assertTrue(all(r[2] is False for r in evaluate.judge(c, d)))
        d["A1"] = d["A1"][:4]
        self.assertIsNone(evaluate.judge(c, d)[0][2])                           # too few samples is no pass

    def test_sample_volume(self):
        s = samples.load()["fatigue"]
        v, L, dz = samples.waisted(s, s["end_diameter"])
        self.assertTrue(v.isValid())
        self.assertAlmostEqual(dz, math.sqrt(48 ** 2 - 45 ** 2), places=6)
        self.assertAlmostEqual(L, 15 + 2 * (dz + 25), places=6)


class TestTestEngineParts(unittest.TestCase):
    def test_crank_is_balanced(self):
        p = parts.load()
        v, g = parts.crank(p, parts.balance(p)).val(), p["eng"]
        rod = g["structure"]["rod_kg"] * (1 - g["structure"]["rod_small_end_share"]) * g["geometry"]["stroke"] / 2
        self.assertAlmostEqual(v.Volume() * parts.STEEL * v.Center().z + rod, 0, delta=1.0)     # kg mm
        self.assertAlmostEqual(v.Center().y * v.Volume() * parts.STEEL, 0, delta=0.05)

    def test_balance_shaft_weight(self):
        """Half disc outside the round body: m r = 2/3 rho w (R^3 - r^3)."""
        p = parts.load()
        for which in ("shaft_first", "shaft_second"):
            q = p[which]
            by_hand = 2 / 3 * parts.STEEL * parts.shaft_width(p, which) * (q["radius"] ** 3 - (q["body"] / 2) ** 3)
            self.assertAlmostEqual(by_hand / parts.shaft_moment(p, which), 1, delta=0.03)

    def test_flywheel_inertia(self):
        p = parts.load()
        d, w = p["flywheel"]["diameter"], p["flywheel"]["width"]
        full = 0.5 * parts.STEEL * math.pi * d ** 2 / 4 * w * (d / 2) ** 2 * 1e-6
        got = parts._inertia(parts.flywheel(p).val())[0] * 1e-6
        self.assertLess(got, full); self.assertGreater(got, 0.95 * full)


class TestBalanceGears(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = housing.load()

    def test_involute_tooth_thickness(self):
        """At the pitch circle a tooth and its gap share the pitch, less a quarter of the backlash per flank."""
        from shapely.geometry import Point, Polygon
        G = self.p["h"]["gears"]
        r = G["module"] * 40 / 2
        ring = Point(0, 0).buffer(r + 0.01, 512).difference(Point(0, 0).buffer(r - 0.01, 512))
        tooth = Polygon(housing.outline(40, G)).intersection(ring).area / 0.02 / 40
        self.assertAlmostEqual(tooth, math.pi * G["module"] / 2 - G["backlash"] / 2, delta=0.01)

    def test_teeth_mesh_through_a_turn(self):
        """With the calculated phases no two meshing gears overlap, and half a tooth of error makes them clash."""
        from shapely.affinity import rotate, translate
        from shapely.geometry import Polygon
        h = self.p["h"]
        t, G = h["train"], h["gears"]
        for a, b in t["chain"]:
            A, B = t[a], t[b]
            for d in (0.0, 1.3, 2.9, 4.4, 6.1, 7.7, 33.3):
                g = [translate(rotate(Polygon(housing.outline(q["teeth"], G, q["phase"])), d * q["ratio"], origin=(0, 0)), *q["at"]) for q in (A, B)]
                self.assertLess(g[0].intersection(g[1]).area, 0.02, (a, b, d))
                self.assertLess(g[0].distance(g[1]), 0.05, (a, b, d))
            wrong = rotate(g[1], 180 / B["teeth"], origin=B["at"])
            self.assertGreater(g[0].intersection(wrong).area, 1.0)

    def test_balance_shafts_cancel_piston(self):
        """Shaft weights, turned by the gear train, against the piston's exact motion: no side force, small rest."""
        p, t = self.p, self.p["h"]["train"]
        w = {n: parts.shaft_moment(p, f"shaft_{n}") for n in ("first", "second")}
        g, s = p["eng"]["geometry"], p["eng"]["structure"]
        r, L, m = g["stroke"] / 2, g["rod"], s["piston_assembly_kg"] + s["rod_kg"] * s["rod_small_end_share"]
        top = 0.0
        for d in range(0, 360, 5):
            a, e = math.radians(d), 1e-3
            x = lambda q: r * math.cos(q) + math.sqrt(L ** 2 - (r * math.sin(q)) ** 2)
            fz, fy = -m * (x(a + e) - 2 * x(a) + x(a - e)) / e ** 2, 0.0                    # per crank speed squared, kg mm
            for n in w:
                for sd in ("left", "right"):
                    k = t[f"{n}_{sd}"]["ratio"]
                    fz -= w[n] * k * k * math.cos(k * a); fy += w[n] * k * k * math.sin(k * a)  # weight down at top dead center
            self.assertAlmostEqual(fy, 0, places=9)
            top = max(top, abs(fz))
        self.assertLess(top, 0.02 * m * r)


class TestHeadJoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = head.load()

    def test_thread(self):
        t = joint.thread(self.p)                                   # M11x1.25: 72.1 for the coarse M11x1.5, more for the finer one
        self.assertAlmostEqual(t["area"], 75.8, delta=0.3)
        self.assertAlmostEqual(t["pitch_d"], 10.188, delta=0.001)

    def test_plain_rod_stiffness_bounds(self):
        H, k = joint.heights(self.p), joint.stiffness(self.p)["stud"]
        plain = lambda d: 206000 * math.pi / 4 * d * d / H["free"]
        self.assertLess(k, plain(9.5)); self.assertGreater(k, 0.9 * plain(9.0))

    def test_gasket_clears_studs_and_ring(self):
        g = joint.gasket(self.p).val()
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            s = joint.cylz(12.0, -5, 5, sx * 48.0, sy * 53.0).val()
            self.assertGreater(g.distance(s), 0.4)

    def test_studs_clear_carrier_and_followers(self):
        up = joint.washer(self.p).translate((0, 0, 72)).union(joint.nut(self.p).translate((0, 0, 92))).union(joint.stud(self.p).translate((0, 0, joint.heights(self.p)["bottom"] - self.p["fire"])))
        C = head.carrier(self.p).val()
        F = [head.put(self.p, head.follower(self.p, 0), n, x * self.p["vx"][n]).val() for n in head.SIDES for x in (1, -1)]
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            a = up.translate((sx * 48.0, sy * 53.0, 0)).val()
            self.assertGreater(a.distance(C), 3); self.assertGreater(min(a.distance(f) for f in F), 5)


class TestFluids(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = head.load()

    def test_viscosity_and_orifice(self):
        o = self.p["fl"]["oil"]
        self.assertAlmostEqual(fluids.viscosity(o, 40), o["visc_40"], places=6)
        self.assertAlmostEqual(fluids.viscosity(o, 100), o["visc_100"], places=6)
        self.assertLess(fluids.viscosity(o, 120), o["visc_100"])
        self.assertAlmostEqual(fluids.orifice({"discharge": 1.0, "density": 1000.0}, 10.0, 50.0), 47.12, places=2)       # 10 m/s through 78.5 mm2

    def test_meshes_lie_on_both_pitch_circles(self):
        t, G = self.p["h"]["train"], self.p["h"]["gears"]
        for m in fluids.meshes(self.p):
            for n in m["name"]:
                self.assertAlmostEqual(math.dist(m["at"], t[n]["at"]), G["module"] * t[n]["teeth"] / 2, places=3)

    def test_jet_aims_at_the_hole_in_the_piston(self):
        j = self.p["fl"]["jet"]
        ray = parts.cylz(1.0, -40, self.p["eng"]["geometry"]["compression_height"] + self.p["fea"]["piston"]["gallery"][2] + 1, *j["aim"])
        self.assertLess(sum(s.Volume() for s in ray.intersect(parts.piston(self.p)).solids().vals()), 1e-6)

    def test_jet_shares_no_space(self):
        v = fluids.jet(self.p).val()
        self.assertGreater(min(g for _, g in fluids.clashes(self.p)), 0.9)
        self.assertLess(sum(s.Volume() for s in v.intersect(housing.case(self.p).val()).Solids()), 1e-6)


class TestValveTrain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = head.load()

    def test_follower_gives_the_lift(self):
        """Turn the follower's pad by hand and measure how far its lowest point has gone down."""
        f, T = self.p["hd"]["follower"], self.p["hd"]["valve"]["length"]
        pu, pw = f["pivot"]
        for lift in (0.0, 2.0, 5.5, 10.5):
            a = float(valvetrain.follower(self.p["hd"], lift)[0])
            w = pw + (-pu) * math.sin(a) + (T + f["pad_radius"] - pw) * math.cos(a)
            self.assertAlmostEqual(T - (w - f["pad_radius"]), lift, places=9)

    def test_lobes_touch_the_roller(self):
        for n in ("intake", "exhaust"):
            self.assertLess(max(head_clash.lobe_fit(self.p, n)), 0.005)

    def test_mirrored_lobe_would_not_fit(self):
        q = valvetrain.polar
        try:
            valvetrain.polar = lambda *a: (lambda t: (t[0], t[1][::-1]))(q(*a))
            self.assertGreater(max(head_clash.lobe_fit(self.p, "intake")), 0.1)
        finally:
            valvetrain.polar = q

    def test_belt_path(self):
        """Open belt over the same wheels without the tensioner is the shortest path; ours is longer, tangent, and turns once in all."""
        b = valvetrain.belt(self.p)
        self.assertAlmostEqual(sum(b["wrap"]), 2 * math.pi, places=9)
        self.assertLess(b["off_tangent"], 1e-9)
        from shapely.geometry import MultiPoint, Point
        c = valvetrain.cams_at(self.p)
        hull = MultiPoint([(0, 0)]).buffer(b["rk"], 256).union(Point(c["intake"]).buffer(b["rc"], 256)).union(Point(c["exhaust"]).buffer(b["rc"], 256)).convex_hull.length
        self.assertGreater(b["length"], hull)
        self.assertLess(b["length"], hull + 30)

    def test_spring_rate(self):
        s = valvetrain.spring(self.p)
        self.assertAlmostEqual(s["rate"], 80000 * 4.1 ** 4 / (8 * 24.5 ** 3 * 4), places=9)

    def test_head_water_has_two_spaces(self):
        self.assertEqual(len(head.water(self.p, passages=False).solids().vals()), 2)      # joined only by the small passages
        self.assertEqual(len(head.water(self.p).solids().vals()), 1)

    def test_carrier_holes_do_not_meet(self):
        ends = [head.tapped(head.CORE["M6"], (sx * 65.0, a, b), (-sx, 0, 0), 14.0).val() for n in head.SIDES for sx in (1, -1) for a, b in head.plate_bolts(self.p, n)]
        z = self.p["hd"]["carrier"]["top"]
        for x, y in head.lid_bolts(self.p):
            lid = head.tapped(head.CORE["M6"], (x, y, z), (0, 0, -1), 14.0).val()
            self.assertGreater(min(lid.distance(e) for e in ends), 1.5)

    def test_outer_water_has_one_way_round(self):
        cut = head.water(self.p, passages=False).intersect(head.box(-60, -27, 4.9, 5.1, 0, 38))                          # through the wall beside the spark plug
        self.assertEqual(sum(s.Volume() for s in cut.solids().vals()), 0)
        flow = head.outer_flow(self.p)
        for f in flow.values():                                    # same flow through every cut
            self.assertAlmostEqual(f["speed"] * f["area"] * 0.06, self.p["hd"]["water"]["outer_flow"], places=6)




class TestWaves(unittest.TestCase):
    def pipe(self, L=1.0, cell=0.005, **kw):
        return waves.Pipe([(0, 1e-3), (L, 1e-3)], cell, 1e5, 300.0, 1.4, 300.0, 0.0, 0.0, **kw)

    def test_sound_travels_at_the_speed_of_sound(self):
        q = self.pipe()
        q.U[0][:10] *= 1.01 ** (1 / 1.4); q.U[2][:10] *= 1.01                                   # a small pulse at the closed end
        t, c = 0.0, math.sqrt(1.4 * 287 * 300)
        while t < 0.8 / c:
            dt = 0.5 * q.dx / q.fastest()
            q.step(dt, (0.0, 0.0), 1e5, 300.0); t += dt
        self.assertAlmostEqual(q.dx * (int(np.argmax(q.prim()[2])) + 0.5), 0.8 + 0.02, delta=0.03)

    def test_closed_pipe_rings_at_its_quarter_wave(self):
        q = self.pipe(0.5)
        q.U[2] *= 1.02
        t, seen, c = 0.0, [], math.sqrt(1.4 * 287 * 300)
        while t < 0.04:
            dt = 0.5 * q.dx / q.fastest()
            q.step(dt, (0.0, 0.0), 1e5, 300.0); t += dt
            seen.append((t, float(q.prim()[2][0]) - 1e5))
        up = [a[0] for a, b in zip(seen, seen[1:]) if a[1] < 0 <= b[1]]
        self.assertAlmostEqual((up[-1] - up[0]) / (len(up) - 1), 4 * 0.5 / c, delta=0.03 * 2 / c)

    def test_shock_tube(self):
        """Sod's problem: density on the plateau behind the shock is 0.2656, pressure 0.3031 of the high side."""
        q = self.pipe(cell=0.0025)
        n = q.n // 2
        q.U = np.array([np.r_[np.full(n, 1.0), np.full(q.n - n, 0.125)], np.zeros(q.n), np.r_[np.full(n, 1e5), np.full(q.n - n, 1e4)] / 0.4])
        t = 0.0
        while t < 0.2 / math.sqrt(1e5):
            dt = min(0.5 * q.dx / q.fastest(), 0.2 / math.sqrt(1e5) - t + 1e-12)
            q.step(dt, (0.0, 0.0), 1e4, 1e4 / 0.125 / 287); t += dt
        r, u, p = q.prim()
        i = int(0.76 * q.n)
        self.assertAlmostEqual(r[i], 0.2656, delta=0.004); self.assertAlmostEqual(p[i] / 1e5, 0.3031, delta=0.003); self.assertAlmostEqual(u[i] / math.sqrt(1e5), 0.9275, delta=0.01)

    def test_mass_is_kept(self):
        q = self.pipe(0.3)
        start, out, put = float(q.U[0].sum() * q.dx * 1e-3), 0.0, 0.0
        for k in range(400):
            dt = 0.5 * q.dx / q.fastest()
            m = 0.05 if k < 100 else 0.0
            mo, _ = q.step(dt, (m, m * 1005 * 400), 1e5, 300.0)
            out += mo * dt; put += m * dt
        self.assertAlmostEqual(float(q.U[0].sum() * q.dx * 1e-3), start + put - out, places=12)

    def test_steady_pressures_give_the_cylinder_model(self):
        cyl = waves.C.Cylinder(waves.C.load())
        a = cyl.run(4000, 2.19e5, 1.75e5, 19, -30, 0.0, cycles=5)
        b = waves.simulate(cyl, 4000, 2.19e5, 1.75e5, 19, -30, None, cycles=5)
        for k in ("m_in", "work", "pmax", "T_ex"):
            self.assertAlmostEqual(b[k] / a[k], 1.0, delta=0.01)


class TestGas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = gas.load()

    def test_valve_passes_what_it_was_opened_for(self):
        flow, T, up = 0.05, 900.0, 1.8e5
        a = gas.throat(self.p, flow, T, up)
        self.assertAlmostEqual(gas.opening(self.p, gas.angle(self.p, a)), a, places=6)
        self.assertAlmostEqual(waves.nozzle(up, T, 1.04e5, a / 1e6), flow, places=9)

    def test_tank_volumes(self):
        inside = gas._vessel(132.5, 600.0).val().Volume() / 1e6
        self.assertAlmostEqual(gas.litres(self.p)["exhaust"], inside, places=2)

    def test_no_wall_open_between_injector_and_tubes(self):
        w, d = gas.adapter_way(self.p), head.port_bore(self.p, "intake")
        x = self.p["vx"]["intake"]
        bore = gas.bar((x, *w["face"]), (x, *w["bend"]), d).union(gas.bar((x, *w["bend"]), (x, *w["end"]), d)).val()
        self.assertGreater(bore.distance(gas.inj_space(self.p, self.p["g"]["adapter"]["injector_gap"]).val()), 2.0)

    def test_screws_can_be_reached(self):
        c = gas.collector(self.p)
        for x, z in head.FLANGE["exhaust"]:
            tool = gas.bar((x, -90.01, z), (x, -170.0, z), 14.0)
            self.assertEqual(sum(s.Volume() for s in c.intersect(tool).solids().vals()), 0)


class TestCars(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sedan, cls.coupe = cars.load("sedan"), cars.load("supercar")

    def test_grip_limited_launch(self):
        """With endless power, no drag and all-wheel drive, the car pulls 0.97 of its grip."""
        c = copy.deepcopy(self.sedan)
        c["drive"].update(input_max_nm=1e6, motor_nm=1e6, motor_kw=1e6, combined_max_kw=1e6, torque_build_s=1e-6, shift_s=0.0)
        c["air"].update(cda=0.0, cla=0.0); c["tire"]["rolling"] = 0.0
        self.assertAlmostEqual(cars.run_up(c, [20.0])[20.0], 20 * 1.04 / (0.97 * 1.2 * cars.G), delta=0.06)

    def test_stop_without_air(self):
        c = copy.deepcopy(self.sedan)
        c["air"].update(cda=0.0, cla=0.0)
        self.assertAlmostEqual(cars.stop_m(c, 100), (100 / 3.6) ** 2 / (2 * 0.95 * 1.2 * cars.G), delta=0.1)

    def test_launch_model_against_production_cars(self):
        for who, what, published, model in cars.rivals(self.sedan, self.coupe):
            self.assertLess(abs(model / published - 1), 0.10, f"{who}, {what}")

    def test_front_motors_stop_at_their_top_speed(self):
        d = self.coupe["drive"]
        u = d["front_motor_rpm_max"] * math.pi / 30 / d["front_ratio"] * cars.radius(self.coupe["tire"]["front"])
        self.assertGreater(cars.push(self.coupe, u * 0.99, 7)[1], 0)
        self.assertEqual(cars.push(self.coupe, u * 1.01, 7)[1], 0)

    def test_battery_limits_the_motors(self):
        c, u = self.coupe, 50.0
        rear, front = cars.push(c, u, 3)
        q = copy.deepcopy(c); q["battery"]["power_kw"] = 0.0
        r0, f0 = cars.push(q, u, 3)
        self.assertEqual(f0, 0)
        self.assertLessEqual((front + rear - r0) * u, 265e3)

    def test_tank_volume(self):
        self.assertAlmostEqual(cars.tank_litres({"fuel": dict(profile=[[0, 0], [100, 0], [100, 200], [0, 200]], half_width=500, usable_share=1.0)}), 20.0, places=9)


class TestStand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = stand.load()

    def test_burst_energy_adds_up(self):
        b = stand.burst(self.p)
        w = b["rpm"] * math.pi / 30
        self.assertAlmostEqual(b["total"], 0.5 * b["J"] * w * w, places=3)
        about_own = b["J"] - b["mass"] * (b["speed"] / w) ** 2          # parallel axes
        self.assertAlmostEqual(b["spin"], 0.5 * about_own * w * w, delta=0.02 * b["total"])
        self.assertAlmostEqual(b["e1"] + b["e2"], 0.5 * b["piece"] * b["speed"] ** 2, places=3)

    def test_ring_touches_no_rod(self):
        r, q = self.p["s"]["ring"], self.p["s"]["plates"]
        self.assertGreaterEqual(q["rod_circle"] - q["spacer"] / 2, r["inside"] / 2 + r["wall"])

    def test_foot_bolts_sit_on_slots(self):
        b = self.p["s"]["bed"]
        for q in (stand.mount(self.p), stand.saddle(self.p)):
            hole = q.faces("<Z").val()
            for w in hole.innerWires():
                y = w.BoundingBox().center.y
                self.assertAlmostEqual(y / b["slot_pitch"], round(y / b["slot_pitch"]), places=3)

    def test_bracket_bolts_clear_the_ribs(self):
        m = self.p["s"]["mount"]
        v = stand.mount(self.p).val()
        for w in stand.mount(self.p).faces("<Z").val().innerWires():
            c = w.BoundingBox().center
            washer = stand.cylz(30.0, m["base"][0] + self.p["s"]["bed"]["top"] + 0.1, m["base"][0] + self.p["s"]["bed"]["top"] + 20, c.x, c.y)
            self.assertLess(sum(x.Volume() for x in washer.intersect(stand.mount(self.p)).solids().vals()), 1.0)


if __name__ == "__main__":
    unittest.main()
