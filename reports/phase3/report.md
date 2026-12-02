# Phase 3 · Controlled tracheal stenosis experiments

8 of 9 cases passed the recorded checks. Blocked cases were eccentric. Their unconverged pressure and velocity values are omitted. The study compares static pressure drop, estimated resistance and velocity under changes to area reduction, length, eccentricity and flow. It contains eight stenotic settings and one normal reference. The normal and symmetric 50% references were reused from the accepted Phase 2 run. The run record identifies the local source and includes each original metrics file hash.

## Design and definitions

The domain is 200 mm long and the baseline internal diameter is 20 mm. The reference narrowing is centred at z = 0.100 m and has a 50% area reduction over 20 mm. Reference flow is 1.57079633e-04 m³/s (9.425 L/min). Cases vary one factor relative to the symmetric reference. The normal case supplies context for the geometry experiments.

- **Area** uses 25%, 50% and 65% reduction at fixed length and flow. The minimum radius is R₀√(1 − area reduction).
- **Length** uses 10, 20 and 30 mm at fixed area reduction and flow. This also changes the slope of the cosine-shaped walls.
- **Shape** matches the symmetric radius r(z) at each axial station. The eccentric cross-section centre shifts by +ε[R₀ − r(z)] along x, with ε = 1. The throat offset is 2.9289 mm. The radius and centre shift meet the straight sections with zero slope. For ε = 1, the +x wall stays at the baseline radius in the y = 0 plane and the opposite wall moves inward. Cross-sectional area and wetted perimeter in each plane match the symmetric case. The axial wall slopes and flow path differ.
- **Flow** uses 0.5, 1 and 1.5 times the reference flow on the same symmetric mesh. The inlet parabola keeps its shape and scales in amplitude.

All cases use constant air density 1.204 kg/m³ and dynamic viscosity 1.81e-05 Pa·s at the prescribed 20 °C. The inlet imposes a face-averaged parabolic axial profile scaled to the target flow. The rigid wall is stationary and no slip. Outlet velocity has zero normal gradient and outlet static gauge pressure is fixed at 0 Pa.

The Phase 2 five-block O-grid has 11/6/200 core-side, outer-radial and axial subdivisions, with 1 mm axial spacing. The 10 mm narrowing therefore spans 10 layers. Polygonal areas are integrated on the actual mesh and are slightly smaller than the nominal circular areas. All solves use native OpenFOAM `foamRun` (14-cf21a6baebd5) with steady laminar `incompressibleFluid`. SIMPLEC uses a momentum predictor, one non-orthogonal correction, and relaxation factors of 0.9 for pressure and 0.8 for momentum. The schemes use bounded linear-upwind momentum convection, Gauss linear gradients and corrected diffusion. Pressure uses DIC-PCG and velocity uses symmetric Gauss–Seidel. The absolute linear tolerance is 10⁻¹¹, with relative tolerance 0.01 and final relative tolerance 0. The steady iteration cap is 2,000.

Static pressure drop Δp uses area-weighted gauge pressure at z = 0.070 and 0.140 m, outside every narrowing. It includes pressure recovery between those planes. Resistance is Δp divided by inlet Q. Peak speed is the largest internal cell-centre speed. The U means use native axial face flux divided by area at the three stations (0.070, 0.100, 0.140 m). Nominal Reynolds numbers use mean velocity and hydraulic diameter at the baseline or minimum-area circular section. The eccentric velocity maps use physical x and y to retain the direction of the asymmetry.

## CFD results

| Case | Reduction (%) | Length (mm) | ε | Nominal min area (mm²) | Mesh min area (mm²) | Q (m³/s) | Δp (Pa) | R (Pa·s/m³) | Peak speed (m/s) | Upstream U (m/s) | Throat U (m/s) | Downstream U (m/s) | Upstream Re | Throat Re |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| normal | 0 | 0 | 0 | 314.159 | 313.093 | 0.00015708 | 0.0511377 | 325.553 | 0.999779 | 0.501703 | 0.501703 | 0.501703 | 665.193 | 665.193 |
| baseline | 50 | 20 | 0 | 157.08 | 156.546 | 0.00015708 | 0.361103 | 2298.85 | 1.31118 | 0.501703 | 1.00341 | 0.501703 | 665.193 | 940.725 |
| area-0.25 | 25 | 20 | 0 | 235.619 | 234.819 | 0.00015708 | 0.0833691 | 530.744 | 1.06437 | 0.501703 | 0.668938 | 0.501703 | 665.193 | 768.099 |
| area-0.65 | 65 | 20 | 0 | 109.956 | 109.582 | 0.00015708 | 1.14119 | 7265.06 | 1.724 | 0.501703 | 1.43344 | 0.501703 | 665.193 | 1124.38 |
| length-0.01 | 50 | 10 | 0 | 157.08 | 156.546 | 0.00015708 | 0.395063 | 2515.05 | 1.32871 | 0.501703 | 1.00341 | 0.501703 | 665.193 | 940.725 |
| length-0.03 | 50 | 30 | 0 | 157.08 | 156.546 | 0.00015708 | 0.381858 | 2430.98 | 1.32788 | 0.501703 | 1.00341 | 0.501703 | 665.193 | 940.725 |
| eccentric | 50 | 20 | 1 | 157.08 | 156.546 | — | — | — | — | — | — | — | 665.193 | 940.725 |
| flow-0.5 | 50 | 20 | 0 | 157.08 | 156.546 | 7.85398e-05 | 0.0979868 | 1247.61 | 0.670558 | 0.250852 | 0.501703 | 0.250852 | 332.597 | 470.363 |
| flow-1.5 | 50 | 20 | 0 | 157.08 | 156.546 | 0.000235619 | 0.798262 | 3387.93 | 1.94247 | 0.752555 | 1.50511 | 0.752555 | 997.79 | 1411.09 |

| Case | Cells | Max aspect ratio | Max non-orthogonality | Max skewness | Min cell volume (m³) | Final iteration | Largest final initial residual | Inlet–outlet mass imbalance | Solver record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| normal | 77,000 | 2.728 | 28.60° | 0.897 | 4.57e-10 | 163 | 9.09e-08 | 1.31e-09% | Reused |
| baseline | 77,000 | 3.488 | 31.74° | 0.897 | 2.31e-10 | 177 | 9.8e-08 | 7.89e-12% | Reused |
| area-0.25 | 77,000 | 3.030 | 29.26° | 0.897 | 3.44e-10 | 133 | 9.51e-08 | 1.78e-11% | New |
| area-0.65 | 77,000 | 3.918 | 34.28° | 0.897 | 1.63e-10 | 433 | 9.98e-08 | 3.4e-10% | New |
| length-0.01 | 77,000 | 2.728 | 40.13° | 0.897 | 2.38e-10 | 193 | 9.28e-08 | 8.09e-11% | New |
| length-0.03 | 77,000 | 3.684 | 30.08° | 0.897 | 2.3e-10 | 167 | 8.85e-08 | 2.29e-11% | New |
| eccentric | 77,000 | 3.243 | 44.09° | 0.897 | 2.31e-10 | 766 (unconverged) | 0.0958 | — | New |
| flow-0.5 | 77,000 | 3.488 | 31.74° | 0.897 | 2.31e-10 | 131 | 8.45e-08 | 1.43e-10% | New |
| flow-1.5 | 77,000 | 3.488 | 31.74° | 0.897 | 2.31e-10 | 232 | 9.85e-08 | 1.01e-10% | New |

Every case passed full `checkMesh` geometry and topology checks. Accepted solves reported SIMPLE convergence, with an initial residual ceiling of 1e-07, the written iteration matching the residual history, and an inlet–outlet imbalance below 0.5%. Mesh connectivity and prescribed physics were verified against the symmetric reference. The flow-only cases used identical mesh points.

eccentric was stopped at a residual plateau with a symmetric solution initial field using SIMPLEC with pressure and momentum relaxation of 0.65 and 0.5. Earlier attempts are preserved in the run directory. These numerical changes apply to the steady iteration procedure. The equations, schemes, boundary conditions and residual target were held fixed.

- [Pressure drop by area reduction, stenosis length and flow rate, with flow resistance](sweeps.png)
- [Symmetric and eccentric cross-sections with accepted velocity samples](shape.png)
- [Selected radial velocity profiles for the three quantitative sweeps](profiles.png)

## Interpretation

- **Area.** At 25%, 50% and 65% reduction, the pressure drops were 0.08337, 0.3611, 1.141 Pa. The corresponding throat means were 0.6689, 1.003, 1.433 m/s. The mean acceleration follows directly from continuity at fixed flow. The pressure change also depends on the velocity distribution and the downstream pressure recovery.
- **Length.** At 10, 20 and 30 mm, the pressure drops were 0.3951, 0.3611, 0.3819 Pa at the same throat area and flow. Static pressure recovery from the throat to the downstream plane was 0.0490, 0.0872, 0.0901 Pa, respectively. The cosine construction changes contraction and expansion slopes along with length. Every Δp spans the same measurement interval. Three cases at one mesh resolution do not establish a general length trend.
- **Shape.** The matched eccentric mesh passed the geometry and quality checks. The solver failed to converge after retries, so the effect on pressure and velocity remains unresolved. The archived attempts ended near iterations 562, 449, 355. The final attempt ended at iteration 766. The residual history establishes nonconvergence under the tested settings. The stability of the physical flow remains unresolved.
- **Flow.** At 0.5, 1 and 1.5 times reference flow, Δp was 0.09799, 0.3611, 0.7983 Pa and Δp/Q was 1248, 2299, 3388 Pa·s/m³. The changing Δp/Q shows that one constant resistance cannot describe these operating points. The highest-flow throat Re was 1411.1. The minimum axial cell velocity at that condition was -0.1045 m/s.

## Literature comparison and limitations

Brouns et al. reported increasing pressure drop with increasing constriction and flow in a CT-derived upper airway. Their airway included the glottis, their pressure intervals differed and they used a turbulence model and different flow rates. The comparison is qualitative because those inputs differ from the present cases. [Brouns et al., *Journal of Applied Physiology* (2007)](https://pubmed.ncbi.nlm.nih.gov/17138831/)

The steady laminar model is useful for controlled comparisons. Its suitability as a physical prediction is less certain at the higher flow and narrower throats. Local reverse axial velocity flags possible separation, and a converged steady solution cannot establish that the flow is stable. Experiments and calculations on abrupt stenoses show that downstream shear layers can amplify disturbances even under steady inflow. Their geometry differs from the cosine narrowing here, so their thresholds do not transfer directly. [Griffith et al., *Journal of Fluid Mechanics* (2010)](https://doi.org/10.1017/S0022112010001229)

The cases use rigid synthetic walls and a prescribed inlet and outlet. A single mesh resolution leaves discretisation error unquantified, particularly where the wall slope and shear are largest. The finite downstream length and outlet condition can affect recovery. The model omits breathing transients and wall motion. Independent measurements would be needed for physical validation.

## Reproduction

From the repository root with the documented FoamWin environment loaded, run:

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase3 --phase2-run results/phase2-run-03 --output results/phase3-new-run
```

Supply a verified Phase 2 run to reuse its reference cases. Omitting `--phase2-run` recomputes the references. Use a fresh output directory. To resume after an interruption, repeat the command with the existing output path and `--resume`. The driver keeps accepted results and archives incomplete attempts. After a solve reaches its cap, the driver retries SIMPLEC at 0.55/0.40 pressure and momentum relaxation, then SIMPLE at 0.30/0.55. An eccentric case can also use the symmetric solution as its initial field with SIMPLEC at 0.65/0.50. Use `--resume --record-eccentric-stall` to record an already-stopped final eccentric attempt when the archived attempts and residual log meet the stall checks.

The run writes `study.json`, `environment.json`, `verification.json` and `comparison.csv`. Case directories retain the logs and available diagnostics, meshes, dictionaries, fields, sampled profiles and residuals. Reused native fields stay in the original Phase 2 run. Exit code 2 marks a study with documented unconverged cases.
