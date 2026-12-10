# Phase 13 · Advanced CFD analysis

The patch location is its actual planar cap. Static gauge pressure in Pa equals the native kinematic pressure multiplied by density. The area-weighted means use written outlet pressure and owner-cell inlet pressure under the zero-gradient condition. Total pressure is p + ρ|U|²/2 with the written patch velocities. The positive through-flow weights are inward on the inlet and outward on each outlet, and the combined outlet reference uses the net outlet flows.

| Refined 6 L/min patch | Static gauge (Pa) | Through-flow total (Pa) | Outward flow (L/min) | Mean speed (m/s) | Reversed flow (L/min) |
| --- | ---: | ---: | ---: | ---: | ---: |
| inlet | 0.243842 | 0.415526 | -6.0000000 | 0.53403 | 0 |
| outlet_right | 0.000000 | 0.275094 | 2.9305875 | 0.56771 | 0 |
| outlet_left | 0.000000 | 0.304651 | 3.0694125 | 0.60161 | 0 |

Static drops to the right and left are 0.243842 and 0.243842 Pa. Total-pressure losses to the right and left are 0.140432 and 0.110875 Pa. The combined total-pressure loss is 0.125312 Pa.

| Cap | Area (mm²) | Area centroid (RAS mm) | Outward normal (RAS) |
| --- | ---: | --- | --- |
| inlet | 187.255 | 22.018, 151.717, 153.332 | 0.149402, 0.329015, 0.932431 |
| outlet_right | 86.388 | 32.238, 147.105, 139.405 | 0.664349, -0.226578, -0.712252 |
| outlet_left | 85.533 | 8.698, 145.477, 138.233 | -0.690996, -0.213751, -0.690532 |


The axial reversal screen uses the inward tracheal axis upstream of the carinal plane and the nearer of two outward bronchial rays downstream. It counts cell volume at thresholds 0, −0.02 and −0.05 m/s. Adjacent flagged cells are grouped by shared mesh faces and screened for wall contact. The refined case reverse-volume percentages were {'0.0': 8.3625982604095e-05, '0.02': 0.0, '0.05': 0.0}. The direction assignment is approximate near the junction. Axial reversal indicates candidates and cannot establish closed recirculation or separation by itself.

The wall-gradient diagnostic approximates tangential shear as μ|U_t|/d, with d the wall-normal distance from face to owner cell centre. Its area mean is 0.02362 Pa and its maximum is 0.26124 Pa. Near-wall centre distances in mm are [0.0028746057276211393, 0.1320942579496792, 0.2590003013975426] (minimum, median, maximum). The unlayered tetrahedral wall mesh and grid sensitivity of the maxima limit the diagnostic. The face distribution is exported for research inspection and does not establish a resolved or clinically meaningful wall shear stress field.

| Prescribed inlet (L/min) | Inlet Re | Static pressure drop (Pa) | Peak speed (m/s) | Right split (%) | Iterations | Mass imbalance (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 274.3 | 0.085573 | 0.45123 | 49.3037 | 215 | 2.978e-08 |
| 6 | 548.5 | 0.243842 | 0.84685 | 48.8431 | 182 | 4.34e-08 |
| 9 | 822.8 | 0.459589 | 1.23468 | 48.5736 | 170 | 4.476e-08 |

All sweep settings use the same mesh and equal outlet gauge pressure. The recorded bulk Reynolds range supports an initial steady laminar comparison. The short domain and bifurcation can still introduce local flow structures, and the model does not assess transition or time-dependent breathing. Outlet impedance and measured patient flow and pressure remain unavailable.
