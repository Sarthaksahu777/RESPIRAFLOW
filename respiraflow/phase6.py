"""Run one steady engineering airflow case on the proximal AeroPath Case 01 lumen."""

import argparse
from dataclasses import replace
import json
import logging
from pathlib import Path
import re
import shutil
import subprocess
from time import perf_counter

import numpy as np

from .benchmark import load_config
from .foam import NUMBER, latest_fields, patch_body, read_field, read_foam, read_list, run_tool, write_controls
from .geometry import write_dictionary
from .measure import converged, residual_history, write_rows
from .phase6_conditioning import condition_case
from .phase6_geometry import SOURCE_HASH, STL, source_hashes
from .phase6_proximal_geometry import PLANES, prepare_proximal

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'local_data/phase5_demo/aeropath_case_01'
FLOW = 1e-4  # m^3/s, prescribed 6 L/min
OUTLETS = ('outlet_right', 'outlet_left')
PATCHES = (*PLANES, 'wall')
GMSH = ROOT / '.tools/foamwin14/gmsh/gmsh.exe'
MESH_AREA_TOLERANCE_PCT = .01
OUTLET_BACKFLOW_LIMIT_PCT = 5
LOCAL_FLUX_LIMIT = 1e-5
CONFIG = replace(load_config(ROOT / 'configs/phase1.json'), max_iterations=1500)


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def run_gmsh(case: Path, name: str, dimension: str, gmsh: Path) -> None:
    logging.info('Gmsh %sD in %s', dimension, case)
    subprocess.run([str(gmsh.resolve()), f'{name}.geo', f'-{dimension}', '-format', 'msh2',
                    '-nopopup', '-o', f'{name}.msh', '-log', f'{name}-gmsh.log'],
                   cwd=case, check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if not (case / f'{name}.msh').is_file():
        raise RuntimeError(f'Gmsh did not write {name}.msh')


def tetrahedral_mesh(case: Path, geometry: dict, gmsh: Path, *,
                     min_size_m=.00072, max_size_m=.00145, size_field='') -> None:
    # Gmsh keeps the audited triangles as its boundary to preserve all cap regions.
    surface = case / 'domain.off'
    with surface.open(encoding='ascii') as stream:
        if stream.readline().strip() != 'OFF':
            raise ValueError(f'Expected an OFF surface at {surface}')
        vertices, triangles, _ = map(int, stream.readline().split())
        counts = {'wall': geometry['wall_faces'],
                  **{name: cap['cap_faces'] for name, cap in geometry['boundaries'].items()}}
        if sum(counts.values()) != triangles:
            raise ValueError('Surface patch counts do not cover all faces')
        with (case / 'surface.msh').open('w', encoding='ascii') as msh:
            msh.write(f'$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$Nodes\n{vertices}\n')
            for index in range(1, vertices + 1):
                msh.write(f'{index} {stream.readline()}')
            msh.write(f'$EndNodes\n$Elements\n{triangles}\n')
            index = 0
            for region, count in enumerate(counts.values(), 1):
                for _ in range(count):
                    _, a, b, c = map(int, stream.readline().split())
                    index += 1
                    msh.write(f'{index} 2 2 0 {region} {a+1} {b+1} {c+1}\n')
            msh.write('$EndElements\n')
    groups = '\n'.join(f'Physical Surface("{name}", {i}) = {{{i}}};'
                       for i, name in enumerate(counts, 1))
    regions = ', '.join(str(i) for i in range(1, len(counts) + 1))
    (case / 'airway.geo').write_text(f"""
Merge "surface.msh";
Surface Loop(7) = {{{regions}}};
Volume(7) = {{7}};
{groups}
Physical Volume("air", 7) = {{7}};
Mesh.MeshOnlyEmpty = 1;
Mesh.Algorithm3D = 10;
Mesh.Optimize = 1;
Mesh.MshFileVersion = 2.2;
Mesh.MeshSizeExtendFromBoundary = 0;
Mesh.MeshSizeMin = {min_size_m:.12g};
Mesh.MeshSizeMax = {max_size_m:.12g};
{size_field}
""", encoding='ascii')
    run_gmsh(case, 'airway', '3', gmsh)
    run_tool(case, 'gmshToFoam', 'airway.msh')
    boundary = case / 'constant/polyMesh/boundary'
    # Gmsh physical names survive the conversion. Its wall region imports as type patch.
    text, changes = re.subn(r'(?m)(^\s*wall\s*\{\s*type\s+)patch;', r'\g<1>wall;',
                           boundary.read_text(encoding='ascii'))
    if changes != 1:
        raise ValueError('Expected one converted wall patch')
    boundary.write_text(text, encoding='ascii')


def write_fields(case: Path, *, flow=FLOW) -> None:
    outlets_u = '\n'.join(f'{name} {{ type pressureInletOutletVelocity; value uniform (0 0 0); }}'
                          for name in OUTLETS)
    outlets_p = '\n'.join(f'{name} {{ type fixedValue; value uniform 0; }}' for name in OUTLETS)
    write_dictionary(case / '0/U', f"""
dimensions [0 1 -1 0 0 0 0];
internalField uniform (0 0 0);
boundaryField
{{
    inlet {{ type flowRateInletVelocity; volumetricFlowRate {flow}; value uniform (0 0 0); }}
    {outlets_u}
    wall {{ type noSlip; }}
}}
""", 'volVectorField')
    write_dictionary(case / '0/p', f"""
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0;
boundaryField
{{
    inlet {{ type zeroGradient; }}
    {outlets_p}
    wall {{ type zeroGradient; }}
}}
""", 'volScalarField')


def mesh_boundaries(case: Path, geometry: dict, *, frame='lps') -> tuple[dict, dict]:
    mesh = case / 'constant/polyMesh'
    points = read_list(read_foam(mesh / 'points'), 3)
    owners = read_list(read_foam(mesh / 'owner'), dtype=int)
    neighbours = read_list(read_foam(mesh / 'neighbour'), dtype=int)
    n_cells = int(max(owners.max(), neighbours.max())) + 1
    face_file = read_foam(mesh / 'faces')
    faces = [np.fromstring(indices, dtype=int, sep=' ')
             for indices in re.findall(r'\d+\s*\(([^()]*)\)', face_file)]
    if len(faces) != len(owners):
        raise ValueError('Face/owner length mismatch')
    boundaries = read_foam(mesh / 'boundary')
    actual = {k for k in re.findall(r'(?m)^\s*(\w+)\s*\{', boundaries)
              if int(re.search(r'\bnFaces\s+(\d+);', patch_body(boundaries, k))[1])}
    if actual != set(PATCHES):
        raise ValueError(f'Unexpected nonempty mesh patches: {sorted(actual)}')
    patches = {}
    info = {}
    for name in PATCHES:
        body = patch_body(boundaries, name)
        start = int(re.search(r'\bstartFace\s+(\d+);', body)[1])
        count = int(re.search(r'\bnFaces\s+(\d+);', body)[1])
        kind = re.search(r'\btype\s+(\w+);', body)[1]
        if kind != ('wall' if name == 'wall' else 'patch'):
            raise ValueError(f'Unexpected patch type for {name}: {kind}')
        patches[name] = {'slice': slice(start, start + count)}
        if name == 'wall':
            info[name] = {'faces': count}
            continue
        areas, centers, normals = [], [], []
        for face in faces[start:start + count]:
            vertices = points[face]
            center = vertices.mean(axis=0)
            area_vector = np.cross(vertices - center, np.roll(vertices, -1, axis=0) - center).sum(0) / 2
            centers.append(center)
            normals.append(area_vector)
            areas.append(np.linalg.norm(area_vector))
        areas, normals = np.array(areas), np.array(normals)
        patches[name]['areas'] = areas
        goal = geometry['boundaries'][name]
        area_error = 100 * (areas.sum() * 1e6 / goal['area_mm2'] - 1)
        info[name] = {
            'faces': count, 'area_mm2': float(areas.sum() * 1e6), 'area_change_pct': float(area_error),
            f'centroid_{frame}_mm': (1000 * np.average(centers, axis=0, weights=areas)).tolist(),
            'aligned_area_fraction': float(normals.sum(0) @ goal['outward_normal'] / areas.sum()),
        }
    return {'owners': owners, 'neighbours': neighbours, 'cells': n_cells, 'patches': patches}, info


NONFINITE_RESIDUAL = re.compile(r'residual = [+-]?(?:nan|inf)\b', re.I)


def solve(case: Path) -> tuple[str, float, str | None]:
    executable = shutil.which('foamRun')
    if not executable:
        raise RuntimeError('foamRun is unavailable. Load the FoamWin OpenFOAM 14 shell.')
    log = case / 'foamRun.log'
    logging.info('foamRun in %s (log %s)', case.name, log)
    started = perf_counter()
    reason = None
    with log.open('wb') as writer, log.open(encoding='ascii', errors='replace') as reader:
        with subprocess.Popen([executable], cwd=case, stdout=writer,
                              stderr=subprocess.STDOUT) as process:
            while process.poll() is None:
                if any(NONFINITE_RESIDUAL.search(line) for line in reader):
                    process.terminate()
                    reason = 'Stopped after a non-finite solver residual'
                    break
                try:
                    process.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    continue
            code = process.wait()
    output = log.read_text(encoding='ascii', errors='replace')
    if NONFINITE_RESIDUAL.search(output):
        reason = reason or 'Solver reported a non-finite residual'
    if code and reason is None:
        reason = f'foamRun exited with code {code}'
    return output, perf_counter() - started, reason


def write_solver_history(case: Path, log: str) -> tuple[list[dict], list[list[str]]]:
    history = residual_history(log)
    columns = ('iteration', 'p', 'Ux', 'Uy', 'Uz')
    write_rows(case / 'residuals.csv', list(columns),
               ([row.get(key, '') for key in columns] for row in history))
    continuity = []
    entry = rf'(?:{NUMBER}|[+-]?(?:nan|inf))'
    for time in re.split(r'(?m)^\s*Time = ', log)[1:]:
        iteration = re.match(NUMBER, time)[0]
        values = re.findall(
            rf'sum local = ({entry}), global = ({entry}), cumulative = ({entry})', time, re.I)
        continuity.extend([iteration, *row] for row in values)
    write_rows(case / 'continuity.csv', ['iteration', 'sum_local', 'global', 'cumulative'], continuity)
    return history, continuity


def verify(case: Path, mesh: dict, log: str, mesh_accepted: bool,
           solver_seconds: float, failure: str | None, *, target_flow=FLOW) -> dict:
    history, continuity = write_solver_history(case, log)
    if failure:
        finite = [row for row in continuity if np.isfinite(np.asarray(row, dtype=float)).all()]
        return {
            'accepted': False, 'solver_seconds': solver_seconds, 'solver_failure': failure,
            'checks': {'mesh_accepted': mesh_accepted, 'residual_convergence': False,
                       'mass_conservation': None},
            'last_finite_continuity': finite[-1] if finite else None,
            'last_logged_continuity': continuity[-1] if continuity else None,
        }
    try:
        results = measure(case, mesh, log, history, mesh_accepted, target_flow=target_flow)
    except (RuntimeError, ValueError, OSError) as exc:
        return {'accepted': False, 'solver_seconds': solver_seconds, 'measurement_failure': str(exc),
                'checks': {'mesh_accepted': mesh_accepted, 'mass_conservation': None}}
    results['solver_seconds'] = solver_seconds
    return results


def plot_fields(case: Path) -> None:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    with np.load(case / 'converged-fields.npz', allow_pickle=False) as data:
        xyz = data['cell_centres_lps_mm']
        pressure = data['gauge_pressure_pa']
        speed = np.linalg.norm(data['velocity_lps_m_s'], axis=1)
    x, y, z = xyz.T
    # An oblique band follows the trachea in the sagittal projection and crosses both branches.
    keep = np.abs(y + 148 + .30 * (z + 190)) <= 1
    figure, axes = plt.subplots(1, 2, figsize=(7.4, 5.2), layout='constrained', sharey=True)
    for ax, values, label, colors in zip(
        axes, (pressure, speed), ('Static gauge pressure (Pa)', 'Speed (m/s)'),
        ('viridis', 'magma'), strict=True
    ):
        artist = ax.scatter(x[keep], z[keep], c=values[keep], s=2, cmap=colors, linewidths=0)
        ax.set(xlabel='LPS X (mm)', aspect='equal')
        figure.colorbar(artist, ax=ax, label=label, shrink=.7)
    axes[0].set_ylabel('LPS Z (mm)')
    figure.suptitle('AeroPath Case 01 at 6 L/min, cell centres within the oblique band')
    figure.savefig(case / 'field-slice.png', dpi=170)
    plt.close(figure)



def conservative_cell_flux(owners, neighbours, face_flux, cells):
    """Owner-oriented flux is outgoing for the owner and incoming for the neighbour."""
    return (np.bincount(owners, weights=face_flux, minlength=cells)
            - np.bincount(neighbours, weights=face_flux[:len(neighbours)], minlength=cells))


def measure(case: Path, mesh: dict, log: str, history: list[dict], mesh_accepted: bool, *, target_flow=FLOW) -> dict:
    time = latest_fields(case)
    frame = mesh.get('frame', 'lps')
    phi = read_foam(time / 'phi')
    owners, neighbours = mesh['owners'], mesh['neighbours']
    internal = read_field(phi, 'internalField', len(neighbours))
    face_flux = np.zeros(len(owners))
    face_flux[:len(internal)] = internal
    metrics = {}
    for name, patch in mesh['patches'].items():
        where = patch['slice']
        values = read_field(patch_body(phi, name), 'value', where.stop - where.start)
        face_flux[where] = values
        positive, negative = float(np.maximum(values, 0).sum()), float(-np.minimum(values, 0).sum())
        metrics[name] = {'net_outward_m3_s': float(values.sum()), 'outward_m3_s': positive,
                         'inward_m3_s': negative}
        if name in OUTLETS:
            metrics[name]['backflow_pct_of_outward'] = 100 * negative / positive if positive else None
    inlet = -metrics['inlet']['net_outward_m3_s']
    net_outlets = sum(metrics[name]['net_outward_m3_s'] for name in OUTLETS)
    wall = metrics['wall']['net_outward_m3_s']
    if inlet <= 0:
        raise ValueError('Terminal inlet did not carry net inflow')
    # Conservative finite-volume continuity from the native face flux, including every wall face.
    cell_net = conservative_cell_flux(owners, neighbours, face_flux, mesh['cells'])
    residual_ok = converged(log, history, CONFIG.initial_residual_limit, float(time.name))
    balance = 100 * abs(net_outlets + wall - inlet) / inlet
    inlet_error = 100 * abs(inlet - target_flow) / target_flow
    wall_absolute = metrics['wall']['inward_m3_s'] + metrics['wall']['outward_m3_s']
    local = np.abs(cell_net).sum() / inlet
    mass_ok = (balance <= CONFIG.mass_imbalance_limit_pct and inlet_error <= 0.01
               and wall_absolute <= inlet * 1e-10 and local <= LOCAL_FLUX_LIMIT
               and all(metrics[n]['net_outward_m3_s'] > 0 for n in OUTLETS))
    outlet_ok = all(metrics[n]['backflow_pct_of_outward'] is not None
                    and metrics[n]['backflow_pct_of_outward'] <= OUTLET_BACKFLOW_LIMIT_PCT for n in OUTLETS)
    checks = {'mesh_accepted': mesh_accepted, 'residual_convergence': residual_ok,
              'mass_conservation': bool(mass_ok),
              'outlet_backflow': outlet_ok}
    result = {
        'checks': checks, 'accepted': all(checks.values()), 'iteration': float(time.name),
        'last_initial_residuals': history[-1] if history else {}, 'patch_fluxes': metrics,
        'inlet_mass_kg_s': inlet * CONFIG.density_kg_m3,
        'outlet_mass_kg_s': net_outlets * CONFIG.density_kg_m3,
        'net_mass_imbalance_pct': balance, 'inlet_target_error_pct': inlet_error,
        'wall_absolute_flux_m3_s': wall_absolute, 'cell_flux_l1_over_inlet': float(local),
        'cell_flux_max_m3_s': float(np.abs(cell_net).max()),
    }
    if result['accepted']:
        velocity = read_field(read_foam(time / 'U'), 'internalField', mesh['cells'], 3)
        p = read_foam(time / 'p')
        pressure = read_field(p, 'internalField', mesh['cells']) * CONFIG.density_kg_m3
        inlet_patch = mesh['patches']['inlet']
        # zeroGradient makes inlet patch pressure equal to the adjacent cell value.
        mean_p = {'inlet': float(np.average(pressure[owners[inlet_patch['slice']]],
                                            weights=inlet_patch['areas']))}
        for name in OUTLETS:
            areas = mesh['patches'][name]['areas']
            values = read_field(patch_body(p, name), 'value', len(areas))
            mean_p[name] = float(np.average(values, weights=areas) * CONFIG.density_kg_m3)
        outlet_p = sum(mean_p[name] * metrics[name]['net_outward_m3_s'] for name in OUTLETS) / net_outlets
        drop = mean_p['inlet'] - outlet_p
        speeds = np.linalg.norm(velocity, axis=1)
        run_tool(case, 'foamPostProcess', '-func', 'writeCellCentres', '-latestTime')
        centres = read_field(read_foam(time / 'C'), 'internalField', mesh['cells'], 3)
        peak = int(speeds.argmax())
        result['outputs'] = {
            'area_mean_gauge_pressure_pa': mean_p,
            'static_pressure_drop_pa': drop, 'resistance_pa_s_m3': drop / inlet,
            'peak_speed_m_s': float(speeds[peak]), f'peak_{frame}_mm': (centres[peak] * 1000).tolist(),
            'outlet_split_pct': {name: 100 * metrics[name]['net_outward_m3_s'] / net_outlets
                                 for name in OUTLETS},
            'bulk_reynolds_number': {
                name: CONFIG.density_kg_m3 * abs(metrics[name]['net_outward_m3_s'])
                * np.sqrt(4 / (np.pi * patch['areas'].sum())) / CONFIG.dynamic_viscosity_pa_s
                for name, patch in mesh['patches'].items() if name != 'wall'
            },
            'speed_quantiles_m_s': dict(zip(('min', 'p05', 'p50', 'p95', 'p99', 'max'),
                                          np.quantile(speeds, [0, .05, .50, .95, .99, 1]).tolist())),
            'static_pressure_range_pa': [float(pressure.min()), float(pressure.max())],
        }
        np.savez_compressed(case / 'converged-fields.npz', **{f'cell_centres_{frame}_mm': centres * 1000,
                            'gauge_pressure_pa': pressure, f'velocity_{frame}_m_s': velocity})
    return result


def run(source: Path, case: Path, gmsh: Path, condition_from: Path | None = None) -> bool:
    source = source.resolve()
    case = case.resolve()
    case.mkdir(parents=True, exist_ok=False)
    before = source_hashes(source)
    save_json(case / 'source-hashes.json', before)
    if before[STL] != SOURCE_HASH:
        raise ValueError('Repaired STL SHA-256 differs from the accepted Phase 5 file')
    try:
        write_controls(case, CONFIG)
        if condition_from:
            if before != json.loads((condition_from / 'source-hashes.json').read_text()):
                raise ValueError('Previous mesh and current inputs have different digests')
            geometry = json.loads((condition_from / 'geometry.json').read_text())
            correction = condition_case(condition_from / 'airway.msh', case)
            save_json(case / 'conditioning.json', correction)
        else:
            geometry = prepare_proximal(source, case, lambda directory, name, dim:
                                        run_gmsh(directory, name, dim, gmsh))
            tetrahedral_mesh(case, geometry, gmsh)
        save_json(case / 'geometry.json', geometry)
        check, _ = run_tool(case, 'checkMesh', '-allTopology', '-allGeometry')
        mesh, patches = mesh_boundaries(case, geometry)
        good_boundaries = all(abs(p['area_change_pct']) <= MESH_AREA_TOLERANCE_PCT
                              and p['aligned_area_fraction'] >= .999
                              for name, p in patches.items() if name != 'wall')
        connected = re.search(r'Number of regions:\s*1\s', check) is not None
        good_quality = 'Mesh OK.' in check and connected
        save_json(case / 'mesh.json', {'cells': mesh['cells'], 'patches': patches,
                                       'quality_passed': good_quality, 'boundaries_passed': good_boundaries})
        if not (good_boundaries and good_quality and 'Cell volumes OK.' in check):
            save_json(case / 'verification.json', {
                'accepted': False, 'solver_started': False,
                'checks': {'mesh_quality': good_quality, 'mesh_boundaries': good_boundaries},
                'reason': 'Mesh did not pass mandatory acceptance checks',
            })
            return False
        write_fields(case)
        (case / 'airway.foam').touch()
        log, elapsed, failure = solve(case)
        results = verify(case, mesh, log, good_quality, elapsed, failure)
        results['solver_started'] = True
        save_json(case / 'verification.json', results)
        if results['accepted']:
            plot_fields(case)
        return results['accepted']
    finally:
        after = source_hashes(source)
        save_json(case / 'source-hashes-after.json', after)
        if before != after:
            raise RuntimeError('Phase 5 input hashes changed during the run')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--gmsh', type=Path, default=GMSH)
    parser.add_argument('--condition-from', type=Path,
                        help='Apply the documented correction to the initial Case 01 mesh')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    try:
        return 0 if run(args.source, args.output, args.gmsh, args.condition_from) else 2
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        logging.error('%s', exc)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
