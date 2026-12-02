"""Check the radius perturbation and sensitivity comparison conventions."""

from dataclasses import replace
import math
from pathlib import Path
import unittest

import numpy as np

from respiraflow.phase4 import OUTPUTS, RefinedTrachea, comparison, perturb_radius
from respiraflow.trachea import Trachea


class Phase4Test(unittest.TestCase):
    def setUp(self):
        self.base = Trachea.load(Path('configs/phase2.json'))

    def test_perturbation_changes_only_radius_and_derived_area(self):
        for change in (-.01, .01):
            cfg = perturb_radius(self.base, change)
            self.assertEqual(replace(cfg, minimum_area_ratio=self.base.minimum_area_ratio), self.base)
            radius = cfg.radius(cfg.sections[1], 'stenotic')
            self.assertAlmostEqual(radius / self.base.minimum_radius_m, 1 + change)
            area = math.pi * radius**2
            self.assertAlmostEqual(area / (math.pi * self.base.minimum_radius_m**2), (1 + change)**2)

    def test_graded_grid_places_all_measurement_stations_on_faces(self):
        cfg = RefinedTrachea(**{**vars(self.base), 'mesh': [7, 4, 120]}, axial_divisions=[32, 8, 32, 16, 32])
        stations = cfg.axial_stations
        self.assertEqual(len(stations), 121)
        self.assertTrue(np.all(np.diff(stations) > 0))
        np.testing.assert_allclose(stations[[32, 40, 56, 72, 88]], [.07, .09, .10, .11, .14])

    def test_comparison_preserves_direction_and_excludes_unaccepted_pairs(self):
        base = dict.fromkeys(OUTPUTS, 4) | {'accepted': True, 'solver_build': '14'}
        variant = dict.fromkeys(OUTPUTS, 3) | {'accepted': True, 'solver_build': '14'}
        self.assertEqual(comparison(base, variant), dict.fromkeys(OUTPUTS, (-1, -25)))
        self.assertEqual(comparison(base, variant | {'accepted': False}), {})
        self.assertEqual(comparison(base, variant | {'solver_build': 'other'}), {})
