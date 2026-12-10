"""Extend the recorded Case 03 study without modifying its accepted inputs."""
import argparse
from hashlib import file_digest
import json
import logging
from pathlib import Path
import shutil

from . import phase6, phase8
from .phase6_conditioning import condition_case

ROOT = phase6.ROOT
SOURCE = phase8.SOURCE
DEFAULT = ROOT / 'results/case03-phase12-15'
INPUTS = ('0/U', '0/p', 'constant/physicalProperties', 'constant/momentumTransport',
          'system/controlDict', 'system/fvSchemes', 'system/fvSolution')
TARGET_RATIO = 1.42


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def saved_inputs(source):
    return {name: {key: digest(source / 'prepared' / name / key) for key in
                   (*INPUTS, 'domain.off', 'surface-audit.json', 'constant/polyMesh/points',
                    'constant/polyMesh/faces', 'constant/polyMesh/owner',
                    'constant/polyMesh/neighbour', 'constant/polyMesh/boundary')}
            for name in ('coarse', 'fine')}


def baseline_audit(source):
    state = read_json(source / 'results/pipeline-status.json')
    if state['status'] != 'numerically verified':
        raise ValueError('The Phase 8–11 benchmark must have passed')
    if phase8.hashes(source) != read_json(source / 'prepared/source-hashes.json'):
        raise ValueError('The original Slicer inputs differ from the Phase 8–11 source hashes')
    saved = saved_inputs(source)
    if any(saved['coarse'][key] != saved['fine'][key] for key in INPUTS):
        raise ValueError('The recorded coarse and fine benchmark settings differ')
    for name in phase8.PORTS:
        coarse, fine = (state['surfaces'][k]['boundaries'][name] for k in ('coarse', 'fine'))
        for key in ('point_ras_mm', 'outward_normal'):
            if coarse[key] != fine[key]:
                raise ValueError(f'{name} plane definition differs across the benchmark meshes')
    return state, saved


def prepare_third(out, fine, geometry, carina):
    out.mkdir()
    for key in (*INPUTS, 'domain.off'):
        target = out / key
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fine / key, target)
    # Preserve the fine surface triangulation and volume boundary exactly.
    far, near = (.74 / TARGET_RATIO, .46 / TARGET_RATIO)
    phase6.tetrahedral_mesh(out, geometry, phase6.GMSH, min_size_m=near*.001, max_size_m=far*.001,
                           size_field=phase8.refinement(geometry, carina, near, far))
    mesh, initial = phase8.inspect_mesh(out, geometry)
    phase6.save_json(out / 'mesh-quality-initial.json', initial)
    if initial['accepted']:
        return mesh, initial
    shutil.copyfile(out / 'checkMesh.log', out / 'checkMesh-initial.log')
    if not initial['patches_passed'] or initial['regions'] != 1:
        raise ValueError('The initial third mesh failed connectivity or patch transfer')
    correction = condition_case(out / 'airway.msh', out / 'conditioning', case01=False)
    phase6.save_json(out / 'mesh-conditioning.json', correction)
    original = (out / 'constant/polyMesh').resolve()
    archived = (out / 'initial-polyMesh').resolve()
    replacement = (out / 'conditioning/constant/polyMesh').resolve()
    if not all(path.is_relative_to(out.resolve()) for path in (original, archived, replacement)):
        raise ValueError('Mesh installation paths must stay inside the case')
    original.rename(archived)
    replacement.rename(original)
    return phase8.inspect_mesh(out, geometry)


def solve_case(case, mesh, flow):
    (case / 'airway.foam').touch()
    log, duration, failure = phase6.solve(case)
    verification = phase6.verify(case, mesh, log, True, duration, failure, target_flow=flow)
    phase6.save_json(case / 'verification.json', verification)
    phase8.convergence_plot(case)
    return verification


def runs(source, out):
    baseline, digests = baseline_audit(source)
    fine = source / 'prepared/fine'
    geometry = baseline['surfaces']['fine']
    coarse_geometry = baseline['surfaces']['coarse']
    phase6.save_json(out / 'baseline-audit.json', {
        'hashes': digests, 'same_case_dictionaries': True, 'same_boundary_planes': True,
        'same_coarse_fine_facets': digests['coarse']['domain.off'] == digests['fine']['domain.off'],
        'surface_comparison': {name: {
            'coarse_area_mm2': coarse_geometry['boundaries'][name]['area_mm2'],
            'fine_area_mm2': geometry['boundaries'][name]['area_mm2']} for name in phase8.PORTS},
        'coarse_enclosed_volume_mm3': coarse_geometry['audit']['oriented_triangle_integral_mm3'],
        'fine_enclosed_volume_mm3': geometry['audit']['oriented_triangle_integral_mm3'],
    })
    third = out / 'refined'
    mesh, quality = prepare_third(third, fine, geometry, baseline['geometry']['centreline']['carina_ras_mm'])
    phase6.save_json(third / 'mesh-quality.json', quality)
    if not quality['accepted'] or quality['cells'] <= baseline['meshes']['fine']['cells']:
        raise ValueError(f'Third mesh failed the native or refinement gate. See {third}')
    if any(digest(third / key) != digests['fine'][key] for key in (*INPUTS, 'domain.off')):
        raise ValueError('The refined case changed a benchmark input or the fine boundary surface')
    verified = solve_case(third, mesh, phase6.FLOW)
    if not verified['accepted']:
        raise ValueError(f'Third solution failed verification. See {third}')
    failed = []
    for rate in (3, 9):
        case = out / f'flow-{rate}'
        case.mkdir()
        for directory in ('0', 'constant', 'system'):
            shutil.copytree(third / directory, case / directory)
        flow = phase6.FLOW * rate / 6
        phase6.write_fields(case, flow=flow)
        if not solve_case(case, mesh, flow)['accepted']:
            failed.append(rate)
    if digests != saved_inputs(source):
        raise ValueError('The saved Case 03 inputs changed during execution')
    if phase8.hashes(source) != read_json(source / 'prepared/source-hashes.json'):
        raise ValueError('The original Slicer inputs changed during execution')
    if failed:
        raise ValueError(f'Flow rates failed terminal verification: {failed} L/min. See {out}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=DEFAULT)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    phase8.configure_foam()
    args.output.mkdir(parents=True)
    runs(args.source.resolve(), args.output.resolve())


if __name__ == '__main__':
    main()
