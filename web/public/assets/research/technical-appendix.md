# Technical appendix · Case 03

OpenFOAM Foundation 14 uses incompressible steady laminar flow with no-slip rigid walls. ρ = 1.204 kg/m³, μ = 1.81×10⁻⁵ Pa·s and ν = 1.50332e-05 m²/s. The volumetric inlet boundary normalizes the patch flow. Both outlet static gauge pressures are zero in the baseline. Native kinematic gauge pressure is converted to Pa with density. Native signed face flux gives terminal flow, including any backflow. The terminal convergence and conservation criteria are in the accepted Phase 8–11 evidence.

| Mesh | Cells | Faces | Min. volume (m³) | Max. aspect | Max. non-orth. (°) | Max. skew | Patch faces (in / right / left / wall) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| coarse | 23,250 | 51,264 | 6.136e-13 | 14.05 | 69.37 | 1.41 | 1581/748/709/6490 |
| fine | 66,218 | 143,102 | 5.097e-14 | 16.58 | 67.88 | 2.26 | 4074/1523/1622/14113 |
| refined | 139,858 | 290,382 | 5.097e-14 | 16.58 | 66.19 | 2.26 | 4074/1523/1622/14113 |

| Inlet (L/min) | Iterations | Static drop (Pa) | Total loss (Pa) | Peak speed (m/s) | Right (%) | Mass imbalance (%) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 215 | 0.085573 | 0.050007 | 0.45123 | 49.304 | 2.978e-08 |
| 6 | 182 | 0.243842 | 0.125312 | 0.84685 | 48.843 | 4.340e-08 |
| 9 | 170 | 0.459589 | 0.220040 | 1.23468 | 48.574 | 4.476e-08 |

The first-cell wall-gradient proxy uses tangential owner-cell velocity divided by wall-normal face-to-centre distance, multiplied by μ. It is a diagnostic on an unlayered tetrahedral mesh. The axial reversal diagnostic projects velocity onto approximate branch axes and groups connected flagged cells. Neither measurement establishes an experimental wall shear or recirculation map.

The original input, patch geometry, volume cells, raw field files and native logs are in the Phase 8–15 artifact manifests. The Phase 16–18 manifest adds the two perturbation cases, external benchmark trials and exhibit derivatives.
