# Phase 4 · Numerical reliability and sensitivity

Phase 4 measures how much the Phase 2 airflow predictions change with mesh refinement, inlet profile, and a 1% change in minimum stenosis radius. It also investigates the Phase 3 eccentric solver failure. The [experimental protocol](../../docs/phase4_protocol.md) specifies the comparisons and acceptance criteria.

## Physical model and measurements

The normal and stenotic domains are 200 mm long with a 20 mm reference diameter. The symmetric stenosis spans z = 90 to 110 mm. Its radius is \(R-(R-r_{\min})\sin^2(\pi s)\), where \(s\) is the fractional distance through the constriction and \(r_{\min}=R\sqrt{0.5}\). Both use steady incompressible Newtonian airflow with constant density 1.204 kg/m³ and dynamic viscosity 1.81 × 10⁻⁵ Pa·s at 20 °C, prescribed inlet flow of 1.57079633 × 10⁻⁴ m³/s (9.425 L/min), stationary rigid no-slip walls, and an outlet with zero static gauge pressure and zero normal velocity gradient. Nominal upstream and throat Reynolds numbers are 665 and 941 for the reference stenosis. Retaining the steady laminar model isolates the numerical and input effects. Downstream flow stability remains a separate physical question. [Phase 2 model and inputs](../phase2/report.md)

Static pressure drop Δp is the area-weighted gauge pressure at z = 70 mm minus that at z = 140 mm, including downstream recovery. Native kinematic pressure is multiplied by density. Resistance is Δp divided by inlet Q for the stated operating point. Peak speed is the maximum internal cell-centre speed magnitude. Plane means use native axial face flux divided by mesh area. The profile CSVs retain individual interpolated axial-velocity samples at z = 70, 100 and 140 mm. The pressure and velocity interpolation uses the adjoining cell positions and accounts for variable layer widths. Changes are signed variant minus reference. Percent changes divide that difference by the reference magnitude.

All nine primary cases use FoamWin OpenFOAM Foundation `14-cf21a6baebd5`, the steady laminar `incompressibleFluid` solver, SIMPLEC, the momentum predictor, one non-orthogonal pressure correction, and pressure and momentum relaxation of 0.9 and 0.8. The discretisation uses bounded linear-upwind convection, Gauss linear gradients and corrected diffusion. The linear solvers are DIC-PCG for pressure and symmetric Gauss–Seidel for velocity, with absolute tolerance 10⁻¹¹, relative tolerance 0.01 and final relative tolerance 0. The steady iteration cap is 2,000.

## A · Mesh sensitivity

The baseline target radius function, length, throat and pressure planes are identical at every level. Both geometries use the same five-block O-grid strategy. Axial multi-grading preserves the plane locations and fits more cells through the 20 mm constriction. Points on the wall follow the target circular sections and their cosine mapping. Between stations the mesh uses straight edges, so the faceted representation changes as the grid is refined. [OpenFOAM v14 blockMesh multi-grading](https://doc.cfd.direct/openfoam/user-guide-v14/blockmesh)

| Level | Core-side / outer-radial cells | Axial counts for 0–70 / 70–90 / 90–110 / 110–140 / 140–200 mm | Throat-region Δz (mm) | Cells per geometry |
|---|---:|---:|---:|---:|
| Coarse | 7 / 4 | 32 / 8 / 32 / 16 / 32 | 0.6250 | 19,320 |
| Medium | 11 / 6 | 48 / 12 / 48 / 24 / 48 | 0.4167 | 69,300 |
| Fine | 17 / 9 | 72 / 18 / 72 / 36 / 72 | 0.2778 | 243,270 |

The fully developed Hagen–Poiseuille reference in the normal circular airway gives Δp = 8 μ Q Δz/(π R⁴) = 0.0506800 Pa over 70 mm. The simulated errors declined from +2.165% to +0.903% to +0.434%. Relative to that known value, the effective refinement ratios of 1.531 and 1.520 give empirical error orders of 2.05 and 1.75. That trend supports numerical convergence toward the analytical pressure drop, with a contribution from shrinking wall-faceting error. The two observed orders and direction-dependent refinement leave limited evidence for a single asymptotic order. [NASA NPARC guidance on spatial grid convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html)

| Geometry | Grid | Mesh throat area (mm²) | Δp (Pa) | Δp/Q (Pa·s/m³) | Mean upstream speed (m/s) | Mean throat speed (m/s) | Peak speed (m/s) |
|---|---|---:|---:|---:|---:|---:|---:|
| Normal | Coarse | 311.5293 | 0.0517773 | 329.625 | 0.504221 | 0.504221 | 0.999996 |
| Normal | Medium | 313.0926 | 0.0511377 | 325.553 | 0.501703 | 0.501703 | 0.999782 |
| Normal | Fine | 313.7124 | 0.0508998 | 324.038 | 0.500712 | 0.500712 | 0.999826 |
| Stenotic | Coarse | 155.7647 | 0.3294705 | 2097.475 | 0.504221 | 1.008442 | 1.284975 |
| Stenotic | Medium | 156.5463 | 0.3594844 | 2288.549 | 0.501703 | 1.003407 | 1.309244 |
| Stenotic | Fine | 156.8562 | 0.3641529 | 2318.269 | 0.500712 | 1.001424 | 1.316621 |

| Grid change | Δp change (Pa) | Δp/Q change (Pa·s/m³) | Mean throat speed change (m/s) | Peak speed change (m/s) |
|---|---:|---:|---:|---:|
| Normal coarse → medium | −0.000640 (−1.235%) | −4.072 (−1.235%) | −0.002518 (−0.499%) | −0.000214 (−0.021%) |
| Normal medium → fine | −0.000238 (−0.465%) | −1.515 (−0.465%) | −0.000991 (−0.198%) | +0.000044 (+0.004%) |
| Stenotic coarse → medium | +0.030014 (+9.110%) | +191.074 (+9.110%) | −0.005035 (−0.499%) | +0.024269 (+1.889%) |
| Stenotic medium → fine | +0.004668 (+1.299%) | +29.720 (+1.299%) | −0.001982 (−0.198%) | +0.007377 (+0.563%) |

The 2% screen sets a practical tolerance for comparing outputs at successive levels. Both velocity metrics passed at both steps for both geometries. Normal Δp passed at both steps. Stenotic Δp exceeded the screen at the first step and passed between medium and fine. As mesh area approaches the nominal value, the mean speed decreases at fixed Q. Stenotic pressure responds to the resolved velocity distribution and pressure recovery as well as wall faceting.

The stenotic pressure increments differ by a factor of 6.43 despite similar effective refinement ratios. Fitting a single apparent order from that triplet would suggest about 4.4, high for the nominal spatial schemes. The normal peak also changes direction across the two refinements. These observations and the unequal directional refinement leave the asymptotic regime unestablished. The study reports successive differences and the analytical normal error trend. Formal GCI and mesh-independence claims require stronger evidence. [NASA NPARC guidance on spatial grid convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html)

![Pressure and velocity values across the six refinement cases](mesh-sensitivity.png)

## B · Inlet-profile sensitivity

The Phase 2 parabola has shape \(1 - (r/R)^2\). The flatter alternative is \(u_z = C[1 - (r/R)^4]\), where \(r\) is radial distance and \(R\) = 10 mm. On a circular disk the quartic coefficient is \(C = 3Q/(2\pi R^2)\), or 0.75 m/s at the study flow. On the mesh, exact quartic integration on face triangles and subsequent flow normalisation set \(C\) so the discrete face sum is Q. Both profiles smoothly approach zero at the circular rim and are compatible with no slip there. Boundary faces store averages over their finite areas. The quartic represents a controlled change in the imposed radial distribution. The medium symmetric cases share byte-identical mesh files and all case inputs outside the inlet velocity numbers.

| Inlet profile | Δp (Pa) | Δp/Q (Pa·s/m³) | Mean throat speed (m/s) | Peak speed (m/s) |
|---|---:|---:|---:|---:|
| Parabolic | 0.3594844 | 2288.549 | 1.003407 | 1.309244 |
| Quartic | 0.3900069 | 2482.861 | 1.003407 | 1.220502 |
| Change | +0.030523 (+8.491%) | +194.312 (+8.491%) | −1.75 × 10⁻¹² (< 2 × 10⁻¹⁰% in magnitude) | −0.088742 (−6.778%) |

At the same Q, the pressure rise relative to the reference was concentrated at the upstream measurement plane (+0.028029 Pa), with a smaller drop at the downstream plane (−0.002493 Pa). The plane-mean speed was insensitive because Q and area were matched. Area-weighted RMS differences in the sampled axial profiles were 0.05588, 0.03753 and 0.02140 m/s at 70, 100 and 140 mm. The profile effect persisted through the throat despite the smaller difference downstream.

## C · Minimum-radius perturbations

The reference radius is \(R\sqrt{0.5}\) = 7.07107 mm. The two perturbed radii are 7.00036 and 7.14178 mm. Because \(A = \pi r^2\), the exact area factors for −1% and +1% radius are \(0.99^2 = 0.9801\) and \(1.01^2 = 1.0201\), or −1.99% and +2.01%. All three runs use the same medium topology, with only the within-constriction radial mapping changed. Centre, length, domain size and inlet conditions match. The analysis independently checks the mesh throat integral against the regular polygon area for 44 circumferential faces and confirms the throat is the minimum sampled area. These are deterministic synthetic changes with no CT error distribution attached.

| Throat radius | Nominal min. area (mm²) | Mesh min. area (mm²) | Δp (Pa) | Δp/Q (Pa·s/m³) | Mean throat speed (m/s) | Peak speed (m/s) |
|---|---:|---:|---:|---:|---:|---:|
| Reference | 157.0796 | 156.5463 | 0.3594844 | 2288.549 | 1.003407 | 1.309244 |
| Radius −1% | 153.9537 | 153.4311 | 0.3874294 | 2466.452 | 1.023780 | 1.327145 |
| Radius +1% | 160.2369 | 159.6929 | 0.3334675 | 2122.920 | 0.983636 | 1.292080 |

| Change from reference | Mesh min. area (mm²) | Δp (Pa) | Δp/Q (Pa·s/m³) | Mean throat speed (m/s) | Peak speed (m/s) |
|---|---:|---:|---:|---:|---:|
| Radius −1% | −3.1153 (−1.990%) | +0.027945 (+7.774%) | +177.904 (+7.774%) | +0.020373 (+2.030%) | +0.017901 (+1.367%) |
| Radius +1% | +3.1466 (+2.010%) | −0.026017 (−7.237%) | −165.629 (−7.237%) | −0.019771 (−1.970%) | −0.017164 (−1.311%) |

The mean throat speed followed the inverse of area as expected from continuity at fixed flow. Pressure changed more than peak speed in these two cases. The pressure response includes contraction, viscous effects and downstream recovery over the defined interval, so the tested radius changes give local sensitivities at the reference flow and geometry.

![Radial axial-velocity samples at 70, 100 and 140 mm for the inlet comparison above and the radius comparison below](velocity-profiles.png)

## D · Eccentric solver investigation

The four archived cases share byte-identical mesh geometry, connectivity, physical dictionaries, spatial schemes and run controls. Attempt 4 changed the initial fields to the accepted symmetric solution. The mesh has 77,000 hex cells, a 156.5463 mm² polygonal throat area and a 2.9289 mm throat-centre offset. It passed all topology and geometry checks. Its reported worst aspect ratio was 3.243, maximum face skewness 0.897 and minimum volume 2.31 × 10⁻¹⁰ m³. Its 44.09° maximum non-orthogonality exceeds the Phase 2 symmetric mesh's 31.74°. An independent face-angle calculation placed that maximum at z = 105.5 mm on the expansion side, with a maximum of 28.59° outside the constriction. The concentrated angle increase and persistent pressure residual provide a testable numerical hypothesis. Each original run's within-iteration pressure solve reduced its own residual, yet the next outer iteration recovered a large pressure residual. The logs provide no accepted eccentric flow field from which to identify separation or infer physical unsteadiness.

| Attempt | Coupling | Pressure / momentum relaxation | Starting field | Last logged iteration with all four residuals | Last pressure residual | Last maximum velocity residual |
|---|---|---:|---|---:|---:|---:|
| Phase 3 attempt 1 | SIMPLEC | 0.90 / 0.80 | Uniform | 562 | 0.02829 | 0.06132 |
| Phase 3 attempt 2 | SIMPLEC | 0.55 / 0.40 | Uniform | 449 | 0.09265 | 0.04634 |
| Phase 3 attempt 3 | SIMPLE | 0.30 / 0.55 | Uniform | 355 | 0.21793 | 0.06277 |
| Phase 3 attempt 4 | SIMPLEC | 0.65 / 0.50 | Symmetric solution | 766 | 0.09584 | 0.05285 |
| Phase 4 extra pressure correction | SIMPLEC | 0.90 / 0.80 | Uniform | 2000 | 0.02924 | 0.06158 |

The Phase 4 diagnostic copied attempt 1 and changed only `nNonOrthogonalCorrectors` from 1 to 2. It held the geometry, controls, spatial schemes, fluid model, relaxation and starting fields fixed. This repeats the pressure solve to update its explicit non-orthogonal term. Across the common completed iterations 462–561, the median logged local continuity indicator fell from 7.63 × 10⁻⁴ to 1.12 × 10⁻⁴. Median pressure residuals were 0.03047 and 0.03368, and median maximum velocity residuals were 0.06177 and 0.06428. The additional pressure correction improved local continuity without reducing those outer-iteration residuals over the matched interval. [OpenFOAM v14 pressure-correction controls](https://doc.cfd.direct/openfoam/user-guide-v14/fvsolution)

The diagnostic passed full `checkMesh`, then reached the 2,000-iteration cap with a maximum residual of 0.06158 against the 10⁻⁷ target. Its last 100 pressure and maximum velocity residual medians were 0.02898 and 0.06017. The iteration-2,000 fields gave an inlet–outlet imbalance of 2.43 × 10⁻⁵%, a worst plane-flow deviation of 9.21 × 10⁻⁵%, and zero absolute wall flux. Conservation passed, while convergence failed. The four original attempts stopped before writing final fields. Their mass balance and aerodynamic outputs remain unavailable. The Phase 4 case supplies conservation evidence and leaves the eccentric pressure drop, resistance and velocity comparison unresolved.

The extra correction was insufficient to resolve the outer iteration. The evidence leaves local mesh effects, pressure–velocity coupling and genuine flow unsteadiness unresolved as causes. A time-accurate laminar test on the same geometry, with time-step and mesh checks and pressure and velocity histories in physical time, would help distinguish persistent flow unsteadiness from the behavior of the steady iteration.

![Pressure and velocity residual histories for the four archived attempts and the Phase 4 diagnostic](eccentric-residuals.png)

## Numerical checks, interpretation and limits

All nine cases in A–C passed full `checkMesh`, convergence, mass balance, wall flux and throat area checks. The largest inlet–outlet imbalance was 1.21 × 10⁻⁹% and the largest axial-plane flow deviation was 1.19 × 10⁻⁹%. The independent re-integration of pressure and area from the plane samples reproduced the recorded pressure drops and resistance values.

| Case | Max aspect ratio | Max non-orthogonality (°) | Max skewness | Min volume (m³) | Final iteration | Largest final initial residual | Mass imbalance (%) | Max plane flux error (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Normal coarse | 4.017 | 21.79 | 0.921 | 7.50 × 10⁻¹⁰ | 168 | 8.28 × 10⁻⁸ | 1.21 × 10⁻⁹ | 1.19 × 10⁻⁹ |
| Normal medium | 4.547 | 28.60 | 0.897 | 1.90 × 10⁻¹⁰ | 181 | 9.48 × 10⁻⁸ | 4.45 × 10⁻¹⁰ | 5.88 × 10⁻¹⁰ |
| Normal fine | 4.980 | 33.66 | 0.887 | 5.05 × 10⁻¹¹ | 221 | 9.77 × 10⁻⁸ | 3.49 × 10⁻¹¹ | 4.33 × 10⁻¹¹ |
| Stenotic coarse | 4.017 | 26.59 | 0.921 | 3.77 × 10⁻¹⁰ | 115 | 9.20 × 10⁻⁸ | 1.15 × 10⁻¹⁰ | 4.05 × 10⁻¹⁰ |
| Stenotic medium | 4.547 | 31.82 | 0.897 | 9.54 × 10⁻¹¹ | 165 | 9.33 × 10⁻⁸ | 5.87 × 10⁻¹¹ | 1.60 × 10⁻¹⁰ |
| Stenotic fine | 4.980 | 36.07 | 0.887 | 2.53 × 10⁻¹¹ | 283 | 9.61 × 10⁻⁸ | 2.70 × 10⁻¹¹ | 1.24 × 10⁻¹⁰ |
| Quartic | 4.547 | 31.82 | 0.897 | 9.54 × 10⁻¹¹ | 172 | 9.02 × 10⁻⁸ | 5.85 × 10⁻¹¹ | 1.77 × 10⁻¹⁰ |
| Radius −1% | 4.547 | 31.97 | 0.897 | 9.35 × 10⁻¹¹ | 175 | 9.51 × 10⁻⁸ | 6.50 × 10⁻¹¹ | 1.82 × 10⁻¹⁰ |
| Radius +1% | 4.547 | 31.68 | 0.897 | 9.73 × 10⁻¹¹ | 157 | 9.43 × 10⁻⁸ | 2.71 × 10⁻¹⁰ | 2.70 × 10⁻¹⁰ |

For the stenosis, the largest tested absolute pressure changes were 9.110% for the coarse-to-medium mesh step, 8.491% for the quartic inlet, and 7.774% for the radius perturbations. Peak speed was most sensitive to the inlet profile (6.778%), followed by mesh (1.889%) and radius (1.367%). These rankings depend on the size of the tested changes. The medium-to-fine pressure change (1.299%) was smaller than either medium-grid input effect. The input effects themselves were evaluated at one resolution, so their interaction with refinement remains open.

The original numerical thresholds are an explicit steady convergence message with a matching written iteration and each final logged initial residual ≤ 10⁻⁷, mass and target/plane-flux errors ≤ 0.5%, and wall flux ≤ 10⁻¹² times inlet Q. These checks and the refinements constitute numerical verification. The inlet and radius tests quantify deterministic sensitivity at one resolution and flow. The influence of the outlet distance, unsteady flow and wall motion remains unquantified. Independent physical measurements would be required to validate simulated airflow for these geometries or establish any clinical use.

## Reproduction

Load the native Windows OpenFOAM environment from the [README](../../README.md#run-on-windows-powershell). Run from the repository root using a fresh output path.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase4 --output results/phase4-new-run
.\.venv\Scripts\python.exe -m respiraflow.phase4_eccentric --phase3-run results/phase3-run-01 --output results/phase4-new-run/eccentric-audit --diagnostic
.\.venv\Scripts\python.exe -m respiraflow.phase4_report --run results/phase4-new-run --audit results/phase4-new-run/eccentric-audit --output results/phase4-new-run/figures
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The recorded run is `results/phase4-run-01`. The study manifest, environment, verification and full-precision comparisons are saved beside the nine native cases. Each case retains its dictionaries, mesh, solver fields, logs and plane samples. `eccentric-audit/audit.json` records settings, input hashes, residual summaries and terminal flow checks. Omit `--diagnostic` to audit the four local Phase 3 attempts without another solve. Raw cases under `results/` are local workspace evidence. All 16 tests passed, including the native OpenFOAM integration test. The report has a companion [scientific review package](scientific_review_package.md).
