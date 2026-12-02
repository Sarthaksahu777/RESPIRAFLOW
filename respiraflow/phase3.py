"""Run the sequential, one-factor-at-a-time Phase 3 airway study."""

import argparse
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import logging
from pathlib import Path
import re
import shutil

import numpy as np

from .__main__ import save_json
from .benchmark import analytical
from .foam import latest_fields, run_tool
from .measure import residual_history, write_rows
from .geometry import write_dictionary
from .mesh import face_quadrature, mesh_quality, read_mesh
from .phase2 import environment
from .phase2_measure import SECTIONS, measure_trachea
from .trachea import Trachea, prepare_case


@dataclass(frozen=True)
class Case:
    name: str
    config: Trachea
    geometry: str = 'stenotic'
    eccentricity: float = 0

    def offset(self, z):
        return self.eccentricity * (self.config.radius_m - self.config.radius(z, self.geometry))

    @property
    def area_ratio(self):
        return self.config.minimum_area_ratio if self.geometry == 'stenotic' else 1.0


def design(base: Trachea, study: dict) -> tuple[dict, dict]:
    cases = {'normal': Case('normal', base, 'normal'), 'baseline': Case('baseline', base)}
    groups = {}
    mid = base.sections[1]
    for group, key, label in (('area', 'area_reductions', 'area'),
                              ('length', 'lengths_m', 'length'),
                              ('flow', 'flow_multipliers', 'flow')):
        groups[group] = []
        for value in study[key]:
            if group == 'area':
                config = replace(base, minimum_area_ratio=1 - value)
            elif group == 'length':
                config = replace(base, stenosis_start_m=round(mid - value / 2, 12),
                                 stenosis_end_m=round(mid + value / 2, 12))
            else:
                config = replace(base, mean_velocity_m_s=base.mean_velocity_m_s * value)
            name = 'baseline' if config == base else f'{label}-{value:g}'
            cases.setdefault(name, Case(name, config))
            groups[group].append((value, name))
        if len(groups[group]) != 3 or len({name for _, name in groups[group]}) != 3 or not any(
                name == 'baseline' for _, name in groups[group]):
            raise ValueError(f'{group} requires two distinct variations and the Phase 2 baseline')
    cases['eccentric'] = Case('eccentric', base, eccentricity=study['eccentricity'])
    if not 0 < cases['eccentric'].eccentricity <= 1:
        raise ValueError('Eccentricity must be greater than zero and at most one')
    groups['shape'] = [('Symmetric', 'baseline'), ('Eccentric', 'eccentric')]
    # Dict insertion order defines the execution sequence.
    order = ('normal', 'baseline', *(name for group in ('area', 'length', 'shape', 'flow')
                                     for _, name in groups[group] if name != 'baseline'))
    return {name: cases[name] for name in order}, groups


def verify_geometry(case: Case) -> None:
    cfg = case.config
    a, b = cfg.stenosis_start_m, cfg.stenosis_end_m
    z = np.linspace(0, cfg.length_m, 2001)
    radius = cfg.radius(z, case.geometry)
    if (not np.isclose((radius.min() / cfg.radius_m)**2, case.area_ratio, atol=1e-8, rtol=0)
            or not np.all(radius > 0)
            or not np.allclose(cfg.radius([a, b], case.geometry), cfg.radius_m, atol=1e-12, rtol=0)
            or np.any(case.offset(z) + radius > cfg.radius_m + 1e-12)):
        raise ValueError(f'{case.name}: invalid minimum area or containment')
    eps = (b - a) * 1e-5
    for bound in (a, b):
        samples = np.array([bound - eps, bound, bound + eps])
        r, offset = cfg.radius(samples, case.geometry), case.offset(samples)
        if np.max(np.abs(np.diff(r + offset))) / eps > 1e-4 or np.max(
                np.abs(np.diff(offset - r))) / eps > 1e-4:
            raise ValueError(f'{case.name}: wall does not join with continuous slope')


def shift_mesh(folder: Path, case: Case, mesh):
    points = mesh.points.copy()
    points[:, 0] += case.offset(points[:, 2])
    rows = '\n'.join(f'({x:.16g} {y:.16g} {z:.16g})' for x, y, z in points)
    write_dictionary(folder / 'constant/polyMesh/points', f'{len(points)}\n(\n{rows}\n)\n', 'vectorField')
    return read_mesh(folder)


COMMON_DICTIONARIES = (
    '0/p', 'constant/physicalProperties', 'constant/momentumTransport', 'system/blockMeshDict',
    'system/controlDict', 'system/fvSchemes', 'system/fvSolution',
)
SOLVER_ATTEMPTS = ((0.9, 0.8, True), (0.55, 0.40, True), (0.30, 0.55, False))
WARM_START = (0.65, 0.50, True)


def verify_mesh(folder: Path, case: Case, mesh, reference: Path) -> None:
    cfg = case.config
    wall = mesh.points[np.unique(mesh.faces[mesh.patches['wall']])]
    xy = wall[:, :2].copy()
    xy[:, 0] -= case.offset(wall[:, 2])
    if not np.allclose(np.linalg.norm(xy, axis=1), cfg.radius(wall[:, 2], case.geometry), atol=1e-11, rtol=0):
        raise ValueError(f'{case.name}: measured wall radius or centre is incorrect')
    # Check the actual faceted throat area before solving.
    quads = mesh.face_points[:len(mesh.neighbour)]
    throat = quads[np.all(np.abs(quads[:, :, 2] - cfg.sections[1]) < 1e-11, axis=1)]
    _, _, throat_area = face_quadrature(throat)
    _, _, inlet_area = face_quadrature(mesh.face_points[mesh.patches['inlet']])
    if len(throat) != cfg.faces_per_section or not np.isclose(
            np.abs(throat_area).sum() / np.abs(inlet_area).sum(), case.area_ratio, atol=1e-9, rtol=0):
        raise ValueError(f'{case.name}: mesh throat area differs from design')
    for path in (*COMMON_DICTIONARIES, *(f'constant/polyMesh/{part}' for part in
                                        ('faces', 'owner', 'neighbour', 'boundary'))):
        if (folder / path).read_bytes() != (reference / path).read_bytes():
            raise ValueError(f'{case.name}: unmatched input {path}')
    flow_case = case.name.startswith('flow-')
    if flow_case:
        if (folder / 'constant/polyMesh/points').read_bytes() != (reference / 'constant/polyMesh/points').read_bytes():
            raise ValueError(f'{case.name}: mesh changed in flow experiment')
    elif (folder / '0/U').read_bytes() != (reference / '0/U').read_bytes():
        raise ValueError(f'{case.name}: inlet or initial velocity changed')


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def checks_for(case: Case, metrics: dict) -> dict:
    cfg = case.config
    return {
        'geometry': bool(np.isclose(metrics['throat_to_upstream_area_ratio'], case.area_ratio,
                                    atol=1e-9, rtol=0) and np.isclose(
                                        metrics['minimum_interior_area_m2'],
                                        metrics['sections']['throat']['area_m2'], atol=1e-12, rtol=0)),
        'convergence': metrics['converged'],
        'mass_balance': metrics['mass_imbalance_pct'] <= cfg.mass_imbalance_limit_pct,
        'flux': (metrics['target_flow_error_pct'] <= cfg.mass_imbalance_limit_pct
                 and metrics['max_plane_flow_error_pct'] <= cfg.mass_imbalance_limit_pct
                 and metrics['wall_absolute_flow_m3_s'] <= 1e-12 * metrics['inlet_flow_m3_s']),
    }


def reuse_reference(root: Path, case: Case, folder: Path) -> dict:
    if read_json(root / 'config.json') != asdict(case.config) or not all(
            read_json(root / 'verification.json').values()):
        raise ValueError('Phase 2 saved configuration or verification does not match')
    source = root / case.geometry
    log = (source / 'foamRun.log').read_text(encoding='utf-8')
    saved = read_json(source / 'metrics.json')
    mesh_quality((source / 'checkMesh.log').read_text(encoding='utf-8'))
    fields = latest_fields(source)
    if not all((fields / name).stat().st_size > 0 for name in ('U', 'p', 'phi')):
        raise ValueError(f'{source}: incomplete native fields')
    if f"SIMPLE solution converged in {saved['iterations']} iterations" not in log:
        raise ValueError(f'{source}: solver log disagrees with saved metrics')
    if not all(checks_for(case, saved).values()):
        raise ValueError(f'{source}: failed saved-case checks')
    folder.mkdir()
    names = ('axial.csv', 'residuals.csv', *(f'{name}.csv' for name in SECTIONS),
             'foamRun.log', 'checkMesh.log', 'blockMesh.log')
    for name in names:
        shutil.copy2(source / name, folder / name)
    saved['source_case'] = str(source)
    saved['source_metrics_sha256'] = hashlib.sha256((source / 'metrics.json').read_bytes()).hexdigest()
    return saved


def simulate(folder: Path, case: Case, reference: Path | None,
             controls: tuple = SOLVER_ATTEMPTS[0]) -> dict:
    cfg = case.config
    if case.eccentricity:
        # Start from the verified symmetric mesh. Shifting its sections preserves
        # connectivity, the inlet profile and the phase 2 measurement stations.
        if reference is None:
            raise ValueError('Eccentric case requires its symmetric reference')
        folder.mkdir()
        for directory in ('0', 'constant', 'system'):
            shutil.copytree(reference / directory, folder / directory)
        shutil.copy2(reference / 'blockMesh.log', folder / 'blockMesh.log')
        (folder / 'airway.foam').touch()
        mesh = shift_mesh(folder, case, read_mesh(folder))
        mesh_log, _ = run_tool(folder, 'checkMesh', '-allGeometry', '-allTopology')
        metadata = {'cells': mesh.cells, 'mesh_points': len(mesh.points), 'quality': mesh_quality(mesh_log)}
    else:
        mesh, metadata = prepare_case(folder, cfg, case.geometry)
    if reference is not None:
        verify_mesh(folder, case, mesh, reference)
    if controls == WARM_START:
        # With identical topology the cell ordering already matches. Keep all patch values.
        if reference is None:
            raise ValueError('Warm start requires the symmetric solution')
        fields = latest_fields(reference)
        for name in ('p', 'U'):
            target = folder / '0' / name
            solved = (fields / name).read_text(encoding='ascii')
            internal = re.search(r'\binternalField\s+[^;]+;', solved)[0]
            text = re.sub(r'\binternalField\s+[^;]+;', lambda _: internal,
                          target.read_text(encoding='ascii'), count=1)
            target.write_text(text, encoding='ascii')
    p_relaxation, u_relaxation, consistent = controls
    if controls != SOLVER_ATTEMPTS[0]:
        solution = folder / 'system/fvSolution'
        text = solution.read_text(encoding='ascii')
        for field, original, value in (('p', 0.9, p_relaxation), ('U', 0.8, u_relaxation)):
            text, count = re.subn(rf'(\{{ {field} ){original:g}(; \}})',
                                  rf'\g<1>{value:g}\2', text)
            if count != 1:
                raise ValueError(f'Cannot set relaxation for {field}')
        if not consistent:
            text = text.replace('consistent yes;', 'consistent no;')
        solution.write_text(text, encoding='ascii')
    log, elapsed = run_tool(folder, 'foamRun')
    return {**metadata, **measure_trachea(folder, mesh, cfg, case.geometry, log),
            'runtime_s': elapsed, 'relaxation': {'p': p_relaxation, 'U': u_relaxation},
            'warm_start': controls == WARM_START,
            'pressure_velocity_coupling': 'SIMPLEC' if consistent else 'SIMPLE'}


def record_stall(folder: Path, case: Case, reference: Path, controls: tuple) -> dict:
    log = (folder / 'foamRun.log').read_text(encoding='utf-8')
    fields = ('p', 'Ux', 'Uy', 'Uz')
    history = [row for row in residual_history(log) if all(field in row for field in fields)]
    envelope = np.array([max(row[field] for field in fields) for row in history])
    if ('SIMPLE solution converged' in log or len(history) < 400
            or envelope[-200:].min() < 1e-3
            or np.median(envelope[-100:]) < 0.25 * np.median(envelope[-200:-100])):
        raise ValueError(f'{case.name}: logs do not support recording a stalled final attempt')
    mesh = read_mesh(folder)
    quality = mesh_quality((folder / 'checkMesh.log').read_text(encoding='utf-8'))
    # The original input comparison ran before relaxation and initial-field changes.
    quads = mesh.face_points[:len(mesh.neighbour)]
    throat = quads[np.all(np.abs(quads[:, :, 2] - case.config.sections[1]) < 1e-11, axis=1)]
    _, _, signed_area = face_quadrature(throat)
    if len(throat) != case.config.faces_per_section:
        raise ValueError(f'{case.name}: incorrect throat face count')
    reference_area = read_json(reference / 'metrics.json')['sections']['throat']['area_m2']
    throat_area = float(np.abs(signed_area).sum())
    if not np.isclose(throat_area, reference_area, atol=1e-12, rtol=0):
        raise ValueError(f'{case.name}: stalled case throat area differs from the verified reference')
    columns = ('iteration', *fields)
    write_rows(folder / 'residuals.csv', list(columns), ([row[key] for key in columns] for row in history))
    return {'blocked': 'Final numerical retry stopped after a sustained residual plateau',
            'cells': mesh.cells, 'mesh_points': len(mesh.points), 'quality': quality,
            'minimum_interior_area_m2': throat_area,
            'converged': False, 'iterations': int(history[-1]['iteration']), 'last_residuals': history[-1],
            'solver_build': re.search(r'(?m)^Build\s*:\s*(14(?:-\S+)?)\s*$', log)[1],
            'relaxation': {'p': controls[0], 'U': controls[1]}, 'warm_start': controls == WARM_START,
            'pressure_velocity_coupling': 'SIMPLEC' if controls[2] else 'SIMPLE',
            'checks': {'geometry': True, 'convergence': False, 'mass_balance': None, 'flux': None}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=Path('configs/phase3.json'))
    parser.add_argument('--baseline', type=Path, default=Path('configs/phase2.json'))
    parser.add_argument('--phase2-run', type=Path, help='Reuse references from this verified Phase 2 run')
    parser.add_argument('--output', type=Path, required=True, help='Study output directory')
    parser.add_argument('--resume', action='store_true', help='Keep verified cases and retry an interrupted case')
    parser.add_argument('--record-eccentric-stall', action='store_true',
                        help='On resume, record a stopped and persistently stalled final eccentric attempt')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        base = Trachea.load(args.baseline)
        study = read_json(args.config)
        cases, groups = design(base, study)
        for case in cases.values():
            verify_geometry(case)
        runtime = environment()
        root = args.output.resolve()
        reused = args.phase2_run.resolve() if args.phase2_run else None
        if args.record_eccentric_stall and not args.resume:
            raise ValueError('--record-eccentric-stall requires --resume')
        manifest = {'phase2_baseline': asdict(base), 'study': study, 'groups': groups,
                    'cases': {key: asdict(value) for key, value in cases.items()}}
        if args.resume:
            old = read_json(root / 'study.json')
            old.pop('phase2_run', None)
            if old != json.loads(json.dumps(manifest)) or read_json(root / 'environment.json') != runtime:
                raise ValueError('The study or runtime changed since the original run')
        else:
            root.mkdir(parents=True, exist_ok=False)
            save_json(root / 'environment.json', runtime)
        for name in ('normal', 'baseline'):
            saved_path = root / name / 'metrics.json'
            if args.resume and saved_path.exists():
                expected = str(reused / cases[name].geometry) if reused else None
                if read_json(saved_path).get('source_case') != expected:
                    raise ValueError('The Phase 2 reference source changed since the original run')
        save_json(root / 'study.json', {**manifest, 'phase2_run': str(reused) if reused else None})
        reference = reused / 'stenotic' if reused else root / 'baseline'
        results = {}
        for name, case in cases.items():
            folder = root / name
            result_path = folder / 'metrics.json'
            if args.resume and result_path.exists() and (all(read_json(result_path)['checks'].values())
                                                        or read_json(result_path).get('blocked')):
                metrics = read_json(result_path)
            elif case.eccentricity and args.record_eccentric_stall:
                if len(list((root / 'attempts').glob(f'{name}.attempt-*'))) != len(SOLVER_ATTEMPTS):
                    raise ValueError('Recording a stall requires evidence from all earlier eccentric attempts')
                metrics = record_stall(folder, case, reference, WARM_START)
            elif reused and name in ('normal', 'baseline'):
                metrics = reuse_reference(reused, case, folder)
            else:
                attempts = root / 'attempts'
                reference_case = None if name in ('normal', 'baseline') else reference
                settings = (*SOLVER_ATTEMPTS, WARM_START) if case.eccentricity else SOLVER_ATTEMPTS
                # Each unsuccessful attempt keeps its dictionaries, logs and any written fields.
                if folder.exists():
                    attempts.mkdir(exist_ok=True)
                    number = len(list(attempts.glob(f'{name}.attempt-*'))) + 1
                    folder.rename(attempts / f'{name}.attempt-{number}')
                start = len(list(attempts.glob(f'{name}.attempt-*')))
                if start >= len(settings):
                    raise ValueError(f'{name}: all steady solver attempts exhausted')
                for index, controls in enumerate(settings[start:], start + 1):
                    metrics = simulate(folder, case, reference_case, controls)
                    if metrics['converged'] or index == len(settings):
                        break
                    save_json(folder / 'metrics.json', metrics)
                    attempts.mkdir(exist_ok=True)
                    folder.rename(attempts / f'{name}.attempt-{index}')
                    logging.info('%s: retrying with modified coupling or relaxation after reaching the iteration cap', name)
            cfg = case.config
            reynolds = analytical(cfg)['reynolds']
            checks = metrics.get('checks') if metrics.get('blocked') else checks_for(case, metrics)
            if 'baseline' in results:
                checks['solver_build'] = metrics['solver_build'] == results['baseline']['solver_build']
            if not checks['convergence'] and name not in ('normal', 'baseline'):
                metrics.setdefault('blocked', 'Steady solver did not reach the configured residual target after retries')
            metrics.update(re_upstream=reynolds, re_throat=reynolds / np.sqrt(case.area_ratio),
                           nominal_minimum_area_m2=float(np.pi * cfg.radius_m**2 * case.area_ratio),
                           nominal_throat_diameter_m=cfg.diameter_m * np.sqrt(case.area_ratio),
                           checks=checks)
            results[name] = metrics
            save_json(folder / 'metrics.json', metrics)
            save_json(root / 'verification.json', {key: value['checks'] for key, value in results.items()})
            if metrics.get('blocked'):
                logging.warning('%s: %s. Solver evidence retained', name, metrics['blocked'])
            elif not all(checks.values()):
                raise ValueError(f'{name}: failed checks {checks}. Evidence saved in {folder}')
            else:
                logging.info('%s: %.6g Pa, iteration %d, mass imbalance %.3g%%',
                             name, metrics['pressure_drop_pa'], metrics['iterations'], metrics['mass_imbalance_pct'])
        from .phase3_report import report

        report(root, cases, groups, results)
        return 0 if all(all(value['checks'].values()) for value in results.values()) else 2
    except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
        logging.error('%s', exc)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
