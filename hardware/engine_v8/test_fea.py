# SPDX-License-Identifier: AGPL-3.0-or-later
"""Known answers for the finite-element code: python3 -m unittest test_fea"""
import unittest

import numpy as np
import skfem as fem

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fea  # noqa: E402

MAT = dict(E=200000.0, nu=0.3, alpha=12e-6, conductivity=40.0)


def box(lx=10.0, ly=10.0, lz=40.0):
    m = fem.MeshTet.init_tensor(np.linspace(0, lx, 4), np.linspace(0, ly, 4), np.linspace(0, lz, 9))
    return fea.Part(m, MAT)


class Bar(unittest.TestCase):
    def setUp(self):
        self.p = box()
        x, y, z = self.p.mid
        self.bottom, self.top = self.p.facets(z < 1e-9), self.p.facets(z > 40 - 1e-9)
        self.fix = [(self.p.facets(x < 1e-9), 0), (self.p.facets(y < 1e-9), 1), (self.bottom, 2)]

    def test_heat_through_a_slab(self):
        T = self.p.heat([(self.top, 1000.0, 1000.0), (self.bottom, 5000.0, 100.0)])
        q = 900 / (1 / 1000 + 0.040 / 40 + 1 / 5000)          # W/m2
        self.assertAlmostEqual(self.p.into[0], q * 1e-4, places=6)
        self.assertAlmostEqual(T[self.p.Vt.nodal_dofs[0]].max(), 1000 - q / 1000, places=4)
        self.assertAlmostEqual(sum(self.p.into), 0, places=8)

    def test_a_given_heat_flow_leaves_through_the_other_side(self):
        self.p.heat([(self.bottom, 5000.0, 100.0)], [(self.top, 50.0)])
        self.assertAlmostEqual(self.p.into[0], -50.0, places=6)

    def test_pulled_bar(self):
        self.p.elastic([], self.fix)
        u = self.p.displace(self.p.pressure(self.top, -100.0))
        self.assertAlmostEqual(u[self.p.Vu.nodal_dofs[2]].max(), 100 / 200000 * 40, places=8)
        self.assertTrue(np.allclose(fea.mises(self.p.stress(u, False)), 100, atol=1e-6))

    def test_push_equals_pressure(self):
        self.p.elastic([], self.fix)
        a, b = self.p.pressure(self.top, 100.0), self.p.push(self.top, [0, 0, -100.0 * 100])
        self.assertTrue(np.allclose(a, b, atol=1e-6))

    def test_heated_bar_free_and_held(self):
        self.p.heat([(self.top, 1000.0, 220.0), (self.bottom, 1000.0, 220.0)])
        self.p.elastic([], self.fix)
        u = self.p.displace(self.p.thermal_load())
        self.assertAlmostEqual(u[self.p.Vu.nodal_dofs[2]].max(), 12e-6 * 200 * 40, places=8)
        self.assertLess(np.abs(self.p.stress(u, True)).max(), 1e-5)
        self.p.elastic([], self.fix + [(self.top, 2)])
        s = self.p.stress(self.p.displace(self.p.thermal_load()), True)
        self.assertTrue(np.allclose(s[2, 2], -200000 * 12e-6 * 200, atol=1e-5))


if __name__ == "__main__":
    unittest.main()
