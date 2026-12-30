# SPDX-License-Identifier: AGPL-3.0-or-later
"""Known-answer tests for the design calculations: python3 -m unittest -v"""
import math
import os
import sys
import tomllib
import unittest

import numpy as np

HW = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for d in ("cooling", "safety_cell", "engine_v8", "brakes", "gearbox", "suspension"):
    sys.path.insert(0, os.path.join(HW, d))
import brakes, cooling, cylinder, engine, gearbox, safety_cell, suspension  # noqa: E402,E401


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


if __name__ == "__main__":
    unittest.main()
