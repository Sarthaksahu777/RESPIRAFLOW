"""Extract Case 03 engineering metrics from terminal native OpenFOAM fields."""
import re

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components

from . import phase6, phase8
from .foam import latest_fields, patch_body, read_field, read_foam, read_list
from .phase6_conditioning import signed_volumes


def cell_vertices(faces, owners, neighbours, point_count, cell_count):
    """Decode the four unique point labels of every tetrahedron in native cell order."""
    shared = faces[:len(neighbours)]
    keys = np.concatenate(((owners[:, None] * point_count + faces).ravel(),
                           (neighbours[:, None] * point_count + shared).ravel()))
    keys = np.unique(keys)
    if len(keys) != 4 * cell_count or np.any(keys.reshape(-1, 4) // point_count != np.arange(cell_count)[:, None]):
        raise ValueError('Expected exactly four vertices in each native mesh cell')
    return keys.reshape(-1, 4) % point_count


def native_grid(case):
    poly = case / 'constant/polyMesh'
    points = read_list(read_foam(poly / 'points'), 3)
    face_data = read_foam(poly / 'faces')
    faces = read_list(re.sub(r'\b3\s*\(', '(', face_data), 3, dtype=int)
    owners = read_list(read_foam(poly / 'owner'), dtype=int)
    neighbours = read_list(read_foam(poly / 'neighbour'), dtype=int)
    cells = int(max(owners.max(), neighbours.max(initial=-1))) + 1
    tetrahedra = cell_vertices(faces, owners, neighbours, len(points), cells)
    return points,faces,owners,neighbours,tetrahedra


def read_case(case, geometry, *, field_time=None):
    poly = case / 'constant/polyMesh'
    points,faces,owners,neighbours,tetrahedra = native_grid(case)
    cells = len(tetrahedra)
    xyz = points[tetrahedra]
    centres = xyz.mean(1)
    volumes = np.abs(signed_volumes(xyz))
    if np.any(volumes <= 0):
        raise ValueError('The reconstructed mesh contains a zero-volume cell')
    time = latest_fields(case) if field_time is None else case / str(field_time)
    U, P, Phi = [read_foam(time / key) for key in ('U', 'p', 'phi')]
    rho = phase6.CONFIG.density_kg_m3
    p = read_field(P, 'internalField', cells) * rho
    u = read_field(U, 'internalField', cells, 3)
    flux = np.empty(len(faces))
    flux[:len(neighbours)] = read_field(Phi, 'internalField', len(neighbours))
    boundary = read_foam(poly / 'boundary')
    patches = {}
    for name in (*phase8.PORTS, 'wall'):
        body = patch_body(boundary, name)
        start, count = [int(re.search(rf'\b{key}\s+(\d+);', body)[1]) for key in ('startFace', 'nFaces')]
        sl = slice(start, start + count)
        tri = points[faces[sl]]
        area_vector = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) * .5
        area = np.linalg.norm(area_vector, axis=1)
        flux[sl] = read_field(patch_body(Phi, name), 'value', count)
        patches[name] = {
            'slice': sl, 'tri': tri, 'area': area, 'normal': area_vector / area[:, None],
            'p': (read_field(patch_body(P, name), 'value', count) * rho if name in phase6.OUTLETS else p[owners[sl]]),
            'u': (np.zeros((count, 3)) if name == 'wall' else read_field(patch_body(U, name), 'value', count, 3)),
        }
        if name != 'wall' and not np.isclose(area.sum() * 1e6, geometry['boundaries'][name]['area_mm2'], rtol=1e-4):
            raise ValueError(f'Unexpected area at native {name} patch')
    return {'points': points, 'faces': faces, 'owners': owners, 'neighbours': neighbours,
            'tetrahedra': tetrahedra, 'centres': centres, 'volumes': volumes, 'velocity': u,
            'pressure': p, 'flux': flux, 'patches': patches}


def pressure_flow(data):
    rho = phase6.CONFIG.density_kg_m3
    patches = {}
    for name, patch in data['patches'].items():
        flux = data['flux'][patch['slice']]
        area = patch['area']
        speed = np.linalg.norm(patch['u'], axis=1)
        pressure = patch['p']
        through = np.maximum(-flux if name == 'inlet' else flux, 0)
        patches[name] = {
            'area_mm2': float(1e6 * area.sum()), 'outward_flow_l_min': float(60000 * flux.sum()),
            'area_mean_static_pa': float(np.average(pressure, weights=area)),
            'area_mean_speed_m_s': float(np.average(speed, weights=area)),
            'mean_outward_normal_velocity_m_s': float(flux.sum() / area.sum()),
            'reverse_flow_l_min': float(60000 * (np.maximum(flux, 0) if name == 'inlet' else np.maximum(-flux, 0)).sum()),
        }
        if name != 'wall':
            if not np.any(through > 0):
                raise ValueError(f'No through-flow at {name}')
            patches[name]['through_flux_mean_total_pa'] = float(
                np.average(pressure + .5 * rho * speed**2, weights=through))
    inlet = patches['inlet']
    outflow = sum(patches[name]['outward_flow_l_min'] for name in phase6.OUTLETS)
    speeds = np.linalg.norm(data['velocity'], axis=1)
    net = phase6.conservative_cell_flux(data['owners'], data['neighbours'], data['flux'], len(speeds))
    return {
        'patches': patches, 'inlet_flow_l_min': -inlet['outward_flow_l_min'], 'outlets_flow_l_min': outflow,
        'flow_split_pct': {key: 100 * patches[key]['outward_flow_l_min'] / outflow for key in phase6.OUTLETS},
        'static_drop_pa': {key: inlet['area_mean_static_pa'] - patches[key]['area_mean_static_pa']
                           for key in phase6.OUTLETS},
        'total_pressure_loss_pa': {key: inlet['through_flux_mean_total_pa'] - patches[key]['through_flux_mean_total_pa']
                                   for key in phase6.OUTLETS},
        'flow_weighted_static_drop_pa': inlet['area_mean_static_pa'] - sum(
            patches[key]['area_mean_static_pa'] * patches[key]['outward_flow_l_min'] / outflow for key in phase6.OUTLETS),
        'combined_total_pressure_loss_pa': inlet['through_flux_mean_total_pa'] - sum(
            patches[key]['through_flux_mean_total_pa'] * patches[key]['outward_flow_l_min'] / outflow
            for key in phase6.OUTLETS),
        'peak_speed_m_s': float(speeds.max()),
        'volume_mean_speed_m_s': float(np.average(speeds, weights=data['volumes'])),
        'global_imbalance_pct': 100 * abs(sum(p['outward_flow_l_min'] for p in patches.values()))
        / abs(inlet['outward_flow_l_min']),
        'normalized_cell_balance_l1': float(np.abs(net).sum() / (-inlet['outward_flow_l_min'] / 60000)),
    }


def axial_reversal(data, geometry, source_geometry):
    """Screen against a documented piecewise axial direction; reversal alone cannot identify closed paths."""
    xyz = data['centres'] * 1000
    normal = {name: np.asarray(geometry['boundaries'][name]['outward_normal']) for name in phase8.PORTS}
    ridge = np.asarray(source_geometry['centreline']['carina_ras_mm'])
    upstream = (xyz - ridge) @ normal['inlet'] >= 0
    distances = []
    for name in phase6.OUTLETS:
        normal_vector = normal[name]
        delta = xyz - ridge
        longitudinal = np.maximum(delta @ normal_vector, 0)
        distances.append(np.linalg.norm(delta - longitudinal[:, None] * normal_vector, axis=1))
    axes = np.broadcast_to(normal['outlet_left'], xyz.shape).copy()
    axes[distances[0] < distances[1]] = normal['outlet_right']
    axes[upstream] = -normal['inlet']
    axial_speed = (data['velocity'] * axes).sum(1)
    volume = data['volumes']
    criterion = .02
    marked = axial_speed < -criterion
    selected = np.flatnonzero(marked)
    pockets = []
    if len(selected):
        a = data['owners'][:len(data['neighbours'])]
        b = data['neighbours']
        edges = marked[a] & marked[b]
        index = np.full(len(xyz), -1)
        index[selected] = np.arange(len(selected))
        graph = sparse.coo_matrix((np.ones(edges.sum()), (index[a[edges]], index[b[edges]])),
                                  shape=(len(selected), len(selected)))
        _, labels = connected_components(graph, directed=False)
        pocket_volume = np.bincount(labels, weights=volume[selected])
        wall_cells = data['owners'][data['patches']['wall']['slice']]
        wall_adjacent = set(labels[index[wall_cells[marked[wall_cells]]]])
        for key in np.argsort(pocket_volume)[-5:][::-1]:
            cells = selected[labels == key]
            pockets.append({'volume_mm3': float(pocket_volume[key] * 1e9),
                            'centroid_ras_mm': np.average(xyz[cells], weights=volume[cells], axis=0).tolist(),
                            'cells': len(cells), 'touches_wall': int(key) in wall_adjacent})
    return {'criterion_m_s': criterion, 'minimum_axial_m_s': float(axial_speed.min()),
            'reverse_volume_pct_by_threshold': {
                str(value): 100 * float(volume[axial_speed < -value].sum() / volume.sum())
                for value in (0., .02, .05)},
            'largest_connected_candidates': pockets}, axial_speed


def wall_gradient_proxy(data):
    wall = data['patches']['wall']
    cells = data['owners'][wall['slice']]
    u = data['velocity'][cells]
    n = wall['normal']
    dx = np.abs(((data['centres'][cells] - wall['tri'].mean(1)) * n).sum(1))
    if np.any(dx <= 0):
        raise ValueError('Wall-normal distance must be positive')
    tangential = u - (u*n).sum(1)[:, None] * n
    magnitude = phase6.CONFIG.dynamic_viscosity_pa_s * np.linalg.norm(tangential, axis=1) / dx
    return {'area_mean_pa': float(np.average(magnitude, weights=wall['area'])),
            'maximum_pa': float(magnitude.max()),
            'wall_normal_cell_distance_mm_min_median_max': np.quantile(dx*1000, [0, .5, 1]).tolist()}, magnitude


def measure(case, geometry, source_geometry, verification):
    data = read_case(case, geometry)
    output = pressure_flow(data)
    output['axial_reversal'], axial = axial_reversal(data, geometry, source_geometry)
    output['near_wall_gradient_proxy'], shear = wall_gradient_proxy(data)
    output['verification'] = verification
    tiny = int(data['volumes'].argmin())
    output['minimum_cell'] = {'volume_m3': float(data['volumes'][tiny]),
                              'centre_ras_mm': (1000 * data['centres'][tiny]).tolist(),
                              'boundary_patches': [
                                  name for name, patch in data['patches'].items()
                                  if np.any(data['owners'][patch['slice']] == tiny)]}
    native = verification['outputs']
    if (abs(output['flow_weighted_static_drop_pa'] - native['static_pressure_drop_pa']) > 1e-11 or
            abs(output['peak_speed_m_s'] - native['peak_speed_m_s']) > 1e-11 or
            abs(output['global_imbalance_pct'] - verification['net_mass_imbalance_pct']) > 1e-9):
        raise ValueError('Advanced metrics disagree with the independent terminal verification')
    data['axial_speed'] = axial
    data['wall_proxy'] = shear
    return output, data
