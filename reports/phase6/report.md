# Phase 6 · Simplified AeroPath Case 01 airway CFD

**Outcome.** The revised three-opening domain passed the geometry and mesh checks. The native steady solver converged and met the flux criteria. At the prescribed 6 L/min, the static pressure drop was 0.08202 Pa and peak cell-centred speed was 0.4130 m/s.

## Scope and provenance

The revised domain uses the upper trachea, carina and proximal right and left main bronchi from AeroPath Case 01. Git preflight verified Phase 5 at commit `4ea50441290d9d68efc332f2b64396d9768ba9d8`. The source is the accepted `AeroPath_Airway_Case01_repaired.stl` in `local_data/phase5_demo/aeropath_case_01/`, checked against the Phase 5 SHA-256. The original CT and airway annotation determine the anatomical interpretation and physical grid. Input digests are recorded before and after execution. [Phase 4–5 checkpoint](../../RespiraFlow_PROGRESS_PHASE_4-5.md) · [Phase 5 repair](../phase5/aeropath_case01_geometry_repair.md) · [AeroPath dataset and licence](https://zenodo.org/records/10069289)

The CT and annotation share a 512 × 512 × 767 grid with spacing 0.684 × 0.684 × 0.500 mm and LPS origin (−173.658, −334.658, −428.500) mm. Increasing X points left, Y posterior and Z superior. The prior four-outlet pilot found 1,345 intersecting triangle pairs on the full source surface, lost one opening during hex meshing and diverged on a tetrahedral diagnostic mesh. Those records remain available separately. [Four-outlet pilot](four_outlet_pilot.md)

## Anatomical cuts and surface preparation

Coronal CT and annotation review located the central bifurcation and the proximal right upper-lobe takeoff. The oblique right plane crosses the main bronchial lumen before the right upper-lobe takeoff. The left cut crosses the descending left main bronchus before its next major division. The tracheal plane crosses a single upper tracheal lumen below the superior termination of the STL. The normals follow the approximate local airway directions seen on the annotation. Oblique CT overlays through the final plane locations show a single annotated lumen on each cut ring. [Coronal planning review](../../results/phase6-proximal-review/carina.png) · [CT cut-plane review](../../results/phase6-proximal-run/cut-plane-review.png)

For each plane the driver retains the half-space opposite its outward normal. It clips the Phase 5 STL directly in LPS millimetres and keeps the 77,065-face edge-connected wall containing the three cut rings. It discards eight disconnected fragments outside the retained proximal path. The clipped wall has consistent winding, exactly three simple loops and zero CGAL intersections. Its Euler characteristic is −3. Capping the same topology produces Euler characteristic 0, corresponding to one retained handle whose anatomical significance is uncertain.

Five iterations of CGAL isotropic remeshing at a 0.50 mm target removed the short clipping facets and preserved wall topology. In preliminary surface preparation a 0.72 mm target produced five localized intersecting face pairs near LPS (−3.4, −138.8, −186) mm. Refining the edge target resolved these intersections. Gmsh used planar frontal-Delaunay triangulation with each remeshed rim segment fixed, then the driver oriented all caps outward. Caps and wall were combined and scaled by 0.001 to SI metres without changing the LPS origin or orientation. The 112,626-facet closed surface has one component, zero degenerate or duplicate facets and zero self-intersections in CGAL and native OpenFOAM.

The surface tolerance is 0.50 mm in both directions, measured from each sampled surface to the nearest triangle on the other. Samples comprise all wall vertices, edge midpoints and triangle centroids. Maximum distances were 0.356 mm from clipped to remeshed and 0.175 mm in reverse. The corresponding 95th percentiles were 0.0089 mm and 0.0067 mm. Cap areas changed by at most 0.030% against the clipped rims. The minimum edge on the completed surface was 0.0852 mm. The finite sampling is a comparison of the two surfaces at the stated points. [Geometry audit](../../results/phase6-proximal-run/geometry.json) · [Native surface check](../../results/phase6-proximal-run/surfaceCheck.log) · [CGAL remeshing](https://doc.cgal.org/latest/Polygon_mesh_processing/index.html)

| Boundary | Plane point in LPS mm | Outward unit normal | Cap area (mm²) | Area-equivalent diameter (mm) |
| --- | --- | --- | ---: | ---: |
| Tracheal inlet | (4, −172, −116) | (0.200, −0.608, 0.768) | 514.25 | 25.59 |
| Right main bronchus | (−19, −147, −191) | (−0.799, 0.040, −0.600) | 235.45 | 17.31 |
| Left main bronchus | (10, −144, −208) | (0.441, 0.100, −0.892) | 187.77 | 15.46 |

## Volume mesh

Gmsh 4.15.2 used HXT to generate the initial 189,126-tetrahedron mesh with 0.72–1.45 mm size targets and the audited triangles held fixed as the boundary. The domain was one mesh region with positive volumes and all three openings. OpenFOAM's `checkMesh -allTopology -allGeometry` found 470 cells below the 0.001 determinant limit and 15 faces below the 0.05 interpolation-weight limit. An independent reconstruction of the tests reproduced those counts. Of the 470 failing cells, 469 had only two internal faces, which leaves the internal face area tensor rank deficient in three dimensions. An offline centroid-only subdivision trial reduced the initial structural failures and created new poor-quality cells. It was rejected before any CFD. [Initial mesh inspection](../../results/phase6-proximal-run/checkMesh.log) · [Initial solver gate](../../results/phase6-proximal-run/verification.json) · [OpenFOAM determinant implementation](https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-14/master/src/meshCheck/primitiveMeshCheck/primitiveMeshCheck.C)

The applied correction subdivided 482 selected tetrahedra around interior points chosen to improve determinants and interpolation weights. Two neighboring pairs near the thin anterior carinal feature were merged into convex six-face cells. The correction left all exterior nodes, faces and patch labels fixed and produced 190,570 cells in one connected region. The native check reported `Mesh OK.` with positive volumes from 7.15 × 10⁻¹⁴ to 3.70 × 10⁻⁹ m³, maximum aspect ratio 19.00, maximum skewness 3.82, minimum determinant 0.001534 and minimum face interpolation weight 0.05074. Average non-orthogonality was 24.98°, with a maximum of 76.63° and 189 faces above 70°. Those faces passed OpenFOAM's mandatory non-orthogonality check. All three openings preserve the audited face counts, centroids and areas to numerical precision. The computed domain volume is 54,771.53 mm³. [Corrected mesh inspection](../../results/phase6-proximal-corrected/checkMesh.log) · [Boundary transfer](../../results/phase6-proximal-corrected/mesh.json)

## Engineering condition and acceptance

The prescribed inspiration condition is **6.00 L/min** or 1.000 × 10⁻⁴ m³/s of steady incompressible Newtonian air at an assumed 20 °C. Density is 1.204 kg/m³, dynamic viscosity is 1.81 × 10⁻⁵ Pa·s and kinematic viscosity is 1.50332 × 10⁻⁵ m²/s. The inlet uses `flowRateInletVelocity` normal to the cap and zero normal pressure gradient. Both outlets are fixed at zero static gauge pressure and use `pressureInletOutletVelocity`, which permits local return flow. The flow split follows from the model and truncation conditions. Walls are rigid and stationary with no slip and zero normal pressure gradient. The CT supplies geometry. The flow rate and pressures are engineering assumptions.

The area-equivalent inlet speed is 0.194 m/s and the inlet Reynolds number is about 331. Assigning the entire inlet flow to either outlet would place its nominal bulk Reynolds number below 550. These bulk scales support an initial steady laminar model. They give limited information about local recirculation at an asymmetric carina. Phase 4's eccentric case showed that conservation alone can coexist with a stalled steady solve. [Phase 4 eccentric diagnostic](../phase4/eccentric_relaxation_diagnostic.md)

FoamWin OpenFOAM Foundation 14, build `14-cf21a6baebd5`, runs `foamRun` with `incompressibleFluid`, SIMPLEC, one non-orthogonal correction, bounded linear-upwind convection and corrected diffusion. The inherited pressure and velocity relaxation factors are 0.9 and 0.8. The residual screen requires native steady convergence and all four final initial residuals ≤ 10⁻⁷. The prescribed-flow screen is 0.01%. Net mass imbalance must be ≤ 0.5%, the sum of absolute wall-face flux must be ≤ 10⁻¹⁰ of inlet flow, and the summed absolute cell imbalance must be ≤ 10⁻⁵ of inlet flow. Both outlets must have positive net flow, and reverse flux must be ≤ 5% of outward flux at each.

## Solver and conservation

The accepted corrected mesh converged in **199 SIMPLE iterations** in about 201 seconds of wall time. Maximum final initial residuals were 9.47 × 10⁻⁸ for pressure, 7.70 × 10⁻⁸ for Ux, 5.12 × 10⁻⁸ for Uy and 4.77 × 10⁻⁸ for Uz. The final native sum-local continuity indicator was 1.53 × 10⁻⁸. The first solver run on the accepted mesh met the numerical criteria without a solver adjustment. [Native solver log](../../results/phase6-proximal-corrected/foamRun.log) · [Residuals](../../results/phase6-proximal-corrected/residuals.csv) · [Continuity history](../../results/phase6-proximal-corrected/continuity.csv)

Mass conservation was evaluated from every face in the terminal native `phi` field. Inlet mass flow was 1.204000000 × 10⁻⁴ kg/s and total outlet mass flow was 1.203999999 × 10⁻⁴ kg/s. Net imbalance was 9.81 × 10⁻⁸% of inlet flow. The inlet matched the target to numerical precision, the wall flux was zero and neither outlet had reverse face flux. The sum of absolute cell imbalance relative to inlet flow was 8.36 × 10⁻⁹, with maximum absolute cell imbalance 9.28 × 10⁻¹⁶ m³/s. [Verification JSON with signed patch fluxes](../../results/phase6-proximal-corrected/verification.json)

## Pressure and velocity

Area-weighted static gauge pressure was **0.08202 Pa at the inlet** and **0 Pa at both outlets**. The resulting inlet-to-outlet static pressure drop was **0.08202 Pa**, with Δp/Q of **820.2 Pa·s/m³** at this operating point. The outlet reference is the flow-weighted mean of the two outlet patch pressures, which are equal here. The inlet pressure uses face-area weighting with zero-gradient boundary values. The conversion from OpenFOAM's kinematic pressure multiplies by density.

Right outlet flow was **3.5929 L/min (59.88%)** and left outlet flow was **2.4071 L/min (40.12%)**. The area-equivalent terminal Reynolds numbers were 331 at the inlet, 293 at the right cap and 220 at the left cap. Peak cell-centred speed was **0.4130 m/s**, in the proximal right bronchial segment at LPS (−14.266, −142.791, −196.528) mm. Cell-centred speed had a median of 0.0693 m/s and a 95th percentile of 0.2978 m/s. The internal static gauge pressure ranged from −0.0226 to 0.4613 Pa. Its local extrema are sensitive to the mesh and the truncated boundaries. [Native field directory](../../results/phase6-proximal-corrected/199/) · [Cell centres, pressure and velocity arrays](../../results/phase6-proximal-corrected/converged-fields.npz)

![Static pressure and speed at cell centres in a 2 mm oblique band through the proximal airway](../../results/phase6-proximal-corrected/field-slice.png)

The pressure and speed panels plot cell centres within a ±1 mm posterior-coordinate band around the oblique plane y = −148 − 0.30(z + 190) in LPS millimetres. Colour ranges show the band values. The native fields include the full 3D solution.

## Limitations

The study verifies one laminar engineering simulation on a single mesh. No measured airflow, pressure, branch split or respiratory timing was available for physiological validation. Equal outlet pressures omit distal bronchial impedance, so the branch split describes this proximal model under its specified boundary conditions. The simplified domain retains an unresolved small topological handle near the carina, and rigid walls and the steady velocity inlet omit wall motion and the breathing cycle. The retained geometry, pressure estimate and local peak have no mesh-convergence or segmentation-sensitivity assessment in this experiment.

## Reproduction

Use the existing Python and FoamWin 14 environment from the [Windows setup in the README](../../README.md#run-on-windows-powershell). Select fresh output directories. Gmsh 4.15.2 is bundled with the existing runtime. The commands produce the initial mesh, then apply the correction and run the solver only after native mesh acceptance.

```powershell
.\.venv\Scripts\python.exe -m pip install -r configs/phase6-requirements.txt
.\.venv\Scripts\python.exe -m respiraflow.phase6 --output results/phase6-proximal-reproduce
.\.venv\Scripts\python.exe -m respiraflow.phase6 --condition-from results/phase6-proximal-reproduce --output results/phase6-proximal-reproduce-corrected
```

The first command that runs Phase 6 exits with code 2 for the recorded mesh-quality rejection. The correction checks the SHA-256 of the initial MSH2 file because its four merge cell indices and additional split index refer to that mesh's ordering. The correction module reproduced all five native `polyMesh` files byte for byte from the saved initial mesh. The accepted case retains the solver dictionaries, audited patch measurements, raw histories, native fields and input digests. The correction is specific to this Case 01 mesh. Links into `results/` refer to generated local evidence outside Git. [Initial MSH2 artifact](../../results/phase6-proximal-run/airway.msh) · [Correction record](../../results/phase6-proximal-corrected/conditioning.json)

**Acceptance.** The revised three-opening surface, full mesh quality, actual solver convergence, terminal conservation and gated field extraction all passed. The four-outlet pilot and the rejected initial mesh remain available for review.
