"""Controlled mathematical inputs for the post-processing functions."""

from pathlib import Path
import unittest

import numpy as np

from respiraflow.benchmark import load_config
from respiraflow.foam import read_field, read_list
from respiraflow.measure import converged, flow_imbalance, residual_history
from respiraflow.mesh import Mesh, inlet_profile


class MeasureTests(unittest.TestCase):
    def test_quadrature_and_parabolic_face_mean(self):
        config = load_config(Path('configs/phase1.json'))
        r = config.radius_m / 2
        # The square is oriented upstream and E[x² + y²] = 2r²/3.
        points = np.array([[-r, -r, 0], [-r, r, 0], [r, r, 0], [r, -r, 0]])
        mesh = Mesh(points, np.array([[0, 1, 2, 3]]), np.array([0]), np.array([]), {'inlet': slice(0, 1)})
        speed, area = inlet_profile(mesh, config)
        self.assertAlmostEqual(area[0], 4 * r**2)
        self.assertAlmostEqual(speed[0], 5 / 6)

    def test_parse_ascii_field_shapes(self):
        np.testing.assert_array_equal(read_field('internalField uniform (1 2 3);', 'internalField', 2, 3),
                                      [[1, 2, 3], [1, 2, 3]])
        np.testing.assert_allclose(read_field('value nonuniform List<scalar> 2 (1e-4 -3e-4);', 'value', 2),
                                   [1e-4, -3e-4])
        with self.assertRaises(ValueError):
            read_list('2 (1)')

    def test_flow_imbalance_constant_density(self):
        self.assertAlmostEqual(flow_imbalance(2e-4, 1.99e-4), 0.5)
        with self.assertRaises(ValueError):
            flow_imbalance(0, 1)

    def test_residual_requires_all_fields_and_a_convergence_stop(self):
        text = ('Time = 1s\n'
                'smoothSolver: Solving for Ux, Initial residual = 1e-8\n'
                'smoothSolver: Solving for Uy, Initial residual = 2e-8\n'
                'smoothSolver: Solving for Uz, Initial residual = 3e-8\n'
                'GAMG: Solving for p, Initial residual = 4e-8\n'
                'GAMG: Solving for p, Initial residual = 3e-9\n')
        history = residual_history(text)
        self.assertEqual(history[0]['p'], 4e-8)
        self.assertFalse(converged(text, history, 1e-7, 1))
        stop = text + 'SIMPLE solution converged in 1 iterations\n'
        self.assertFalse(converged(stop, history, 1e-9, 1))
        self.assertFalse(converged(stop, history, 1e-7, 2))
        self.assertTrue(converged(stop, history, 1e-7, 1))
