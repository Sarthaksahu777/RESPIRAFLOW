"""Generate the technical report and evaluate the predeclared numerical checks."""

import json
from pathlib import Path

from .benchmark import Config, MESH_NAMES, percent_error
from .figures import METRICS, mesh_figure, profile_figures, sensitivity_figures
from .measure import write_rows


def verification(cfg: Config, results: dict) -> tuple[dict, dict]:
    successors = {
        f'{previous} to {current}': {
            key: percent_error(results[previous][key], results[current][key]) for key in METRICS}
        for previous, current in zip(MESH_NAMES[:-1], MESH_NAMES[1:])
    }
    mesh_change = successors['medium to fine']
    checks = {
        **{f'{label} solver residual and convergence stop': row['converged'] for label, row in results.items()},
        **{f'{label} inlet–outlet mass imbalance ≤ {cfg.mass_imbalance_limit_pct:g}%':
           row['mass_imbalance_pct'] <= cfg.mass_imbalance_limit_pct for label, row in results.items()},
        f'Medium-to-fine pressure-drop change ≤ {cfg.medium_to_fine_limit_pct:g}%':
            mesh_change['pressure_drop_pa'] <= cfg.medium_to_fine_limit_pct,
        f'Medium-to-fine centreline velocity change ≤ {cfg.medium_to_fine_limit_pct:g}%':
            mesh_change['centreline_velocity_m_s'] <= cfg.medium_to_fine_limit_pct,
        f'Fine pressure-drop error ≤ {cfg.fine_pressure_error_limit_pct:g}%':
            results['fine']['errors_pct']['pressure_drop_pa'] <= cfg.fine_pressure_error_limit_pct,
    }
    return checks, successors


def report(root: Path, cfg: Config, ref: dict, results: dict) -> bool:
    checks, successors = verification(cfg, results)
    passed = all(checks.values())
    evidence = {'passed': passed, 'checks': checks, 'successive_changes_pct': successors, 'meshes': results}
    (root / 'verification.json').write_text(json.dumps(evidence, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    write_rows(root / 'mesh-comparison.csv',
               ['mesh', 'cells', *METRICS, 'mass_imbalance_pct', 'converged'],
               ([label, row['cells'], *(row[key] for key in METRICS), row['mass_imbalance_pct'],
                 row['converged']] for label, row in results.items()))
    mesh_figure(root)
    profile_figures(root, cfg, ref)
    sensitivity_figures(root, results, ref, cfg.initial_residual_limit)
    upstream, downstream = cfg.pressure_planes_m
    lines = [
        '# RespiraFlow Phase 1 technical report', '',
        f"**Numerical verification {'passed' if passed else 'is incomplete'}**.", '',
        '## Objective and model', '',
        'Test whether a three-dimensional CFD calculation reproduces Hagen–Poiseuille flow in a rigid circular pipe.',
        f'The pipe diameter is {cfg.diameter_m:g} m and the length is {cfg.length_m:g} m. Air at {cfg.temperature_c:g} °C is '
        f'represented by constant density {cfg.density_kg_m3:g} kg/m³ and dynamic viscosity {cfg.dynamic_viscosity_pa_s:g} Pa·s.',
        'The steady incompressible Newtonian equations are ∇·u = 0 and ρ(u·∇)u = −∇p + μ∇²u.', '',
        f'The inlet prescribes a face-averaged parabolic velocity scaled to the nominal flow. The rigid wall is stationary and no-slip. '
        f'The outlet specifies {cfg.outlet_gauge_pressure_pa:g} Pa static gauge pressure and zero normal velocity gradient. '
        'The inlet and wall use zero normal pressure gradient.', '',
        '## Mesh and numerical method', '',
        'OpenFOAM Foundation 14 foamRun with incompressibleFluid runs the steady laminar finite-volume model. '
        'The scheme uses SIMPLEC, bounded linear upwind convection, Gauss linear gradients and corrected diffusion. '
        'Pressure uses conjugate gradients with DIC preconditioning. Each case preserves solution tolerances, relaxation, and discretisation settings in its system dictionaries. '
        'The cylindrical O-grid has hexahedral cells and named inlet, outlet and wall patches. All meshes passed checkMesh.', '',
        '| Mesh | Core cells per side | Radial cells per block | Axial cells | Total cells | Mesh area (m²) | Inlet scale |',
        '|---|---:|---:|---:|---:|---:|---:|',
    ]
    for name, row in results.items():
        core, radial, axial = cfg.meshes[name]
        lines.append(f"| {name} | {core} | {radial} | {axial} | {row['cells']:,} | "
                     f"{row['inlet_area_m2']:.8g} | {row['inlet_profile_scale']:.9f} |")
    lines += ['', '[Three-dimensional mesh and inlet sections](meshes.png)', '', '### Mesh quality', '']
    for name, row in results.items():
        lines += [f'**{name.title()}** ([full check log]({name}/checkMesh.log))', '']
        lines.extend(f'- {line}' for line in row['quality'])
        lines.append('')
    lines += [
        '## Analytical reference and CFD comparison', '',
        f"Re = {ref['reynolds']:.6g}, Q = {ref['flow_m3_s']:.8g} m³/s, U = {ref['mean_velocity_m_s']:.6g} m/s, "
        f"centreline velocity = {ref['centreline_velocity_m_s']:.6g} m/s, and −dp/dz = {ref['pressure_gradient_pa_m']:.6g} Pa/m.",
        f"The reference Δp = 8μQΔz/(πR⁴) is {ref['pressure_drop_pa']:.8g} Pa over Δz = {downstream-upstream:g} m.",
        '', f'CFD pressure is area-weighted static gauge pressure on z = {upstream:g} and {downstream:g} m. '
        'Plane pressure and velocity interpolate the adjacent cell values. '
        f'The mean velocity at z = {cfg.profile_plane_m:g} m is the native axial face flux divided by mesh area. '
        'The centreline sample is taken at the on-axis face, and the peak is the largest face sample on that plane. '
        'Absolute analytical errors are percentages of the corresponding analytical quantity.', '',
        '| Mesh | Upstream p (Pa) | Downstream p (Pa) | Δp (Pa) | Mean u (m/s) | Centreline u (m/s) | Peak u (m/s) | Δp error | Mean error | Centreline error |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for name, row in results.items():
        values = [row['upstream_pressure_pa'], row['downstream_pressure_pa'],
                  *(row[key] for key in METRICS), row['max_sampled_velocity_m_s']]
        table_values = ' | '.join(f'{value:.8g}' for value in values)
        errors = ' | '.join(f"{row['errors_pct'][key]:.5g}%" for key in METRICS)
        lines.append(f'| {name} | {table_values} | {errors} |')
    lines += ['', '[Axial profiles](axial.png) · [Velocity sections](sections.png) · '
              '[Static pressure section](pressure-section.png)', '',
              '## Mesh sensitivity', '', 'Each percentage uses the finer mesh as its denominator.', '',
              '| Refinement | Pressure drop | Mean velocity | Centreline velocity |',
              '|---|---:|---:|---:|']
    for key, changes in successors.items():
        values = ' | '.join(f'{changes[metric]:.5g}%' for metric in METRICS)
        lines.append(f'| {key} | {values} |')
    lines += ['', '[Mesh sensitivity figure](mesh-sensitivity.png)', '',
              '## Conservation and convergence', '',
              'Inlet and outlet flow come from the solver’s written volumetric face flux. '
              'Mass flow uses the fixed density above. Imbalance = 100 × |Qout − Qin|/Qin. '
              'Residuals are the largest initial linear residual for that field in each iteration.', '',
              '| Mesh | Inlet (m³/s) | Outlet (m³/s) | Imbalance | Iterations | Final p residual | Final U residual (max) | Solver runtime (s) |',
              '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name, row in results.items():
        history = row['last_residuals']
        velocity_residuals = [history[key] for key in ('Ux', 'Uy', 'Uz') if key in history]
        lines.append(f"| {name} | {row['inlet_flow_m3_s']:.9g} | {row['outlet_flow_m3_s']:.9g} | "
                     f"{row['mass_imbalance_pct']:.4g}% | {row['iterations']:g} | "
                     f"{history.get('p', float('nan')):.4g} | {max(velocity_residuals, default=float('nan')):.4g} | "
                     f"{row['runtime_s']:.3g} |")
    lines += ['', '[Residual histories](residuals.png)', '']
    lines.extend(f"- {'PASS' if ok else 'FAIL'} — {description}" for description, ok in checks.items())
    lines += ['', '## Limitations and conclusion', '',
              'The wall consists of planar facets between true-radius mesh vertices. Geometry error and finite-volume '
              'discretisation error therefore change together. Centreline velocity is a resolved on-axis sample. '
              'The three grids support a sensitivity check without a formal estimate of asymptotic convergence order. '
              'The benchmark tests numerical agreement with a fully developed analytical solution. Independent physical '
              'measurements would be required for experimental validation.', '',
              ('All prescribed numerical acceptance checks passed.' if passed else
               'The experiment remains incomplete. The failed checks are listed above.'), '',
              '[Run inputs](config.json) · [Environment](environment.json) · [Verification data](verification.json)', '']
    (root / 'report.md').write_text('\n'.join(lines), encoding='utf-8')
    return passed
