# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tests for the BMIS lamp reference model: python3 -m unittest discover software/bmis_lamp"""
import os
import unittest

import lamp_model as lm

REAR = 0x320
HERE = os.path.dirname(os.path.abspath(__file__))


class TestLampModel(unittest.TestCase):
    def setUp(self):
        self.m = lm.LampModule(lm.TAIL | lm.STOP | lm.TURN_LEFT, REAR)  # left rear combination lamp

    def run_frames(self, functions, start_ms=0, n=5, period=20, first_counter=0):
        for i in range(n):
            self.assertTrue(self.m.receive(lm.make_frame(first_counter + i, functions, REAR), start_ms + i * period))
        return start_ms + (n - 1) * period

    def test_crc_known_value(self):
        # SAE J1850 CRC-8 check value for the ASCII string "123456789"
        self.assertEqual(lm.crc8_j1850(b"123456789"), 0x4B)

    def test_failsafe_at_power_up(self):
        self.assertEqual(self.m.lit(0, safe_line=False), lm.TAIL)
        self.assertEqual(self.m.lit(0, safe_line=True), lm.TAIL | lm.STOP)

    def test_normal_command(self):
        t = self.run_frames(lm.TAIL | lm.STOP | lm.REVERSE)
        self.assertEqual(self.m.lit(t, False), lm.TAIL | lm.STOP)   # carries no reverse lamp

    def test_bad_crc_ignored(self):
        t = self.run_frames(lm.TAIL)
        f = bytearray(lm.make_frame(5, lm.STOP, REAR)); f[2] ^= lm.STOP   # corrupt after CRC
        self.assertFalse(self.m.receive(bytes(f), t + 20))
        self.assertEqual(self.m.lit(t + 20, False), lm.TAIL)

    def test_wrong_data_id_rejected(self):
        self.assertFalse(self.m.receive(lm.make_frame(0, lm.STOP, 0x310), 0))   # a front frame

    def test_counter_jump_rejected_then_resyncs(self):
        t = self.run_frames(lm.TAIL)                       # counters 0..4
        self.assertFalse(self.m.receive(lm.make_frame(9, lm.STOP, REAR), t + 20))
        self.assertTrue(self.m.receive(lm.make_frame(10, lm.STOP, REAR), t + 40))
        self.assertEqual(self.m.lit(t + 40, False), lm.STOP & self.m.carries)

    def test_timeout_enters_failsafe_and_safe_line_drives_stop(self):
        t = self.run_frames(lm.TAIL | lm.TURN_LEFT)
        self.assertEqual(self.m.lit(t + 200, False), lm.TAIL | lm.TURN_LEFT)   # at the limit: still commanded
        self.assertEqual(self.m.lit(t + 201, False), lm.TAIL)                 # turn off, tail steady
        self.assertEqual(self.m.lit(t + 300, True), lm.TAIL | lm.STOP)        # brake pressed: hard-wired stop

    def test_recovery_needs_two_frames(self):
        t = self.run_frames(lm.TAIL)
        t += 500
        self.m.lit(t, False)                                                   # timed out
        self.assertTrue(self.m.receive(lm.make_frame(5, lm.STOP, REAR), t))
        self.assertEqual(self.m.lit(t, False), lm.TAIL)                       # still fail-safe
        self.assertTrue(self.m.receive(lm.make_frame(6, lm.STOP, REAR), t + 20))
        self.assertEqual(self.m.lit(t + 20, False), lm.STOP)

    def test_dbc_matches_model(self):
        try:
            import cantools
        except ImportError:
            self.skipTest("cantools not installed")
        db = cantools.database.load_file(os.path.join(HERE, "bmis_lamp.dbc"))
        rear = db.get_message_by_name("BMIS_LAMP_CMD_REAR")
        self.assertEqual(rear.frame_id, REAR)
        d = rear.decode(lm.make_frame(3, lm.TAIL | lm.STOP | lm.TURN_RIGHT, REAR))
        self.assertEqual((d["Counter"], d["Tail"], d["Stop"], d["TurnRight"], d["TurnLeft"], d["Reverse"]), (3, 1, 1, 1, 0, 0))
        front = db.get_message_by_name("BMIS_LAMP_CMD_FRONT")
        d = front.decode(lm.make_frame(0, lm.LOW_BEAM | lm.TURN_LEFT, 0x310))
        self.assertEqual((d["LowBeam"], d["TurnLeft"], d["HighBeam"]), (1, 1, 0))


if __name__ == "__main__":
    unittest.main()
