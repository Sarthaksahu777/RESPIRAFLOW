"""Plot the mesh, sampled fields and numerical verification data."""

from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Line3DCollection
import numpy as np

from .benchmark import Config, MESH_NAMES
from .mesh import read_mesh


METRICS = ('pressure_drop_pa', 'mean_velocity_m_s', 'centreline_velocity_m_s')
METRIC_LABELS = ('Pressure drop (Pa)', 'Mean axial velocity (m/s)', 'Centreline velocity (m/s)')


def save_figure(figure, root: Path, filename: str) -> None:
    figure.savefig(root / filename, dpi=165, bbox_inches='tight')
    plt.close(figure)


def csv_data(path: Path) -> np.ndarray:
    return np.genfromtxt(path, delimiter=',', names=True, ndmin=1)


def mesh_figure(root: Path) -> None:
    figure = plt.figure(figsize=(12, 6), layout='constrained')
    for index, label in enumerate(MESH_NAMES):
        mesh = read_mesh(root / label)
        wall = mesh.face_points[mesh.patches['wall']] * 1000
        ends = mesh.face_points[mesh.patches['inlet']] * 1000
        axis = figure.add_subplot(2, 3, index + 1, projection='3d')
        lines = np.concatenate((wall, ends))
        axis.add_collection3d(Line3DCollection(lines[:, [0, 1, 2, 3, 0]], linewidths=.35, colors='#28647a'))
        axis.set(xlim=(mesh.points[:, 0].min() * 1000, mesh.points[:, 0].max() * 1000),
                 ylim=(mesh.points[:, 1].min() * 1000, mesh.points[:, 1].max() * 1000),
                 zlim=(0, mesh.points[:, 2].max() * 1000),
                 title=f'{label.title()} · {mesh.cells:,} cells', zlabel='z (mm)')
        axis.set_box_aspect((1, 1, 2.2))
        axis.view_init(elev=-20, azim=-55)
        axis.set_xticks([])
        axis.set_yticks([])
        section = figure.add_subplot(2, 3, index + 4)
        section.plot(ends[:, [0, 1, 2, 3, 0], 0].T, ends[:, [0, 1, 2, 3, 0], 1].T,
                     linewidth=.55, color='#28647a')
        section.set(xlabel='x (mm)', ylabel='y (mm)', aspect='equal')
    figure.suptitle('Pipe wall mesh (axially compressed for display) and inlet cross-sections')
    save_figure(figure, root, 'meshes.png')


def profile_figures(root: Path, cfg: Config, ref: dict) -> None:
    figure, (pressure, velocity) = plt.subplots(2, 1, figsize=(8.5, 6.5), layout='constrained')
    z = np.linspace(0, cfg.length_m, 100)
    pressure.plot(z, cfg.outlet_gauge_pressure_pa + (cfg.length_m - z) * ref['pressure_gradient_pa_m'],
                  '--', color='#1d1d1d', label='Hagen–Poiseuille')
    velocity.axhline(ref['centreline_velocity_m_s'], linestyle='--', color='#1d1d1d', label='Exact centreline')
    velocity.axhline(ref['mean_velocity_m_s'], linestyle=':', color='#1d1d1d', label='Exact mean')
    for label in MESH_NAMES:
        data = csv_data(root / label / 'axial.csv')
        line, = pressure.plot(data['z_m'], data['pressure_pa'], label=label.title())
        velocity.plot(data['z_m'], data['centreline_velocity_m_s'], color=line.get_color(), label=label.title())
        velocity.plot(data['z_m'], data['mean_velocity_m_s'], color=line.get_color(), linestyle=':')
    for plane in cfg.pressure_planes_m:
        pressure.axvline(plane, color='0.65', linewidth=.8)
    pressure.set(xlabel='Axial position (m)', ylabel='Mean gauge pressure (Pa)')
    velocity.set(xlabel='Axial position (m)', ylabel='Axial velocity (m/s)',
                 title='Centreline (solid) and cross-sectional mean (dotted)')
    for axis in (pressure, velocity):
        axis.legend(ncols=2, fontsize='small')
        axis.grid(alpha=.2)
    save_figure(figure, root, 'axial.png')

    figure, axes = plt.subplots(2, 3, figsize=(12, 7), layout='constrained')
    radii = np.linspace(0, cfg.radius_m, 100)
    for index, plane in enumerate((*cfg.pressure_planes_m, cfg.profile_plane_m)):
        profile = axes[0, index]
        profile.plot(radii * 1000, ref['centreline_velocity_m_s'] * (1 - (radii / cfg.radius_m)**2),
                     '--', color='black', label='Hagen–Poiseuille')
        for label in MESH_NAMES:
            data = csv_data(root / label / f'section-{index}.csv')
            profile.scatter(data['r_m'] * 1000, data['axial_velocity_m_s'], s=7, alpha=.5, label=label.title())
        profile.set(xlabel='Radius (mm)', ylabel='Axial velocity (m/s)', title=f'z = {plane:g} m')
        axis = axes[1, index]
        image = axis.scatter(data['x_m'] * 1000, data['y_m'] * 1000, c=data['speed_m_s'],
                             s=15, vmin=0, vmax=1.05 * ref['centreline_velocity_m_s'])
        axis.set(xlabel='x (mm)', ylabel='y (mm)', title=f'Fine mesh · z = {plane:g} m', aspect='equal')
        figure.colorbar(image, ax=axis, label='Velocity magnitude (m/s)')
    axes[0, 0].legend(fontsize='small')
    save_figure(figure, root, 'sections.png')

    data = csv_data(root / 'fine/section-2.csv')
    figure, axis = plt.subplots(figsize=(5.6, 4.6), layout='constrained')
    static_pressure = data['pressure_pa']
    reference_inlet_pa = cfg.outlet_gauge_pressure_pa + cfg.length_m * ref['pressure_gradient_pa_m']
    image = axis.scatter(data['x_m'] * 1000, data['y_m'] * 1000, c=static_pressure, s=20,
                         vmin=min(cfg.outlet_gauge_pressure_pa, static_pressure.min()),
                         vmax=max(reference_inlet_pa, static_pressure.max()))
    axis.set(xlabel='x (mm)', ylabel='y (mm)', aspect='equal',
             title=(f'Fine mesh · z = {cfg.profile_plane_m:g} m'
                    f'\nCross-section pressure range {np.ptp(static_pressure):.2g} Pa'))
    figure.colorbar(image, ax=axis, label='Static gauge pressure (Pa)')
    save_figure(figure, root, 'pressure-section.png')


def sensitivity_figures(root: Path, results: dict, ref: dict, residual_limit: float) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(12, 3.8), layout='constrained')
    counts = [row['cells'] for row in results.values()]
    for metric, label, axis in zip(METRICS, METRIC_LABELS, axes):
        axis.plot(counts, [row[metric] for row in results.values()], 'o-', label='CFD')
        axis.axhline(ref[metric], linestyle='--', color='black', label='Hagen–Poiseuille')
        axis.set(xlabel='Mesh cells', ylabel=label, xscale='log')
        axis.grid(alpha=.2)
        axis.set_xticks(counts, labels=[f'{count:,}' for count in counts])
        axis.ticklabel_format(axis='y', useOffset=False)
    axes[0].legend(fontsize='small')
    save_figure(figure, root, 'mesh-sensitivity.png')

    figure, axes = plt.subplots(1, 3, figsize=(12, 3.8), layout='constrained', sharey=True)
    for mesh, axis in zip(MESH_NAMES, axes):
        data = csv_data(root / mesh / 'residuals.csv')
        for field in ('p', 'Ux', 'Uy', 'Uz'):
            axis.semilogy(data['iteration'], np.where(data[field] > 0, data[field], np.nan), label=field,
                          linestyle='--' if field == 'Ux' else '-', zorder=3 if field == 'Ux' else 2)
        axis.axhline(residual_limit, color='0.5', linewidth=.75, linestyle=':', label='Limit')
        axis.set(title=mesh.title(), xlabel='Steady iteration')
        axis.grid(alpha=.2)
    axes[0].set_ylabel('Initial linear-solve residual')
    axes[-1].legend()
    save_figure(figure, root, 'residuals.png')
