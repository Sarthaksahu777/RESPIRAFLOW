"""Synthetic main-bronchus selection regression."""
from importlib.util import find_spec
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np


@unittest.skipUnless(all(find_spec(n) for n in ('CGAL','nibabel','scipy','trimesh','shapely')),
                     'Scientific dependencies are needed')
class MultiCaseTests(unittest.TestCase):
    def test_marker_tracking_selects_common_inlet_and_anatomical_right_left(self):
        from respiraflow.phase20 import identify_markers
        x,y,z=np.mgrid[:61,:47,:80]
        upper=(z>=25)&((x-30)**2+(y-23)**2<=9**2)
        lower=(z<25)&(((x-23)**2+(y-23)**2<=5.5**2)|((x-37)**2+(y-23)**2<=5.5**2))
        markers=identify_markers(upper|lower,np.zeros(3),np.ones(3))
        self.assertGreater(markers['outlet_right'][0],markers['inlet'][0])
        self.assertLess(markers['outlet_left'][0],markers['inlet'][0])
        self.assertEqual(markers['outlet_right'][2],markers['outlet_left'][2])
        self.assertGreater(markers['inlet_axis_reference'][2],markers['inlet'][2])

    def test_ct_registration_and_conservative_fragment_accounting(self):
        import nibabel as nib
        from respiraflow.phase20 import input_grid
        shape=(22,18,14)
        data=np.zeros(shape,dtype=np.uint8)
        data[2:12,3:12,4:10]=1
        data[17,14,9]=1
        affine=np.diag([-0.7,0.7,.5,1.])
        with TemporaryDirectory() as directory:
            path=Path(directory)
            for name in ('2_CT_HR.nii.gz','2_CT_HR_label_airways.nii.gz'):
                nib.save(nib.Nifti1Image(data,affine),path/name)
            mask,_,_,info,excluded=input_grid(path)
            self.assertEqual(int(mask.sum()),540)
            self.assertEqual(int(excluded.sum()),1)
            self.assertEqual(info['native_axis_codes'],('L','A','S'))
            self.assertTrue(info['fragment_distance_to_dominant_mm']>0.)
            affine[0,3]=1.
            nib.save(nib.Nifti1Image(data,affine),path/'2_CT_HR.nii.gz')
            with self.assertRaisesRegex(ValueError,'misregistered'):
                input_grid(path)

    def test_completed_additional_case_keeps_named_patch_and_flux_gates(self):
        from respiraflow.phase20 import OUT
        from respiraflow.phase12 import read_json
        where=OUT/'geometry-and-run-status.json'
        if not where.is_file():
            self.skipTest('Run Phase 20 first')
        evidence=read_json(where)
        if evidence['status']!='numerically verified':
            self.skipTest('No accepted Case 02 CFD result available')
        self.assertEqual(set(evidence['mesh']['patches']),{'inlet','outlet_right','outlet_left','wall'})
        self.assertEqual(evidence['mesh']['regions'],1)
        self.assertTrue(evidence['mesh']['accepted'])
        surface=evidence['prepared_surface']['audit']
        self.assertEqual(surface['components'],1)
        self.assertEqual(surface['boundary_edges'],0)
        self.assertEqual(surface['non_manifold_edges'],0)
        self.assertEqual(surface['self_intersection_pairs'],0)
        self.assertEqual(evidence['fragment_voxels_in_retained_halfspaces'],0)
        self.assertTrue(all(evidence['verification']['checks'].values()))
        self.assertAlmostEqual(evidence['metrics']['inlet_flow_l_min'],6.)
        self.assertAlmostEqual(sum(evidence['metrics']['flow_split_pct'].values()),100.)
