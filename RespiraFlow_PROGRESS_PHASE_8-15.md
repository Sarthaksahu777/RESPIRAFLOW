# RespiraFlow Case 03 checkpoint · Phases 8–15

The existing Phase 8–11 package contains the three-port proximal geometry, original input hashes and two accepted native 6 L/min cases. Phase 12 reused the fine surface exactly and produced a 139,858-cell mesh. The initial determinant failure affected 274 cells. Boundary-preserving subdivision and a complete mesh replacement restored native acceptance without changing cap triangles or patches. The minimum-volume refined cell touches the left outlet.

| 6 L/min mesh | Cells | Static pressure drop (Pa) | Total-pressure loss (Pa) |
| --- | ---: | ---: | ---: |
| Coarse | 23,250 | 0.222309 | 0.120206 |
| Fine | 66,218 | 0.239642 | 0.126556 |
| Refined | 139,858 | 0.243842 | 0.125312 |

The static pressure increments were 7.80% and 1.75%. The coarse surface was discretized independently and the realized spacing ratios were 1.417 and 1.283. Formal spatial convergence remains open. The 3, 6 and 9 L/min runs passed solver and flux checks with zero outlet backflow. The refined 6 L/min result split 48.84% right and 51.16% left. Its axial reversal screen found no volume below −0.02 m/s. Wall gradients are first-cell diagnostics on tetrahedra without a dedicated wall-layer sequence. The steady solver and imposed outlet pressures represent the engineering comparison. Physiological validation remains open.

The existing exhibit now includes Case 03 anatomy, pressure and velocity scenes, a play/pause control for computed inlet-seeded trajectories, an archived flow-rate selector and the three-resolution comparison. The figure pack contains nine plots and the indexed anatomy reference. Native solver results, quantitative analysis, trajectories, figures and the exact artifact manifest are in results/case03-phase12-15. The web assets occupy 4.4 MB.

All 27 Python tests passed with the OpenFOAM integration test enabled. Six web integrity tests, the TypeScript and Vite production build, and the offline Chrome smoke test also passed. The smoke test exercised Case 03 flow and field selection, camera, playback and mobile fallback alongside the existing site. [Reproduction](README.md#reproduce-aeropath-case-03-phases-1215) · [Mesh report](reports/phase12_mesh_convergence.md) · [Analysis report](reports/phase13_advanced_cfd_analysis.md) · [Visualization report](reports/phase14_flow_visualization.md) · [Exhibit report](reports/phase15_exhibition_integration.md)

Phases 16–18 extend this checkpoint with [the final research report](reports/phase16-18/research-report.md), [the external benchmark audit](reports/phase16-18/benchmark-reproduction.md) and [the uncertainty analysis](reports/phase16-18/case03-uncertainty.md). Both new Case 03 sensitivity cases passed the original flow and convergence criteria. The numerical benchmark uses a different published geometry and cannot supply individual physiological validation.

The controlled narrowing and multi-case follow-up accepted ten Phase 19 flow runs and one additional Phase 20 solve. The eccentric 9 L/min run failed the steady convergence criterion. The surveyed proximal geometry ruled out the 10, 20 and 30 mm lesions. Case 02 passed on a 261,299-cell mesh at 6 L/min using the same engineering settings. The [Phase 19–20 execution checkpoint](reports/phase19_20_execution_checkpoint.md) records the accepted outputs, failures and reproduction commands.
