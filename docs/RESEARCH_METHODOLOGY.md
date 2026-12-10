# Research methodology

## Motivation and question

This engineering prototype investigates: **How does CT-derived airway geometry influence simulated airflow distribution and pressure losses?** CT demonstrates image anatomy. Segmentation reconstructs an approximate lumen. CFD calculates a solution to chosen equations, geometry, material properties and boundary conditions. A numerical solution is not a direct measurement of patient physiology.

## Geometry and domain preparation

Phase 8–11 records AeroPath CT/label provenance, orientation, spacing, alignment, centreline and section audits. Case 03 is the accepted baseline. Case 02 was selected from already local data; Phase 20 records conservative fragment handling, registration checks and the comparable proximal cut. Phase 19 creates smooth prescribed narrowing maps on the Case 03 surface while retaining domain ports. Its 10, 20 and 30 mm lesion-length designs failed geometric feasibility and have no flow results.

## Meshing

Case 03 Phase 12–15 uses Gmsh tetrahedral volume meshes with a preserved accepted exterior surface on the refined mesh. Three meshes contain 23,250, 66,218 and 139,858 cells. `checkMesh` and project gates check connectivity, patches, determinant, interpolation weight, non-orthogonality, skewness and volume. Some Phase 19 variants required volume-sizing retries; rejected trials are retained. These differently generated meshes do not establish formal mesh independence.

## Solver and boundary conditions

The native dictionaries and archived reports are authoritative for each run. Case 03 uses OpenFOAM Foundation 14, steady incompressible flow, rigid no-slip walls, prescribed inlet flow and fixed outlet static pressure, constant density 1.204 kg/m³ and dynamic viscosity 1.81e-5 Pa·s. The refined 6 L/min mesh-sensitivity case has identical solver settings and boundary conditions across its three meshes. The model uses prescribed engineering boundary conditions; patient-specific physiological conditions have not been established.

The existing Phase 17 uncertainty report contains two one-factor exploratory perturbations at 6 L/min: a center-weighted inlet profile and a +0.050 Pa right-outlet pressure perturbation. These are numerical sensitivity probes, not measured patient variations or physiological ranges. See `reports/phase16-18/case03-uncertainty.md` for exact configurations and measured effects. They show that imposed boundaries affect computed results; they do not establish a patient-specific boundary model.

## Numerical methods and measurements

The Phase 1 straight-pipe benchmark solves steady laminar incompressible flow and compares interior-plane static pressure with Hagen–Poiseuille. Phase 12–15 and 19–20 use the saved OpenFOAM fields and project analysis routines for static pressure drop, total-pressure loss, velocity sections, outlet flux split, residual/convergence status and mass imbalance. Pressure quantities are not interchangeable: static drop uses area-weighted static pressure at specified planes; total-pressure loss includes the reported velocity contribution at the documented stations. WSS is a first-cell wall-gradient proxy, not a wall-resolved measurement.

## Experiments and verification

- **Analytical numerical verification:** Phase 1 reference is 0.217200 Pa; coarse, medium and fine errors are 1.99%, 0.96% and 0.53%. This checks implementation against an ideal straight-pipe solution, not complex anatomical geometry or physical measurements.
- **Mesh sensitivity:** Case 03 at 6 L/min: coarse/fine/refined static drops 0.222309/0.239642/0.243842 Pa; total losses 0.120206/0.126556/0.125312 Pa. Static changes diminish; total loss is non-monotonic. A formal GCI is not justified by this mesh family and observed behavior.
- **Flow sweep:** baseline and 50% concentric Case 03 at 3, 6, 9 L/min; eccentric at 3 and 6 L/min. Eccentric 9 L/min failed steady convergence and is excluded from successful comparisons.
- **Controlled geometry:** 25%, 50%, 65% concentric and matched-area 50% eccentric modifications. At 6 L/min static drop rises with severity. Similar sampled throat areas can give differing results for the concentric/eccentric pair.
- **Multi-case:** one accepted Case 02 vs Case 03 comparison at 6 L/min. Two cases do not support cohort or population conclusions.
- **External numerical benchmark:** the 2017 trachea CFD dataset reproduction is documented separately; it is numerical comparison to published CFD, not experimental validation.

Solver residuals, terminal status, mesh gates, flux balance and artifact digests are recorded in phase reports, native outputs and manifests. Numerical verification, external numerical benchmarking and physical validation are separate categories. Mylavarapu et al. (2009) reports experimental validation methodology at 200 L/min; those results are not directly compared with this project's 3–9 L/min simulations.

## Interpretation, assumptions and limitations

Within the modeled conditions, imposed narrowing increases computed pressure loss, and a matched-area shape pair shows different computed outlet distributions and pressure. Geometry alone does not determine functional behavior: boundary conditions, wall assumptions, fluid properties, domain cuts, branches, transient effects and numerical resolution matter. CT-derived surfaces are not validated physiology. Steady particle traces are not transient breathing. Rigid walls and specified flow/pressure conditions are engineering assumptions. Mesh independence, clinically meaningful correlation, diagnostic performance and clinical utility have not been demonstrated.

Future work requires independently measured pressures and flow distributions in matched geometries, justified boundary-condition sensitivity, refined near-wall meshes, transient modeling where warranted, and a larger ethically governed cohort with appropriate permissions. No clinical conclusions follow from the present prototype.
