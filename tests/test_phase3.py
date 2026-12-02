"""Check the geometry and controlled comparisons in the Phase 3 matrix."""

import math
from pathlib import Path
import unittest

import numpy as np

from respiraflow.phase3 import design, read_json, verify_geometry
from respiraflow.trachea import Trachea


class Phase3DesignTest(unittest.TestCase):
    def setUp(self):
        self.base = Trachea.load(Path('configs/phase2.json'))
        self.cases, self.groups = design(self.base, read_json(Path('configs/phase3.json')))

    def test_area_and_length_geometry(self):
        self.assertEqual(len(self.cases), 9)
        for case in self.cases.values():
            verify_geometry(case)
            self.assertEqual(case.config.sections, self.base.sections)
        for reduction, name in self.groups['area']:
            cfg = self.cases[name].config
            self.assertAlmostEqual(cfg.radius(cfg.sections[1], 'stenotic')**2 / cfg.radius_m**2,
                                   1 - reduction)
        for length, name in self.groups['length']:
            cfg = self.cases[name].config
            self.assertAlmostEqual(cfg.stenosis_end_m - cfg.stenosis_start_m, length)
            self.assertAlmostEqual(cfg.radius(cfg.stenosis_start_m, 'stenotic'), cfg.radius_m)
            self.assertAlmostEqual(cfg.radius(cfg.stenosis_end_m, 'stenotic'), cfg.radius_m)

    def test_eccentric_area_and_offset(self):
        eccentric = self.cases['eccentric']
        symmetric = self.cases['baseline']
        z = np.linspace(0, self.base.length_m, 201)
        theta = np.linspace(0, 2 * np.pi, 360, endpoint=False)
        radius = eccentric.config.radius(z, eccentric.geometry)[:, None]
        x = eccentric.offset(z)[:, None] + radius * np.cos(theta)
        y = radius * np.sin(theta)
        area = .5 * np.sum(x * np.roll(y, -1, axis=1) - y * np.roll(x, -1, axis=1), axis=1)
        np.testing.assert_allclose(area / area[0],
                                   (symmetric.config.radius(z, symmetric.geometry) / self.base.radius_m)**2)
        np.testing.assert_allclose(eccentric.offset([0, self.base.length_m]), 0, atol=1e-14)
        self.assertTrue(math.isclose(eccentric.offset(self.base.sections[1]),
                                     self.base.radius_m - self.base.minimum_radius_m))
