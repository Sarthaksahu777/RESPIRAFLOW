# Phase 6 · AeroPath Case 01 airway CFD feasibility

**Outcome.** A closed airway surface passed the geometry checks, but every volume mesh failed at least one acceptance criterion. OpenFOAM reached non-finite residuals during the diagnostic. No valid pressure drop, velocity distribution, resistance or terminal mass balance is available.

## Provenance and scope

Preflight found a clean `main` at Phase 5 commit `4ea5044`, matching the local `origin/main` tracking ref. Phase 6 uses the local `AeroPath_Airway_Case01_repaired.stl` as the primary geometry with the original CT, airway and lung NIfTI files as spatial references. The repaired STL matched the accepted Phase 5 SHA-256. Each run records input hashes before and after execution. All derivatives and native tool logs are stored under `results/`. [Phase 4–5 checkpoint](../../RespiraFlow_PROGRESS_PHASE_4-5.md) · [Phase 5 repair](../phase5/aeropath_case01_geometry_repair.md) · [AeroPath dataset and CC BY 4.0 licence](https://zenodo.org/records/10069289)

The contrast-enhanced chest CT and both supplied annotations share a 512 × 512 × 767 voxel grid at 0.684 × 0.684 × 0.500 mm. The LPS origin is (−173.658, −334.658, −428.500) mm. The axes point left, posterior and superior. The lung label was used for the affine check only. The original airway label has 451,530 foreground voxels. Four axial CT overlays at z = −115, −144, −180 and −205 mm showed that the main retained lumen tracks the annotated main air column, including the two inferior branches. At the two middle levels, the overlays also show where the lateral cut excludes labelled peripheral airways. This is a sampled spatial review. The small lateral structures and the four tunnels implied by the retained surface topology have no independent anatomical adjudication. [Local CT overlay](../../results/phase6-case01/ct-overlay.png)

## CFD domain

The repaired binary STL contains 311,152 triangles and spans X [−85.969, 97.108], Y [−215.201, −88.322] and Z [−316.234, −68.938] mm. The global CGAL triangle-pair test found **1,345 intersecting face pairs**. Native `surfaceCheck -checkSelfIntersection` flagged **897 locations**, using a different test and count. The full reconstructed tree is unsuitable as supplied for volume meshing.

The CFD derivative keeps z between −205.75 and −114.75 mm and x ≥ −31.00 mm. The upper cut is within a single tracheal lumen below the original superior termination. The lower cut retains the central split and reaches two distinct inferior lumens before further distal branching. In an axial-only pilot the retained component still self-intersected. The right lateral cut removes the affected distal region and leaves two discrete open contours. The designated lateral outlets use position-based names because branch-level anatomical identities were not established. The retained component encompasses the lower trachea, the central split, and selected proximal airway paths. The reduced extent isolates a computationally tractable region with unambiguous surface topology for the trial.

The driver splits intersected triangles at the three planes and merges coincident clipping vertices at eight-decimal-place millimetre precision. It keeps the largest edge-connected component containing a tracheal seed confirmed in the airway label. Five disconnected components after clipping had 13,497, 3,981, 1,456, 403 and 32 triangles and were discarded. Each boundary loop was triangulated in its clipping plane by constrained Delaunay triangulation. The wall received no smoothing, decimation or extension. Coordinates were multiplied by 0.001 for metres while preserving the LPS axes and origin. The resulting surface contains 92,183 wall triangles and 1,431 cap triangles, with 46,801 vertices and a signed volume of 58,928.94 mm³. Its bounds are X [−31.000, 17.969], Y [−191.792, −135.505] and Z [−205.750, −114.750] mm. The closed surface has consistent outward winding, one component, Euler characteristic −6, zero CGAL intersecting pairs, and zero OpenFOAM-reported intersections. The native surface audit identified skinny but nonzero-area triangles, with a minimum triangle quality of 1.09 × 10⁻⁷. Volume-cell quality was evaluated separately.

| Boundary | Cap centroid in LPS mm | Outward normal | Area (mm²) | Area-equivalent diameter (mm) |
| --- | --- | --- | ---: | ---: |
| `inlet` | (4.797, −172.420, −114.750) | +Z | 728.73 | 30.46 |
| `outlet_right_inferior` | (−20.616, −144.918, −205.750) | −Z | 161.82 | 14.35 |
| `outlet_left_inferior` | (8.586, −144.503, −205.750) | −Z | 215.22 | 16.55 |
| `outlet_right_lateral_inferior` | (−31.000, −151.582, −179.919) | −X | 299.62 | 19.53 |
| `outlet_right_lateral_superior` | (−31.000, −147.045, −143.340) | −X | 62.94 | 8.95 |

## Engineering flow condition

The patient-derived input is the lumen geometry. The flow condition is a prescribed **6.00 L/min** (1.000 × 10⁻⁴ m³/s) engineering inspiration case. OpenFOAM applies the inlet flow normal to the mesh inlet via `flowRateInletVelocity`, with zero normal gradient of kinematic pressure. All four outlet pressures are fixed to zero static gauge pressure. Outlet velocity uses `pressureInletOutletVelocity`, which permits local return flow. Flow sharing follows from the clipped geometry and equal-pressure boundary condition. Stationary, rigid walls use no slip and zero normal pressure gradient. No patient measurements informed these settings.

The case uses steady laminar, incompressible Newtonian air at 20 °C, with density 1.204 kg/m³, dynamic viscosity 1.81 × 10⁻⁵ Pa·s and kinematic viscosity 1.503322 × 10⁻⁵ m²/s. Body forces, energy transport and wall motion are omitted. The inlet surface area gives mean speed 0.137 m/s and area-equivalent Reynolds number about 278. At these nominal scales a steady laminar first trial is reasonable. The clipped asymmetric bifurcation and side branches can still separate or recirculate. The area-equivalent Reynolds number provides a scale estimate and cannot establish local stability.

The driver reuses the OpenFOAM 14 `foamRun` / `incompressibleFluid` settings from the benchmark. It uses SIMPLEC with one non-orthogonal correction, bounded linear-upwind convection, corrected diffusion, pressure relaxation 0.9 and momentum relaxation 0.8. The steady budget is 1,500 iterations, and pressure plus all velocity components must reach final initial residuals ≤ 10⁻⁷ with the solver reporting convergence. The Phase 4 eccentric runs passed terminal conservation checks while residuals stalled. Phase 6 therefore requires both residual and continuity checks, and iteration oscillation alone would not establish physical unsteadiness. [Phase 4 eccentric evidence](../phase4/report.md#d--eccentric-solver-investigation)

## Volume mesh and boundary transfer

**No volume mesh passed acceptance.** All tests used the same clipped and capped surface. Expanded inspection used `checkMesh -allTopology -allGeometry` with FoamWin OpenFOAM Foundation build `14-cf21a6baebd5`.

| Mesh | Cells | Max non-orthogonality | Max skewness | Outcome |
| --- | ---: | ---: | ---: | --- |
| Hex-dominant, nominal 1.2 mm wall cells | 17,999 | 64.35° | 2.10 | Lost the right-lateral superior outlet. Two quality checks failed, with 17 low-quality face-decomposition tets and 696 cells flagged as concave. |
| Hex-dominant, nominal 0.6 mm wall cells | 84,401 | 64.97° | 2.46 | Still lost the same outlet. Stricter snapping removed face-decomposition failures. The expanded check flagged 4,416 concave cells. |
| Surface-conforming Delaunay tetrahedra, default sizing | 1,002,601 | 90.00° | 28.27 | All five openings transferred. Six quality checks failed, including 2,502 cells with determinant below 0.001. |
| Surface-conforming Delaunay tetrahedra, 0.85–1.40 mm interior size targets | 254,109 | 90.00° | 42.18 | All five openings transferred. Six quality checks failed, including 2,874 cells with determinant below 0.001. Used only for the solver diagnostic. |

The hex cases used a 2.4 mm background, implicit snapping and no added boundary layers. Two earlier setup invocations stopped before volume meshing because the unnamed block boundary defaulted to `empty` and the compiled v14 mesher required `allowFreeStandingZoneFaces`. The successful meshing invocations corrected both dictionary entries. The smallest opening was still absent after halving nominal surface cell size.

The tetrahedral alternative used bundled Gmsh 4.15.2 to keep the input triangles, generate interior tetrahedra and export MSH 2.2 physical regions. Native `gmshToFoam` preserved the patch names. The driver assigned the imported wall its OpenFOAM wall type. The size-controlled trial switched off propagation of the surface mesh size into the interior and used 0.85–1.40 mm interior targets as a computational measure. These are mesher targets. Tiny boundary facets and adjacent volume cells remain. In this trial all cap face counts and areas matched their surface targets to rounding precision, and the single connected mesh volume matched the surface-derived 58,928.94 mm³. The minimum cell volume was 1.19 × 10⁻¹⁹ m³, maximum aspect ratio was 584,098, and 4,422 faces had non-orthogonality above 70°. The minimum surface edge was 2.67 × 10⁻⁵ mm on the wall next to the right-lateral cut around z = −142.5 mm. Exact boundary conformity carries such short edges and skinny facets into the tetrahedral decomposition. [Hex mesh checks, 1.2 mm](../../results/phase6-case01-03/checkMesh.log) · [Hex mesh checks, 0.6 mm](../../results/phase6-case01-04/checkMesh.log) · [Default tetra mesh checks](../../results/phase6-tet-pilot/checkMesh.log) · [Size-controlled tetra mesh checks](../../results/phase6-tet-size/checkMesh.log) · [OpenFOAM snappyHexMesh guide](https://doc.cfd.direct/openfoam/user-guide-v14/snappyhexmesh) · [Gmsh reference manual](https://gmsh.info/doc/texinfo/gmsh.html)

## Actual solver execution and conservation

Native `foamRun` loaded the 254,109-cell tetrahedral mesh and executed the stated steady laminar model. The five valid boundary transfers and positive cell volumes made a bounded diagnostic possible despite the failed quality checks. The diagnostic budget was 100 iterations and the stop condition was a non-finite residual. The initial diagnostic was terminated after divergence, before a terminal field write. The first non-finite pressure residual occurred at iteration 4. The maximum initial pressure residual remained near unity, three momentum component solves hit 1,000 linear iterations at iteration 4, and the native local continuity indicator grew by roughly twenty orders of magnitude from iteration 1 to 3.

| SIMPLE iteration | Maximum finite initial p residual | Maximum finite initial U residual | Native local continuity indicator | Native global continuity indicator |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1.0000 | 1.0000 | 6.279 × 10³ | 4.750 |
| 2 | 0.9999 | 0.7237 | 4.971 × 10¹¹ | −6.529 × 10⁵ |
| 3 | 0.9834 | 0.6320 | 1.765 × 10²⁴ | 4.135 × 10¹⁵ |
| 4 | Non-finite pressure correction | 0.4128 | Non-finite | Non-finite |

The native continuity indicators show divergence and do not supply a terminal patch mass balance. A finite terminal `phi` was unavailable, so inlet and outlet flux, wall leakage and mass imbalance could not be verified. For a valid terminal field, the driver would require a net imbalance of at most 0.5%, inlet flow within 0.01% of the prescribed value, wall flux magnitude at most 10⁻¹⁰ of inlet flow, summed absolute cell imbalance divided by inlet flow at most 10⁻⁵, net outflow on all outlet patches and return flow at most 5% of outward flux on each outlet. The last screen identifies sensitivity to the truncated pressure boundaries. [Actual solver log](../../results/phase6-tet-size/foamRun.log) · [Residual history](../../results/phase6-tet-size/residuals.csv) · [Continuity history](../../results/phase6-tet-size/continuity.csv) · [Verification record](../../results/phase6-tet-size/verification.json)

**Pressure drop, velocity distribution and resistance are unavailable.** The measurement code defines the static pressure drop as area-weighted inlet static gauge pressure minus the common outlet pressure, converts native kinematic pressure with density, and uses inlet flux to estimate Δp/Q. Its velocity summaries would use cell-centred speed magnitudes. All three outputs are gated on mesh acceptance, residual convergence and flux checks.

## Interpretation and limitations

This trial established a closed, globally checked surface and demonstrated the difficulty of transferring and solving its retained right-lateral pathways. Snapping lost one outlet at both tested resolutions; exact surface conformity kept the outlet at the cost of near-degenerate tetrahedra. The solver diverged on the poor-quality conforming mesh. The diagnostics leave the stability of physically resolved flow in this asymmetric anatomy undetermined. They provide no evidence for a turbulence model change, an unsteady model claim or a useful comparison of pressure and velocity.

The reduced geometry omits the more distal airway tree and retains narrow connections whose anatomical significance is unresolved. Equal pressures at the truncated outlets provide no distal impedance or measured branch flow. Other limitations include the steady inlet, rigid walls, CT segmentation and reconstruction uncertainty, a single case, and absence of a mesh-convergence study or independent pressure or flow measurements. Feasibility requires a surface representation with controlled minimum feature size at the cuts and documented agreement with the retained CT lumen, especially around the right-lateral superior path.

## Historical reproduction

The current Phase 6 command runs the revised proximal case. Review the four-outlet pilot using the saved native inputs, logs and verification records under `results/`. Those files belong to the original local workspace and are excluded from Git. The retained driver snapshot records the workflow and its exit codes. [Original driver snapshot](../../results/phase6-proximal-review/four_outlet_driver_snapshot.py)

The replay in `results/phase6-replay` matched the initial diagnostic's audited OFF geometry, both Gmsh mesh files and residual CSV byte for byte. It stopped at the first non-finite pressure residual during iteration 4, before writing that iteration's continuity line. [Replay verification](../../results/phase6-replay/verification.json) · [Replay solver log](../../results/phase6-replay/foamRun.log)

## Acceptance

- [x] Prepare the airway CFD surface and verify closure, winding and global intersections.
- [x] Document the inlet, outlet and wall boundaries.
- [x] Generate and inspect volume meshes.
- [x] Attempt actual OpenFOAM CFD.
- [x] Record residual and continuity evidence.
- [ ] Pass volume-mesh, convergence and terminal conservation checks.
- [ ] Extract valid pressure drop, velocity and resistance.
- [x] Complete the report and document the limitations.

**Overall disposition: failed CFD feasibility for the tested domain and meshing methods.** Source files were preserved. No commit, push or Phase 7 work was performed.
