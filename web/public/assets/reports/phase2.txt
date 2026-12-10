# Phase 2 · Idealised tracheal narrowing

Two native OpenFOAM solutions compare a normal cylindrical lumen with one cosine narrowing at fixed flow. **Passed all numerical checks.** The static pressure drop across the measurement interval was 0.051138 Pa for the normal case and 0.361103 Pa for the stenotic case (+606.14%).

## Geometry and operating point

Both rigid lumens are 200 mm long with circular cross-sections and a baseline internal diameter of 20 mm. The stenosis spans z = 0.090–0.110 m. With s the fractional distance along that interval, the radius is R₀ − (R₀ − Rₘᵢₙ) sin²(πs). The radius and its slope meet the straight wall continuously. At z = 0.100 m the radius is 0.00707107 m and the area is 50% of baseline. The measured mesh throat-to-upstream area ratio is 0.50000000. These dimensions define a synthetic test case.

Air is Newtonian and incompressible at the prescribed 20 °C, with density 1.204 kg/m³ and dynamic viscosity 1.81e-05 Pa·s. At Q = 1.57079633e-04 m³/s, the nominal upstream mean is 0.50 m/s and Re = 665.19. The nominal mean at the narrowed throat is 1.00 m/s with hydraulic diameter 0.01414214 m and local Re = 940.73. A steady laminar calculation provides a controlled comparison at this operating point. The post-throat adverse pressure gradient and shear layer can support flow instability. Reynolds numbers alone do not establish steady laminar behaviour in a constriction, and a converged steady solution does not establish flow stability. [Griffith et al., experimental and numerical stenosis study](https://eng.monash.edu/lbe/Publications/2010/GrifThomLewHour_JFM2010_conv_inst_sten_flow.pdf#page=2)

Both cases use the Phase 1 boundary conditions. A fully developed parabolic profile is quadrature-averaged over the inlet faces and rescaled to the specified Q on the faceted mesh. The outlet fixes static gauge pressure at 0 Pa and uses zero normal velocity gradient. The stationary wall imposes no slip. Pressure has zero normal gradient at the inlet and wall.

## Mesh, solver and measurements

The Phase 1 five-block hexahedral O-grid uses circular arcs at the ends and 11/6/200 core-side, outer-radial and axial subdivisions. The paired grids have 1 mm axial spacing and 20 layers in the narrowing interval. The stenotic points are radially scaled on every z station using the cosine radius; axial interpolation between mesh stations is piecewise linear. Checks confirmed identical connectivity, matching coordinates outside the narrowing and identical solver and boundary dictionaries. Full topology and geometry checks passed with `checkMesh`.

`foamRun` (14-cf21a6baebd5) uses steady laminar `incompressibleFluid`, SIMPLEC, a momentum predictor and one non-orthogonal correction. It retains bounded linear-upwind convection, Gauss linear gradients and corrected diffusion. Pressure uses DIC-PCG and velocity uses symmetric Gauss–Seidel, with absolute tolerance 10⁻¹¹, relative tolerance 0.01 and final relative tolerance 0. Relaxation is 0.9 for pressure and 0.8 for momentum. Acceptance requires an explicit convergence stop, matching written iteration and initial residuals at or below 1e-07. The cap is 2,000 iterations and the mass imbalance limit is 0.5%.

The primary Δp is the difference in area-weighted static gauge pressure at z = 0.070 and 0.140 m, spanning 0.070 m inside the domain. It includes local pressure recovery and applies to this interval. Cell pressures are converted from kinematic to static gauge pressure by multiplying by density. Face pressure and velocity are interpolated along z using distances to adjacent cell centroids. Native signed face flux gives Q and plane mean axial velocity (Q divided by mesh area). Resistance is Δp divided by inlet Q at this operating point. Peak speed is the largest magnitude of the internal cell-centre velocities. The throat peak uses interpolated face values. Profiles at z = 0.070, 0.100 and 0.140 m plot each face sample against its radius. Inlet and outlet mass flows are positive through-flow magnitudes and imbalance is 100 × |ṁout − ṁin| / ṁin.

## Comparison

| Measurement | Normal | Stenotic | Change | Relative change |
|---|---:|---:|---:|---:|
| Inlet flow (m³/s) | 0.00015707963 | 0.00015707963 | — | — |
| Outlet flow (m³/s) | 0.00015707963 | 0.00015707963 | — | — |
| Upstream plane gauge pressure (Pa) | 0.094992324 | 0.29407873 | +0.1991 | — |
| Downstream plane gauge pressure (Pa) | 0.043854613 | -0.067024082 | -0.1109 | — |
| Plane-to-plane pressure drop (Pa) | 0.051137711 | 0.36110281 | +0.31 | +606.138% |
| Estimated resistance (Pa·s/m³) | 325.55278 | 2298.8519 | +1973 | +606.138% |
| Maximum cell-centre speed (m/s) | 0.99977941 | 1.3111815 | +0.3114 | +31.147% |
| Upstream mean axial velocity (m/s) | 0.50170336 | 0.50170336 | — | — |
| Throat mean axial velocity (m/s) | 0.50170336 | 1.0034067 | +0.5017 | +100.000% |
| Throat peak sampled speed (m/s) | 0.99938238 | 1.2609926 | +0.2616 | +26.177% |
| Inlet mass flow (kg/s) | 0.00018912388 | 0.00018912388 | — | — |
| Outlet mass flow (kg/s) | 0.00018912388 | 0.00018912388 | — | — |
| Inlet–outlet mass imbalance (%) | 1.3113749e-09 | 7.8858154e-12 | — | — |
| Mesh cell count | 77000 | 77000 | — | — |
| Solver convergence | Pass | Pass | — | — |
| Written steady iteration | 163 | 177 | — | — |

Changes are stenotic minus normal, with percentages relative to the normal value. Gauge pressure differences are reported in Pa. Hagen–Poiseuille gives 0.050680 Pa over the normal measurement interval. The normal CFD value differs by +0.903%.

The stenotic case reached its lowest area-mean static gauge pressure of -0.1894 Pa at z = 0.103 m. At the downstream measurement plane it was -0.0670 Pa, referenced to the prescribed outlet pressure. This axial variation makes the pressure drop sensitive to the chosen measurement interval. The minimum cell-centre axial velocity in the stenotic case was -0.0698 m/s. Local reverse flow in a steady solution does not establish the size or persistence of a recirculation zone. The longitudinal plots show cell-centred fields in the mesh cut at y = 0, using the same colour scale within each field.

| Case | Mesh points | Max aspect ratio | Max non-orthogonality | Max skewness | Min cell volume (m³) | Largest final initial residual | Max interior plane flow error |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal | 82,008 | 2.728 | 28.597° | 0.897 | 4.57e-10 | 9.09e-08 | 1.32e-09% |
| Stenotic | 82,008 | 3.488 | 31.740° | 0.897 | 2.31e-10 | 9.8e-08 | 1.34e-10% |

- [Nominal geometry](geometry.png)
- [Matched mesh detail near the stenosis](mesh.png)
- [Axial pressure and longitudinal pressure fields](pressure.png)
- [Longitudinal velocity magnitude](velocity.png)
- [Axial velocity profiles at the three measurement planes](profiles.png)
- [Pressure drop between the primary planes](pressure-drop.png)

## Reproduction and scope

The Phase 2 instructions in the repository README give the run command. The output directory contains `config.json`, `environment.json`, `verification.json` and `comparison.csv`. Each case retains the dictionaries, native mesh and solution, original logs, residuals, axial measurements, three cross-sectional profiles and midplane cell data. The run used Python 3.12.10, NumPy 2.2.6 and Matplotlib 3.10.3 on Windows-11-10.0.26200-SP0. The stenotic `blockMeshDict` describes the straight template. The driver applies the radial mapping before `checkMesh`.

The circular synthetic lumen, rigid wall, fixed inflow and pressure outlet represent one controlled operating point. The steady laminar model omits breathing transients and does not assess transition. The finite outlet distance can affect the downstream pressure and velocity. The wall mesh is faceted, and a single resolution per geometry leaves discretisation uncertainty unquantified. Independent physical measurements were unavailable for validation. The results do not establish clinical severity or predict patient airflow.
