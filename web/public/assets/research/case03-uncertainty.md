# Case 03 uncertainty and interpretation

The refined 139,858-cell model calculates how a fixed proximal airway divides flow and loses pressure under prescribed conditions. The 3–9 L/min rates are engineering inputs. The underlying CT records anatomy at acquisition. Segmentation reconstructs the lumen, and CFD calculates velocity and pressure under the chosen mathematical model.

## Pressure, resistance and conservation

Each pressure plane is the actual triangulated cap. Its RAS origin in mm and outward normal are listed below. Cap-centroid and area values, with section plots 2 mm inward, are in the [advanced analysis](../phase13_advanced_cfd_analysis.md).

| Cap | Plane origin (RAS mm) | Outward normal (RAS) |
| --- | --- | --- |
| inlet | 22.097038, 151.384653, 153.436441 | 0.14940239, 0.32901537, 0.93243113 |
| outlet_right | 31.290682, 147.130779, 138.512712 | 0.66434897, -0.22657815, -0.71225192 |
| outlet_left | 8.212118, 146.141698, 138.512712 | -0.69099629, -0.21375131, -0.69053204 |

Static drop uses inlet area-mean gauge pressure minus the net flow-weighted combination of the two outlet area-mean static pressures. Inlet zero gradient gives owner-cell pressure. Total loss uses through-flow weighted p + ρ|U|²/2 at each cap and weights the outlet means by net branch flow. The two definitions answer different questions. At 6 L/min the right and left total losses were 0.140432 and 0.110875 Pa even with equal outlet static pressure. Their flow-weighted combination was 0.125312 Pa.

Resistance is the reported drop divided by inlet Q in m³/s. Each quotient is a secant resistance for one operating point and its specified cap/averaging convention. Neither series is constant over 3–9 L/min.

| L/min | Static drop (Pa) | Total loss (Pa) | Static resistance (Pa s/m³) | Total resistance (Pa s/m³) | Right flow (%) | Mass imbalance (%) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 0.085573 | 0.050007 | 1711.5 | 1000.1 | 49.304 | 2.978e-08 |
| 6 | 0.243842 | 0.125312 | 2438.4 | 1253.1 | 48.843 | 4.340e-08 |
| 9 | 0.459589 | 0.220040 | 3063.9 | 1466.9 | 48.574 | 4.476e-08 |

The three rates show monotonic pressure increases for both definitions on the refined mesh. The static and total secant resistances rise across the sweep. At fixed 6 L/min, the mesh sequence is a different comparison. Static drop increased from 0.222309 to 0.239642 and 0.243842 Pa. Total loss was **0.120206 → 0.126556 → 0.125312 Pa**. The latter sequence is non-monotonic. The realized refinement ratios and differing coarse wall limit formal mesh-convergence inference.

## One-factor sensitivity at 6 L/min

Both variants used the identical refined mesh, same viscosity and density, and the same steady equations. The inlet-profile variant assigns an inward speed proportional to each cap-face centroid's in-plane distance to the rim, normalized against face areas to 6 L/min. The outlet variant changes the right cap from 0 to +0.050 Pa gauge while leaving the left cap at 0. The perturbations are illustrative and do not assign physiological likelihoods.

| Condition | Static drop (Pa) | Total loss (Pa) | Right flow (%) | Peak speed (m/s) | Mass imbalance (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 0.243842 | 0.125312 | 48.843 | 0.8468 | 4.340e-08 |
| Center-weighted inlet | 0.111933 | 0.168332 | 46.132 | 1.4167 | 8.892e-09 |
| Right outlet +0.050 Pa | 0.247526 | 0.126191 | 47.139 | 0.8705 | 3.266e-08 |

Changing the inlet shape reduced the static drop by 54.1% while increasing total loss by 34.3%. The different inlet kinetic-energy flux helps explain why static and total changes have opposite signs. Raising right outlet pressure shifted the right share by -1.70 percentage points. Similar splits under the original flow sweep do not establish robustness to different boundary conditions.

## Uncertainty ledger

| Source | Evidence and likely influence | Status |
| --- | --- | --- |
| Segmentation | Source voxel spacing and chosen crop set the reconstructed lumen. Remesh deviation screens quantify processing differences within the chosen segmentation. They do not measure operator or imaging uncertainty. | Alternate segmentations unavailable. |
| Mesh | Static drop shifted +7.80% then +1.75%. Peak speed shifted less than 0.21% per refinement step. Total loss changed direction. | Numerical spatial sensitivity observed. Formal grid independence unresolved. |
| Boundary conditions | +0.050 Pa on the right changed the flow split. The center-weighted inlet altered static/total pressure and peak speed. Distal pressure and inlet profile are imposed. | Two controlled perturbations. No uncertainty distribution or measured patient boundary data. |
| Fluid properties | ρ = 1.204 kg/m³, μ = 1.81×10⁻⁵ Pa·s. Density scales conversion and dynamic pressure. Viscosity changes Reynolds number and viscous dissipation. | Properties held fixed. A property sweep was not performed. |
| Steady / transient | A rigid steady laminar model supplies engineering comparisons. A converged solution and steady-field particle paths provide no estimate of phase-dependent breathing. | No transient, wall-motion or transition sensitivity study. |
| Near-wall resolution | Refined first-cell median distance 0.132 mm, with mean proxy 0.02362 Pa and maximum 0.26124 Pa. Coarse-to-fine maximum rose 38.8%. | Unlayered mesh. Diagnostic gradients only. |
| Separation | Approximate local axes give 8.36e-05% volume with negative projection and 0% below −0.02 m/s at 6 L/min. The axes change near the junction. | No established separated or closed recirculating region. |

Numerical verification checks mesh validity, residual convergence and mass balance. External numerical benchmarking compares two computational solutions. Physical validation requires measurements corresponding to the model being assessed. This Case 03 result remains a research calculation.
