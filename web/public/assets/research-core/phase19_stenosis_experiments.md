# Phase 19 · Controlled narrowing in AeroPath Case 03

The accepted fine wall and refined-mesh benchmark are reused. The natural domain is an anatomical reference. Each variant tapers smoothly by homothetic scaling within transverse sections perpendicular to the inlet-normal tracheal direction, centered on the reference section centroid. A compact sixth-degree axial envelope joins the original wall with zero first and second derivatives. The eccentric variant adds a smooth +RAS X offset while retaining a matched area target. The prescribing map leaves vertices outside lesion support and all cap coordinates unchanged.

The first bronchial cap reaches station 8.499 mm. The severity and eccentricity variants use 7 mm support at 0.75–7.75 mm from the inlet. The 10, 20 and 30 mm designs fail the unchanged-port geometry constraint. They have no simulation values. Extending the inlet would define another baseline.

The right and left main bronchi were examined separately. Single-loop section-centroid paths over their optimistic ridge-parallel-to-cap intervals were 7.77 and 9.45 mm before cap and junction clearance. Sections were measured parallel to each branch cap, with 0.03 mm end offsets. The corresponding left voxel-grid path appears longer because it follows stair-step moves. The actual smooth lumen-centroid curves and proximity to the junction rule out even the 10 mm case. The 20 and 30 mm supports exceed all three surveyed segments.

| Geometry | Maximum paired reduction (%) | Min area (mm²) | Lateral offset (mm) | Area-deficit FWHM (mm) | Max mapped vertex displacement (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| area25 | 25.000 | 160.092 | 0.000 | 3.266 | 1.456 |
| area50 | 50.000 | 107.019 | 0.000 | 3.367 | 3.184 |
| area65 | 64.938 | 75.138 | 0.000 | 3.456 | 4.439 |
| eccentric50 | 50.000 | 107.037 | 1.704 | 3.368 | 4.752 |

The effective length is the full width at half the maximum paired area deficit. It is measured from the 0.125 mm geometry grid. The maximum displacement refers to the prescribing map. The 65% triangulation correction and its independent deviation screen are recorded separately.

| Mesh | Cells | Regions | Max non-orthogonality (°) | Max skewness | Accepted |
| --- | ---: | ---: | ---: | ---: | --- |
| baseline refined | 139858 | 1 | 66.192 | 2.255 | True |
| area25 | 134901 | 1 | 67.367 | 2.255 | True |
| area50 | 129856 | 1 | 87.977 | 2.255 | False |
| area50 boundary-driven | 172141 | 1 | 68.079 | 2.255 | True |
| area65 | 126888 | 1 | 83.670 | 2.255 | False |
| area65 boundary-driven | 156720 | 1 | 89.348 | 2.255 | False |
| eccentric50 | 129961 | 1 | 89.563 | 2.541 | False |
| eccentric50 boundary-driven | 169096 | 1 | 71.895 | 2.255 | True |
| area65\surface-mesh-0.47\flow-6 | 117600 | 1 | 85.830 | 2.255 | False |
| area65\local-wall-mesh\flow-6 | 205173 | 1 | 66.250 | 2.255 | True |

| Geometry | Flow (L/min) | Static drop (Pa) | Total loss (Pa) | Peak (m/s) | Mean (m/s) | Throat bulk (m/s) | Throat cut mean (m/s) | Throat Re | Right (%) | Flux imbalance (%) | Reverse volume (%) | Wall proxy (Pa) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline | 3 | 0.0855735 | 0.0500072 | 0.451233 | 0.262115 | 0.233318 | 0.247796 | 256.367 | 49.3037 | 2.97837e-08 | 0 | 0.00943096 |
| baseline | 6 | 0.243842 | 0.125312 | 0.846847 | 0.524962 | 0.466635 | 0.494461 | 512.733 | 48.8431 | 4.33982e-08 | 0 | 0.0236186 |
| baseline | 9 | 0.459589 | 0.22004 | 1.23468 | 0.787993 | 0.699953 | 0.740498 | 769.1 | 48.5736 | 4.47626e-08 | 0 | 0.0409722 |
| area25 | 6 | 0.308792 | 0.162322 | 0.915341 | 0.561893 | 0.624642 | 0.644592 | 593.224 | 47.4305 | 4.41964e-09 | 0.0114978 | 0.0259887 |
| area50 | 6 | 0.712827 | 0.36463 | 1.46904 | 0.640741 | 0.934416 | 0.952229 | 725.56 | 46.6049 | 9.01279e-08 | 3.4224 | 0.0364945 |
| area50 | 3 | 0.210024 | 0.124372 | 0.688101 | 0.31772 | 0.467208 | 0.477166 | 362.78 | 46.8724 | 2.73322e-08 | 0.937748 | 0.013562 |
| area50 | 9 | 1.48007 | 0.698869 | 2.36208 | 0.964799 | 1.40162 | 1.42648 | 1088.34 | 46.6269 | 6.53931e-08 | 4.17281 | 0.064896 |
| area65 | 6 | 1.55728 | 0.828681 | 2.23651 | 0.730535 | 1.33088 | 1.36453 | 865.911 | 47.859 | 4.4729e-08 | 7.09828 | 0.0544193 |
| eccentric50 | 6 | 0.916079 | 0.484518 | 1.93446 | 0.646112 | 0.934256 | 1.00158 | 725.497 | 65.4123 | 1.89325e-07 | 7.12926 | 0.0398354 |
| eccentric50 | 3 | 0.259596 | 0.159235 | 0.933351 | 0.320187 | 0.467128 | 0.499701 | 362.749 | 62.8538 | 7.26594e-08 | 3.90668 | 0.0147692 |

At 6 L/min the baseline through 65% series gave static drops of 0.24384, 0.30879, 0.71283, 1.55728 Pa and total-pressure losses of 0.12531, 0.16232, 0.36463, 0.82868 Pa. The matched throat bulk speeds were 0.4666, 0.6246, 0.9344, 1.3309 m/s.

At 6 L/min the eccentric minus concentric 50% changes were +0.20325 Pa static drop, +0.11989 Pa total loss, and +18.807 percentage points of right outlet share. The absolute differences include remaining mesh and discretization effects.

| Geometry | Flow (L/min) | Iterations | Left share (%) | Right / left reverse flow (L/min) |
| --- | ---: | ---: | ---: | --- |
| baseline | 3 | 215 | 50.6963 | 0 / 0 |
| baseline | 6 | 182 | 51.1569 | 0 / 0 |
| baseline | 9 | 170 | 51.4264 | 0 / 0 |
| area25 | 6 | 181 | 52.5695 | 0 / 0 |
| area50 | 6 | 303 | 53.3951 | 0.0208 / 0 |
| area50 | 3 | 234 | 53.1276 | 0 / 0 |
| area50 | 9 | 235 | 53.3731 | 0.05733 / 0.0007258 |
| area65 | 6 | 554 | 52.1410 | 0.1164 / 0.03884 |
| eccentric50 | 6 | 664 | 34.5877 | 0 / 0.1037 |
| eccentric50 | 3 | 439 | 37.1462 | 0 / 0.01025 |

Throat bulk speed is the solved inlet flow divided by the tetrahedral section area. The cut mean weights the native cell-centred speed by the intersection area. Throat Re uses the area-equivalent diameter, bulk speed and fixed air properties. The control section uses the nominal lesion centre. Area reductions refer to the largest paired loss on a 0.125 mm transverse grid. Static and total pressure use the Phase 13 stations and weighting. The wall value is the first-cell wall-gradient proxy because no dedicated wall layers were resolved. Reverse volume counts native cell projections below −0.02 m/s against the local axes. It identifies reversal candidates and does not establish closed recirculation or separation.

All added cases used the prior solver dictionaries, air properties and flux verification. The original mesh recipe was attempted first. The boundary-driven retry preserved the exact same perturbed exterior triangles and changed only volume sizing. Mesh-dependent error remains possible and different accepted cell counts do not isolate it. Only verified solutions populate the table. These are engineered lesions, with no clinical diagnosis implied.

- area50: ***Cells with small determinant (< 0.001) found, number of cells: 4; Failed 1 mesh checks.
- area65: ***Cells with small determinant (< 0.001) found, number of cells: 6; ***Faces with small interpolation weight (< 0.05) found, number of faces: 5; ***Faces with small volume ratio (< 0.01) found, number of faces: 1; Failed 3 mesh checks.
- area65 boundary-driven: ***Cells with small determinant (< 0.001) found, number of cells: 4; ***Faces with small interpolation weight (< 0.05) found, number of faces: 2; Failed 2 mesh checks.
- eccentric50: ***Cells with small determinant (< 0.001) found, number of cells: 16; ***Faces with small interpolation weight (< 0.05) found, number of faces: 7; Failed 2 mesh checks.
- area65\surface-mesh-0.47\flow-6: ***Cells with small determinant (< 0.001) found, number of cells: 4; ***Faces with small interpolation weight (< 0.05) found, number of faces: 2; Failed 2 mesh checks.
- eccentric50 9 L/min: {'mesh_accepted': True, 'residual_convergence': False, 'mass_conservation': None}
- Stopped the 9 L/min eccentric run after sustained residual growth and rising continuity error, with unchanged acceptance criteria. Ux initial residual reached 0.02784; the native local continuity error was 0.8079. The last periodic iterate is retained as failed-solver evidence.

The local 65% wall retessellation screened at 0.060 mm maximum sampled departure and 64.938% measured reduction. Three iterations retiled only the pre-outlet wall around the lesion, including a short region past the mathematical shoulders. The original cap triangle coordinates passed the equivalence check.
