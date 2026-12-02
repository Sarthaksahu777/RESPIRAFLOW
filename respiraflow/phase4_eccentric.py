"""Audit the four preserved eccentric runs and reproduce one pressure-correction diagnostic."""

import argparse
import hashlib
import logging
import math
from pathlib import Path
import re
import shutil

import numpy as np

from .__main__ import save_json
from .foam import NUMBER, read_foam, run_tool
from .measure import residual_history, write_rows
from .mesh import Mesh, face_quadrature, mesh_quality, read_mesh
from .phase2_measure import measure_trachea
from .phase3 import design, read_json, verify_geometry
from .trachea import Trachea


FIELDS = ('p', 'Ux', 'Uy', 'Uz')
SOLVE_INPUTS = ('0/U', '0/p', 'system/fvSolution', 'system/controlDict', 'system/fvSchemes',
                'constant/physicalProperties', 'constant/momentumTransport',
                *(f'constant/polyMesh/{name}' for name in ('points', 'faces', 'owner', 'neighbour', 'boundary')))


def digest(file: Path) -> str:
    with file.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def describe(case: Path, output: Path, label: str) -> dict:
    log = (case / 'foamRun.log').read_text(encoding='utf-8')
    controls = read_foam(case / 'system/fvSolution')
    rows = [row for row in residual_history(log) if all(field in row for field in FIELDS)]
    if not rows:
        raise ValueError(f'{case}: no complete residual records')
    write_rows(output / f'{label}.csv', ['iteration', *FIELDS],
               ([row['iteration'], *(row[field] for field in FIELDS)] for row in rows))
    tail = rows[-100:]
    local_errors = [float(value) for value in re.findall(rf'continuity errors\s*:\s*sum local\s*=\s*({NUMBER})', log)]
    return {
        'case_path': str(case), 'log_sha256': digest(case / 'foamRun.log'),
        'check_mesh': mesh_quality((case / 'checkMesh.log').read_text(encoding='utf-8')),
        'input_hashes': {name: digest(case / name) for name in SOLVE_INPUTS},
        'consistent': re.search(r'\bconsistent\s+(yes|no);', controls)[1],
        'pressure_relaxation': float(re.search(rf'fields\s*\{{\s*p\s+({NUMBER});', controls)[1]),
        'velocity_relaxation': float(re.search(rf'equations\s*\{{\s*U\s+({NUMBER});', controls)[1]),
        'non_orthogonal_correctors': int(re.search(r'\bnNonOrthogonalCorrectors\s+(\d+);', controls)[1]),
        'last_residuals': rows[-1],
        'written_iterations': sorted(float(p.name) for p in case.iterdir()
                                     if p.is_dir() and re.fullmatch(NUMBER, p.name) and float(p.name) > 0),
        'tail_median_residuals': {field: float(np.median([r[field] for r in tail])) for field in FIELDS},
        'tail_median_local_continuity_error': float(np.median(local_errors[-100:])) if local_errors else None,
    }


def locate_non_orthogonality(mesh: Mesh, cfg: Trachea) -> dict:
    """Locate angled faces using vertex-average cell centres for this hex grid."""
    quads = mesh.face_points
    centres = quads.mean(axis=1)
    cell_centres = np.zeros((mesh.cells, 3))
    internal_count = len(mesh.neighbour)
    np.add.at(cell_centres, mesh.owner, centres)
    np.add.at(cell_centres, mesh.neighbour, centres[:internal_count])
    cell_centres /= 6
    normal = np.cross(quads[:internal_count, 2] - quads[:internal_count, 0],
                      quads[:internal_count, 3] - quads[:internal_count, 1])
    direction = cell_centres[mesh.neighbour] - cell_centres[mesh.owner[:internal_count]]
    angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(normal, direction), axis=1),
                                 np.abs(np.einsum('ij,ij->i', normal, direction))))
    z = centres[:internal_count, 2]
    in_stenosis = (z >= cfg.stenosis_start_m) & (z <= cfg.stenosis_end_m)
    maximum = int(np.argmax(angle))
    throat = np.all(np.isclose(quads[:, :, 2], cfg.sections[1], atol=1e-11, rtol=0), axis=1)
    _, _, signed_area = face_quadrature(quads[throat])
    return {'estimated_max_angle_deg': float(angle[maximum]),
            'estimated_max_angle_face_xyz_m': centres[maximum].tolist(),
            'estimated_max_outside_stenosis_deg': float(angle[~in_stenosis].max()),
            'mesh_throat_area_m2': float(np.abs(signed_area).sum())}


def audit(source: Path, output: Path, diagnostic: bool) -> None:
    source = source.resolve()
    output = output.resolve()
    originals = [source / 'attempts' / f'eccentric.attempt-{n}' for n in range(1, 4)] + [source / 'eccentric']
    base = Trachea(**read_json(source / 'study.json')['phase2_baseline'])
    cases, _ = design(base, read_json(source / 'study.json')['study'])
    eccentric = cases['eccentric']
    verify_geometry(eccentric)
    output.mkdir(parents=True, exist_ok=False)
    entries = {f'original-{n}': describe(case, output, f'original-{n}') for n, case in enumerate(originals, 1)}
    reference = entries['original-1']['input_hashes']
    for label, entry in entries.items():
        expected = {'0/U', '0/p'} if label == 'original-4' else set()
        allowed = expected | {'system/fvSolution'}
        changed = {name for name in reference if reference[name] != entry['input_hashes'][name]}
        if not expected <= changed <= allowed:
            raise ValueError(f'{label}: archived inputs differ outside the expected settings')
    mesh = read_mesh(originals[0])
    wall = mesh.points[np.unique(mesh.faces[mesh.patches['wall']])]
    xy = wall[:, :2].copy()
    xy[:, 0] -= eccentric.offset(wall[:, 2])
    if not np.allclose(np.linalg.norm(xy, axis=1), base.radius(wall[:, 2], eccentric.geometry), rtol=0, atol=1e-11):
        raise ValueError('Archived eccentric mesh does not match the prescribed wall radii and offsets')
    record = {'cells': mesh.cells, 'throat_offset_m': float(eccentric.offset(base.sections[1])),
              'nominal_throat_area_m2': math.pi * base.minimum_radius_m**2,
              'geometry': locate_non_orthogonality(mesh, base), 'attempts': entries}
    save_json(output / 'audit.json', record)

    if diagnostic:
        folder = output / 'extra-pressure-correction'
        for name in ('0', 'constant', 'system'):
            shutil.copytree(originals[0] / name, folder / name)
        controls = folder / 'system/fvSolution'
        content = controls.read_bytes()
        changed, count = re.subn(rb'(\bnNonOrthogonalCorrectors\s+)1;', rb'\g<1>2;', content)
        if count != 1:
            raise ValueError('Expected exactly one original non-orthogonal corrector setting')
        controls.write_bytes(changed)
        run_tool(folder, 'checkMesh', '-allGeometry', '-allTopology')
        log, elapsed = run_tool(folder, 'foamRun')
        entry = describe(folder, output, 'extra-pressure-correction')
        changed_inputs = {name for name in reference if reference[name] != entry['input_hashes'][name]}
        if changed_inputs != {'system/fvSolution'}:
            raise ValueError('Diagnostic changed additional solver inputs')
        entries['extra-pressure-correction'] = entry
        entry['runtime_s'] = elapsed
        save_json(output / 'audit.json', record)
        result = measure_trachea(folder, mesh, base, eccentric.geometry, log)
        entry['converged'] = result['converged']
        entry['mass_imbalance_pct'] = result['mass_imbalance_pct']
        entry['max_plane_flow_error_pct'] = result['max_plane_flow_error_pct']
        entry['target_flow_error_pct'] = result['target_flow_error_pct']
        entry['wall_absolute_flow_m3_s'] = result['wall_absolute_flow_m3_s']
        entry['accepted'] = (entry['converged']
                             and max(entry[key] for key in ('mass_imbalance_pct', 'max_plane_flow_error_pct',
                                                            'target_flow_error_pct')) <= base.mass_imbalance_limit_pct
                             and entry['wall_absolute_flow_m3_s'] <= 1e-12 * result['inlet_flow_m3_s'])
        save_json(output / 'audit.json', record)
        save_json(folder / 'metrics.json', result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase3-run', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--diagnostic', action='store_true')
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    audit(args.phase3_run, args.output, args.diagnostic)


if __name__ == '__main__':
    main()
