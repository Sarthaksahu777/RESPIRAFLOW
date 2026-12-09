"""Phase 6 safeguards that can be tested without CT data or OpenFOAM."""

from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from respiraflow.phase6_conditioning import condition_case


PHASE6_DEPENDENCIES = ('CGAL', 'networkx', 'nibabel', 'scipy', 'shapely', 'trimesh')


class Phase6Tests(unittest.TestCase):
    def test_conditioning_rejects_a_different_mesh_before_writing(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'other.msh'
            source.write_text('Different mesh', encoding='ascii')
            output = root / 'corrected'
            with self.assertRaisesRegex(ValueError, 'recorded Case 01 HXT mesh SHA-256'):
                condition_case(source, output)
            self.assertFalse(output.exists())

    @unittest.skipUnless(all(find_spec(name) is not None for name in PHASE6_DEPENDENCIES),
                         'Phase 6 Python requirements are needed to import the driver')
    def test_mesh_rejection_prevents_solver_launch(self):
        from respiraflow import phase6

        geometry = {'boundaries': {}}
        patch_info = {
            name: {'area_change_pct': 0.0, 'aligned_area_fraction': 1.0}
            for name in ('inlet', 'outlet_right', 'outlet_left')
        }
        check_log = 'Number of regions: 1 (OK).\nCell volumes OK.\nFailed 1 mesh checks.\n'
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / 'rejected'

            def check_meshing_prerequisite(case, _geometry, _gmsh):
                self.assertTrue((case / 'system/controlDict').is_file())

            with (
                patch.object(phase6, 'source_hashes', return_value={phase6.STL: phase6.SOURCE_HASH}),
                patch.object(phase6, 'prepare_proximal', return_value=geometry),
                patch.object(phase6, 'tetrahedral_mesh', side_effect=check_meshing_prerequisite),
                patch.object(phase6, 'mesh_boundaries', return_value=({'cells': 10}, patch_info)),
                patch.object(phase6, 'run_tool', return_value=(check_log, 0.0)),
                patch.object(phase6, 'solve') as solver,
            ):
                self.assertFalse(phase6.run(root, output, root / 'gmsh'))
            solver.assert_not_called()
            verification = json.loads((output / 'verification.json').read_text(encoding='utf-8'))
            self.assertFalse(verification['accepted'])
            self.assertFalse(verification['solver_started'])
            self.assertFalse(verification['checks']['mesh_quality'])
            self.assertTrue(verification['checks']['mesh_boundaries'])
