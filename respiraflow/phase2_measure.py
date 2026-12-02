"""Extract Phase 2 plane integrals and cell-centred fields from OpenFOAM output."""

from pathlib import Path
import re

import numpy as np

from .benchmark import analytical
from .foam import latest_fields, patch_body, read_field, read_foam
from .measure import converged, flow_imbalance, residual_history, write_rows
from .mesh import Mesh, face_quadrature
from .trachea import Trachea


SECTIONS = ('upstream', 'throat', 'downstream')


def write_midplane(case: Path, mesh: Mesh, face_ids: np.ndarray, quads: np.ndarray,
                   signed_area: np.ndarray, pressure: np.ndarray, speed: np.ndarray) -> None:
    """Intersect axial mesh faces with y=0 and pair the two ends of each cut cell."""
    y = quads[:, :, 1]
    cut = (y.min(axis=1) < 0) & (y.max(axis=1) > 0)
    face_ids, quads, signed_area = face_ids[cut], quads[cut], signed_area[cut]
    next_points = np.roll(quads, -1, axis=1)
    edge_crosses = (quads[:, :, 1] < 0) != (next_points[:, :, 1] < 0)
    if np.any(edge_crosses.sum(axis=1) != 2):
        raise ValueError('Expected two midplane intersections per cut face')
    start, end = quads[edge_crosses], next_points[edge_crosses]
    x = (start[:, 0] - start[:, 1] * (end[:, 0] - start[:, 0]) / (end[:, 1] - start[:, 1]))
    xmin, xmax = np.sort(x.reshape(-1, 2), axis=1).T
    coordinates = np.column_stack((quads[:, 0, 2], xmin, xmax))
    internal = face_ids < len(mesh.neighbour)
    other = np.full(len(face_ids), -1)
    other[internal] = mesh.neighbour[face_ids[internal]]
    above = np.where(signed_area > 0, other, mesh.owner[face_ids])
    below = np.where(signed_area > 0, mesh.owner[face_ids], other)
    above_order, below_order = np.argsort(above), np.argsort(below)
    low = above_order[above[above_order] >= 0]
    high = below_order[below[below_order] >= 0]
    cells = above[low]
    if (not np.array_equal(cells, below[high]) or len(np.unique(cells)) != len(cells)
            or not len(cells) or np.any(coordinates[high, 0] <= coordinates[low, 0])):
        raise ValueError('Could not pair axial faces of the cut cells')
    write_rows(case / 'midplane.csv',
               ['z0_m', 'xmin0_m', 'xmax0_m', 'z1_m', 'xmin1_m', 'xmax1_m',
                'pressure_pa', 'speed_m_s'],
               np.column_stack((coordinates[low], coordinates[high], pressure[cells], speed[cells])))


def measure_trachea(case: Path, mesh: Mesh, cfg: Trachea, label: str, log: str) -> dict:
    fields = latest_fields(case)
    u = read_field(read_foam(fields / 'U'), 'internalField', mesh.cells, 3)
    speed = np.linalg.norm(u, axis=1)
    p = cfg.density_kg_m3 * read_field(read_foam(fields / 'p'), 'internalField', mesh.cells)
    phi = read_foam(fields / 'phi')
    internal_flux = read_field(phi, 'internalField', len(mesh.neighbour))

    def patch_flux(name: str) -> np.ndarray:
        patch = mesh.patches[name]
        return read_field(patch_body(phi, name), 'value', patch.stop - patch.start)

    inlet, outlet = -float(patch_flux('inlet').sum()), float(patch_flux('outlet').sum())
    wall_flux = float(np.abs(patch_flux('wall')).sum())
    build = re.search(r'(?m)^Build\s*:\s*(14(?:-\S+)?)\s*$', log)
    if not build:
        raise ValueError('Expected an OpenFOAM Foundation 14 solver log')

    all_quads = mesh.face_points
    face_ids = np.flatnonzero(np.ptp(all_quads[:, :, 2], axis=1) < cfg.dz * 1e-8)
    quads = all_quads[face_ids]
    positions, weights, signed_area = face_quadrature(quads)
    if np.any(signed_area == 0):
        raise ValueError('Degenerate axial face')
    write_midplane(case, mesh, face_ids, quads, signed_area, p, speed)

    internal = face_ids < len(mesh.neighbour)
    ids = face_ids[internal]
    area = np.abs(signed_area[internal])
    downstream_flux = internal_flux[ids] * np.sign(signed_area[internal])
    xy = np.einsum('fti,ftij->fj', weights[internal], positions[internal, ..., :2]) / area[:, None]
    z = quads[internal, 0, 2]
    axial_stations = cfg.axial_stations
    midpoints = (axial_stations[:-1] + axial_stations[1:]) / 2
    station_ids = np.searchsorted(midpoints, z)
    layers = range(1, cfg.mesh[2])
    layer_radii = cfg.radius(axial_stations, label)
    left, right = layer_radii[:-1], layer_radii[1:]
    # Area varies as the square of the linearly interpolated radius in a mesh layer.
    offset = (left**2 + 2 * left * right + 3 * right**2) / (4 * (left**2 + left * right + right**2))
    cell_z = axial_stations[:-1] + offset * np.diff(axial_stations)
    z_below, z_above = cell_z[station_ids - 1], cell_z[station_ids]
    below_weight = (z_above - z) / (z_above - z_below)
    owner_weight = np.where(signed_area[internal] > 0, below_weight, 1 - below_weight)
    owner, neighbour = mesh.owner[ids], mesh.neighbour[ids]
    face_p = owner_weight * p[owner] + (1 - owner_weight) * p[neighbour]
    face_u = owner_weight[:, None] * u[owner] + (1 - owner_weight[:, None]) * u[neighbour]
    face_speed = np.linalg.norm(face_u, axis=1)
    radius = np.linalg.norm(xy, axis=1)

    sample_names = dict(zip(np.searchsorted(midpoints, cfg.sections), SECTIONS))
    columns = ['z_m', 'area_m2', 'pressure_pa', 'flow_m3_s', 'mean_velocity_m_s',
               'max_sampled_speed_m_s', 'min_sampled_axial_velocity_m_s']
    stations, samples = [], {}
    for layer in layers:
        mask = station_ids == layer
        if mask.sum() != cfg.faces_per_section:
            raise ValueError(f'Unexpected cross-section face count at station {layer}')
        section_area = float(area[mask].sum())
        flow = float(downstream_flux[mask].sum())
        row = [axial_stations[layer], section_area, float(np.average(face_p[mask], weights=area[mask])),
               flow, flow / section_area, float(face_speed[mask].max()), float(face_u[mask, 2].min())]
        stations.append(row)
        if layer in sample_names:
            name = sample_names[layer]
            samples[name] = dict(zip(columns, row))
            write_rows(case / f'{name}.csv',
                       ['x_m', 'y_m', 'r_m', 'axial_velocity_m_s', 'speed_m_s', 'pressure_pa', 'area_m2'],
                       np.column_stack((xy[mask], radius[mask], face_u[mask, 2], face_speed[mask],
                                        face_p[mask], area[mask])))
    write_rows(case / 'axial.csv', columns, stations)
    values = np.array(stations)
    upstream, throat, downstream = (samples[name] for name in SECTIONS)
    dp = upstream['pressure_pa'] - downstream['pressure_pa']
    history = residual_history(log)
    residual_columns = ['iteration', 'p', 'Ux', 'Uy', 'Uz']
    write_rows(case / 'residuals.csv', residual_columns,
               ([row.get(name, '') for name in residual_columns] for row in history))
    converged_at = float(fields.name)
    return {
        'solver_build': build[1], 'converged': converged(log, history, cfg.initial_residual_limit, converged_at),
        'iterations': int(converged_at), 'last_residuals': history[-1] if history else {},
        'inlet_flow_m3_s': inlet, 'outlet_flow_m3_s': outlet, 'wall_absolute_flow_m3_s': wall_flux,
        'target_flow_error_pct': flow_imbalance(analytical(cfg)['flow_m3_s'], inlet),
        'max_plane_flow_error_pct': float(100 * np.max(np.abs(values[:, 3] / inlet - 1))),
        'inlet_mass_kg_s': inlet * cfg.density_kg_m3, 'outlet_mass_kg_s': outlet * cfg.density_kg_m3,
        'mass_imbalance_pct': flow_imbalance(inlet, outlet),
        'upstream_pressure_pa': upstream['pressure_pa'], 'downstream_pressure_pa': downstream['pressure_pa'],
        'pressure_drop_pa': dp, 'resistance_pa_s_m3': dp / inlet,
        'max_cell_speed_m_s': float(speed.max()), 'min_cell_axial_velocity_m_s': float(u[:, 2].min()),
        'upstream_mean_velocity_m_s': upstream['mean_velocity_m_s'],
        'throat_mean_velocity_m_s': throat['mean_velocity_m_s'],
        'throat_peak_speed_m_s': throat['max_sampled_speed_m_s'],
        'throat_to_upstream_area_ratio': throat['area_m2'] / upstream['area_m2'],
        'minimum_interior_area_m2': float(values[:, 1].min()), 'sections': samples,
    }
