"""Focused geometry tests for the Phase 2 cosine narrowing."""

from pathlib import Path
import unittest

import numpy as np

from respiraflow.trachea import Trachea


class TracheaTest(unittest.TestCase):
    def setUp(self):
        self.config = Trachea.load(Path('configs/phase2.json'))

    def test_throat_area_and_symmetry(self):
        cfg = self.config
        throat = cfg.sections[1]
        z = np.linspace(cfg.stenosis_start_m, cfg.stenosis_end_m, 101)
        radii = cfg.radius(z, 'stenotic')
        self.assertAlmostEqual((radii.min() / cfg.radius_m)**2, cfg.minimum_area_ratio)
        self.assertAlmostEqual(z[np.argmin(radii)], throat)
        np.testing.assert_allclose(radii, radii[::-1], rtol=0, atol=1e-14)
        np.testing.assert_array_equal(cfg.radius(z, 'normal'), np.full(z.shape, cfg.radius_m))

    def test_stenosis_joins_straight_wall_with_zero_slope(self):
        cfg = self.config
        step = 1e-7
        for bound, direction in ((cfg.stenosis_start_m, 1), (cfg.stenosis_end_m, -1)):
            radii = cfg.radius(bound + direction * step * np.array([-1, 0, 1]), 'stenotic')
            np.testing.assert_array_equal(radii[:2], np.full(2, cfg.radius_m))
            self.assertLess(abs(radii[2] - radii[1]) / step, 1e-5)
