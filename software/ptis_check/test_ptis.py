# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for the powertrain interface: python3 -m unittest -v"""
import copy
import os
import tomllib
import unittest

import engine_model as em
import ptis_check as pc

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


class TestCheck(unittest.TestCase):
    def setUp(self):
        self.ptis, self.bmis = load(pc.DEFAULT_PTIS), load(pc.DEFAULT_BMIS)
        self.good = load(os.path.join(HERE, "examples", "example_v8.toml"))

    def errors(self, eng):
        return pc.check(eng, self.ptis, self.bmis)[0]

    def test_example_conforms(self):
        self.assertEqual(self.errors(self.good), [])

    def test_mistakes_fail(self):
        errs = self.errors(load(os.path.join(HERE, "examples", "example_v8_with_mistakes.toml")))
        self.assertEqual(len(errs), 7, errs)

    def test_part_may_span_zones_but_not_leave_them(self):
        z = [{"min": [0, 0, 0], "max": [1, 2, 2]}, {"min": [1, 0, 0], "max": [2, 1, 2]}]
        self.assertTrue(pc.covered({"min": [0, 0, 0], "max": [2, 1, 2]}, z))
        self.assertFalse(pc.covered({"min": [0, 0, 0], "max": [2, 1.5, 2]}, z))

    def test_mount_load_by_hand(self):
        case = [{"name": "1 g", "kind": "crash", "accel": [0, 0, 1]}]
        # center of gravity on the engine mounts: each carries half the weight
        self.assertAlmostEqual(pc.mount_loads(self.ptis, case, 400, -200)["1 g"], 200 * pc.G)
        case[0]["kind"] = "service"     # plus 1050 Nm x 5 over 0.6 m
        self.assertAlmostEqual(pc.mount_loads(self.ptis, case, 400, -200)["1 g"], 200 * pc.G + 8750)

    def test_performance_adds_up(self):
        p = self.ptis["performance"]
        self.assertGreaterEqual(p["engine_power_min_kw"] + p["motor_power_kw"], p["combined_power_kw"])
        self.assertGreaterEqual(p["engine_torque_nm"][0] + p["motor_torque_nm"], p["combined_torque_nm"])

    def test_layout_is_consistent(self):
        z = self.ptis
        for g in z["gearbox_envelope"]:
            for other in z["engine_envelope"] + z["engine_keepout"]:
                self.assertFalse(pc.overlap(g, other), (g["name"], other["name"]))
        for x, y, h in z["exhaust"]["flange_centers"]:       # an 89 mm pipe ends inside its corridor
            pipe = {"min": [x - 20, y - 44.5, h - 44.5], "max": [x, y + 44.5, h + 44.5]}
            self.assertTrue(pc.covered(pipe, z["engine_envelope"]))
        for m in z["mount"][:2]:
            for k in z["engine_keepout"]:
                self.assertFalse(all(k["min"][i] <= m["point"][i] <= k["max"][i] for i in range(3)), k["name"])

    def test_flange_fits_one_way_only(self):
        f = self.ptis["flange"]
        def pattern(turn, flip=1):
            return sorted(round((flip * a + turn) % 360, 3) for a in f["bolt_angles_deg"])
        a, b = f["dowel_angles_deg"]
        self.assertNotAlmostEqual((b - a) % 360, 180)
        self.assertFalse(any(pattern(t) == pattern(0) for t in range(1, 360)))
        self.assertLess(f["bolt_circle_mm"] + 18, f["outer_diameter_max_mm"])


class TestController(unittest.TestCase):
    def setUp(self):
        self.c, self.n = em.EngineController(900), 0
        self.c.set_enable(True)
        self.send(em.START)
        self.send(em.RUN, 500)

    def send(self, mode, torque=0.0, dt=10):
        self.c.advance(dt)
        ok = self.c.receive(em.command_frame(self.n, mode, torque))
        self.n += 1
        return ok

    def test_runs_and_limits_torque(self):
        self.assertEqual(self.c.torque, 500)
        self.send(em.RUN, 1000)
        self.assertEqual(self.c.torque, 900)

    def test_bad_crc_and_repeated_counter_ignored(self):
        bad = bytearray(em.command_frame(self.n, em.RUN, 800))
        bad[1] ^= 1
        self.assertFalse(self.c.receive(bytes(bad)))
        self.assertFalse(self.c.receive(em.command_frame(self.n - 1, em.RUN, 800)))
        self.assertEqual(self.c.torque, 500)

    def test_timeout_then_recovery(self):
        self.c.advance(49)
        self.assertEqual(self.c.torque, 500)
        self.c.advance(1)
        self.assertEqual((self.c.torque, self.c.fuel_on), (0, True))
        self.send(em.RUN, 300)
        self.assertEqual(self.c.torque, 0)
        self.send(em.RUN, 300)
        self.assertEqual(self.c.torque, 300)

    def test_long_timeout_latches_fault(self):
        self.c.advance(250)
        self.assertFalse(self.c.fuel_on)
        self.send(em.RUN, 300); self.send(em.RUN, 300)
        self.assertEqual(self.c.state, em.S_FAULT)
        self.send(em.OFF); self.send(em.START); self.send(em.RUN, 300)
        self.assertEqual(self.c.torque, 300)

    def test_enable_wire_beats_the_bus(self):
        self.c.set_enable(False)
        self.assertFalse(self.c.fuel_on)
        self.send(em.RUN, 300)
        self.assertEqual(self.c.torque, 0)
        self.c.set_enable(True)
        self.send(em.RUN, 300)
        self.assertFalse(self.c.fuel_on)

    def test_dbc_matches_model(self):
        try:
            import cantools
        except ImportError:
            self.skipTest("cantools not installed")
        db = cantools.database.load_file(os.path.join(HERE, "ptis_powertrain.dbc"))
        m = db.get_message_by_name("HCM_EngineCommand")
        d = m.decode(em.command_frame(5, em.RUN, -120.5, 2500, True), decode_choices=False)
        self.assertEqual((m.frame_id, d["Counter"], d["Mode"], d["TorqueRequest"], d["SpeedTarget"], d["CatalystHeating"]),
                         (em.COMMAND_ID, 5, em.RUN, -120.5, 2500, 1))


if __name__ == "__main__":
    unittest.main()
