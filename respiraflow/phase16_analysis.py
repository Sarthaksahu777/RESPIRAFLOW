"""Digitize published Case B profiles and compare a completed OpenFOAM screening case."""
import csv
import json
from pathlib import Path
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import trimesh

from . import phase12, phase13, phase14
from .foam import NUMBER

# Hand-identified centers of clearly separated grey/black lines on Europe PMC gr3.jpg.
# Points where the traces coincide are omitted. The y-axis goes from row 264 (0) to row 6 (8 m/s).
PANELS = (
    {'origin': 48, 'extent': 363, 'scale_mm': 8.,
     'start': [148.63, 131.14, -162.03], 'stop': [156.82, 134.21, -158.17],
     'pixels': [(75, 44, 38), (104, 15, 20), (111, 17, 20), (122, 21, 26), (132, 28, 31),
                (170, 50, 53), (190, 60, 63), (212, 74, 70), (240, 83, 79), (260, 87, 81),
                (280, 91, 85), (303, 90, 96), (320, 94, 106), (332, 105, 115), (342, 120, 127)]},
    {'origin': 403, 'extent': 718, 'scale_mm': 315/23.8,
     'start': [142.82, 114.12, -139.45], 'stop': [156.16, 114.54, -140.37],
     'pixels': [(420, 125, 114), (435, 123, 113), (450, 133, 124), (470, 143, 148), (490, 159, 154),
                (512, 167, 159), (530, 163, 155), (570, 150, 147), (590, 149, 146), (611, 135, 137),
                (632, 115, 122), (650, 107, 116), (670, 93, 104), (688, 76, 91), (698, 68, 87),
                (705, 71, 96)]},
)


def station(field, centre, normal, rho):
    transform = trimesh.geometry.plane_transform(centre, normal)
    x, y = np.meshgrid(np.linspace(-16, 16, 141), np.linspace(-16, 16, 141))
    local = np.column_stack((x.ravel(), y.ravel(), np.zeros(x.size)))
    values = field.evaluate(trimesh.transform_points(local, np.linalg.inv(transform)))
    keep = np.isfinite(values).all(1)
    if not keep.any():
        return {'origin_mm': centre.tolist(), 'normal': normal.tolist(), 'available': False}
    u = values[keep, :3]
    p = values[keep, 3]
    forward = u @ normal
    da = (32/140)**2
    return {'origin_mm': centre.tolist(), 'normal': normal.tolist(), 'area_mm2': float(da*keep.sum()),
            'static_mean_pa': float(p.mean()), 'total_mean_pa': float(np.mean(p+.5*rho*np.linalg.norm(u, axis=1)**2)),
            'utilised_area_max_fraction': float(np.mean(forward > .5*forward.max())),
            'utilised_area_mean_fraction': float(np.mean(forward > forward.mean()))}


def comparison(case: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    geometry = phase12.read_json(case/'geometry.json')
    source_figure = np.asarray(Image.open(case/'figure3.jpg'))
    if source_figure.shape[:2] != (354, 720):
        raise ValueError('The calibrated Figure 3 raster has changed dimensions')
    status_path = case/'run-status.json'
    status = phase12.read_json(status_path) if status_path.is_file() else None
    field = analysis = None
    terminal_iteration = None
    verified = bool(status and not status['failure'] and status['solver_reported_convergence'])
    checkpoints = []
    times = sorted((directory for directory in case.iterdir() if directory.is_dir()
                    and re.fullmatch(NUMBER, directory.name) and float(directory.name)>0 and
                    all((directory/item).is_file() for item in ('U','p','phi'))),
                   key=lambda directory: float(directory.name), reverse=True)
    if status and times and (case/'mesh-quality.json').is_file() and status['last_logged_residuals'] is not None:
        for time in times:
            data = phase13.read_case(case, geometry, field_time=time.name)
            evidence = phase13.pressure_flow(data)
            flux_ok = (abs(evidence['inlet_flow_l_min'] - 30) < .003 and evidence['global_imbalance_pct'] <= .5
                       and evidence['normalized_cell_balance_l1'] <= (.0001 if verified else .05))
            checkpoints.append({'iteration': float(time.name), 'global_imbalance_pct': evidence['global_imbalance_pct'],
                                'normalized_cell_balance_l1': evidence['normalized_cell_balance_l1'],
                                'inlet_flow_l_min': evidence['inlet_flow_l_min'], 'profile_flux_gate': flux_ok})
            if flux_ok:
                terminal_iteration, analysis = float(time.name), evidence
                field = phase14.TetraField(data)
                verified = verified and time == times[0]
                break
            del data
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout='constrained')
    stats = []
    rows = []
    line = np.loadtxt(case/'centreline.csv', delimiter=',', skiprows=1)*1000
    for i, (panel, ax) in enumerate(zip(PANELS, axes, strict=True), 1):
        pix = np.array(panel['pixels'])
        fraction = (pix[:, 0] - panel['origin']) / (panel['extent'] - panel['origin'])
        ref, les = (264 - pix[:, 1:].T)*8/258
        start, stop = np.array([panel['start'], panel['stop']])
        chord = stop - start
        result = {'panel': i, 'caption_chord_mm': float(np.linalg.norm(chord)),
                  'figure_axis_span_mm': panel['scale_mm'],
                  'published_les_vs_reference_rmse_m_s': float(np.sqrt(np.mean((les-ref)**2))),
                  'digitized_points': len(pix)}
        ax.plot(fraction, ref, 'o-', label='Published near-DNS', color='#65737e', ms=4)
        ax.plot(fraction, les, 'x--', label='Published LES', color='#1b3e57', ms=5)
        calculated = np.full(len(pix), np.nan)
        if field:
            points = start + fraction[:, None]*chord
            calculated = np.linalg.norm(field.evaluate(points)[:, :3], axis=1)
            keep = np.isfinite(calculated)
            if keep.any():
                result['openfoam_comparable_points'] = int(keep.sum())
                result['openfoam_rmse_m_s_normalized_chord'] = float(np.sqrt(np.mean((calculated[keep]-ref[keep])**2)))
                result['openfoam_mean_signed_error_m_s_normalized_chord'] = float(np.mean(calculated[keep]-ref[keep]))
                ax.plot(fraction, calculated, 's-' if verified else 's:',
                        label='OpenFOAM SST screen' if verified else 'OpenFOAM SST · provisional',
                        color='#a54e38', ms=4)
            centre = (start + stop)/2
            nearest = int(np.argmin(np.linalg.norm(line - centre, axis=1)))
            direction = line[max(nearest-2, 0)] - line[min(len(line)-1, nearest+2)]
            result['openfoam_diagnostic_section'] = station(field, centre, direction/np.linalg.norm(direction), 1.204)
        stats.append(result)
        for f, r, l, sim in zip(fraction, ref, les, calculated, strict=True):
            rows.append((i, float(f), float(r), float(l), float(sim) if np.isfinite(sim) else ''))
        ax.set(xlabel='Normalized distance along plotted line / caption chord', ylim=(0, 10), title=f'Figure 3 · panel {i}')
        ax.grid(alpha=.2)
    axes[0].set_ylabel('Mean velocity / computed speed (m/s)')
    axes[-1].legend(fontsize=8)
    fig.suptitle('Bates Case B · digitized means at 30 L/min')
    fig.savefig(out/'benchmark-velocity-profiles.png', dpi=180)
    plt.close(fig)
    with (out/'benchmark-profiles.csv').open('w', newline='', encoding='utf-8') as stream:
        csv.writer(stream).writerows([('panel', 'normalized_position', 'near_dns_mean_m_s',
                                        'les_mean_m_s', 'openfoam_speed_m_s'), *rows])
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.8), layout='constrained')
    for ax, values, label in zip(axes, ([53.8, 53.8], [6.2, 6.3], [312, 312]),
                                 ('Mean total-pressure loss (Pa)', 'Oscillation amplitude (Pa)', 'Oscillation frequency (Hz)'), strict=True):
        bars = ax.bar(['Near-DNS', 'LES'], values, color=['#28698a', '#56a491'])
        ax.bar_label(bars, padding=3)
        ax.set_title(label, fontsize=10)
        ax.set_ylim(0, max(values)*1.23)
        ax.grid(axis='y', alpha=.2)
    fig.suptitle('Published Bates Case B reference versus LES · Table 2')
    fig.savefig(out/'benchmark-published-pressure.png', dpi=180)
    plt.close(fig)
    model = trimesh.load_mesh(case/'domain.off', process=False)
    surface = model.vertices[::3]*1000
    fig = plt.figure(figsize=(8,5.2), layout='constrained')
    ax = fig.add_subplot(projection='3d')
    ax.scatter(*surface.T, s=1, alpha=.12, color='#397a96')
    ax.plot(*line.T, lw=1.4, color='#278476', label='Published centreline')
    for i, panel in enumerate(PANELS, 1):
        ax.plot(*np.asarray([panel['start'], panel['stop']]).T, lw=2.1,
                color=('#a54e38' if i == 1 else '#162e42'), label=f'Figure 3 chord {i}')
    ax.set_box_aspect(np.ptp(surface,axis=0))
    ax.view_init(elev=15, azim=-54)
    ax.set(xlabel='Source X (mm)', ylabel='Source Y (mm)', zlabel='Source Z (mm)',
           title='Published Case B · centreline and profile chords')
    ax.legend(loc='lower right', fontsize=8)
    fig.savefig(out/'benchmark-stations.png', dpi=175)
    plt.close(fig)
    turbulence = {}
    if (case/'foamRun.log').is_file():
        log = (case/'foamRun.log').read_text(encoding='ascii', errors='replace')
        for name in ('k','omega'):
            matches = re.findall(rf'Solving for {name}, Initial residual = ({NUMBER})', log)
            if matches:
                turbulence[name] = float(matches[-1])
    payload = {'case': str(case), 'run_status': status, 'openfoam_flow': analysis,
               'openfoam_fields_iteration': terminal_iteration, 'openfoam_profile_verified': verified and field is not None,
               'last_turbulence_initial_residuals': turbulence, 'checkpoint_flux_audit': checkpoints,
               'profile_results': stats, 'figure3_pixel_calibration_m_s_per_pixel': 8/258,
               'published_pressure': {'near_dns': [53.8, 6.2, 312], 'les': [53.8, 6.3, 312]},
               'published_pressure_units_order': ['Pa mean total loss', 'Pa oscillation amplitude', 'Hz frequency']}
    (out/'benchmark-comparison.json').write_text(json.dumps(payload, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    return payload
