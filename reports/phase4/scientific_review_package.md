# Phase 4 · Scientific review package

The review concerns numerical reliability in two synthetic airways and a steady-solver failure in a matched eccentric geometry. See the [technical report](report.md) for the full tables, figures and reproduction commands.

## Equations and controls

The flow model solves \(\nabla\cdot\mathbf{u}=0\) and \(\rho(\mathbf{u}\cdot\nabla)\mathbf{u}=-\nabla p+\mu\nabla^2\mathbf{u}\), with no body force, steady laminar Newtonian flow and rigid no-slip walls. At 20 °C the prescribed constants are \(\rho=1.204\) kg/m³ and \(\mu=1.81\times10^{-5}\) Pa·s. The nominal diameter is 20 mm and length is 200 mm. Matched Q is 1.57079633 × 10⁻⁴ m³/s. The outlet fixes zero gauge pressure and uses zero normal velocity gradient. Nominal upstream/throat Re are 665/941 for the reference stenosis.

The solver is FoamWin OpenFOAM Foundation 14 build `14-cf21a6baebd5`, steady `incompressibleFluid`, SIMPLEC with momentum predictor, one non-orthogonal corrector, pressure/momentum relaxation 0.9/0.8, bounded linear-upwind convection, Gauss linear gradients and corrected diffusion. Pressure uses DIC-PCG and velocity uses symmetric Gauss–Seidel. The linear tolerances are 10⁻¹¹ absolute, 0.01 relative and 0 final relative. The cap is 2,000 steady iterations. Acceptance requires written and logged convergence with all final initial residuals ≤ 10⁻⁷, inlet–outlet and internal flux agreement within 0.5%, and verified area and wall flux.

## Mesh and measurements

The five-block O-grid uses core/radial/axial counts of 7/4/120, 11/6/180 and 17/9/270 for each geometry. Cell counts are 19,320, 69,300 and 243,270. Axial spacing in the 20 mm constriction is 0.625, 0.4167 and 0.2778 mm. Both geometries and all pressure planes are fixed as the grids refine. Polygonal wall faceting and axial wall chords change with resolution.

Pressure drop is the difference in area-weighted static pressure at 70 and 140 mm. Resistance uses Δp/Q and the peak is cell-centred speed magnitude. Mean throat speed uses native face flux divided by polygon area at 100 mm. The full record includes transverse samples at each of these stations.

## Controlled results

| Quantity | Normal coarse / medium / fine | Stenotic coarse / medium / fine |
|---|---|---|
| Δp (Pa) | 0.051777 / 0.051138 / 0.050900 | 0.329471 / 0.359484 / 0.364153 |
| Δp/Q (Pa·s/m³) | 329.625 / 325.553 / 324.038 | 2097.475 / 2288.549 / 2318.269 |
| Mean throat speed (m/s) | 0.504221 / 0.501703 / 0.500712 | 1.008442 / 1.003407 / 1.001424 |
| Peak speed (m/s) | 0.999996 / 0.999782 / 0.999826 | 1.284975 / 1.309244 / 1.316621 |

Normal pressure error fell from 2.165% to 0.434% against the 0.050680 Pa Hagen–Poiseuille reference. Stenotic pressure changed by +9.110% and +1.299% at the successive steps. Both velocity metrics met the 2% screen at every step. A triplet fit of the stenotic pressure would suggest an apparent order near 4.4. The study uses direct differences because one asymptotic order was unestablished.

- **Inlet.** A face-averaged quartic `C[1 − (r/R)^4]` with the same medium mesh, Q and zero rim speed changed Δp and resistance by +8.491%, to 0.390007 Pa and 2482.861 Pa·s/m³. Peak speed fell by 6.778%, to 1.220502 m/s. The throat mean was unchanged at the reported precision. The upstream/throat/downstream profile RMS differences were 0.05588/0.03753/0.02140 m/s.
- **Radius.** A 1% decrease and increase changes nominal throat area from 157.0796 to 153.9537 and 160.2369 mm² (−1.99%, +2.01%). The mesh areas changed by the same percentages. Δp moved to 0.387429 and 0.333467 Pa (+7.774%, −7.237%). Resistance moved to 2466.452 and 2122.920 Pa·s/m³ with the same relative changes. Peak speed changed by +1.367% and −1.311%.

All nine cases passed full mesh, convergence, mass, wall-flux and area checks. The worst inlet–outlet imbalance was 1.21 × 10⁻⁹%. Maximum non-orthogonality ranged from 21.79° to 36.07° and maximum skewness from 0.887 to 0.921 across the six meshes. The specific input responses are larger than the medium-to-fine Δp difference, with mesh interaction still unresolved.

## Eccentric result

The original geometry preserved the symmetric radius at each station and shifted the throat centre 2.929 mm. The 77,000-cell mesh passed full `checkMesh` and reached 44.09° maximum non-orthogonality near z = 105.5 mm. The four archived attempts share topology, mesh points and spatial schemes. Their final maximum initial residuals were 0.06132, 0.09265, 0.21793 and 0.09584 across changes in coupling, relaxation and initial field.

The targeted diagnostic changed only the count of non-orthogonal pressure corrections from one to two relative to original attempt 1. Over matching completed iterations 462–561 the median local continuity indicator fell by 85.3%, while median pressure and largest velocity residuals remained near 0.03 and 0.06. The diagnostic reached iteration 2,000 with a maximum initial residual of 0.06158. Its terminal fields passed flux checks with 2.43 × 10⁻⁵% inlet–outlet imbalance, while failed convergence excludes those fields from the aerodynamic comparison. The result leaves both the steady convergence mechanism and physical flow stability unresolved. [Residual plot](eccentric-residuals.png)

## Questions for scientific review

1. How should the wall faceting and inlet-normalisation errors be separated from finite-volume error when assessing apparent convergence of the normal pressure drop?
2. Given the magnitude of the stenotic pressure differences across grids, what mesh evidence would justify a formal convergence estimate and allow radius sensitivity to be distinguished from discretisation effects?
3. Is a cross-sectional profile norm at fixed physical locations preferable to the domain-wide cell peak for comparing near-wall and throat changes?
4. What independent evidence would distinguish failure of the steady pressure–velocity iteration from flow instability in the eccentric geometry, and which diagnostic should come first?

The tests quantify numerical behaviour and responses to prescribed changes in a synthetic model. Physical validation would require independent flow or pressure measurements.
