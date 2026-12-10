"""Synthetic tests for the controlled lesion and measurement geometry."""
from importlib.util import find_spec
import unittest
from pathlib import Path

import numpy as np

DEPS = ('CGAL', 'scipy', 'trimesh', 'shapely', 'nibabel')


@unittest.skipUnless(all(find_spec(dependency) for dependency in DEPS), 'Scientific dependencies are needed')
class LesionTests(unittest.TestCase):
    def test_eccentric_translation_preserves_throat_area_and_station(self):
        from respiraflow.phase19 import deform
        from scipy.spatial import ConvexHull

        vertices = np.array([[-1,-1,0],[-1,1,0],[1,1,0],[1,-1,0],[1,1,4]])
        origin = np.zeros(3)
        normal = np.array([0.,0.,1.])
        strength = 1-np.sqrt(.5)
        concentric = deform(vertices,origin,normal,0,strength,0.,1.,7.)
        eccentric = deform(vertices,origin,normal,0,strength,.7,1.,7.)
        for output in (concentric,eccentric):
            self.assertAlmostEqual(ConvexHull(output[:4,:2]).volume,2.)
            np.testing.assert_array_equal(output[:,2],vertices[:,2])
            np.testing.assert_array_equal(output[4],vertices[4])
        self.assertGreater(eccentric[:4,0].mean(),concentric[:4,0].mean())

    def test_physical_tetrahedron_cut_area_and_speed(self):
        from respiraflow.phase19 import throat

        data={'points':np.array([[0.,0.,0.],[.001,0.,0.],[0.,.001,0.],[0.,0.,.001]]),
              'tetrahedra':np.array([[0,1,2,3]]), 'velocity':np.array([[0.,0.,-.3]])}
        result=throat(data,np.array([0.,0.,.5]),np.array([0.,0.,1.]))
        self.assertAlmostEqual(result['area_mm2'],.125)
        self.assertAlmostEqual(result['mean_speed_m_s'],.3)
        self.assertAlmostEqual(result['reversed_area_pct'],100.)

    def test_saved_terminal_runs_meet_phase6_conservation_gates(self):
        from respiraflow.phase19 import OUT
        from respiraflow.phase12 import read_json
        table=OUT/'summary.json'
        if not table.is_file():
            self.skipTest('Generate the Phase 19 summary first')
        rows=read_json(table)['results']
        self.assertTrue(rows)
        for row in rows:
            self.assertAlmostEqual(row['flow_l_min'], round(row['flow_l_min']))
            case=Path(row['case_path'])
            evidence=read_json(case/'verification.json')
            self.assertTrue(all(evidence['checks'].values()))
            self.assertLessEqual(row['imbalance'],.5)
            self.assertGreater(row['throat_re'],0.)
