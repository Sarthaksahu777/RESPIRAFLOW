from dataclasses import replace
import math
from pathlib import Path
import unittest

from respiraflow.benchmark import analytical, load_config, percent_error


class BenchmarkTests(unittest.TestCase):
    config = load_config(Path('configs/phase1.json'))

    def test_known_si_reference(self):
        result = analytical(self.config)
        self.assertAlmostEqual(result['reynolds'], 665.193370165746)
        self.assertAlmostEqual(result['flow_m3_s'], 0.5 * math.pi * 0.01**2, places=14)
        self.assertAlmostEqual(result['mean_velocity_m_s'], 0.5)
        self.assertAlmostEqual(result['centreline_velocity_m_s'], 1.0)
        self.assertAlmostEqual(result['pressure_gradient_pa_m'], 0.724)
        self.assertAlmostEqual(result['pressure_drop_pa'], 0.2172)

    def test_scaling_at_fixed_mean_velocity(self):
        base = analytical(self.config)
        scaled = analytical(replace(self.config, diameter_m=2 * self.config.diameter_m))
        self.assertAlmostEqual(scaled['flow_m3_s'] / base['flow_m3_s'], 4)
        self.assertAlmostEqual(scaled['pressure_drop_pa'] / base['pressure_drop_pa'], 0.25)
        self.assertAlmostEqual(scaled['reynolds'] / base['reynolds'], 2)

    def test_invalid_inputs(self):
        for changes in ({'diameter_m': 0}, {'dynamic_viscosity_pa_s': -1},
                        {'temperature_c': -274}, {'density_kg_m3': float('nan')},
                        {'pressure_planes_m': [0.4, 0.1]}, {'profile_plane_m': 0.234},
                        {'mean_velocity_m_s': 2}, {'max_iterations': True}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(self.config, **changes)

    def test_percentage_error(self):
        self.assertAlmostEqual(percent_error(4.9, 5), 2)
        self.assertAlmostEqual(percent_error(-5.1, -5), 2)
