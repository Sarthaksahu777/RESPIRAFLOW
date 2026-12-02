"""Write the Phase 2 comparison table, technical report and scientific figures."""

from pathlib import Path
import re

from matplotlib.collections import PolyCollection
import numpy as np

from .benchmark import analytical
from .figures import csv_data, plt, save_figure
from .foam import NUMBER
from .measure import write_rows
from .phase2_measure import SECTIONS
from .trachea import CASES, Trachea


COLORS = ('#236589', '#a54129')
METRICS = (
    ('Inlet flow (m³/s)', 'inlet_flow_m3_s'),
    ('Outlet flow (m³/s)', 'outlet_flow_m3_s'),
    ('Upstream plane gauge pressure (Pa)', 'upstream_pressure_pa'),
    ('Downstream plane gauge pressure (Pa)', 'downstream_pressure_pa'),
    ('Plane-to-plane pressure drop (Pa)', 'pressure_drop_pa'),
    ('Estimated resistance (Pa·s/m³)', 'resistance_pa_s_m3'),
    ('Maximum cell-centre speed (m/s)', 'max_cell_speed_m_s'),
    ('Upstream mean axial velocity (m/s)', 'upstream_mean_velocity_m_s'),
    ('Throat mean axial velocity (m/s)', 'throat_mean_velocity_m_s'),
    ('Throat peak sampled speed (m/s)', 'throat_peak_speed_m_s'),
    ('Inlet mass flow (kg/s)', 'inlet_mass_kg_s'),
    ('Outlet mass flow (kg/s)', 'outlet_mass_kg_s'),
    ('Inlet–outlet mass imbalance (%)', 'mass_imbalance_pct'),
    ('Mesh cell count', 'cells'),
    ('Solver convergence', 'converged'),
    ('Written steady iteration', 'iterations'),
)
FIGURES = (
    ('geometry.png', 'Nominal geometry'),
    ('mesh.png', 'Matched mesh detail near the stenosis'),
    ('pressure.png', 'Axial pressure and longitudinal pressure fields'),
    ('velocity.png', 'Longitudinal velocity magnitude'),
    ('profiles.png', 'Axial velocity profiles at the three measurement planes'),
    ('pressure-drop.png', 'Pressure drop between the primary planes'),
)


def plot_comparison(root: Path, cfg: Trachea, results: dict) -> None:
    z = np.linspace(0, cfg.length_m, 1201)
    radius_mm = cfg.radius_m * 1e3
    length_mm = cfg.length_m * 1e3
    figure, axes = plt.subplots(1, 2, figsize=(12, 2.5), sharex=True, sharey=True, layout='constrained')
    for axis, label, color in zip(axes, CASES, COLORS):
        radius = cfg.radius(z, label) * 1e3
        axis.fill_between(z * 1e3, -radius, radius, facecolor=color, alpha=.2,
                          edgecolor=color)
        for plane in cfg.sections:
            axis.axvline(plane * 1e3, color='0.45', ls=':', lw=.8)
        axis.set(title=label.title(), xlabel='z (mm)', aspect='equal', xlim=(0, length_mm),
                 ylim=(-1.05 * radius_mm, 1.05 * radius_mm))
    axes[0].set_ylabel('x (mm)')
    save_figure(figure, root, 'geometry.png')

    data = {label: csv_data(root / label / 'midplane.csv') for label in CASES}
    polygons = {}
    for label, rows in data.items():
        coordinates = (('z0_m', 'xmin0_m'), ('z1_m', 'xmin1_m'),
                       ('z1_m', 'xmax1_m'), ('z0_m', 'xmax0_m'))
        polygons[label] = 1e3 * np.stack([np.column_stack((rows[z], rows[x]))
                                         for z, x in coordinates], axis=1)

    figure, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharex=True, sharey=True,
                                layout='constrained')
    for axis, label in zip(axes, CASES):
        axis.add_collection(PolyCollection(polygons[label], facecolors='none',
                                           edgecolors='#34586a', linewidths=.25))
        axis.set(title=f'{label.title()} · {results[label]["cells"]:,} cells', aspect='equal',
                 xlabel='z (mm)', ylim=(-1.05 * radius_mm, 1.05 * radius_mm),
                 xlim=(max(0, cfg.stenosis_start_m * 1e3 - 5),
                       min(length_mm, cfg.stenosis_end_m * 1e3 + 5)))
    axes[0].set_ylabel('x (mm)')
    save_figure(figure, root, 'mesh.png')

    for filename, field, unit, cmap in (
        ('pressure.png', 'pressure_pa', 'Static gauge pressure (Pa)', 'viridis'),
        ('velocity.png', 'speed_m_s', 'Velocity magnitude (m/s)', 'magma'),
    ):
        is_pressure = field == 'pressure_pa'
        figure = plt.figure(figsize=(9, 5.8 if is_pressure else 3.1), layout='constrained')
        grid = figure.add_gridspec(3 if is_pressure else 2, 1,
                                  height_ratios=(3, 1, 1) if is_pressure else (1, 1))
        if is_pressure:
            axis = figure.add_subplot(grid[0])
            for label, color in zip(CASES, COLORS):
                axial = csv_data(root / label / 'axial.csv')
                axis.plot(axial['z_m'] * 1e3, axial['pressure_pa'], color=color, label=label.title())
            for plane in cfg.pressure_planes_m:
                axis.axvline(plane * 1e3, color='0.5', ls=':', lw=.8)
            axis.set(xlim=(0, length_mm), xlabel='z (mm)', ylabel='Area-mean static\ngauge pressure (Pa)')
            axis.legend()
        axes = [figure.add_subplot(grid[index]) for index in (-2, -1)]
        low = min(rows[field].min() for rows in data.values()) if is_pressure else 0
        high = max(rows[field].max() for rows in data.values())
        for axis, label in zip(axes, CASES):
            image = PolyCollection(polygons[label], array=data[label][field], cmap=cmap,
                                   edgecolors='face', linewidths=.06)
            image.set_clim(low, high)
            axis.add_collection(image)
            axis.set(title=label.title(), aspect='equal', xlim=(0, length_mm),
                     ylim=(-radius_mm, radius_mm), ylabel='x (mm)')
        axes[-1].set_xlabel('z (mm) · longitudinal slice at y = 0')
        figure.colorbar(image, ax=axes, label=unit, shrink=.85)
        save_figure(figure, root, filename)

    figure, axes = plt.subplots(1, 3, figsize=(9, 3.5), sharex=True, sharey=True, layout='constrained')
    for axis, name, plane in zip(axes, SECTIONS, cfg.sections):
        for label, color in zip(CASES, COLORS):
            samples = csv_data(root / label / f'{name}.csv')
            axis.scatter(samples['r_m'] * 1e3, samples['axial_velocity_m_s'],
                         s=9, color=color, alpha=.55, label=label.title())
        axis.set(title=f'{name.title()} · {plane * 1e3:g} mm', xlabel='Radius (mm)', xlim=(0, radius_mm))
        axis.axhline(0, color='0.7', lw=.65)
    axes[0].set_ylabel('Axial velocity (m/s)')
    axes[0].legend()
    save_figure(figure, root, 'profiles.png')

    figure, axis = plt.subplots(figsize=(5.3, 3.6), layout='constrained')
    bars = axis.bar([label.title() for label in CASES],
                    [results[label]['pressure_drop_pa'] for label in CASES], color=COLORS)
    axis.bar_label(bars, fmt='%.4g', padding=3)
    axis.margins(y=.16)
    axis.set(ylabel='Static pressure drop (Pa)',
             title=f'z = {cfg.sections[0]:g} to {cfg.sections[-1]:g} m')
    save_figure(figure, root, 'pressure-drop.png')


def report(root: Path, cfg: Trachea, results: dict, checks: dict, environment: dict) -> None:
    normal, stenotic = (results[label] for label in CASES)
    normal_ref = analytical(cfg)
    nominal_flow = normal_ref['flow_m3_s']
    throat_speed = cfg.mean_velocity_m_s / cfg.minimum_area_ratio
    throat_diameter = 2 * cfg.minimum_radius_m
    throat_re = cfg.density_kg_m3 * throat_speed * throat_diameter / cfg.dynamic_viscosity_pa_s
    upstream_z, throat_z, downstream_z = cfg.sections

    rows, csv_rows = [], []
    for title, key in METRICS:
        a, b = normal[key], stenotic[key]
        use_change = key in ('upstream_pressure_pa', 'downstream_pressure_pa', 'pressure_drop_pa',
                             'resistance_pa_s_m3', 'max_cell_speed_m_s', 'throat_mean_velocity_m_s',
                             'throat_peak_speed_m_s')
        difference = b - a if use_change else None
        relative = (100 * difference / a
                    if difference is not None and a != 0 and not key.endswith('_pressure_pa') else None)
        csv_rows.append((title, a, b, difference, relative))
        if key == 'converged':
            values = ('Pass' if a else 'Fail', 'Pass' if b else 'Fail', '—', '—')
        else:
            values = (f'{a:.8g}', f'{b:.8g}', f'{difference:+.4g}' if difference is not None else '—',
                      f'{relative:+.3f}%' if relative is not None else '—')
        rows.append('| ' + ' | '.join((title, *values)) + ' |')
    write_rows(root / 'comparison.csv',
               ['measurement', 'normal', 'stenotic', 'difference', 'change_pct'], csv_rows)
    plot_comparison(root, cfg, results)

    quality = []
    for label, result in results.items():
        def value(prefix: str) -> float:
            match = re.search(re.escape(prefix) + f'({NUMBER})', '\n'.join(result['quality']))
            if not match:
                raise ValueError(f'Missing mesh quality value after {prefix!r}')
            return float(match[1])

        residual = max((result['last_residuals'].get(field, float('nan'))
                        for field in ('p', 'Ux', 'Uy', 'Uz')))
        quality.append(f'| {label.title()} | {result["mesh_points"]:,} | '
                       f'{value("Max aspect ratio = "):.3f} | '
                       f'{value("non-orthogonality Max: "):.3f}° | '
                       f'{value("Max skewness = "):.3f} | '
                       f'{value("Min volume = "):.3g} | {residual:.3g} | '
                       f'{result["max_plane_flow_error_pct"]:.3g}% |')
    tables = '\n'.join(rows)
    quality_rows = '\n'.join(quality)
    evidence = '\n'.join(f'- [{title}]({filename})' for filename, title in FIGURES)
    failed = [name for name, passed in checks.items() if not passed]
    verdict = 'Passed all numerical checks.' if not failed else f'Failed numerical checks: {", ".join(failed)}.'
    pressure_change = 100 * (stenotic['pressure_drop_pa'] / normal['pressure_drop_pa'] - 1)
    normal_error = 100 * (normal['pressure_drop_pa'] / normal_ref['pressure_drop_pa'] - 1)
    stenotic_axial = csv_data(root / 'stenotic/axial.csv')
    minimum = stenotic_axial[np.argmin(stenotic_axial['pressure_pa'])]
    stenosis_length = cfg.stenosis_end_m - cfg.stenosis_start_m
    stenosis_cells = round(stenosis_length / cfg.dz)
    (root / 'report.md').write_text(f"""# Phase 2 · Idealised tracheal narrowing

Two native OpenFOAM solutions compare a normal cylindrical lumen with one cosine narrowing at fixed flow. **{verdict}** The static pressure drop across the measurement interval was {normal['pressure_drop_pa']:.6f} Pa for the normal case and {stenotic['pressure_drop_pa']:.6f} Pa for the stenotic case ({pressure_change:+.2f}%).

## Geometry and operating point

Both rigid lumens are {length(cfg.length_m)} long with circular cross-sections and a baseline internal diameter of {length(cfg.diameter_m)}. The stenosis spans z = {cfg.stenosis_start_m:.3f}–{cfg.stenosis_end_m:.3f} m. With s the fractional distance along that interval, the radius is R₀ − (R₀ − Rₘᵢₙ) sin²(πs). The radius and its slope meet the straight wall continuously. At z = {throat_z:.3f} m the radius is {cfg.minimum_radius_m:.8f} m and the area is {cfg.minimum_area_ratio:.0%} of baseline. The measured mesh throat-to-upstream area ratio is {stenotic['throat_to_upstream_area_ratio']:.8f}. These dimensions define a synthetic test case.

Air is Newtonian and incompressible at the prescribed {cfg.temperature_c:g} °C, with density {cfg.density_kg_m3:g} kg/m³ and dynamic viscosity {cfg.dynamic_viscosity_pa_s:.3g} Pa·s. At Q = {nominal_flow:.8e} m³/s, the nominal upstream mean is {cfg.mean_velocity_m_s:.2f} m/s and Re = {normal_ref['reynolds']:.2f}. The nominal mean at the narrowed throat is {throat_speed:.2f} m/s with hydraulic diameter {throat_diameter:.8f} m and local Re = {throat_re:.2f}. A steady laminar calculation provides a controlled comparison at this operating point. The post-throat adverse pressure gradient and shear layer can support flow instability. Reynolds numbers alone do not establish steady laminar behaviour in a constriction, and a converged steady solution does not establish flow stability. [Griffith et al., experimental and numerical stenosis study](https://eng.monash.edu/lbe/Publications/2010/GrifThomLewHour_JFM2010_conv_inst_sten_flow.pdf#page=2)

Both cases use the Phase 1 boundary conditions. A fully developed parabolic profile is quadrature-averaged over the inlet faces and rescaled to the specified Q on the faceted mesh. The outlet fixes static gauge pressure at {cfg.outlet_gauge_pressure_pa:g} Pa and uses zero normal velocity gradient. The stationary wall imposes no slip. Pressure has zero normal gradient at the inlet and wall.

## Mesh, solver and measurements

The Phase 1 five-block hexahedral O-grid uses circular arcs at the ends and {cfg.mesh[0]}/{cfg.mesh[1]}/{cfg.mesh[2]} core-side, outer-radial and axial subdivisions. The paired grids have {length(cfg.dz)} axial spacing and {stenosis_cells} layers in the narrowing interval. The stenotic points are radially scaled on every z station using the cosine radius; axial interpolation between mesh stations is piecewise linear. Checks confirmed identical connectivity, matching coordinates outside the narrowing and identical solver and boundary dictionaries. Full topology and geometry checks passed with `checkMesh`.

`foamRun` ({normal['solver_build']}) uses steady laminar `incompressibleFluid`, SIMPLEC, a momentum predictor and one non-orthogonal correction. It retains bounded linear-upwind convection, Gauss linear gradients and corrected diffusion. Pressure uses DIC-PCG and velocity uses symmetric Gauss–Seidel, with absolute tolerance 10⁻¹¹, relative tolerance 0.01 and final relative tolerance 0. Relaxation is 0.9 for pressure and 0.8 for momentum. Acceptance requires an explicit convergence stop, matching written iteration and initial residuals at or below {cfg.initial_residual_limit:.0e}. The cap is {cfg.max_iterations:,} iterations and the mass imbalance limit is {cfg.mass_imbalance_limit_pct:g}%.

The primary Δp is the difference in area-weighted static gauge pressure at z = {upstream_z:.3f} and {downstream_z:.3f} m, spanning {(downstream_z - upstream_z):.3f} m inside the domain. It includes local pressure recovery and applies to this interval. Cell pressures are converted from kinematic to static gauge pressure by multiplying by density. Face pressure and velocity are interpolated along z using distances to adjacent cell centroids. Native signed face flux gives Q and plane mean axial velocity (Q divided by mesh area). Resistance is Δp divided by inlet Q at this operating point. Peak speed is the largest magnitude of the internal cell-centre velocities. The throat peak uses interpolated face values. Profiles at z = {upstream_z:.3f}, {throat_z:.3f} and {downstream_z:.3f} m plot each face sample against its radius. Inlet and outlet mass flows are positive through-flow magnitudes and imbalance is 100 × |ṁout − ṁin| / ṁin.

## Comparison

| Measurement | Normal | Stenotic | Change | Relative change |
|---|---:|---:|---:|---:|
{tables}

Changes are stenotic minus normal, with percentages relative to the normal value. Gauge pressure differences are reported in Pa. Hagen–Poiseuille gives {normal_ref['pressure_drop_pa']:.6f} Pa over the normal measurement interval. The normal CFD value differs by {normal_error:+.3f}%.

The stenotic case reached its lowest area-mean static gauge pressure of {minimum['pressure_pa']:.4f} Pa at z = {minimum['z_m']:.3f} m. At the downstream measurement plane it was {stenotic['downstream_pressure_pa']:.4f} Pa, referenced to the prescribed outlet pressure. This axial variation makes the pressure drop sensitive to the chosen measurement interval. The minimum cell-centre axial velocity in the stenotic case was {stenotic['min_cell_axial_velocity_m_s']:.4f} m/s. Local reverse flow in a steady solution does not establish the size or persistence of a recirculation zone. The longitudinal plots show cell-centred fields in the mesh cut at y = 0, using the same colour scale within each field.

| Case | Mesh points | Max aspect ratio | Max non-orthogonality | Max skewness | Min cell volume (m³) | Largest final initial residual | Max interior plane flow error |
|---|---:|---:|---:|---:|---:|---:|---:|
{quality_rows}

{evidence}

## Reproduction and scope

The Phase 2 instructions in the repository README give the run command. The output directory contains `config.json`, `environment.json`, `verification.json` and `comparison.csv`. Each case retains the dictionaries, native mesh and solution, original logs, residuals, axial measurements, three cross-sectional profiles and midplane cell data. The run used Python {environment['python']}, NumPy {environment['numpy']} and Matplotlib {environment['matplotlib']} on {environment['platform']}. The stenotic `blockMeshDict` describes the straight template. The driver applies the radial mapping before `checkMesh`.

The circular synthetic lumen, rigid wall, fixed inflow and pressure outlet represent one controlled operating point. The steady laminar model omits breathing transients and does not assess transition. The finite outlet distance can affect the downstream pressure and velocity. The wall mesh is faceted, and a single resolution per geometry leaves discretisation uncertainty unquantified. Independent physical measurements were unavailable for validation. The results do not establish clinical severity or predict patient airflow.
""", encoding='utf-8')


def length(metres: float) -> str:
    return f'{metres * 1e3:g} mm'
