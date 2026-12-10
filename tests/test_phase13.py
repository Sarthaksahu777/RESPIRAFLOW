"""Case 03 field regression tests that require no patient inputs."""
from importlib.util import find_spec
import unittest

import numpy as np

from respiraflow.foam import patch_body, read_field


class NativeFieldTests(unittest.TestCase):
    def test_extract_written_velocity_after_nested_flow_function(self):
        values = """
        inlet
        {
            type flowRateInletVelocity;
            volumetricFlowRate { type constant; value 0.0001; }
            value nonuniform List<vector> 2 ((0 0 -1) (0 0 -2));
        }
        outlet { type fixedValue; value uniform 0; }
        """
        data = read_field(patch_body(values, 'inlet'), 'value', 2, 3)
        np.testing.assert_array_equal(data, [[0, 0, -1], [0, 0, -2]])


@unittest.skipUnless(all(find_spec(name) for name in ('CGAL', 'trimesh', 'scipy', 'shapely', 'nibabel')),
                     'Phase 6 scientific requirements are needed')
class AdvancedAnalysisTests(unittest.TestCase):
    def test_flux_weighted_total_pressure_uses_patch_velocity_and_positive_throughflow(self):
        from respiraflow.phase13 import pressure_flow

        def patch(start, p, speed):
            return {'slice': slice(start, start+len(p)), 'area': np.ones(len(p)),
                    'p': np.asarray(p), 'u': np.column_stack((speed, np.zeros((len(p), 2))))}

        data = {
            'patches': {'inlet': patch(1, [8], [2]), 'outlet_right': patch(2, [0, 0], [1, 5]),
                        'outlet_left': patch(4, [0], [1]), 'wall': patch(5, [0], [0])},
            'pressure': np.array([8, 0]), 'velocity': np.array([[1., 0, 0], [3., 0, 0]]),
            'volumes': np.array([3., 1.]), 'flux': np.array([3., -3., 2., -1., 2., 0.])/60000,
            'owners': np.array([0, 0, 1, 1, 1, 1]), 'neighbours': np.array([1]),
        }
        result = pressure_flow(data)
        self.assertAlmostEqual(result['global_imbalance_pct'], 0.)
        self.assertAlmostEqual(result['normalized_cell_balance_l1'], 0.)
        self.assertAlmostEqual(result['flow_split_pct']['outlet_left'], 200/3)
        self.assertAlmostEqual(result['volume_mean_speed_m_s'], 1.5)
        self.assertAlmostEqual(result['combined_total_pressure_loss_pa'], 8 + 1.5*1.204)
        self.assertAlmostEqual(result['patches']['outlet_right']['reverse_flow_l_min'], 1.)

    def test_native_tetra_connectivity_and_masked_point_interpolation(self):
        from respiraflow.phase13 import cell_vertices
        from respiraflow.phase14 import TetraField

        faces = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3],
                          [0, 1, 4], [0, 2, 4], [1, 2, 4]])
        owners = np.array([0, 0, 0, 0, 1, 1, 1])
        cells = cell_vertices(faces, owners, np.array([1]), 5, 2)
        np.testing.assert_array_equal(cells, [[0, 1, 2, 3], [0, 1, 2, 4]])
        points = np.asarray([[0, 0, 0], [2, 0, 0], [0, 2, 0], [0, 0, 2], [0, 0, -2]]) * .001
        empty = {'slice': slice(0, 0), 'area': np.empty(0), 'u': np.empty((0, 3)), 'p': np.empty(0)}
        field = TetraField({'points': points, 'tetrahedra': cells, 'faces': faces,
                           'centres': points[cells].mean(1), 'pressure': np.full(2, 5.),
                           'velocity': np.tile([1., .25, 0.], (2, 1)),
                           'patches': dict.fromkeys(('inlet', 'outlet_left', 'outlet_right', 'wall'), empty)})
        values = field.evaluate([[.25, .25, .25], [.25, .25, -.25], [1.75, 1.75, .1]])
        np.testing.assert_allclose(values[:2], [[1., .25, 0., 5.], [1., .25, 0., 5.]])
        self.assertTrue(np.isnan(values[2]).all())
