"""Export verified Case 03 data and figures into the existing research exhibit."""
import argparse
from pathlib import Path
import shutil

import numpy as np

from . import phase6, phase8, phase12, phase13, phase14


def compact_metrics(metrics):
    v = metrics['verification']
    return {
        'drop_pa': metrics['flow_weighted_static_drop_pa'],
        'total_loss_pa': metrics['combined_total_pressure_loss_pa'],
        'peak_m_s': metrics['peak_speed_m_s'], 'mean_m_s': metrics['volume_mean_speed_m_s'],
        'right_pct': metrics['flow_split_pct']['outlet_right'], 'left_pct': metrics['flow_split_pct']['outlet_left'],
        'imbalance_pct': metrics['global_imbalance_pct'], 'inlet_l_min': metrics['inlet_flow_l_min'],
        'right_l_min': metrics['patches']['outlet_right']['outward_flow_l_min'],
        'left_l_min': metrics['patches']['outlet_left']['outward_flow_l_min'],
        'iterations': int(v['iteration']), 'inlet_reynolds': v['outputs']['bulk_reynolds_number']['inlet'],
        'reverse_outlet_l_min': sum(metrics['patches'][n]['reverse_flow_l_min'] for n in phase6.OUTLETS),
        'wall_gradient_mean_pa': metrics['near_wall_gradient_proxy']['area_mean_pa'],
        'wall_gradient_max_pa': metrics['near_wall_gradient_proxy']['maximum_pa'],
    }


def comparison(first, second):
    keys = ('drop_pa', 'total_loss_pa', 'peak_m_s', 'mean_m_s', 'wall_gradient_mean_pa', 'wall_gradient_max_pa')
    return {**{key + '_relative_pct': 100 * (second[key] / first[key] - 1) for key in keys},
            'right_flow_percentage_points': second['right_pct'] - first['right_pct'],
            'effective_h_ratio': first['effective_h_mm'] / second['effective_h_mm']}


def reports(directory, study, quality, audit, metrics, traces, geometry):
    directory.mkdir(parents=True, exist_ok=True)
    initial = study['initial_quality']
    smallest = metrics['refined']['minimum_cell']
    mesh = f"""# Phase 12 · Case 03 mesh convergence

The three 6 L/min cases use byte-identical boundary conditions, air properties, solver controls and schemes. Density is 1.204 kg/m³ and dynamic viscosity is 1.81e-5 Pa·s. The coarse and fine meshes share cut planes and have independently remeshed surfaces. Their enclosed volumes are {audit['coarse_enclosed_volume_mm3']:.3f} and {audit['fine_enclosed_volume_mm3']:.3f} mm³. The refined mesh preserves the fine exterior triangles exactly. The Gmsh interior size fields were divided by {phase12.TARGET_RATIO} relative to the fine case. The realized spacing uses h = (domain volume / cell count)^(1/3).

| Resolution | Cells | h (mm) | Static drop (Pa) | Total loss (Pa) | Peak speed (m/s) | Volume mean speed (m/s) | Right split (%) | Iterations | Mass imbalance (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
"""
    for row in study['meshes']:
        mesh += (f"| {row['label']} | {row['cells']} | {row['effective_h_mm']:.5f} | {row['drop_pa']:.6f} | "
                 f"{row['total_loss_pa']:.6f} | {row['peak_m_s']:.5f} | {row['mean_m_s']:.5f} | "
                 f"{row['right_pct']:.5f} | {row['iterations']} | {row['imbalance_pct']:.4g} |\n")
    mesh += "\n| Comparison | h ratio | Δ static drop (%) | Δ peak speed (%) | Δ mean speed (%) | Δ right share (pp) | Δ wall proxy mean (%) | Δ wall proxy max (%) |\n| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n"
    for label, row in zip(('Coarse to fine', 'Fine to refined'), study['mesh_changes'], strict=True):
        values = [row[k] for k in ('effective_h_ratio', 'drop_pa_relative_pct', 'peak_m_s_relative_pct',
                                   'mean_m_s_relative_pct', 'right_flow_percentage_points',
                                   'wall_gradient_mean_pa_relative_pct', 'wall_gradient_max_pa_relative_pct')]
        mesh += '| ' + label + ' | ' + ' | '.join(f'{value:.4f}' for value in values) + ' |\n'
    mesh += f"""
The refined mesh passed full OpenFOAM 14 checks with {quality['faces']:,} faces and one connected region. Minimum cell volume was {quality['minimum_cell_volume_m3']:.4g} m³, maximum aspect ratio {quality['maximum_aspect_ratio']:.2f}, maximum non-orthogonality {quality['maximum_nonorthogonality_degrees']:.2f}°, and maximum skewness {quality['maximum_skewness']:.2f}. Boundary transition cells retain a spread of sizes. Their geometry and low face weights deserve attention for near-wall gradient estimates. The native logs include interpolation weights, determinant and volume ratio. Initial failure messages: {initial['native_failure_lines']}. Conditioning preserved the surface and patch naming. Patch faces were {', '.join(f'{key} {value["faces"]:,}' for key, value in quality['patches'].items())}.

The smallest cell touches {', '.join(smallest['boundary_patches']) or 'no exterior patch'}. Its centre is ({', '.join(f'{x:.3f}' for x in smallest['centre_ras_mm'])}) RAS mm. The initial mesh, the conditioning record and the accepted check logs are archived together.

The static pressure-drop changes decrease as cell count rises. Total loss changes direction across the three grids. A Grid Convergence Index would require a more consistent refinement family. The original coarse and fine surfaces differ, the exterior stays fixed between fine and refined, and the realized h ratios differ. Each solver converged and conserved mass under these prescribed engineering conditions. Physical validation remains open.
"""
    m = metrics['refined']
    wall = m['near_wall_gradient_proxy']
    reverse = m['axial_reversal']
    analysis = """# Phase 13 · Advanced CFD analysis

The patch location is its actual planar cap. Static gauge pressure in Pa equals the native kinematic pressure multiplied by density. The area-weighted means use written outlet pressure and owner-cell inlet pressure under the zero-gradient condition. Total pressure is p + ρ|U|²/2 with the written patch velocities. The positive through-flow weights are inward on the inlet and outward on each outlet, and the combined outlet reference uses the net outlet flows.

| Refined 6 L/min patch | Static gauge (Pa) | Through-flow total (Pa) | Outward flow (L/min) | Mean speed (m/s) | Reversed flow (L/min) |
| --- | ---: | ---: | ---: | ---: | ---: |
"""
    for name in phase8.PORTS:
        p = m['patches'][name]
        analysis += (f"| {name} | {p['area_mean_static_pa']:.6f} | {p['through_flux_mean_total_pa']:.6f} | "
                     f"{p['outward_flow_l_min']:.7f} | {p['area_mean_speed_m_s']:.5f} | {p['reverse_flow_l_min']:.5g} |\n")
    analysis += f"""
Static drops to the right and left are {m['static_drop_pa']['outlet_right']:.6f} and {m['static_drop_pa']['outlet_left']:.6f} Pa. Total-pressure losses to the right and left are {m['total_pressure_loss_pa']['outlet_right']:.6f} and {m['total_pressure_loss_pa']['outlet_left']:.6f} Pa. The combined total-pressure loss is {m['combined_total_pressure_loss_pa']:.6f} Pa.
"""
    analysis += "\n| Cap | Area (mm²) | Area centroid (RAS mm) | Outward normal (RAS) |\n| --- | ---: | --- | --- |\n"
    for name, cap in geometry['boundaries'].items():
        centroid = ', '.join(f'{c:.3f}' for c in cap['centroid_ras_mm'])
        normal = ', '.join(f'{c:.6f}' for c in cap['outward_normal'])
        analysis += f"| {name} | {cap['area_mm2']:.3f} | {centroid} | {normal} |\n"
    analysis += f"""

The axial reversal screen uses the inward tracheal axis upstream of the carinal plane and the nearer of two outward bronchial rays downstream. It counts cell volume at thresholds 0, −0.02 and −0.05 m/s. Adjacent flagged cells are grouped by shared mesh faces and screened for wall contact. The refined case reverse-volume percentages were {reverse['reverse_volume_pct_by_threshold']}. The direction assignment is approximate near the junction. Axial reversal indicates candidates and cannot establish closed recirculation or separation by itself.

The wall-gradient diagnostic approximates tangential shear as μ|U_t|/d, with d the wall-normal distance from face to owner cell centre. Its area mean is {wall['area_mean_pa']:.5f} Pa and its maximum is {wall['maximum_pa']:.5f} Pa. Near-wall centre distances in mm are {wall['wall_normal_cell_distance_mm_min_median_max']} (minimum, median, maximum). The unlayered tetrahedral wall mesh and grid sensitivity of the maxima limit the diagnostic. The face distribution is exported for research inspection and does not establish a resolved or clinically meaningful wall shear stress field.

| Prescribed inlet (L/min) | Inlet Re | Static pressure drop (Pa) | Peak speed (m/s) | Right split (%) | Iterations | Mass imbalance (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
"""
    for row in study['flows']:
        if row['accepted']:
            analysis += (f"| {row['rate']} | {row['inlet_reynolds']:.1f} | {row['drop_pa']:.6f} | "
                         f"{row['peak_m_s']:.5f} | {row['right_pct']:.4f} | {row['iterations']} | {row['imbalance_pct']:.4g} |\n")
        else:
            analysis += f"| {row['rate']} | verification failed | unavailable | unavailable | unavailable | unavailable | unavailable |\n"
    analysis += """
All sweep settings use the same mesh and equal outlet gauge pressure. The recorded bulk Reynolds range supports an initial steady laminar comparison. The short domain and bifurcation can still introduce local flow structures, and the model does not assess transition or time-dependent breathing. Outlet impedance and measured patient flow and pressure remain unavailable.
"""
    visual = """# Phase 14 · Actual CFD visualizations

The figure pack contains 3D native cell-centre speed and pressure samples, cross-sections with velocity vectors, inlet-seeded paths, pressure versus flow, outlet split and the three-resolution comparison. Velocity and pressure scales are shared with the web viewer across the accepted rates. Cross-section planes are parallel to the caps and offset 2 mm inward from the corresponding cap centroids. The NPZ profiles include plane coordinates and sampled velocity and pressure.

For field sampling, inverse-distance weighting reconstructs cell-centre values at tetrahedron vertices. Cap velocity, outlet pressure and no-slip wall velocity come from the native boundary values. The sampler gates points with native tetrahedron barycentric coordinates. Inlet seeds start 0.04 mm inward with 0.55 mm rim clearance. Midpoint integration limits steps to 0.0006 s or 0.25 mm. Exported VTP paths carry RAS millimetres, speed and advection time. The playback animates this steady field. Track counts are not a measure of branch flow split.
"""
    for rate, detail in traces.items():
        visual += f"\n- {rate} L/min used {detail['seeds']} seeds and rendered {detail['rendered']} trajectories. Termination counts {detail['terminations']}."
    visual += "\n\nUnconfirmed endpoints can reflect near-wall slow flow, time limits or numerical point location. The native fluxes supply the quantitative outlet balance.\n"
    exhibit = """# Phase 15 · Exhibit integration

The Case 03 section extends the existing React and Vite exhibit. It loads indexed anatomy, named ports and carina, sampled static pressure and velocity, and inlet-seeded steady particle paths. Camera rotation, zoom, reset and play/pause operate on the displayed data. A static 6 L/min figure provides a fallback. At each engineering setting the section loads the actual archived fields and metrics. The resolution table shows the unresolved spatial sensitivity. The interface identifies the AeroPath geometry source, RespiraFlow processing and the limits on physiology claims.

The exported assets are local and compact. Native meshes, CT and segmentation remain in the research workspace. The asset manifest hashes shipped files, and the research manifest includes solver logs, figures, VTP trajectories, sampled sections and advanced verification. See the root README for the execution commands and web README for the production checks.
"""
    for filename, contents in zip(('phase12_mesh_convergence', 'phase13_advanced_cfd_analysis',
                                   'phase14_flow_visualization', 'phase15_exhibition_integration'),
                                  (mesh, analysis, visual, exhibit), strict=True):
        (directory / f'{filename}.md').write_text(contents.strip() + '\n', encoding='utf-8')


def export(source, out, web_assets=None, report_directory=None):
    state, _ = phase12.baseline_audit(source)
    shape = state['geometry']
    fine_geometry = state['surfaces']['fine']
    metrics, cases, quality, mesh_rows = {}, {}, {}, []
    for name in ('coarse', 'fine', 'refined'):
        case = out / name if name == 'refined' else source / 'prepared' / name
        geom = state['surfaces'][name] if name != 'refined' else fine_geometry
        verification = state['solutions'][name] if name != 'refined' else phase12.read_json(case / 'verification.json')
        quality[name] = phase12.read_json(case / 'mesh-quality.json')
        metrics[name], data = phase13.measure(case, geom, shape, verification)
        mesh_rows.append({'label': name, 'cells': quality[name]['cells'],
                          'effective_h_mm': float((1e9 * data['volumes'].sum() / len(data['volumes']))**(1/3)),
                          **compact_metrics(metrics[name])})
        if name == 'refined':
            cases[6] = data
    flow_rows = []
    for rate in (3, 6, 9):
        if rate == 6:
            flow_rows.append({'rate': rate, 'accepted': True, **compact_metrics(metrics['refined'])})
            continue
        case = out / f'flow-{rate}'
        verification = phase12.read_json(case / 'verification.json')
        if not verification['accepted']:
            metrics[f'flow-{rate}'] = {'verification': verification}
            flow_rows.append({'rate': rate, 'accepted': False})
            continue
        metrics[f'flow-{rate}'], cases[rate] = phase13.measure(case, fine_geometry, shape, verification)
        flow_rows.append({'rate': rate, 'accepted': True, **compact_metrics(metrics[f'flow-{rate}'])})
    study = {
        'meshes': mesh_rows, 'flows': flow_rows,
        'initial_quality': phase12.read_json(out / 'refined/mesh-quality-initial.json'),
        'mesh_changes': [comparison(first, second) for first, second in zip(mesh_rows, mesh_rows[1:])],
        'scale': {'speed': [0., max(row['peak_m_s'] for row in flow_rows if row['accepted'])],
                  'pressure': [min(float(case['pressure'].min()) for case in cases.values()),
                               max(float(case['pressure'].max()) for case in cases.values())]},
    }
    figures, assets, field_out = [out / name for name in ('figures', 'web-assets', 'field-products')]
    for folder in (figures, assets, field_out):
        folder.mkdir(exist_ok=True)
    reference = phase14.web_geometry(assets, cases[6], fine_geometry, shape)
    trace_details = {}
    for rate, data in sorted(cases.items()):
        field = phase14.TetraField(data)
        traces, detail = phase14.trajectories(field, data, fine_geometry)
        print(f'{rate} L/min trajectories {detail}', flush=True)
        if not all(detail['terminations'].get(name, 0) for name in phase6.OUTLETS):
            raise ValueError(f'Trajectory integration at {rate} L/min did not reach both anatomical outlets')
        trace_details[rate] = detail
        phase14.web_flow(assets / f'flow-{rate}.json', data, traces, reference)
        phase14.vtp(field_out / f'streamlines-{rate}-l-min.vtp', traces)
        if rate == 6:
            sections = phase14.slices(field, fine_geometry)
            phase14.figures(figures, data, sections, traces, study, fine_geometry, shape)
            for name, origin, x, y, u, p in sections:
                np.savez_compressed(field_out / f'{name}-section.npz', origin_ras_mm=origin,
                                    plane_x_mm=x, plane_y_mm=y, local_velocity_m_s=u, static_pressure_pa=p)
            np.savez_compressed(field_out / 'wall-gradient-diagnostic.npz',
                                face_triangles_ras_mm=data['patches']['wall']['tri']*1000,
                                tangential_stress_proxy_pa=data['wall_proxy'])
    phase6.save_json(out / 'advanced-analysis.json', metrics)
    phase6.save_json(out / 'trajectory-audit.json', trace_details)
    phase14.save_asset(assets / 'study.json', study)
    for name in ('geometry', 'speed-3d', 'pressure-3d', 'streamlines', 'mesh-convergence', 'pressure-flow',
                 'speed-sections', 'pressure-sections', 'outlet-split'):
        shutil.copyfile(figures / f'{name}.png', assets / f'{name}.png')
    reports(out / 'reports', study, quality['refined'], phase12.read_json(out / 'baseline-audit.json'),
            metrics, trace_details, fine_geometry)
    phase6.save_json(assets / 'manifest.json', {item.name: phase12.digest(item) for item in sorted(assets.iterdir())
                                                if item.is_file() and item.name != 'manifest.json'})
    (out / 'artifact-manifest.txt').write_text('\n'.join(sorted([
        *(path.relative_to(out).as_posix() for path in out.rglob('*')
          if path.is_file() and path.name != 'artifact-manifest.txt'), 'artifact-manifest.txt'])) + '\n', encoding='utf-8')
    if web_assets is not None:
        shutil.copytree(assets, web_assets, dirs_exist_ok=True)
    if report_directory is not None:
        shutil.copytree(out / 'reports', report_directory, dirs_exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=phase12.SOURCE)
    parser.add_argument('--output', type=Path, default=phase12.DEFAULT)
    parser.add_argument('--web-assets', type=Path)
    parser.add_argument('--reports', type=Path)
    args = parser.parse_args()
    export(args.source.resolve(), args.output.resolve(), args.web_assets, args.reports)


if __name__ == '__main__':
    main()
