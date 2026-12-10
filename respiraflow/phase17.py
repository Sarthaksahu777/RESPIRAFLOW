"""Controlled Case 03 inlet and outlet sensitivity cases on the saved refined mesh."""
import argparse
from pathlib import Path
import re
import shutil

import numpy as np
from shapely import LineString, distance, points, union_all

from . import phase6, phase8, phase12, phase13

ROOT = phase6.ROOT / 'results/case03-phase16-18'


def profile(patch):
    triangles = patch['tri']
    # Edge endpoints are identified by the native coordinates before projection.
    key = np.sort(np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)[1].reshape(-1, 3)
                  [:, [[0, 1], [1, 2], [2, 0]]], axis=2).reshape(-1, 2)
    _, index, counts = np.unique(key, axis=0, return_index=True, return_counts=True)
    normal = np.average(patch['normal'], axis=0, weights=patch['area'])
    axis = np.eye(3)[np.argmin(abs(normal))]
    x = np.cross(normal, axis)
    x /= np.linalg.norm(x)
    y = np.cross(normal, x)
    xy = triangles @ np.column_stack((x, y))
    rim = xy[:, [[0, 1], [1, 2], [2, 0]], :].reshape(-1, 2, 2)[index[counts == 1]]
    distance_to_rim = distance(points(xy.mean(1)), union_all([LineString(row) for row in rim]))
    integral = distance_to_rim @ patch['area']
    if not np.isfinite(integral) or integral <= 0:
        raise ValueError('The inlet profile needs a finite open cap with a rim')
    expected = distance_to_rim / integral * phase6.FLOW
    return -expected[:, None] * patch['normal']


def run(name, root):
    source, baseline = phase12.SOURCE, phase12.DEFAULT
    baseline_state, inputs = phase12.baseline_audit(source)
    ref = baseline / 'refined'
    geometry = baseline_state['surfaces']['fine']
    case = root / name
    case.mkdir(parents=True)
    for folder in ('0', 'constant', 'system'):
        shutil.copytree(ref / folder, case / folder)
    mesh, _ = phase6.mesh_boundaries(case, geometry, frame='ras')
    mesh['frame'] = 'ras'
    initial = phase13.read_case(ref, geometry)
    # Only the initial internal velocity is carried over. Each case iterates to its own steady state.
    u = case / '0/U'
    data = u.read_text(encoding='ascii')
    if name == 'inlet-profile':
        velocities = profile(initial['patches']['inlet'])
        vector_rows = '\n'.join('(%.15g %.15g %.15g)' % tuple(row) for row in velocities)
        data, changes = re.subn(r'inlet \{[^{}]+\}', lambda _: (
            f'inlet {{ type fixedValue; value nonuniform List<vector>\n{len(velocities)}\n(\n{vector_rows}\n); }}'),
                      data, count=1)
        if changes != 1:
            raise ValueError('The saved inlet velocity definition could not be replaced')
    else:
        p = case / '0/p'
        original = p.read_text(encoding='ascii')
        token = 'outlet_right { type fixedValue; value uniform 0; }'
        if original.count(token) != 1:
            raise ValueError('The saved right outlet pressure definition could not be replaced')
        p.write_text(original.replace(token,
            f'outlet_right {{ type fixedValue; value uniform {0.05 / phase6.CONFIG.density_kg_m3:.15g}; }}'),
                     encoding='ascii')
    rows = '\n'.join('(%.15g %.15g %.15g)' % tuple(row) for row in initial['velocity'])
    u.write_text(data.replace('internalField uniform (0 0 0);',
                              f'internalField nonuniform List<vector>\n{len(initial["velocity"])}\n(\n{rows}\n);'),
                 encoding='ascii')
    result = phase12.solve_case(case, mesh, phase6.FLOW)
    if not result['accepted']:
        raise ValueError(f'{name} solver did not pass verification. See {case}')
    metrics, _ = phase13.measure(case, geometry, baseline_state['geometry'], result)
    phase6.save_json(case / 'metrics.json', metrics)
    if inputs != phase12.saved_inputs(source):
        raise RuntimeError('The accepted Phase 8–11 inputs changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=('inlet-profile', 'outlet-pressure'))
    parser.add_argument('--output', type=Path, default=ROOT)
    args = parser.parse_args()
    phase8.configure_foam()
    run(args.name, args.output.resolve())


if __name__ == '__main__':
    main()
