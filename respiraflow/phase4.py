"""Execute the controlled Phase 4 mesh, inlet and throat-radius experiments."""

import argparse
from dataclasses import asdict, dataclass, replace
import json
import logging
import math
from pathlib import Path

import numpy as np

from .__main__ import save_json
from .benchmark import analytical
from .foam import patch_body, read_field, read_foam, run_tool
from .measure import write_rows
from .mesh import inlet_profile
from .phase2 import environment
from .phase2_measure import measure_trachea
from .trachea import Trachea, prepare_case, verify_pair


LEVELS = ('coarse', 'medium', 'fine')
OUTPUTS = ('pressure_drop_pa', 'resistance_pa_s_m3', 'max_cell_speed_m_s',
           'upstream_mean_velocity_m_s', 'throat_mean_velocity_m_s',
           'nominal_throat_area_m2', 'minimum_interior_area_m2')
MESH_SCREEN = ('pressure_drop_pa', 'max_cell_speed_m_s', 'throat_mean_velocity_m_s')
REFERENCE = 'stenotic-medium'


@dataclass(frozen=True)
class RefinedTrachea(Trachea):
    axial_divisions: list[int]

    @property
    def division_ends(self) -> tuple[float, ...]:
        upstream, downstream = self.pressure_planes_m
        return 0, upstream, self.stenosis_start_m, self.stenosis_end_m, downstream, self.length_m

    def __post_init__(self):
        if (len(self.axial_divisions) != 5
                or any(type(n) is not int or n <= 0 for n in self.axial_divisions)
                or self.axial_divisions[2] % 2 or sum(self.axial_divisions) != self.mesh[2]):
            raise ValueError('Specify five positive axial counts and an even constriction count')
        super().__post_init__()

    @property
    def axial_grading(self) -> str:
        sections = ' '.join(f'({width / self.length_m:.16g} {count} 1)'
                            for width, count in zip(np.diff(self.division_ends), self.axial_divisions))
        return f'({sections})'

    @property
    def axial_stations(self) -> np.ndarray:
        segments = [np.linspace(start, end, n, endpoint=False)
                    for start, end, n in zip(self.division_ends, self.division_ends[1:], self.axial_divisions)]
        return np.concatenate([*segments, [self.length_m]])


def perturb_radius(cfg: Trachea, fractional_change: float) -> Trachea:
    return replace(cfg, minimum_area_ratio=cfg.minimum_area_ratio * (1 + fractional_change)**2)


def comparison(base: dict, variant: dict) -> dict:
    if not (base['accepted'] and variant['accepted'] and base['solver_build'] == variant['solver_build']):
        return {}
    return {name: (variant[name] - base[name], 100 * (variant[name] - base[name]) / abs(base[name]))
            for name in OUTPUTS}


def verify_variant(case: Path, reference: Path, quartic: bool) -> None:
    fixed = ['0/p', 'constant/physicalProperties', 'constant/momentumTransport',
             'system/blockMeshDict', 'system/controlDict', 'system/fvSchemes', 'system/fvSolution']
    fixed += ['constant/polyMesh/' + name for name in ('boundary', 'faces', 'owner', 'neighbour')]
    if quartic:
        fixed.append('constant/polyMesh/points')
        alternative_u = read_foam(case / '0/U')
        reference_u = read_foam(reference / '0/U')
        if (alternative_u == reference_u or alternative_u.replace(patch_body(alternative_u, 'inlet'), '')
                != reference_u.replace(patch_body(reference_u, 'inlet'), '')):
            raise ValueError('Quartic case must change only the inlet velocity values')
    else:
        fixed.append('0/U')
    for name in fixed:
        if (case / name).read_bytes() != (reference / name).read_bytes():
            raise ValueError(f'{case.name}: unexpected difference from medium baseline in {name}')


def solve(case: Path, mesh, cfg: Trachea, geometry: str, result: dict) -> dict:
    log, elapsed = run_tool(case, 'foamRun')
    result.update(measure_trachea(case, mesh, cfg, geometry, log), runtime_s=elapsed)
    ratio = 1 if geometry == 'normal' else cfg.minimum_area_ratio
    throat_area = result['sections']['throat']['area_m2']
    sides = 4 * cfg.mesh[0]
    polygon_area = sides / 2 * cfg.radius_m**2 * ratio * math.sin(math.tau / sides)
    result['nominal_throat_area_m2'] = math.pi * cfg.radius_m**2 * ratio
    result['expected_polygon_throat_area_m2'] = polygon_area
    result['checks'] = {
        'mesh_quality': True,
        'convergence': result['converged'],
        'mass_and_flow': max(result[key] for key in ('mass_imbalance_pct', 'max_plane_flow_error_pct',
                                                     'target_flow_error_pct')) <= cfg.mass_imbalance_limit_pct,
        'wall_flux': result['wall_absolute_flow_m3_s'] <= 1e-12 * result['inlet_flow_m3_s'],
        'throat_area': (math.isclose(throat_area, polygon_area, rel_tol=1e-9)
                        and math.isclose(throat_area, result['minimum_interior_area_m2'], rel_tol=1e-9)),
    }
    result['accepted'] = all(result['checks'].values())
    save_json(case / 'metrics.json', result)
    logging.info('%s: pressure drop %.6g Pa, accepted=%s', case.name, result['pressure_drop_pa'], result['accepted'])
    return result


def execute(output: Path, base: Trachea, study: dict, runtime: dict) -> bool:
    grids = {}
    for level in LEVELS:
        spec = study['meshes'][level]
        divisions = spec['axial_divisions']
        grids[level] = RefinedTrachea(**{**asdict(base), 'mesh': [spec['core'], spec['radial'], sum(divisions)]},
                                      axial_divisions=divisions)
    medium = grids['medium']
    delta = study['throat_radius_change_fraction']
    limit = study['mesh_change_limit_pct']
    if not (0 < delta < 1 and math.isfinite(limit) and limit > 0):
        raise ValueError('Radius perturbation and mesh-change threshold must be positive and finite')
    configurations = {f'{geometry}-{level}': grids[level] for level in LEVELS
                      for geometry in ('normal', 'stenotic')}
    configurations.update(quartic=medium, **{'radius-minus': perturb_radius(medium, -delta),
                                             'radius-plus': perturb_radius(medium, delta)})
    comparisons = [(f'{geometry}-{before}', f'{geometry}-{after}', 'mesh')
                   for geometry in ('normal', 'stenotic') for before, after in zip(LEVELS, LEVELS[1:])]
    comparisons += [(REFERENCE, 'quartic', 'inlet'), (REFERENCE, 'radius-minus', 'radius'),
                    (REFERENCE, 'radius-plus', 'radius')]

    output.mkdir(parents=True, exist_ok=False)
    save_json(output / 'environment.json', runtime)
    save_json(output / 'study.json', {'baseline': asdict(base), 'study': study,
                                     'cases': {name: asdict(cfg) for name, cfg in configurations.items()},
                                     'comparisons': comparisons})
    results = {}
    normal_mesh = None
    for name, cfg in configurations.items():
        folder = output / name
        geometry = 'normal' if name.startswith('normal-') else 'stenotic'
        mesh, result = prepare_case(folder, cfg, geometry, quartic_inlet=name == 'quartic')
        if name in ('quartic', 'radius-minus', 'radius-plus'):
            verify_variant(folder, output / REFERENCE, name == 'quartic')
        elif geometry == 'normal':
            normal_mesh = mesh
        else:
            normal_name = name.replace('stenotic-', 'normal-', 1)
            verify_pair(output, cfg, normal_mesh, mesh, folders=(normal_name, name))
            normal_mesh = None
        area = inlet_profile(mesh, cfg)[1]
        written_u = read_foam(folder / '0/U')
        speed = read_field(patch_body(written_u, 'inlet'), 'value', len(area), 3)[:, 2]
        target = analytical(cfg)['flow_m3_s']
        if np.any(speed < 0) or not math.isclose(float(speed @ area), target, rel_tol=1e-12):
            raise ValueError(f'{name}: written inlet profile does not match the prescribed flow')
        results[name] = solve(folder, mesh, cfg, geometry, result)

    rows, screen = [], {}
    for ref, variant, group in comparisons:
        changes = comparison(results[ref], results[variant])
        if group == 'mesh':
            screen[f'{ref}_to_{variant}'] = {key: abs(changes[key][1]) <= limit for key in MESH_SCREEN if key in changes}
        rows.extend((group, ref, variant, key, results[ref][key], results[variant][key], *change)
                    for key, change in changes.items())
    write_rows(output / 'comparison.csv', ['experiment', 'reference', 'variant', 'quantity', 'reference_value',
                                            'variant_value', 'absolute_change_signed', 'relative_change_pct'], rows)
    save_json(output / 'verification.json', {'cases': {name: result['checks'] for name, result in results.items()},
                                            'matched_solver_build': len({r['solver_build'] for r in results.values()}) == 1,
                                            'mesh_change_screen': screen})
    return all(result['accepted'] for result in results.values()) and len(rows) == len(comparisons) * len(OUTPUTS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, default=Path('configs/phase2.json'))
    parser.add_argument('--config', type=Path, default=Path('configs/phase4.json'))
    parser.add_argument('--output', required=True, type=Path, help='Fresh run directory')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        base = Trachea.load(args.baseline)
        study = json.loads(args.config.read_text(encoding='utf-8'))
        return 0 if execute(args.output.resolve(), base, study, environment()) else 2
    except (KeyError, OSError, RuntimeError, TypeError, ValueError) as exc:
        logging.error('%s', exc)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
