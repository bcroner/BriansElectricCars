# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for bmis_check: python3 -m unittest discover software/bmis_check"""
import copy
import os
import tomllib
import unittest

import bmis_check as bc

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


class TestBMIS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bmis = load(bc.DEFAULT_BMIS)
        cls.good = load(os.path.join(HERE, "examples", "aurora_suv.toml"))

    def errors(self, body):
        return bc.check(body, self.bmis).errors

    def test_hardpoints_mirror(self):
        names = {g["name"]: g for g in self.bmis["group"]}
        for n, g in names.items():
            if n.endswith("_left"):
                right = names[n[:-5] + "_right"]
                mirrored = sorted((x, -y, z) for x, y, z in g["points"])
                self.assertEqual(mirrored, sorted(tuple(p) for p in right["points"]), n)
        self.assertEqual(sum(len(g["points"]) for g in self.bmis["group"]), 66)

    def test_old_bmis_version_refused(self):
        body = copy.deepcopy(self.good)
        body["bmis_version"] = "0.2"
        self.assertTrue(any("accepts" in e for e in self.errors(body)))

    def test_example_conforms(self):
        self.assertEqual(self.errors(self.good), [])

    def test_mistakes_example_fails(self):
        errs = self.errors(load(os.path.join(HERE, "examples", "aurora_with_mistakes.toml")))
        self.assertEqual(len(errs), 8, errs)

    def test_mount_overload(self):
        bmis = copy.deepcopy(self.bmis)
        bmis["fasteners"]["M8"]["crash_shear"] = 300.0      # a weak insert
        errs = bc.check(self.good, bmis).errors
        self.assertTrue(any("hood_outer" in e and "crash: frontal" in e for e in errs), errs)

    def test_vehicle_cog(self):
        body = copy.deepcopy(self.good)
        body["other_mass"].append({"what": "roof box", "mass_kg": 150.0, "cog": [1700.0, 0.0, 1500.0]})
        errs = self.errors(body)
        self.assertTrue(any("body module mass" in e for e in errs), errs)
        self.assertTrue(any("vehicle center of gravity" in e for e in errs), errs)

    def test_lamp_outboard(self):
        body = copy.deepcopy(self.good)
        for l in body["lamp"]:
            if l["function"] == "tail":
                l["center"][1] = 300.0 if l["center"][1] > 0 else -300.0
        self.assertTrue(any("tail outer edge" in e for e in self.errors(body)))

    def test_range_physics(self):
        a = bc.range_miles(self.bmis, 205.0, 0.95, 0.009)
        self.assertLess(bc.range_miles(self.bmis, 205.0, 1.10, 0.009), a)   # more drag, less range
        self.assertLess(bc.range_miles(self.bmis, 300.0, 0.95, 0.009), a)   # more mass, less range
        self.assertTrue(50 < a < 110, a)                                     # 30 kWh usable at a steady 65 mph
        f = bc.fuel_range_miles(self.bmis, 205.0, 0.95, 0.009)
        mpg = f / (self.bmis["base"]["fuel_tank_l"] / 3.785)
        self.assertTrue(15 < mpg < 30, mpg)                                  # plausible for a V8 SUV at 65 mph

    def test_hybrid_heat_and_cooling(self):
        body = copy.deepcopy(self.good)
        body["hood_material_temp_c"] = 90       # an ordinary plastic hood skin
        body["exhaust_finisher_temp_c"] = 200
        del body["cooling_inlet_open_area_m2"]
        errs = self.errors(body)
        for what in ("hood outer", "exhaust finishers", "cooling inlet"):
            self.assertTrue(any(what in e for e in errs), (what, errs))


if __name__ == "__main__":
    unittest.main()
