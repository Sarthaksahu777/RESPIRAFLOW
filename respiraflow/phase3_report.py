"""Summarise the four controlled comparisons from measured CFD outputs."""

from pathlib import Path
import re

from matplotlib.patches import Circle
import numpy as np

from .benchmark import analytical
from .figures import csv_data, plt, save_figure
from .foam import NUMBER
from .measure import residual_history, write_rows
from .phase2_measure import SECTIONS


PLOTS = (
    ('sweeps.png', 'Pressure drop by area reduction, stenosis length and flow rate, with flow resistance'),
    ('shape.png', 'Symmetric and eccentric cross-sections with accepted velocity samples'),
    ('profiles.png', 'Selected radial velocity profiles for the three quantitative sweeps'),
)
COLORS = ('#22668a', '#3c3c3c', '#a7472e')


def plots(root: Path, cases: dict, groups: dict, results: dict) -> None:
    figure, axes = plt.subplots(2, 2, figsize=(9.2, 6), layout='constrained')
    max_pressure = max(result['pressure_drop_pa'] for result in results.values())
    for axis, group, factor, x_label, metric, y_label in (
        (axes[0, 0], 'area', 100, 'Area reduction (%)', 'pressure_drop_pa', 'Pressure drop (Pa)'),
        (axes[0, 1], 'length', 1000, 'Stenosis length (mm)', 'pressure_drop_pa', 'Pressure drop (Pa)'),
        (axes[1, 0], 'flow', 1, 'Flow rate / reference flow', 'pressure_drop_pa', 'Pressure drop (Pa)'),
        (axes[1, 1], 'flow', 1, 'Flow rate / reference flow', 'resistance_pa_s_m3', 'Resistance (Pa·s/m³)'),
    ):
        rows = sorted(groups[group])
        x = [value * factor for value, _ in rows]
        accepted = [(value * factor, results[name][metric]) for value, name in rows if name in results]
        axis.scatter(*zip(*accepted), color=COLORS[0], s=45)
        baseline_x = next(value * factor for value, name in rows if name == 'baseline')
        axis.scatter([baseline_x], [results['baseline'][metric]], color=COLORS[1], marker='D', s=37)
        axis.set(xlabel=x_label, ylabel=y_label, xticks=x)
        axis.grid(alpha=.24)
        axis.set_ylim(0, max_pressure * 1.08 if metric == 'pressure_drop_pa'
                      else 1.08 * max(results[name][metric] for _, name in rows if name in results))
    save_figure(figure, root, PLOTS[0][0])

    names = ('baseline', 'eccentric')
    shape = {(name, section): csv_data(root / name / f'{section}.csv')
             for name in names if name in results for section in SECTIONS}
    maximum = max(data['axial_velocity_m_s'].max() for data in shape.values())
    minimum = min(0, *(data['axial_velocity_m_s'].min() for data in shape.values()))
    radius_mm = cases['baseline'].config.radius_m * 1000
    figure, axes = plt.subplots(2, 3, figsize=(9.6, 5.7), sharex=True, sharey=True, layout='constrained')
    for row, (name, label) in enumerate(zip(names, ('Symmetric', 'Eccentric'))):
        case = cases[name]
        for column, (section, z) in enumerate(zip(SECTIONS, case.config.sections)):
            axis = axes[row, column]
            if name in results:
                data = shape[name, section]
                image = axis.scatter(data['x_m'] * 1000, data['y_m'] * 1000, c=data['axial_velocity_m_s'],
                                     vmin=minimum, vmax=maximum, cmap='viridis', s=9, linewidths=0)
            else:
                axis.text(.5, .5, 'Geometry only', transform=axis.transAxes, ha='center', va='center')
            axis.add_patch(Circle((case.offset(z) * 1000, 0), case.config.radius(z, case.geometry) * 1000,
                                  fill=False, lw=.7, ec='0.4'))
            axis.set(aspect='equal', xlim=(-1.08 * radius_mm, 1.08 * radius_mm),
                     ylim=(-1.08 * radius_mm, 1.08 * radius_mm))
            if row == 0:
                axis.set_title(f'{section.title()} · {z * 1000:g} mm')
            else:
                axis.set_xlabel('x (mm)')
        axes[row, 0].set_ylabel(f'{label}\ny (mm)')
    figure.colorbar(image, ax=axes, label='Axial velocity (m/s)', shrink=.85)
    save_figure(figure, root, PLOTS[1][0])

    figure, axes = plt.subplots(1, 3, figsize=(11.3, 3.8), sharex=True, sharey=True, layout='constrained')
    for axis, group, section, title, style in (
        (axes[0], 'area', 'throat', 'Area reduction · throat', lambda value: f'{value:.0%}'),
        (axes[1], 'length', 'downstream', 'Stenosis length · downstream', lambda value: f'{value * 1000:g} mm'),
        (axes[2], 'flow', 'throat', 'Flow rate · throat', lambda value: f'{value:g} × reference'),
    ):
        for (value, name), color in zip(sorted(groups[group]), COLORS):
            if name not in results:
                continue
            data = csv_data(root / name / f'{section}.csv')
            axis.scatter(1000 * data['r_m'], data['axial_velocity_m_s'], c=color, s=7,
                         alpha=.58, label=style(value))
        axis.set(title=title, xlabel='Radius (mm)', xlim=(0, radius_mm))
        axis.axhline(0, color='0.65', lw=.65)
        axis.legend(fontsize='small')
    axes[0].set_ylabel('Axial velocity (m/s)')
    save_figure(figure, root, PLOTS[2][0])


def quality_value(metrics: dict, prefix: str) -> float:
    match = re.search(re.escape(prefix) + f'({NUMBER})', '\n'.join(metrics['quality']))
    if not match:
        raise ValueError(f'Missing mesh quality value after {prefix!r}')
    return float(match[1])


def report(root: Path, cases: dict, groups: dict, results: dict) -> None:
    accepted = {name: m for name, m in results.items() if all(m['checks'].values())}
    blocked = {name: m['blocked'] for name, m in results.items() if 'blocked' in m}
    plots(root, cases, groups, accepted)
    base = cases['baseline'].config
    ref = analytical(base)['flow_m3_s']
    result_rows, quality_rows, csv_rows, relaxation_notes = [], [], [], []
    for name, m in results.items():
        case = cases[name]
        cfg = case.config
        length = cfg.stenosis_end_m - cfg.stenosis_start_m if case.geometry == 'stenotic' else 0
        means = [m['sections'][section]['mean_velocity_m_s'] for section in SECTIONS] if name in accepted else []
        columns = [name, 100 * (1 - case.area_ratio), length * 1000, case.eccentricity,
                   1e6 * m['nominal_minimum_area_m2'], 1e6 * m['minimum_interior_area_m2'],
                   *([m['inlet_flow_m3_s'], m['pressure_drop_pa'], m['resistance_pa_s_m3'],
                      m['max_cell_speed_m_s'], *means] if name in accepted else [None] * 7),
                   m['re_upstream'], m['re_throat']]
        rows = [f'{value:.6g}' if isinstance(value, (float, np.floating))
                else '—' if value is None else str(value)
                for value in columns]
        result_rows.append('| ' + ' | '.join(rows) + ' |')
        max_residual = max(m['last_residuals'][field] for field in ('p', 'Ux', 'Uy', 'Uz'))
        aspect = quality_value(m, 'Max aspect ratio = ')
        non_ortho = quality_value(m, 'non-orthogonality Max: ')
        skew = quality_value(m, 'Max skewness = ')
        volume = quality_value(m, 'Min volume = ')
        relaxation = m.get('relaxation', {'p': 0.9, 'U': 0.8})
        coupling = m.get('pressure_velocity_coupling', 'SIMPLEC')
        if relaxation != {'p': 0.9, 'U': 0.8}:
            outcome = ('converged' if name in accepted else 'was stopped at a residual plateau'
                       if 'plateau' in blocked.get(name, '') else 'reached the iteration cap')
            start = ' with a symmetric solution initial field' if m.get('warm_start') else ''
            relaxation_notes.append(f"{name} {outcome}{start} using {coupling} with pressure and momentum "
                                    f"relaxation of {relaxation['p']:g} and {relaxation['U']:g}")
        iterations = str(m['iterations']) if name in accepted else f"{m['iterations']} (unconverged)"
        imbalance = m.get('mass_imbalance_pct')
        balance_display = f'{imbalance:.3g}%' if imbalance is not None else '—'
        quality_rows.append(f"| {name} | {m['cells']:,} | {aspect:.3f} | {non_ortho:.2f}° | "
                            f"{skew:.3f} | {volume:.3g} | {iterations} | {max_residual:.3g} | "
                            f"{balance_display} | {'Reused' if 'source_case' in m else 'New'} |")
        csv_rows.append([*columns, *([m['upstream_pressure_pa'], m['downstream_pressure_pa'],
                          m['throat_peak_speed_m_s'], m['min_cell_axial_velocity_m_s']]
                         if name in accepted else [None] * 4),
                         m.get('inlet_mass_kg_s'), m.get('outlet_mass_kg_s'), imbalance,
                         m.get('max_plane_flow_error_pct'), m['converged'], m['iterations'], max_residual,
                         m['cells'], aspect, non_ortho, skew, volume, coupling, relaxation['p'], relaxation['U'],
                         m.get('source_case', '')])
    write_rows(root / 'comparison.csv',
               ['case', 'area_reduction_pct', 'stenosis_length_mm', 'eccentricity', 'nominal_min_area_mm2',
                'mesh_min_area_mm2', 'inlet_flow_m3_s', 'pressure_drop_pa', 'resistance_pa_s_m3',
                'max_cell_speed_m_s', 'upstream_mean_velocity_m_s', 'throat_mean_velocity_m_s',
                'downstream_mean_velocity_m_s', 're_upstream', 're_throat', 'upstream_pressure_pa',
                'downstream_pressure_pa', 'throat_peak_speed_m_s', 'min_cell_axial_velocity_m_s',
                'inlet_mass_kg_s', 'outlet_mass_kg_s', 'mass_imbalance_pct', 'max_plane_flow_error_pct',
                'converged', 'iterations', 'max_last_initial_residual', 'cells', 'max_aspect_ratio',
                'max_non_orthogonality_deg', 'max_skewness', 'min_cell_volume_m3', 'coupling', 'p_relaxation',
                'momentum_relaxation', 'source_case'], csv_rows)

    def list_values(group, metric):
        return ', '.join(f'{accepted[name][metric]:.4g}' if name in accepted else 'unavailable'
                         for _, name in sorted(groups[group]))

    dp = results['baseline']['pressure_drop_pa']
    shift = cases['eccentric'].offset(base.sections[1]) * 1000
    shape_text = ('The matched eccentric mesh passed the geometry and quality checks. The solver failed to '
                  'converge after retries, so the effect on pressure and velocity remains unresolved.')
    if 'eccentric' in blocked:
        logs = sorted((root / 'attempts').glob('eccentric.attempt-*/foamRun.log'))
        attempts = []
        for log in logs:
            history = residual_history(log.read_text(encoding='utf-8'))
            if history:
                attempts.append(str(int(history[-1]['iteration'])))
        if attempts:
            shape_text += (' The archived attempts ended near iterations ' + ', '.join(attempts) +
                           f". The final attempt ended at iteration {results['eccentric']['iterations']}."
                           ' The residual history establishes nonconvergence under the tested settings.'
                           ' The stability of the physical flow remains unresolved.')
    if 'eccentric' in accepted:
        eccentric_dp = accepted['eccentric']['pressure_drop_pa']
        eccentric_change = 100 * (eccentric_dp / dp - 1)
        downstream_centres = []
        for name in ('baseline', 'eccentric'):
            data = csv_data(root / name / 'downstream.csv')
            weights = data['area_m2'] * np.maximum(0, data['axial_velocity_m_s'])
            downstream_centres.append(float(np.average(data['x_m'], weights=weights)) * 1000)
        shape_text = (f'The pressure drop was {dp:.5f} Pa for the symmetric case and '
                      f'{eccentric_dp:.5f} Pa for the eccentric case ({eccentric_change:+.2f}%). '
                      'Equal throat area fixes the bulk throat velocity at matched Q. At the downstream plane, '
                      'the x-centroid weighted by face area times positive axial velocity was '
                      f'{downstream_centres[0]:+.3f} mm and {downstream_centres[1]:+.3f} mm, respectively. '
                      'The pressure-drop difference has unquantified mesh and model uncertainty.')
    recovery = ', '.join(
        f"{accepted[name]['downstream_pressure_pa'] - accepted[name]['sections']['throat']['pressure_pa']:.4f}"
        if name in accepted else 'unavailable'
        for _, name in sorted(groups['length']))
    high = results[max(groups['flow'])[1]]
    high_velocity = (f"The minimum axial cell velocity at that condition was {high['min_cell_axial_velocity_m_s']:.4f} m/s."
                     if 'blocked' not in high else 'That condition did not yield an accepted velocity field.')
    flow_interpretation = ('The changing Δp/Q shows that one constant resistance cannot describe these operating points. '
                           if sum(name in accepted for _, name in groups['flow']) >= 2 else '')
    results_table = '\n'.join(result_rows)
    quality_table = '\n'.join(quality_rows)
    figure_links = '\n'.join(f'- [{caption}]({filename})' for filename, caption in PLOTS)
    references_reused = sum('source_case' in value for value in results.values())
    references = ('The normal and symmetric 50% references were reused from the accepted Phase 2 run. '
                  'The run record identifies the local source and includes each original metrics file hash.'
                  if references_reused else 'The normal and symmetric 50% reference cases were recomputed.')
    retry_notes = ('. '.join(relaxation_notes) + '. '
                   'Earlier attempts are preserved in the run directory. These numerical changes apply to the '
                   'steady iteration procedure. The equations, schemes, boundary conditions and residual target were held fixed.'
                   if relaxation_notes else '')
    verdict = ('All four experiments completed and passed the recorded checks.'
               if not blocked else f'{len(accepted)} of {len(results)} cases passed the recorded checks. '
               f"Blocked cases were {', '.join(blocked)}. Their unconverged pressure and velocity values are omitted.")
    (root / 'report.md').write_text(f"""# Phase 3 · Controlled tracheal stenosis experiments

{verdict} The study compares static pressure drop, estimated resistance and velocity under changes to area reduction, length, eccentricity and flow. It contains eight stenotic settings and one normal reference. {references}

## Design and definitions

The domain is {base.length_m * 1000:g} mm long and the baseline internal diameter is {base.diameter_m * 1000:g} mm. The reference narrowing is centred at z = {base.sections[1]:.3f} m and has a {100 * (1 - base.minimum_area_ratio):g}% area reduction over {(base.stenosis_end_m - base.stenosis_start_m) * 1000:g} mm. Reference flow is {ref:.8e} m³/s ({ref * 60000:.3f} L/min). Cases vary one factor relative to the symmetric reference. The normal case supplies context for the geometry experiments.

- **Area** uses 25%, 50% and 65% reduction at fixed length and flow. The minimum radius is R₀√(1 − area reduction).
- **Length** uses 10, 20 and 30 mm at fixed area reduction and flow. This also changes the slope of the cosine-shaped walls.
- **Shape** matches the symmetric radius r(z) at each axial station. The eccentric cross-section centre shifts by +ε[R₀ − r(z)] along x, with ε = {cases['eccentric'].eccentricity:g}. The throat offset is {shift:.4f} mm. The radius and centre shift meet the straight sections with zero slope. For ε = 1, the +x wall stays at the baseline radius in the y = 0 plane and the opposite wall moves inward. Cross-sectional area and wetted perimeter in each plane match the symmetric case. The axial wall slopes and flow path differ.
- **Flow** uses 0.5, 1 and 1.5 times the reference flow on the same symmetric mesh. The inlet parabola keeps its shape and scales in amplitude.

All cases use constant air density {base.density_kg_m3:g} kg/m³ and dynamic viscosity {base.dynamic_viscosity_pa_s:.3g} Pa·s at the prescribed {base.temperature_c:g} °C. The inlet imposes a face-averaged parabolic axial profile scaled to the target flow. The rigid wall is stationary and no slip. Outlet velocity has zero normal gradient and outlet static gauge pressure is fixed at {base.outlet_gauge_pressure_pa:g} Pa.

The Phase 2 five-block O-grid has {'/'.join(map(str, base.mesh))} core-side, outer-radial and axial subdivisions, with {base.dz * 1000:g} mm axial spacing. The 10 mm narrowing therefore spans 10 layers. Polygonal areas are integrated on the actual mesh and are slightly smaller than the nominal circular areas. All solves use native OpenFOAM `foamRun` ({results['baseline']['solver_build']}) with steady laminar `incompressibleFluid`. SIMPLEC uses a momentum predictor, one non-orthogonal correction, and relaxation factors of 0.9 for pressure and 0.8 for momentum. The schemes use bounded linear-upwind momentum convection, Gauss linear gradients and corrected diffusion. Pressure uses DIC-PCG and velocity uses symmetric Gauss–Seidel. The absolute linear tolerance is 10⁻¹¹, with relative tolerance 0.01 and final relative tolerance 0. The steady iteration cap is {base.max_iterations:,}.

Static pressure drop Δp uses area-weighted gauge pressure at z = {base.sections[0]:.3f} and {base.sections[2]:.3f} m, outside every narrowing. It includes pressure recovery between those planes. Resistance is Δp divided by inlet Q. Peak speed is the largest internal cell-centre speed. The U means use native axial face flux divided by area at the three stations ({', '.join(f'{z:.3f}' for z in base.sections)} m). Nominal Reynolds numbers use mean velocity and hydraulic diameter at the baseline or minimum-area circular section. The eccentric velocity maps use physical x and y to retain the direction of the asymmetry.

## CFD results

| Case | Reduction (%) | Length (mm) | ε | Nominal min area (mm²) | Mesh min area (mm²) | Q (m³/s) | Δp (Pa) | R (Pa·s/m³) | Peak speed (m/s) | Upstream U (m/s) | Throat U (m/s) | Downstream U (m/s) | Upstream Re | Throat Re |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{results_table}

| Case | Cells | Max aspect ratio | Max non-orthogonality | Max skewness | Min cell volume (m³) | Final iteration | Largest final initial residual | Inlet–outlet mass imbalance | Solver record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
{quality_table}

Every case passed full `checkMesh` geometry and topology checks. Accepted solves reported SIMPLE convergence, with an initial residual ceiling of {base.initial_residual_limit:.0e}, the written iteration matching the residual history, and an inlet–outlet imbalance below {base.mass_imbalance_limit_pct:g}%. Mesh connectivity and prescribed physics were verified against the symmetric reference. The flow-only cases used identical mesh points.

{retry_notes}

{figure_links}

## Interpretation

- **Area.** At 25%, 50% and 65% reduction, the pressure drops were {list_values('area', 'pressure_drop_pa')} Pa. The corresponding throat means were {list_values('area', 'throat_mean_velocity_m_s')} m/s. The mean acceleration follows directly from continuity at fixed flow. The pressure change also depends on the velocity distribution and the downstream pressure recovery.
- **Length.** At 10, 20 and 30 mm, the pressure drops were {list_values('length', 'pressure_drop_pa')} Pa at the same throat area and flow. Static pressure recovery from the throat to the downstream plane was {recovery} Pa, respectively. The cosine construction changes contraction and expansion slopes along with length. Every Δp spans the same measurement interval. Three cases at one mesh resolution do not establish a general length trend.
- **Shape.** {shape_text}
- **Flow.** At 0.5, 1 and 1.5 times reference flow, Δp was {list_values('flow', 'pressure_drop_pa')} Pa and Δp/Q was {list_values('flow', 'resistance_pa_s_m3')} Pa·s/m³. {flow_interpretation}The highest-flow throat Re was {high['re_throat']:.1f}. {high_velocity}

## Literature comparison and limitations

Brouns et al. reported increasing pressure drop with increasing constriction and flow in a CT-derived upper airway. Their airway included the glottis, their pressure intervals differed and they used a turbulence model and different flow rates. The comparison is qualitative because those inputs differ from the present cases. [Brouns et al., *Journal of Applied Physiology* (2007)](https://pubmed.ncbi.nlm.nih.gov/17138831/)

The steady laminar model is useful for controlled comparisons. Its suitability as a physical prediction is less certain at the higher flow and narrower throats. Local reverse axial velocity flags possible separation, and a converged steady solution cannot establish that the flow is stable. Experiments and calculations on abrupt stenoses show that downstream shear layers can amplify disturbances even under steady inflow. Their geometry differs from the cosine narrowing here, so their thresholds do not transfer directly. [Griffith et al., *Journal of Fluid Mechanics* (2010)](https://doi.org/10.1017/S0022112010001229)

The cases use rigid synthetic walls and a prescribed inlet and outlet. A single mesh resolution leaves discretisation error unquantified, particularly where the wall slope and shear are largest. The finite downstream length and outlet condition can affect recovery. The model omits breathing transients and wall motion. Independent measurements would be needed for physical validation.

## Reproduction

From the repository root with the documented FoamWin environment loaded, run:

```powershell
.\\.venv\\Scripts\\python.exe -m respiraflow.phase3 --phase2-run results/phase2-run-03 --output results/phase3-new-run
```

Supply a verified Phase 2 run to reuse its reference cases. Omitting `--phase2-run` recomputes the references. Use a fresh output directory. To resume after an interruption, repeat the command with the existing output path and `--resume`. The driver keeps accepted results and archives incomplete attempts. After a solve reaches its cap, the driver retries SIMPLEC at 0.55/0.40 pressure and momentum relaxation, then SIMPLE at 0.30/0.55. An eccentric case can also use the symmetric solution as its initial field with SIMPLEC at 0.65/0.50. Use `--resume --record-eccentric-stall` to record an already-stopped final eccentric attempt when the archived attempts and residual log meet the stall checks.

The run writes `study.json`, `environment.json`, `verification.json` and `comparison.csv`. Case directories retain the logs and available diagnostics, meshes, dictionaries, fields, sampled profiles and residuals. Reused native fields stay in the original Phase 2 run. Exit code 2 marks a study with documented unconverged cases.
""", encoding='utf-8')
