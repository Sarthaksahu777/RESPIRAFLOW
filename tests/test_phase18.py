"""Tests for the Phase 16–18 calculations that do not require the raw cases."""
from importlib.util import find_spec
import unittest

import numpy as np

from respiraflow.phase6 import FLOW

DEPS = ('CGAL', 'scipy', 'networkx', 'trimesh', 'nibabel', 'shapely')


@unittest.skipUnless(all(find_spec(name) for name in DEPS), 'Phase 6 scientific requirements are needed')
class FinalEvidenceTests(unittest.TestCase):
    def test_center_weighted_inlet_is_inward_and_preserves_the_prescribed_flow(self):
        from respiraflow.phase17 import profile
        corners = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [.6, .6, 0]])
        face = corners[np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])]
        area = np.linalg.norm(np.cross(face[:,1]-face[:,0], face[:,2]-face[:,0]),axis=1)/2
        normal = np.tile([0.,0.,1.],(4,1))
        result = profile({'tri':face, 'area':area, 'normal':normal})
        self.assertTrue((result[:,2]<0).all())
        self.assertAlmostEqual(float((-result[:,2]) @ area), FLOW)
        self.assertGreater(float(np.ptp(result[:,2])), 0.)

    def test_resistance_uses_si_flow_and_keeps_static_and_total_definitions_distinct(self):
        from respiraflow.phase18 import points
        case={'inlet_flow_l_min':6., 'flow_split_pct':{'outlet_right':48.},
              'flow_weighted_static_drop_pa':.25, 'combined_total_pressure_loss_pa':.12,
              'global_imbalance_pct':0., 'peak_speed_m_s':.85, 'verification':{'iteration':1}}
        self.assertAlmostEqual(points(case)['static_resistance_pa_s_m3'],2500.)
        self.assertAlmostEqual(points(case)['total_resistance_pa_s_m3'],1200.)
