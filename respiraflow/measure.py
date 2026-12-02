"""Extract numerical results from solver fields on the extruded mesh."""

import csv
from pathlib import Path
import re

import numpy as np

from .benchmark import Config, analytical, percent_error
from .foam import NUMBER, latest_fields, patch_body, read_field, read_foam
from .mesh import Mesh


def write_rows(path: Path, columns: list[str], values) -> None:
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(values)


def residual_history(log: str) -> list[dict]:
    history = []
    for time in re.split(r'(?m)^\s*Time = ', log)[1:]:
        iteration = float(re.match(NUMBER, time)[0])
        residuals = {}
        for name, value in re.findall(rf'Solving for (\w+), Initial residual = ({NUMBER})', time):
            residuals[name] = max(float(value), residuals.get(name, 0))
        if residuals:
            history.append({'iteration': iteration, **residuals})
    return history


def converged(log: str, history: list[dict], limit: float, written_iteration: float) -> bool:
    return (bool(re.search(r'\b(?:SIMPLE|steady-state solution)\b[^\n]*\bconverged\b', log, re.I))
            and bool(history) and history[-1]['iteration'] == written_iteration
            and all(history[-1].get(field, float('inf')) <= limit for field in ('p', 'Ux', 'Uy', 'Uz')))


def flow_imbalance(inlet_m3_s: float, outlet_m3_s: float) -> float:
    if min(inlet_m3_s, outlet_m3_s) <= 0:
        raise ValueError('Expected downstream through-flow at inlet and outlet')
    return percent_error(outlet_m3_s, inlet_m3_s)


def measure(case: Path, mesh: Mesh, config: Config, label: str, log: str) -> dict:
    time = latest_fields(case)
    u = read_field(read_foam(time / 'U'), 'internalField', mesh.cells, 3)
    p = config.density_kg_m3 * read_field(read_foam(time / 'p'), 'internalField', mesh.cells)
    phi = read_foam(time / 'phi')
    internal_flux = read_field(phi, 'internalField', len(mesh.neighbour))

    def patch_flux(name: str) -> float:
        patch = mesh.patches[name]
        return float(read_field(patch_body(phi, name), 'value', patch.stop - patch.start).sum())

    inlet, outlet, wall = -patch_flux('inlet'), patch_flux('outlet'), patch_flux('wall')
    quads = mesh.face_points[:len(mesh.neighbour)]
    face_z = quads[:, :, 2].mean(axis=1)
    eps = config.length_m * 1e-10
    axial_face = np.ptp(quads[:, :, 2], axis=1) < eps
    axial_ids = np.flatnonzero(axial_face)
    quads = quads[axial_face]
    cross = np.cross(quads[:, 1] - quads[:, 0], quads[:, 2] - quads[:, 0])
    cross += np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 0])
    signed_area = cross[:, 2] / 2
    if np.any(signed_area == 0):
        raise ValueError('Degenerate cross-sectional face')
    # Average cell fields across each face. Adjacent prisms have equal axial length.
    owners, neighbours = mesh.owner[axial_ids], mesh.neighbour[axial_ids]
    face_p = (p[owners] + p[neighbours]) / 2
    face_velocity = (u[owners] + u[neighbours]) / 2
    face_xy = quads[:, :, :2].mean(axis=1)
    radius = np.linalg.norm(face_xy, axis=1)
    core, radial, axial = config.meshes[label]
    stations = np.arange(1, axial) * config.length_m / axial
    station_rows = []
    sections = [*config.pressure_planes_m, config.profile_plane_m]
    for z in stations:
        mask = np.abs(face_z[axial_ids] - z) <= eps
        if mask.sum() != core * (core + 4 * radial):
            raise ValueError(f'Unexpected mesh cross-section at z = {z:g} m')
        area = np.abs(signed_area[mask])
        flow = float(internal_flux[axial_ids[mask]] @ np.sign(signed_area[mask]))
        center = int(np.argmin(radius[mask]))
        if radius[mask][center] > config.radius_m * 1e-8:
            raise ValueError('No on-axis face centre found')
        station_rows.append([z, float(np.average(face_p[mask], weights=area)),
                             flow, flow / float(area.sum()),
                             float(face_velocity[mask, 2][center]),
                             float(face_velocity[mask, 2].max())])
        for index, section in enumerate(sections):
            if abs(z - section) <= eps:
                write_rows(case / f'section-{index}.csv',
                           ['x_m', 'y_m', 'r_m', 'axial_velocity_m_s', 'speed_m_s', 'pressure_pa'],
                           np.column_stack([face_xy[mask], radius[mask], face_velocity[mask, 2],
                                            np.linalg.norm(face_velocity[mask], axis=1), face_p[mask]]))
    write_rows(case / 'axial.csv',
               ['z_m', 'pressure_pa', 'flow_m3_s', 'mean_velocity_m_s',
                'centreline_velocity_m_s', 'max_sampled_velocity_m_s'], station_rows)
    upstream, downstream, profile = [station_rows[round(z / config.length_m * axial) - 1] for z in sections]
    reference = analytical(config)
    metrics = {'pressure_drop_pa': float(upstream[1] - downstream[1]),
               'mean_velocity_m_s': float(profile[3]), 'centreline_velocity_m_s': float(profile[4])}
    history = residual_history(log)
    fields = ['iteration', 'p', 'Ux', 'Uy', 'Uz']
    write_rows(case / 'residuals.csv', fields,
               ([row.get(field, '') for field in fields] for row in history))
    return {
        **metrics, 'errors_pct': {name: percent_error(value, reference[name]) for name, value in metrics.items()},
        'upstream_pressure_pa': upstream[1], 'downstream_pressure_pa': downstream[1],
        'pressure_gradient_pa_m': metrics['pressure_drop_pa'] / (sections[1] - sections[0]),
        'max_sampled_velocity_m_s': profile[5], 'profile_flow_m3_s': profile[2],
        'inlet_flow_m3_s': inlet, 'outlet_flow_m3_s': outlet, 'wall_flow_m3_s': wall,
        'inlet_mass_kg_s': inlet * config.density_kg_m3, 'outlet_mass_kg_s': outlet * config.density_kg_m3,
        'mass_imbalance_pct': flow_imbalance(inlet, outlet),
        'iterations': float(time.name), 'last_residuals': history[-1] if history else {},
        'converged': converged(log, history, config.initial_residual_limit, float(time.name)),
    }
