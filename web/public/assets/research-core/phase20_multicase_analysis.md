# Phase 20 · Case 02 and Case 03 AeroPath comparison

Case 02 was the sole additional case selected. Its CT and airway annotation were already available locally. Case 03 uses the accepted refined benchmark. The two cases share the 6 L/min engineering boundary and solver settings. Their anatomy and cut areas differ, so the comparison does not establish biological or clinical differences.

CT and mask share shape [512, 512, 829], matching affine and native axis codes ['L', 'P', 'S']. RAS grid spacing was [0.7419999837875366, 0.7419999837875366, 0.5] mm. Dominant label retained 280918 of 281127 voxels using face connectivity (109 components). The per-fragment inventory gives coordinates and sizes. The separate 26-neighbor audit records the component count when touching edges and corners are included. The labelmap was reconstructed at the half-voxel isosurface using Slicer VTK Flying Edges and ten windowed-sinc iterations at pass band 0.15. The method kept the physical RAS coordinates and added no image content.

Removed fragments contributed 0 voxels inside the retained half-spaces. Their size, proximity and spatial bounds are in the geometry metadata.

The full-label VTK reconstruction has 214616 triangles, 109 connected components, 0 boundary edges and 0 non-manifold edges. Its largest connected region has 212968 triangles. These counts are for the stated reconstruction algorithm. The dominant-label and proximal derivative audits are recorded separately.

Inlet and outlet landmarks come from the medial voxels and an axial label-component split with a persistent common parent and two distinct distal branches. Cut normals come from the medial paths. Only one connected wall with three marker-containing rims is retained. Both cut-section figures and native surface and mesh checks are archived.

Both 6 L/min solves use the Case 03 steady incompressible laminar model, air density 1.204 kg/m³, dynamic viscosity 1.81e-05 Pa·s, prescribed volumetric inlet flow, no-slip walls and equal fixed gauge pressures at the outlets. Static pressure uses area means on the caps with the two outlet means weighted by net flow. Total pressure uses through-flow-weighted cap means with the same net outlet weighting. Pressure and velocity section plots use matching cap-relative offsets of 2 mm inward.

| Case | Volume (mm³) | Inlet to ridge (mm) | Smallest sampled pre-outlet area (mm²) | Inlet / right / left cap areas (mm²) | Branch-normal angle (°) |
| --- | ---: | ---: | ---: | --- | ---: |
| Case 03 | 3484.55 | 14.73 | 188.76 | 187.25 / 86.39 / 85.53 | 85.34 |
| Case 02 | 6006.26 | 14.64 | 288.63 | 288.84 / 219.59 / 154.84 | 74.89 |

| Case | Static drop (Pa) | Total loss (Pa) | Peak / mean speed (m/s) | Right share (%) | Axial reversal below −0.02 m/s (volume %) | Imbalance (%) |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Case 03 | 0.243842 | 0.125312 | 0.8468 / 0.5250 | 48.843 | 0 | 4.34e-08 |
| Case 02 | 0.061512 | 0.050402 | 0.6919 / 0.3031 | 56.980 | 0 | 2.979e-07 |

Area profiles are perpendicular to each inlet-derived tracheal axis and stop before the first outlet cap. Their normalized plot divides by each case’s pre-outlet axial interval. The numerical companion also records voxel-centreline arcs, which carry voxel stair-step error. Flow reversal uses approximate local axes and is a screening diagnostic. Different domain lengths, boundary positions and near-wall discretization limit interpretation.

Case 02 execution state **numerically verified**.

Case 02 minus Case 03 yielded -0.18233 Pa in static drop, -0.07491 Pa in total-pressure loss and +8.137 percentage points in rightward flow share. These contrasts include the different cut areas and orientations.
Case 02 reached the native terminal checks at iteration 275.
Case 02 had 0.00629 L/min of right-cap reverse flow. Both domains had zero flagged cell volume at the −0.02 m/s screen. At the zero threshold, Case 02 had 0.591% of its volume with a negative projection. The local-axis definition and thresholds limit attribution to separation.

The final surface has 27,204 triangles in 1 region, 0 boundary edges, 0 non-manifold edges and 0 self-intersection pairs. Maximum sampled original-to-remeshed wall displacement was 0.278 mm.

Case 02 mesh contained 261,299 cells and 536,200 faces in 1 region(s). Maximum non-orthogonality was 68.51° and maximum skewness 2.791. Native quality acceptance was True.

The archived flow-6 mesh failed these native checks. ***Cells with small determinant (< 0.001) found, number of cells: 1 ***Faces with small interpolation weight (< 0.05) found, number of faces: 1 Failed 2 mesh checks.

The archived volume-retry-0.47 mesh failed these native checks. ***Cells with small determinant (< 0.001) found, number of cells: 1 ***Faces with small interpolation weight (< 0.05) found, number of faces: 1 Failed 2 mesh checks.

The archived surface-retry-0.65 surface was rejected during geometry preparation. Maximum sampled wall departure 0.366 mm exceeded the 0.35 mm surface gate.

Numerical verification is confined to the documented geometry, mesh, solver and conservation gates. The comparison has one case pair and retains discretization, segmentation and domain-cut sensitivity. Case-specific ventilation and clinical diagnosis would require independent physical or clinical evidence.
