"""Assemble the Case 03 uncertainty and exhibition package from executed studies."""
import argparse
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
import numpy as np

from . import phase6, phase12, phase16, phase16_analysis, phase17

PALETTE = {'paper': '#f4f8f8', 'ink': '#102833', 'muted': '#34515d', 'blue': '#226287', 'green': '#278476'}
QUESTION = ('How does patient-derived airway geometry influence airflow distribution and pressure losses, '
            'and what additional functional information can CFD provide beyond anatomical imaging?')
REPORTS = phase6.ROOT / 'reports/phase16-18'
ASSETS = phase6.ROOT / 'web/public/assets/research'


def difference(first, second):
    return (second/first-1)*100


def points(record):
    q = record['inlet_flow_l_min'] / 60000
    return {'flow': record['inlet_flow_l_min'], 'right_pct': record['flow_split_pct']['outlet_right'],
            'static_pa': record['flow_weighted_static_drop_pa'], 'total_pa': record['combined_total_pressure_loss_pa'],
            'static_resistance_pa_s_m3': record['flow_weighted_static_drop_pa']/q,
            'total_resistance_pa_s_m3': record['combined_total_pressure_loss_pa']/q,
            'imbalance': record['global_imbalance_pct'],
            'peak_m_s': record['peak_speed_m_s'], 'iterations': int(record['verification']['iteration'])}


def write(directory, name, content):
    (directory / name).write_text(content.strip()+'\n', encoding='utf-8')


def uncertainty(out, reports, metrics, variants, pressure_loss):
    baseline = points(metrics['refined'])
    rows = [(rate, points(metrics[key])) for rate,key in ((3,'flow-3'), (6,'refined'), (9,'flow-9'))]
    wall = metrics['refined']['near_wall_gradient_proxy']
    reverse = metrics['refined']['axial_reversal']['reverse_volume_pct_by_threshold']
    study = phase12.read_json(phase12.DEFAULT/'web-assets/study.json')
    mesh = study['meshes']
    phase6.save_json(out/'uncertainty-metrics.json', {'flow_sweep': dict(rows), 'variants': variants,
                     'mesh': mesh, 'matched_rates_resistance_basis': 'pressure difference / inlet volumetric flow in SI'})
    flow_table = "\n".join(f"| {rate} | {p['static_pa']:.6f} | {p['total_pa']:.6f} | "
                           f"{p['static_resistance_pa_s_m3']:.1f} | {p['total_resistance_pa_s_m3']:.1f} | "
                           f"{p['right_pct']:.3f} | {p['imbalance']:.3e} |" for rate, p in rows)
    case_table = "\n".join(f"| {name} | {row['static_pa']:.6f} | {row['total_pa']:.6f} | "
                           f"{row['right_pct']:.3f} | {row['peak_m_s']:.4f} | {row['imbalance']:.3e} |"
                           for name,row in [('Baseline', baseline), *variants.items()])
    inlet, outlet = variants.values()
    write(reports,'case03-uncertainty.md',f"""
# Case 03 uncertainty and interpretation

The refined 139,858-cell model calculates how a fixed proximal airway divides flow and loses pressure under prescribed conditions. The 3–9 L/min rates are engineering inputs. The underlying CT records anatomy at acquisition. Segmentation reconstructs the lumen, and CFD calculates velocity and pressure under the chosen mathematical model.

## Pressure, resistance and conservation

Each pressure plane is the actual triangulated cap. Its RAS origin in mm and outward normal are listed below. Cap-centroid and area values, with section plots 2 mm inward, are in the [advanced analysis](../phase13_advanced_cfd_analysis.md).

| Cap | Plane origin (RAS mm) | Outward normal (RAS) |
| --- | --- | --- |
{pressure_loss}

Static drop uses inlet area-mean gauge pressure minus the net flow-weighted combination of the two outlet area-mean static pressures. Inlet zero gradient gives owner-cell pressure. Total loss uses through-flow weighted p + ρ|U|²/2 at each cap and weights the outlet means by net branch flow. The two definitions answer different questions. At 6 L/min the right and left total losses were {metrics['refined']['total_pressure_loss_pa']['outlet_right']:.6f} and {metrics['refined']['total_pressure_loss_pa']['outlet_left']:.6f} Pa even with equal outlet static pressure. Their flow-weighted combination was {baseline['total_pa']:.6f} Pa.

Resistance is the reported drop divided by inlet Q in m³/s. Each quotient is a secant resistance for one operating point and its specified cap/averaging convention. Neither series is constant over 3–9 L/min.

| L/min | Static drop (Pa) | Total loss (Pa) | Static resistance (Pa s/m³) | Total resistance (Pa s/m³) | Right flow (%) | Mass imbalance (%) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{flow_table}

The three rates show monotonic pressure increases for both definitions on the refined mesh. The static and total secant resistances rise across the sweep. At fixed 6 L/min, the mesh sequence is a different comparison. Static drop increased from {mesh[0]['drop_pa']:.6f} to {mesh[1]['drop_pa']:.6f} and {mesh[2]['drop_pa']:.6f} Pa. Total loss was **{mesh[0]['total_loss_pa']:.6f} → {mesh[1]['total_loss_pa']:.6f} → {mesh[2]['total_loss_pa']:.6f} Pa**. The latter sequence is non-monotonic. The realized refinement ratios and differing coarse wall limit formal mesh-convergence inference.

## One-factor sensitivity at 6 L/min

Both variants used the identical refined mesh, same viscosity and density, and the same steady equations. The inlet-profile variant assigns an inward speed proportional to each cap-face centroid's in-plane distance to the rim, normalized against face areas to 6 L/min. The outlet variant changes the right cap from 0 to +0.050 Pa gauge while leaving the left cap at 0. The perturbations are illustrative and do not assign physiological likelihoods.

| Condition | Static drop (Pa) | Total loss (Pa) | Right flow (%) | Peak speed (m/s) | Mass imbalance (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
{case_table}

Changing the inlet shape reduced the static drop by {abs(difference(baseline['static_pa'],inlet['static_pa'])):.1f}% while increasing total loss by {difference(baseline['total_pa'],inlet['total_pa']):.1f}%. The different inlet kinetic-energy flux helps explain why static and total changes have opposite signs. Raising right outlet pressure shifted the right share by {outlet['right_pct']-baseline['right_pct']:+.2f} percentage points. Similar splits under the original flow sweep do not establish robustness to different boundary conditions.

## Uncertainty ledger

| Source | Evidence and likely influence | Status |
| --- | --- | --- |
| Segmentation | Source voxel spacing and chosen crop set the reconstructed lumen. Remesh deviation screens quantify processing differences within the chosen segmentation. They do not measure operator or imaging uncertainty. | Alternate segmentations unavailable. |
| Mesh | Static drop shifted +7.80% then +1.75%. Peak speed shifted less than 0.21% per refinement step. Total loss changed direction. | Numerical spatial sensitivity observed. Formal grid independence unresolved. |
| Boundary conditions | +0.050 Pa on the right changed the flow split. The center-weighted inlet altered static/total pressure and peak speed. Distal pressure and inlet profile are imposed. | Two controlled perturbations. No uncertainty distribution or measured patient boundary data. |
| Fluid properties | ρ = 1.204 kg/m³, μ = 1.81×10⁻⁵ Pa·s. Density scales conversion and dynamic pressure. Viscosity changes Reynolds number and viscous dissipation. | Properties held fixed. A property sweep was not performed. |
| Steady / transient | A rigid steady laminar model supplies engineering comparisons. A converged solution and steady-field particle paths provide no estimate of phase-dependent breathing. | No transient, wall-motion or transition sensitivity study. |
| Near-wall resolution | Refined first-cell median distance {wall['wall_normal_cell_distance_mm_min_median_max'][1]:.3f} mm, with mean proxy {wall['area_mean_pa']:.5f} Pa and maximum {wall['maximum_pa']:.5f} Pa. Coarse-to-fine maximum rose {difference(mesh[0]['wall_gradient_max_pa'],mesh[1]['wall_gradient_max_pa']):.1f}%. | Unlayered mesh. Diagnostic gradients only. |
| Separation | Approximate local axes give {reverse['0.0']:.3g}% volume with negative projection and {reverse['0.02']:.3g}% below −0.02 m/s at 6 L/min. The axes change near the junction. | No established separated or closed recirculating region. |

Numerical verification checks mesh validity, residual convergence and mass balance. External numerical benchmarking compares two computational solutions. Physical validation requires measurements corresponding to the model being assessed. This Case 03 result remains a research calculation.
""")
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
    fig, axes = plt.subplots(1,2,figsize=(10,4.2),layout='constrained')
    for label,key,col in [('Static drop','static_pa',PALETTE['blue']),('Total loss','total_pa',PALETTE['green'])]:
        axes[0].plot([r for r,_ in rows],[x[key] for _,x in rows],'o-',label=label,color=col)
        axes[1].plot([x['label'] for x in mesh],[x['drop_pa' if key=='static_pa' else 'total_loss_pa'] for x in mesh],
                     'o-',label=label,color=col)
    for ax in axes:
        ax.set_ylabel('Pressure (Pa)')
        ax.grid(alpha=.2)
        ax.legend(loc='best')
    axes[0].set(title='Rate sweep · refined mesh', xlabel='Prescribed flow (L/min)', xticks=[3,6,9])
    axes[1].set(title='Mesh sensitivity · fixed 6 L/min', xlabel='Resolution')
    fig.savefig(out/'case03-pressure-interpretation.png',dpi=175)
    plt.close(fig)
    fig, ax=plt.subplots(figsize=(8,4.2),layout='constrained')
    x=np.arange(3)
    values=[baseline, inlet, outlet]
    ax.bar(x-.16,[v['static_pa'] for v in values], .32,label='Static drop',color=PALETTE['blue'])
    ax.bar(x+.16,[v['total_pa'] for v in values], .32,label='Total loss',color=PALETTE['green'])
    ax.set(ylabel='Pressure (Pa)', title='Boundary-condition sensitivity · 6 L/min',
           xticks=x,xticklabels=['Equal outlet pressure\nUniform inlet','Center-weighted\ninlet','+0.050 Pa on\nright outlet'])
    ax.legend()
    ax.grid(axis='y',alpha=.2)
    fig.savefig(out/'case03-boundary-sensitivity.png',dpi=175)
    plt.close(fig)
    return baseline, rows


def benchmark_report(reports, record, out):
    matches = sum(p.get('openfoam_comparable_points',0) for p in record['profile_results'])
    stat = record['run_status']
    accepted = bool(record['openfoam_profile_verified'] and matches)
    raw = phase12.read_json(out/'bates-case-b/mesh-quality.json')
    case = Path(record['case'])
    final_path = case/'mesh-quality.json'
    final_quality = phase12.read_json(final_path) if final_path.exists() else {}
    geom = phase12.read_json(case/'geometry.json')
    lines = []
    for panel in record['profile_results']:
        extra = (f", screening OpenFOAM speed RMSE {panel['openfoam_rmse_m_s_normalized_chord']:.3f} m/s "
                 f"({panel['openfoam_comparable_points']} points on the normalized chord)"
                 if 'openfoam_rmse_m_s_normalized_chord' in panel else '')
        lines.append(f"- Panel {panel['panel']} uses {panel['digitized_points']} separated raster points. "
                     f"Published LES versus near-DNS mean-speed RMSE {panel['published_les_vs_reference_rmse_m_s']:.3f} m/s{extra}. "
                     f"The endpoint chord is {panel['caption_chord_mm']:.3f} mm and the plotted span "
                     f"is approximately {panel['figure_axis_span_mm']:.2f} mm.")
    if accepted:
        diagnosis = ('The OpenFOAM screen passed the mesh, solver and flux gates and produced '
                     'a steady mean-flow comparison on the Figure 3 chords.')
    elif matches:
        diagnosis = ('The OpenFOAM screen reached the profile and flux diagnostics. Its steady residual gate '
                     'did not pass. The plotted OpenFOAM speeds and errors are provisional.')
    else:
        diagnosis = ('The OpenFOAM screen did not produce a field eligible for profile diagnostics. '
                     'The comparison figures show the published near-DNS and LES curves and metrics.')
    if record['openfoam_flow'] and matches:
        native = record['openfoam_flow']
        details = (f"The screening case used {stat['mesh']['cells']:,} cells, {native['inlet_flow_l_min']:.5f} L/min "
                   f"and a terminal volumetric imbalance of {native['global_imbalance_pct']:.3g}%. "
                   f"The inlet to combined outlet cap total loss was {native['combined_total_pressure_loss_pa']:.4g} Pa. "
                   "This uses external caps, so it is a separate diagnostic from the published internal-station loss.")
    else:
        details = ('The native quality and solver logs identify the last completed gate. Compare the digitized '
                   f'published curves only. Final mesh acceptance was {final_quality.get("accepted", "unavailable")}.')
    if stat:
        residuals = stat['last_logged_residuals']
        details += (f" The field checkpoint was {record['openfoam_fields_iteration']}. "
                    f"The solver's last logged velocity and pressure initial residual record was {residuals}. "
                    f"The last turbulence initial residuals were {record['last_turbulence_initial_residuals']}. "
                    f"The solver exit status was {stat['failure'] or 'normal'}.")
    stop = case / 'operator-stop.json'
    if stop.is_file():
        details += ' ' + phase12.read_json(stop)['reason']
    flux_history = record['checkpoint_flux_audit']
    if flux_history:
        details += ' The checkpoint flux audit is retained in benchmark-comparison.json.'
    sections = [panel.get('openfoam_diagnostic_section', {}) for panel in record['profile_results']]
    section_text = ''
    if all('static_mean_pa' in section for section in sections):
        first, second = sections
        section_text = (f"Diagnostic sections through the Figure 3 chord midpoints, using a nearby centreline tangent, "
                        f"gave area-mean static pressures of {first['static_mean_pa']:.3f} and "
                        f"{second['static_mean_pa']:.3f} Pa and total pressures of {first['total_mean_pa']:.3f} and "
                        f"{second['total_mean_pa']:.3f} Pa. Their half-maximum utilized area fractions were "
                        f"{first['utilised_area_max_fraction']:.3f} and {second['utilised_area_max_fraction']:.3f}. "
                        "These are separate OpenFOAM diagnostics. The article's pressure stations and analytical "
                        "utilized-area entries do not correspond to these planes.")
    write(reports,'benchmark-reproduction.md',f"""
# Phase 16 · Bates Case B external numerical benchmark

**Scope.** {diagnosis}

## Source and availability

Bates et al. (2017) report Case B's near-DNS reference with 9.2 million cells at Δt = 0.01 ms and LES with 2.2 million cells at Δt = 0.1 ms. The condition is 30 L/min inhalation. The companion article describes Star-CCM+, polyhedral bulk cells, prism layers at walls, uniform inlet velocity, constant outlet pressure with freely developing velocity and rigid no-slip walls. The data article describes a 0.25 s run with 0.10 s startup excluded for its averaging example and a Vreman-type filter definition for the LES. Exact inlet turbulence, archived solver files and numerical fluid-property values were not found in these deposited materials. [Data article](https://doi.org/10.1016/j.dib.2016.11.091) · [Companion methods](https://doi.org/10.1016/j.resp.2016.09.002)

The evidence is the [Europe PMC deposit](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5144758/supplementaryFiles) and [article XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5144758/fullTextXML). The associated article declares [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source archive and STL hashes are recorded in each benchmark case. The deposit supplies the STL in mmc2.zip, a centreline table in mmc5.txt, the Fig. 3 profiles and Fig. 4 spectrum as rasters, and pressure/refinement statistics in the article. mmc1.pdf is a scanned author statement. The deposited mmc3.zip and mmc4.zip contain only .DS_Store entries. The reference volume mesh, instantaneous arrays, machine-readable profiles, and pressure-plane origins/normals are unavailable in this deposit. Original materials remain in local_data/bates2017 and the benchmark output.

## Separate OpenFOAM run and gates

The STL has three open rims and metre-scale coordinates confirmed against the centreline. The first run preserved the tessellation and failed mesh quality. Its archived final native failure messages were {raw['native_failure_lines']}. A 0.60 mm remesh trial exposed a cap-winding defect. The first 0.70 mm remesh trial passed closed-surface checks but failed inlet patch-normal alignment and native mesh quality. The planar-rim trial projects its rims onto fitted planes. It retained three determinant failures and 13 low-weight faces after subdivision. A finer-volume trial used the same planar surface and tighter size transition. Its documented rim projections are {geom['rim_projection_mm']} mm and wall departure is {geom['remesh_deviation_mm']['remeshed_to_published_projected']['max_mm']:.3f} mm at the largest sampled point. The driver uses lower-cost steady k-ω SST, bounded first-order upwind transport, ρ = 1.204 kg/m³, μ = 1.81×10⁻⁵ Pa·s, k = 0.005 m²/s² and ω = 50 s⁻¹ at inlet. The last four values are screening inputs. The steady tetrahedral screen cannot resolve DNS/LES fluctuations and differs in wall resolution, turbulence closure, grid, inlet turbulence and discretization.

{details}

## Reference comparison

{chr(10).join(lines)}

{section_text}

The raster calibration is 0.0310 m/s per vertical pixel. Manual selection includes only distinguishable lines, so these sparse RMSEs describe the selected samples. A physical-distance comparison needs the line registration and raw profile samples. A normalized-chord comparison uses the plot fraction as a screening convention. The two series can have different magnitude definitions. At the published pressure stations the near-DNS and LES mean total-pressure loss was **53.8 Pa** for both, with reported amplitudes of **6.2 and 6.3 Pa** and frequency **312 Hz** for both. The amplitude difference is 0.1 Pa (1.6%); the reported mean and frequency differences are zero at article precision. The article identifies the first-ring/glottal region and one diameter above the carina. Missing coordinate/normal pairs prevent a matched OpenFOAM loss error. No turbulence-statistics error is reported for the steady candidate.

## External physical validation reference

Mylavarapu et al. compared a stereolithographic MRI-derived upper-airway replica with FLUENT at a peak **expiratory** flow of 200 L/min. They measured inlet velocity and wall static pressures, and compared unsteady LES and steady RANS closures. Standard k-ω gave about 20% mean wall-pressure error over the ports. At one port the simulated time-mean pressure and the measured pressure had opposite signs. Their experiment provides evidence within that geometry, condition and measurement protocol. Numerical benchmarking against Bates and physical validation against a matched experiment are distinct forms of evidence. [Mylavarapu et al., 2009](https://doi.org/10.1016/j.jbiomech.2009.03.035)
""")
    return accepted


def documents(reports, baseline, flow, variants, benchmark, metrics):
    intro = f"""# RespiraFlow · What CFD adds to airway imaging

**Research question.** {QUESTION}

## Method

CT records the airway anatomy visible at acquisition. Segmentation reconstructs an estimated three-dimensional lumen from that image. We cropped the public AeroPath Case 03 lumen to a tracheal inlet and two main bronchi, capped the openings, and recorded their RAS planes. The geometry gives the model its shape and area. OpenFOAM solves the steady incompressible flow equations on that domain. Pressure, velocity and branch flow then follow from the model, prescribed inlet flow and prescribed outlet pressures. This is one anatomical case, so it cannot isolate causal effects of anatomical variation across subjects.

## What this model calculated

At the refined 6 L/min condition the right outlet carried **{baseline['right_pct']:.2f}%**, and the left carried **{100-baseline['right_pct']:.2f}%**. The inlet-to-combined-outlet static pressure drop was **{baseline['static_pa']:.5f} Pa**, and the total-pressure loss was **{baseline['total_pa']:.5f} Pa**. The latter includes the local velocity contribution. The 3, 6 and 9 L/min runs showed increasing pressure differences on the same geometry and boundary settings. An inlet profile perturbation and a small imposed right-outlet pressure both changed branch balance. These are quantities an anatomical image alone does not provide.

## Strength and scope of evidence

**Numerical verification.** The straight-pipe result was checked against Hagen–Poiseuille. The three Case 03 meshes each pass native quality checks after documented conditioning. The steady runs passed residual and volume-flux checks. Refinement changed static drop by +7.80% and +1.75%. Total loss changed direction. A single fine-grid estimate should retain this uncertainty.

**External numerical benchmarking.** {'The separate OpenFOAM Case B screen gave digitized, normalized-position velocity differences against the Bates study.' if benchmark else 'The project recovered and audited the independent Bates Case B reference and LES curves. OpenFOAM screening evidence remains provisional.'} Exact matched pressure-plane coordinates remained unavailable. This step concerns computational agreement across solvers and model choices.

**Physical validation.** Mylavarapu et al. tested a separate MRI-derived replica with matched physical and simulated expiration. Case 03 has no matched experimental flow or pressure data. It does not support a diagnosis or an individual outcome prediction. Rigid walls, segmentation, near-wall resolution and unmeasured boundary conditions are important limitations.

## Reproduce and inspect

Read the [technical appendix](technical-appendix.md), [uncertainty analysis](case03-uncertainty.md), [benchmark audit](benchmark-reproduction.md), [literature review](literature-review.md) and [reproducibility guide](reproducibility.md). The existing web exhibit shows sampled computed fields and inlet-seeded advection under a steady solution.
"""
    write(reports,'research-report.md',intro)
    write(reports,'literature-review.md',"""
# Source-linked literature review

| Source | What it establishes | Relevance to RespiraFlow |
| --- | --- | --- |
| [AeroPath dataset v1](https://doi.org/10.5281/zenodo.10069289) | Public airway imaging and segmentation, released under CC BY 4.0. | Geometry provenance. The segmentation is a reconstruction and supplies no patient flow or pressure reference for Case 03. |
| [Bates et al., Data in Brief 2017](https://doi.org/10.1016/j.dib.2016.11.091) | A 30 L/min Case B numerical benchmark with near-DNS and LES, anatomical geometry, selected profiles and pressure/turbulence summaries. | Tests external computational agreement. Figure-based digitization and unavailable solver arrays limit the reproducible comparison. |
| [Bates et al., Respiratory Physiology & Neurobiology 2016](https://doi.org/10.1016/j.resp.2016.09.002) | Investigates how curvature, constriction and glottal-jet behavior can affect computed losses. Gives companion boundary conditions and the spatial definition of pressure loss. | Motivates looking beyond a lumen diameter. The independent study's geometries and rates are distinct from Case 03. |
| [Mylavarapu et al., Journal of Biomechanics 2009](https://doi.org/10.1016/j.jbiomech.2009.03.035) | Compares CFD to measurements in a physical replica at 200 L/min peak expiration. | Illustrates matched physical validation. The experiment provides no direct comparison with the 3–9 L/min Case 03 engineering runs. |

Anatomical suitability, numerical accuracy and correspondence with measured physiology require different evidence. Pressure comparisons also require a shared definition of static versus total pressure, matched sampling planes, and a consistent flow direction and rate.
""")
    status = phase12.read_json(phase12.SOURCE/'results/pipeline-status.json')
    mesh_info = {**status['meshes'], 'refined': phase12.read_json(phase12.DEFAULT/'refined/mesh-quality.json')}
    table = "\n".join(
        f"| {n} | {m['cells']:,} | {m['faces']:,} | {m['minimum_cell_volume_m3']:.3e} | "
        f"{m['maximum_aspect_ratio']:.2f} | {m['maximum_nonorthogonality_degrees']:.2f} | {m['maximum_skewness']:.2f} | "
        f"{'/'.join(str(m['patches'][name]['faces']) for name in ('inlet','outlet_right','outlet_left','wall'))} |"
        for n,m in mesh_info.items())
    flow_table = "\n".join(f"| {rate} | {x['iterations']} | {x['static_pa']:.6f} | {x['total_pa']:.6f} | "
                           f"{x['peak_m_s']:.5f} | {x['right_pct']:.3f} | {x['imbalance']:.3e} |" for rate,x in flow)
    write(reports,'technical-appendix.md',f"""
# Technical appendix · Case 03

OpenFOAM Foundation 14 uses incompressible steady laminar flow with no-slip rigid walls. ρ = 1.204 kg/m³, μ = 1.81×10⁻⁵ Pa·s and ν = {phase6.CONFIG.dynamic_viscosity_pa_s/phase6.CONFIG.density_kg_m3:.6g} m²/s. The volumetric inlet boundary normalizes the patch flow. Both outlet static gauge pressures are zero in the baseline. Native kinematic gauge pressure is converted to Pa with density. Native signed face flux gives terminal flow, including any backflow. The terminal convergence and conservation criteria are in the accepted Phase 8–11 evidence.

| Mesh | Cells | Faces | Min. volume (m³) | Max. aspect | Max. non-orth. (°) | Max. skew | Patch faces (in / right / left / wall) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
{table}

| Inlet (L/min) | Iterations | Static drop (Pa) | Total loss (Pa) | Peak speed (m/s) | Right (%) | Mass imbalance (%) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{flow_table}

The first-cell wall-gradient proxy uses tangential owner-cell velocity divided by wall-normal face-to-centre distance, multiplied by μ. It is a diagnostic on an unlayered tetrahedral mesh. The axial reversal diagnostic projects velocity onto approximate branch axes and groups connected flagged cells. Neither measurement establishes an experimental wall shear or recirculation map.

The original input, patch geometry, volume cells, raw field files and native logs are in the Phase 8–15 artifact manifests. The Phase 16–18 manifest adds the two perturbation cases, external benchmark trials and exhibit derivatives.
""")
    write(reports,'judge-questions.md',f"""
# Judge questions and answers

**What problem did you investigate?**  
{QUESTION}

**What can you see in CT, and what needs a simulation?**  
CT records anatomy. A segmentation turns air voxels into an estimated lumen. Pressure, flow split and velocity require equations and boundary conditions. The simulation adds those conditional quantities.

**Why is the flow split close to 50:50?**  
For Case 03 at 6 L/min with both outlets fixed at the same static pressure, the right share was {baseline['right_pct']:.2f}%. It follows from the two branches and their imposed pressure conditions. Raising right-outlet pressure by 0.050 Pa decreased the right share to {variants['Right outlet +0.050 Pa']['right_pct']:.2f}%.

**Why is total pressure different from static pressure?**  
Total pressure includes the local kinetic contribution. The static drop and total loss use explicitly stated averaging conventions. At the same flow, the center-weighted inlet decreased the static drop and increased total loss by changing the entering velocity distribution.

**How did you check the calculations?**  
The pipe benchmark tested an analytical limit. The airway cases passed mesh, residual and mass-balance checks. The three tested grids disagree in pressure by a measurable amount. The fine-to-refined change was 1.75% for static loss and total loss was non-monotonic.

**What was externally compared?**  
The Bates near-DNS and LES represent published numerical evidence at 30 L/min in a separate geometry. Our screen and figure comparisons are documented separately, including the unresolved pressure registration. Mylavarapu's physical replica experiment demonstrates how to validate with matched measurements under its own conditions.

**Is this patient diagnosis or a breathing animation?**  
It is a computational research study of a public anatomical case. The colours and paths derive from a steady velocity field. Clinical diagnosis, time-varying physiology and outcome prediction require different evidence.

**What would strengthen your answer?**  
A same-geometry physical mock-up with flow meters and calibrated pressure taps, alternative segmentations, a systematically refined family and measured distal boundary conditions would each test a specific unresolved assumption.
""")
    write(reports,'reproducibility.md',r"""
# Reproducibility · Phases 16–18

Work from the repository root in PowerShell. Use the existing local Python environment, Gmsh 4.15.2 and OpenFOAM Foundation 14. The native Windows defaults reuse FoamWin already installed for Phase 6. Use the Phase 8–15 README instructions if the earlier accepted cases are absent. Keep the raw Slicer input and accepted Phase 8–15 cases intact.

1. Save the [Europe PMC supplement](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5144758/supplementaryFiles) as local_data/bates2017/europepmc.zip. The default run hashes the archive and the STL, and records the nested ZIP contents.
2. Run the separate benchmark attempts and the 6 L/min perturbations into fresh paths. The direct-source mesh run is expected to return nonzero and retains its gate evidence.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase16 --output results/case03-new/bates-case-b
.\.venv\Scripts\python.exe -m respiraflow.phase16 --remesh-mm .70 --output results/case03-new/bates-case-b-planar
.\.venv\Scripts\python.exe -m respiraflow.phase16 --surface-case results/case03-new/bates-case-b-planar --output results/case03-new/bates-case-b-finer
.\.venv\Scripts\python.exe -m respiraflow.phase17 inlet-profile --output results/case03-new
.\.venv\Scripts\python.exe -m respiraflow.phase17 outlet-pressure --output results/case03-new
.\.venv\Scripts\python.exe -m respiraflow.phase18 --output results/case03-new
npm.cmd --prefix web test
npm.cmd --prefix web run build
npm.cmd --prefix web run preview -- --host 127.0.0.1 --port 4177
```

The direct-source and first planar-rim cases retain their quality failures. The finer run uses a 200-iteration cap and writes every 50 iterations. A normal process exit at the cap does not establish residual convergence. The Phase 18 command can regenerate the package using the existing results/case03-phase16-18 directory. Add --publish-assets to refresh the existing web exhibit's local PDFs and figures. Web preview runs offline. Exact scientific file names and hashes are in the manifest. Source archives and native meshes remain local.
""")
    write(reports,'presentation-notes.md',f"""
# Five-minute science-fair talk

Use the exhibition presentation PDF. The times total 5:00.

## 0:00–0:35 · The question

Look at this airway and imagine a fixed volume of air entering from the top. How much goes to each lung branch, and how much pressure is needed to drive it? Our research question is: {QUESTION} A CT image shows the passage. It does not supply those flow measurements. Our aim was to calculate them for a clearly documented engineering condition.

## 0:35–1:15 · From scan to model

We used a public AeroPath airway. The CT provides anatomical detail, and the segmentation lets us reconstruct an estimate of the air-filled lumen. This is the tracheal inlet, this ridge is the carina, and these are the two main bronchi. We cropped the lumen and capped each of those openings. The mesh divides the fluid into cells, where the solver balances volume flux and momentum. For this comparison the wall is rigid, the inlet flow is prescribed, and the baseline outlet gauge pressures are equal.

## 1:15–2:00 · Inspect what CFD calculated

At six litres per minute, this is the computed velocity field. The coloured paths start at the real inlet of the reconstructed domain and reach both bronchi. Colour gives speed. The moving particles advance through one steady solution, so playback does not represent a breathing cycle. Under the equal-pressure setup, {baseline['right_pct']:.2f} percent of the flow went to the right branch. The static drop was {baseline['static_pa']:.5f} pascals. The total-pressure loss was {baseline['total_pa']:.5f} pascals. Total pressure includes the contribution of local speed, which matters because the two outlets have different velocity distributions.

## 2:00–2:55 · Compare flow and resolution

The left plot compares three, six and nine litres per minute. Both pressure measures rise, even though the geometry and mesh stay fixed. The right plot asks a different question. It keeps the flow at six litres per minute and changes the grid. The static drop rose by 7.80 percent between coarse and fine and by 1.75 percent between fine and refined. Total loss increased and then decreased. The cases conserved volume flow, and their residual checks passed. Neither check by itself shows that a predicted pressure has stopped changing as the cells get smaller. That is why we keep both comparisons visible.

## 2:55–3:35 · Change one assumption

We also changed one boundary assumption at a time on the same refined mesh. First, we put more of the inlet flow near the center and less near the wall, while holding total flow constant. The static drop fell and the total loss rose. Then we raised only the right outlet pressure by 0.050 pascals, which reduced its share of flow. These examples show how the same anatomy can give a different computed answer when the model inputs change.

## 3:35–4:20 · Three levels of evidence

We separate three types of evidence. First, our pipe benchmark, solver histories and flux balance test how the numerics behave. Second, Bates and colleagues provide a different trachea with a published computational reference. Its archived geometry and plots let us investigate numerical differences. Missing exact pressure stations and machine-readable fields limit direct comparison. Third, Mylavarapu and colleagues actually put instruments in a physical replica and compared measurements with simulation at the same conditions. That experiment demonstrates what a validation study looks like. Case 03 has no corresponding experiment.

## 4:20–5:00 · What we learned

So what does CFD add to imaging? The image supplies shape. The simulation supplies estimates of velocity, branch split and pressure, as long as we state the geometry, model and conditions used. The mesh and boundary studies tell us which parts of the answer changed when we changed the calculation. If you choose a different recorded flow rate in the exhibit, you can follow those changes yourself. The data, solver checks and limitations are linked below the viewer.
""")


def visual_package(out, figures, baseline, variants, benchmark):
    plt.rcParams.update({'font.family':'DejaVu Sans', 'pdf.fonttype':42})
    bg, ink, muted, accent = (PALETTE[key] for key in ('paper','ink','muted','blue'))

    def add_image(fig, path, extent):
        ax = fig.add_axes(extent)
        ax.imshow(plt.imread(path))
        ax.axis('off')

    def label(fig,x,y,message,size=23,color=ink,weight='normal'):
        fig.text(x, y, message, fontsize=size, color=color, weight=weight, va='top', linespacing=1.35)

    poster = plt.figure(figsize=(33.1,23.4), facecolor=bg)
    band = FancyBboxPatch((.027,.822),.946,.145,boxstyle='round,pad=0.008,rounding_size=0.012',
                          transform=poster.transFigure,color=ink)
    poster.add_artist(band)
    label(poster,.05,.944,'RESPIRAFLOW  /  AEROPATH CASE 03',26,'#88d2c5', 'bold')
    label(poster,.05,.912,'What CFD adds to airway imaging',63,'white','bold')
    label(poster,.05,.870,'How does patient-derived geometry influence airflow distribution and pressure losses,\nand what can CFD tell us beyond anatomical imaging?',26,'#e7f3f3')
    for x,title,body in (
        (.045,'From CT to a flow model','CT records anatomy. Segmentation reconstructs\nthe lumen. A three-port mesh defines where\nOpenFOAM solves the engineering flow.'),
        (.355,'What the model calculates','The prescribed 6 L/min split was\n'+f"{baseline['right_pct']:.2f}% right and {100-baseline['right_pct']:.2f}% left.\nStatic drop {baseline['static_pa']:.5f} Pa. Total loss {baseline['total_pa']:.5f} Pa."),
        (.66,'What changes the result','The inlet profile and outlet pressures influence\nthe prediction. Both are imposed assumptions.\nThe two sensitivity runs hold total flow fixed.')):
        label(poster,x,.782,title,34,accent,'bold')
        label(poster,x,.749,body,24)
    add_image(poster,figures/'geometry.png',[.044,.397,.278,.274])
    add_image(poster,figures/'streamlines.png',[.350,.397,.278,.274])
    add_image(poster,out/'case03-boundary-sensitivity.png',[.657,.414,.29,.23])
    add_image(poster,out/'case03-pressure-interpretation.png',[.045,.102,.55,.26])
    label(poster,.66,.350,'Evidence and limits',34,accent,'bold')
    label(poster,.66,.312,'Mesh sensitivity at 6 L/min\nStatic drop changed +7.80% then +1.75%.\nTotal loss was non-monotonic.\n\nExternal comparison\nBates Case B is a separate numerical benchmark.\nMylavarapu tested a different physical replica.\n\nCase 03 has no matched physiological measurements.',23,ink)
    label(poster,.045,.060,'Sources  •  AeroPath 10.5281/zenodo.10069289  •  Bates 10.1016/j.dib.2016.11.091  •  Mylavarapu 10.1016/j.jbiomech.2009.03.035',18,muted)
    poster.savefig(out/'science-fair-poster.pdf', facecolor=bg)
    poster.savefig(out/'science-fair-poster-preview.png', dpi=65, facecolor=bg)
    plt.close(poster)

    deck = [
        ('What CFD adds to airway imaging','0:00–0:35',figures/'geometry.png',
         ['How does patient-derived geometry shape flow?', 'AeroPath Case 03 has one inlet and two main bronchi.',
          'Pressure loss and branch flow come from the model.']),
        ('From scan to solver','0:35–1:15',figures/'speed-sections.png',
         ['CT records anatomy. Segmentation reconstructs the lumen.', 'The capped surface defines the flow mesh.',
          'Rigid walls, prescribed inlet flow and outlet pressure.']),
        ('Follow the computed airflow','1:15–2:00',figures/'streamlines.png',
         [f"At 6 L/min, {baseline['right_pct']:.2f}% flows to the right branch.",
          f"Static drop {baseline['static_pa']:.5f} Pa. Total loss {baseline['total_pa']:.5f} Pa.",
          'Particles follow an archived steady velocity field.']),
        ('Change the rate, then the grid','2:00–2:55',out/'case03-pressure-interpretation.png',
         ['The three flow rates share one refined mesh.', 'At fixed flow, static drop changes +7.80%, then +1.75%.',
          'Total loss changes direction over the grid sequence.']),
        ('Change one boundary assumption','2:55–3:35',out/'case03-boundary-sensitivity.png',
         ['Both perturbations keep total inlet flow at 6 L/min.',
          'The center-weighted inlet changes static and total pressure differently.',
          'Right-outlet pressure changes branch balance.']),
        ('What did we check?','3:35–4:20',out/'benchmark-velocity-profiles.png',
         ['Case 03 mesh, solver and conservation checks passed.',
          'Bates Case B supplies external numerical reference profiles.',
          'Mylavarapu measured pressure and velocity in a separate replica.']),
        ('From anatomy to conditional predictions','4:20–5:00',figures/'outlet-split.png',
         ['The model estimates pressure and flow distribution.',
          'Geometry, grid and boundary assumptions shape the results.',
          'Case 03 has no matched physiological measurements.']),
    ]
    import textwrap
    with PdfPages(out/'exhibition-presentation.pdf') as pdf:
        for i,(title,timing,figure,bullets) in enumerate(deck,1):
            slide=plt.figure(figsize=(16,9),facecolor=bg)
            label(slide,.055,.93,title,34,ink,'bold')
            label(slide,.055,.82,timing,19,accent,'bold')
            for j,bullet in enumerate(bullets):
                label(slide,.055,.69-j*.17,'•  '+textwrap.fill(bullet,34,subsequent_indent='   '),20)
            add_image(slide,figure,[.47,.18,.49,.60])
            label(slide,.055,.062,'RespiraFlow  /  AeroPath Case 03 research exhibit',12,muted)
            label(slide,.91,.062,f'{i} / 7',12,muted)
            pdf.savefig(slide,facecolor=bg)
            plt.close(slide)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=phase17.ROOT)
    parser.add_argument('--reports',type=Path,default=REPORTS)
    parser.add_argument('--publish-assets',action='store_true')
    args=parser.parse_args()
    out=args.output.resolve()
    reports=args.reports.resolve()
    reports.mkdir(parents=True,exist_ok=True)
    case=out/'bates-case-b-finer'
    if not case.is_dir():
        case=out/'bates-case-b-planar'
    record=phase16_analysis.comparison(case,out)
    benchmark=benchmark_report(reports,record,out)
    earlier=phase12.DEFAULT
    metrics=phase12.read_json(earlier/'advanced-analysis.json')
    geometry=phase12.read_json(phase12.SOURCE/'prepared/fine/surface-audit.json')
    planes="\n".join(f"| {name} | "+', '.join(f'{v:.6f}' for v in patch['point_ras_mm'])+" | "+
                     ', '.join(f'{v:.8f}' for v in patch['outward_normal'])+" |"
                     for name,patch in geometry['boundaries'].items())
    variants={label: points(phase12.read_json(out/key/'metrics.json')) for label,key in
              (('Center-weighted inlet','inlet-profile'),('Right outlet +0.050 Pa','outlet-pressure'))}
    baseline,flow=uncertainty(out,reports,metrics,variants,planes)
    documents(reports,baseline,flow,variants,benchmark,metrics)
    visual_package(out,earlier/'figures',baseline,variants,benchmark)
    if args.publish_assets:
        ASSETS.mkdir(parents=True,exist_ok=True)
        files=('science-fair-poster.pdf','exhibition-presentation.pdf','case03-pressure-interpretation.png',
               'case03-boundary-sensitivity.png','benchmark-velocity-profiles.png')
        for name in files:
            shutil.copyfile(out/name, ASSETS/name)
        for name in ('research-report.md','technical-appendix.md','case03-uncertainty.md',
                     'benchmark-reproduction.md','literature-review.md','reproducibility.md'):
            shutil.copyfile(reports/name, ASSETS/name)
        phase6.save_json(ASSETS/'evidence.json',{'benchmark_openfoam_screen':benchmark,
                         'phase_17_cases':variants, 'baseline_6_l_min': baseline})
    files={}
    for dir in (out,reports,*((ASSETS,) if args.publish_assets else ())):
        for path in sorted(dir.rglob('*')):
            if path.is_file() and path.name != 'artifact-manifest.json':
                key=path.relative_to(phase6.ROOT).as_posix() if path.is_relative_to(phase6.ROOT) else str(path)
                files[key]={'bytes':path.stat().st_size,'sha256':phase12.digest(path)}
    for name in ('europepmc.zip', 'article.xml', 'companion.pdf'):
        source = phase16.DATA / name
        if source.is_file():
            files[source.relative_to(phase6.ROOT).as_posix()] = {
                'bytes':source.stat().st_size, 'sha256':phase12.digest(source)}
    phase6.save_json(out/'artifact-manifest.json',files)


if __name__=='__main__':
    main()
