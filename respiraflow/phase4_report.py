"""Recreate the Phase 4 numerical verification and sensitivity figures."""

import argparse
import json
from pathlib import Path

import numpy as np

from .figures import csv_data, plt, save_figure
from .phase2_measure import SECTIONS
from .phase4 import LEVELS, REFERENCE
from .phase4_eccentric import FIELDS


MESH_PANELS = (('pressure_drop_pa', 'Static pressure drop (Pa)'),
               ('throat_mean_velocity_m_s', 'Mean throat speed (m/s)'),
               ('max_cell_speed_m_s', 'Peak cell speed (m/s)'))
COLORS = ('#22668a', '#a7472e', '#497550', '#674e89', '#343434')


def mesh_plot(output: Path, results: dict) -> None:
    figure, axes = plt.subplots(2, 3, figsize=(10, 5.8), layout='constrained')
    for (row, geometry), color in zip(enumerate(('normal', 'stenotic')), COLORS):
        names = [f'{geometry}-{level}' for level in LEVELS]
        counts = [results[name]['cells'] for name in names]
        for axis, (quantity, title) in zip(axes[row], MESH_PANELS):
            values = [results[name][quantity] if results[name]['accepted'] else np.nan for name in names]
            axis.plot(counts, values, marker='o', color=color)
            axis.set(xscale='log', xticks=counts, xticklabels=[f'{n / 1000:g}k' for n in counts], ylabel=title)
            axis.ticklabel_format(axis='y', style='plain', useOffset=False)
            axis.grid(alpha=.25)
            if row == 1:
                axis.set_xlabel('Cells')
        axes[row, 0].set_title('Normal airway' if row == 0 else 'Symmetric stenosis', loc='left')
    save_figure(figure, output, 'mesh-sensitivity.png')


def profile_plot(run: Path, output: Path, results: dict) -> None:
    figure, axes = plt.subplots(2, 3, figsize=(10, 5.8), sharex=True, sharey=True, layout='constrained')
    groups = (((REFERENCE, 'Parabolic'), ('quartic', 'Quartic')),
              ((REFERENCE, 'Reference'), ('radius-minus', 'Radius −1%'), ('radius-plus', 'Radius +1%')))
    for row, group in enumerate(groups):
        for index, section in enumerate(SECTIONS):
            axis = axes[row, index]
            for (name, label), color in zip(group, COLORS):
                if results[name]['accepted']:
                    data = csv_data(run / name / f'{section}.csv')
                    axis.scatter(1000 * data['r_m'], data['axial_velocity_m_s'], s=8, alpha=.55,
                                 linewidths=0, color=color, label=label)
            if row == 0:
                axis.set_title(section.title())
            if row == 1:
                axis.set_xlabel('Radius from axis (mm)')
            axis.grid(alpha=.2)
        axes[row, 0].set_ylabel('Axial velocity (m/s)')
        axes[row, 2].legend(fontsize='small', loc='lower left')
    save_figure(figure, output, 'velocity-profiles.png')


def eccentric_plot(audit: Path, output: Path) -> None:
    record = json.loads((audit / 'audit.json').read_text(encoding='utf-8'))
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.7), sharey=True, layout='constrained')
    for name, color in zip(record['attempts'], COLORS):
        data = csv_data(audit / f'{name}.csv')
        label = f"Phase 3 attempt {name[-1]}" if name.startswith('original-') else 'Extra pressure correction'
        axes[0].semilogy(data['iteration'], data['p'], color=color, label=label, lw=1)
        axes[1].semilogy(data['iteration'], np.maximum.reduce([data[key] for key in FIELDS[1:]]),
                        color=color, lw=1)
    for axis, title in zip(axes, ('Pressure', 'Largest velocity component')):
        axis.axhline(1e-7, color='0.35', ls='--', lw=.8)
        axis.set(title=title, xlabel='Steady iteration')
        axis.grid(alpha=.23)
    axes[0].set_ylabel('Initial linear-solve residual')
    axes[0].legend(fontsize='small', loc='lower right')
    save_figure(figure, output, 'eccentric-residuals.png')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, type=Path)
    parser.add_argument('--audit', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.run / 'study.json').read_text(encoding='utf-8'))
    results = {name: json.loads((args.run / name / 'metrics.json').read_text(encoding='utf-8'))
               for name in manifest['cases']}
    args.output.mkdir(parents=True, exist_ok=True)
    mesh_plot(args.output, results)
    profile_plot(args.run, args.output, results)
    eccentric_plot(args.audit, args.output)


if __name__ == '__main__':
    main()
