"""Run the actual coarse OpenFOAM case when its Windows shell is loaded."""

import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from respiraflow.__main__ import run_case
from respiraflow.benchmark import analytical, load_config


@unittest.skipUnless(all(shutil.which(tool) for tool in ('foamRun', 'blockMesh', 'checkMesh')),
                     'OpenFOAM 14 shell is required for the real-solver integration test')
class OpenFoamIntegrationTest(unittest.TestCase):
    def test_coarse_solver_fields_and_conservation(self):
        config = load_config(Path('configs/phase1.json'))
        with TemporaryDirectory(prefix='phase1-test-', dir=Path.cwd()) as folder:
            case = Path(folder)
            result = run_case(case, config, 'coarse')
            self.assertTrue(result['converged'])
            self.assertLessEqual(result['mass_imbalance_pct'], config.mass_imbalance_limit_pct)
            self.assertGreater(result['pressure_drop_pa'], 0)
            self.assertTrue(math.isclose(result['inlet_flow_m3_s'], analytical(config)['flow_m3_s'],
                                         rel_tol=1e-8))
            for name in ('axial.csv', 'section-0.csv', 'section-1.csv', 'section-2.csv',
                         'residuals.csv', 'metrics.json'):
                self.assertGreater((case / name).stat().st_size, 0, name)
