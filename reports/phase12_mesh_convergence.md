# Phase 12 · Case 03 mesh convergence

The three 6 L/min cases use byte-identical boundary conditions, air properties, solver controls and schemes. Density is 1.204 kg/m³ and dynamic viscosity is 1.81e-5 Pa·s. The coarse and fine meshes share cut planes and have independently remeshed surfaces. Their enclosed volumes are 3482.563 and 3484.546 mm³. The refined mesh preserves the fine exterior triangles exactly. The Gmsh interior size fields were divided by 1.42 relative to the fine case. The realized spacing uses h = (domain volume / cell count)^(1/3).

| Resolution | Cells | h (mm) | Static drop (Pa) | Total loss (Pa) | Peak speed (m/s) | Volume mean speed (m/s) | Right split (%) | Iterations | Mass imbalance (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| coarse | 23250 | 0.53108 | 0.222309 | 0.120206 | 0.84954 | 0.53015 | 48.75880 | 103 | 3.859e-08 |
| fine | 66218 | 0.37473 | 0.239642 | 0.126556 | 0.84860 | 0.52751 | 48.79036 | 131 | 2.327e-09 |
| refined | 139858 | 0.29207 | 0.243842 | 0.125312 | 0.84685 | 0.52496 | 48.84312 | 182 | 4.34e-08 |

| Comparison | h ratio | Δ static drop (%) | Δ peak speed (%) | Δ mean speed (%) | Δ right share (pp) | Δ wall proxy mean (%) | Δ wall proxy max (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Coarse to fine | 1.4172 | 7.7971 | -0.1102 | -0.4980 | 0.0316 | 8.4082 | 38.8168 |
| Fine to refined | 1.2830 | 1.7526 | -0.2070 | -0.4829 | 0.0528 | 1.0416 | -0.0443 |

The refined mesh passed full OpenFOAM 14 checks with 290,382 faces and one connected region. Minimum cell volume was 5.097e-14 m³, maximum aspect ratio 16.58, maximum non-orthogonality 66.19°, and maximum skewness 2.26. Boundary transition cells retain a spread of sizes. Their geometry and low face weights deserve attention for near-wall gradient estimates. The native logs include interpolation weights, determinant and volume ratio. Initial failure messages: ['***Cells with small determinant (< 0.001) found, number of cells: 274', 'Failed 1 mesh checks.']. Conditioning preserved the surface and patch naming. Patch faces were inlet 4,074, outlet_right 1,523, outlet_left 1,622, wall 14,113.

The smallest cell touches outlet_left. Its centre is (11.886, 141.632, 136.238) RAS mm. The initial mesh, the conditioning record and the accepted check logs are archived together.

The static pressure-drop changes decrease as cell count rises. Total loss changes direction across the three grids. A Grid Convergence Index would require a more consistent refinement family. The original coarse and fine surfaces differ, the exterior stays fixed between fine and refined, and the realized h ratios differ. Each solver converged and conserved mass under these prescribed engineering conditions. Physical validation remains open.
