"""Case 03 checks that run against generated geometry without private inputs."""
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

DEPS = ('CGAL', 'scipy', 'networkx', 'trimesh', 'nibabel', 'shapely')


@unittest.skipUnless(all(find_spec(name) for name in DEPS), 'Phase 6 scientific requirements are needed')
class Case03Tests(unittest.TestCase):
    def test_ras_lps_round_trip_and_millimetre_scale(self):
        from respiraflow.phase8_geometry import lps_ras
        xyz = np.array([[22., 151., 153.], [31., 147., 139.]])
        converted = lps_ras(xyz)
        np.testing.assert_array_equal(converted[0], [-22., -151., 153.])
        np.testing.assert_array_equal(lps_ras(converted), xyz)
        self.assertAlmostEqual(np.linalg.norm(converted[1] - converted[0]),
                               np.linalg.norm(xyz[1] - xyz[0]))
        self.assertAlmostEqual(np.linalg.det(lps_ras(np.eye(3))), 1.)

    def test_marker_audit_uses_both_lumen_representations(self):
        import trimesh
        from respiraflow.phase8_geometry import marker_checks
        mesh = trimesh.creation.box(extents=[2., 2., 2.])
        mask = np.zeros((7, 7, 7), dtype=bool)
        mask[2:5, 2:5, 2:5] = True
        info = marker_checks(mesh, {'inside': [0., 0., 0.], 'outside': [2., 0., 0.]},
                             mask, np.full(3, -3.), np.ones(3))
        self.assertTrue(info['inside']['inside_by_winding'])
        self.assertTrue(info['inside']['inside_segmentation'])
        self.assertFalse(info['outside']['inside_by_winding'])
        self.assertFalse(info['outside']['inside_segmentation'])
        self.assertAlmostEqual(info['inside']['surface_distance_mm'], 1.)

    def test_independent_path_tangents_and_plane_conventions(self):
        from respiraflow.phase8_geometry import section_planes
        markers = {
            'inlet': np.array([0., 0., 8.]), 'inlet_axis_reference': np.array([0., 0., 16.]),
            'outlet_right': np.array([6., 0., -8.]), 'outlet_left': np.array([-8., 0., -6.]),
        }
        paths = {
            'trachea': [[0., 0., 16.], [0., 0., 8.], [0., 0., 0.]],
            'outlet_right': [[0., 0., 0.], [6., 0., -8.], [9., 0., -12.]],
            'outlet_left': [[0., 0., 0.], [-8., 0., -6.], [-12., 0., -9.]],
        }
        planes = section_planes(markers, {'paths': paths, 'carina_ras_mm': [0., 0., 0.]}, [0., 0., 1.])
        for name, normal in (('inlet', [0., 0., 1.]), ('outlet_right', [.6, 0., -.8]),
                             ('outlet_left', [-.8, 0., -.6])):
            np.testing.assert_allclose(planes[name]['outward_normal'], normal)
            np.testing.assert_array_equal(planes[name]['point_ras_mm'], markers[name])
            self.assertLess(-markers[name] @ normal, 0.)

    def test_connected_wall_clips_to_three_oriented_planar_patches(self):
        import trimesh
        from respiraflow.phase8_geometry import cap_surface, clip_surface, validate_domain
        surface = trimesh.creation.icosphere(subdivisions=3, radius=10.)
        planes = {
            'inlet': {'point_ras_mm': [0., 0., 8.1], 'outward_normal': [0., 0., 1.]},
            'outlet_right': {'point_ras_mm': [8.1, 0., 0.], 'outward_normal': [1., 0., 0.]},
            'outlet_left': {'point_ras_mm': [-8.1, 0., 0.], 'outward_normal': [-1., 0., 0.]},
        }
        wall, rims, rejected = clip_surface(surface, planes)
        domain, patches, information = cap_surface(wall, rims, planes)
        self.assertLess(domain.volume, surface.volume)
        self.assertFalse(rejected)
        self.assertEqual(set(patches), {'wall', *planes})
        for item in information.values():
            self.assertLess(item['max_plane_residual_mm'], 1e-9)
            self.assertGreater(item['minimum_face_normal_alignment'], .9999)
        with TemporaryDirectory() as directory:
            result = validate_domain(domain, Path(directory) / 'domain.off')
        self.assertEqual(result['self_intersection_pairs'], 0)

    def test_native_patch_transfer_checks_area_orientation_and_names(self):
        from respiraflow.phase6 import mesh_boundaries
        from respiraflow.phase6_conditioning import write_poly_mesh
        points = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.],
                           [0., 0., 1.], [0., 0., -1.]]) * .001
        tets = np.array([[0, 1, 2, 3], [0, 2, 1, 4]])
        triangles = np.array([[1, 1, 2, 3], [1, 1, 2, 4], [1, 0, 2, 4],
                              [2, 0, 2, 3], [3, 0, 1, 3], [4, 0, 1, 4]])
        data = {'boundaries': {name: {'area_mm2': .5, 'outward_normal': normal}
                               for name, normal in (('inlet', [-1., 0., 0.]),
                               ('outlet_right', [0., -1., 0.]), ('outlet_left', [0., -1., 0.]))}}
        with TemporaryDirectory() as directory:
            case = Path(directory)
            write_poly_mesh(case / 'constant/polyMesh', points, triangles, tets, np.arange(2))
            mesh, patches = mesh_boundaries(case, data, frame='ras')
            self.assertEqual(mesh['cells'], 2)
            self.assertEqual(patches['wall']['faces'], 3)
            for name, item in patches.items():
                if name != 'wall':
                    self.assertAlmostEqual(item['area_change_pct'], 0.)
                    self.assertAlmostEqual(item['aligned_area_fraction'], 1.)

    def test_conservation_cancels_internal_flux_and_retains_local_error(self):
        from respiraflow.phase6 import conservative_cell_flux
        owners = np.array([0, 0, 0, 1, 1])
        neighbours = np.array([1])
        face_flux = np.array([.6, -1., .1, .4, .5])
        result = conservative_cell_flux(owners, neighbours, face_flux, 2)
        np.testing.assert_allclose(result, [-.3, .3], atol=1e-14)
        self.assertAlmostEqual(result.sum(), face_flux[1:].sum())
        face_flux[0] = .9
        np.testing.assert_allclose(conservative_cell_flux(owners, neighbours, face_flux, 2), 0., atol=1e-14)
