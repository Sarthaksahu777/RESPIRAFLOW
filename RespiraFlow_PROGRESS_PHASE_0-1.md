# RespiraFlow Phase 0–1 completion checkpoint

**2 December 2026**

## Completion status and evidence

**Phase 0 engineering setup is complete.** The Windows runtime, Python environment, repository, benchmark protocol and acceptance criteria are in place. The proposal and overview contain starting references. The phase plan also lists a literature matrix as a deliverable, and no standalone matrix was found in this checkout. Its completion and any external supervisor sign-off remain unverified.

**Phase 1 implementation and numerical verification are complete.** All three saved OpenFOAM cases passed the mesh checks and all nine numerical acceptance checks. This checkpoint inspected the saved dictionaries, output tables and logs and reran the nine automated tests, including the short coarse integration test. The complete three-mesh study and the timing comparison were reviewed from saved run evidence. Phase 2 has not begun in this checkout.

## Windows environment

The recorded run used Windows 11 AMD64 build 26200, Python 3.12.10, pip 25.0.1, Git 2.56.1.windows.1, NumPy 2.2.6 and Matplotlib 3.10.3. It used the workspace-local portable FoamWin win.9 native Windows port of OpenFOAM Foundation 14, solver build `14-cf21a6baebd5`. The archive checksum and setup are recorded in the environment assessment. The documented PowerShell environment assignments load serial OpenFOAM in the current process and address the observed launcher execution-policy restriction. [Environment assessment](docs/phase1_environment.md) · [Run instructions](README.md)

## Physical model and solver

The synthetic rigid circular pipe has an internal diameter of 0.020 m and length of 0.50 m along +z. Air at the prescribed 20 °C uses constant density 1.204 kg/m³ and dynamic viscosity 1.81 × 10⁻⁵ Pa·s. The nominal mean speed is 0.50 m/s and Re = 665.19. The steady incompressible Newtonian model without body forces satisfies ∇·u = 0 and ρ(u·∇)u = −∇p + μ∇²u.

The inlet velocity follows the parabola 2U(1 − r²/R²), averaged over each face and scaled to the nominal flow of 1.57079633 × 10⁻⁴ m³/s. The stationary wall is no-slip. The outlet prescribes 0 Pa static gauge pressure and zero normal velocity gradient. Inlet and wall pressure gradients are zero in the normal direction.

`foamRun` uses the steady laminar `incompressibleFluid` module, SIMPLEC with a momentum predictor and one non-orthogonal correction, bounded linear-upwind momentum convection, Gauss linear gradients and interpolation, and corrected diffusion. Pressure uses PCG with DIC preconditioning and velocity uses symmetric Gauss–Seidel smoothing. Absolute linear tolerances are 10⁻¹¹, with relative tolerance 0.01 and 0 in the final solver settings. Pressure and momentum relaxation are 0.9 and 0.8. The initial-residual convergence threshold is 10⁻⁷ and the iteration cap is 2,000. [Protocol](docs/phase1_protocol.md) · [Configuration](configs/phase1.json)

## Meshes and pressure-drop results

OpenFOAM `blockMesh` produces a five-block hexahedral O-grid with circular arcs and axial extrusion. All grids have the same nominal dimensions and named inlet, outlet and wall patches. Each passed the full `checkMesh` geometry and topology checks.

| Mesh | Core per side / radial per outer block / axial | Cells | Max non-orthogonality | Max aspect ratio | CFD Δp (Pa) | Absolute error |
|---|---:|---:|---:|---:|---:|---:|
| Coarse | 7 / 4 / 40 | 6,440 | 21.79° | 20.08 | 0.22152511 | 1.99130% |
| Medium | 11 / 6 / 60 | 23,100 | 28.60° | 22.74 | 0.21927693 | 0.95623% |
| Fine | 17 / 9 / 80 | 72,080 | 33.66° | 28.01 | 0.21835147 | 0.53014% |

The Hagen–Poiseuille reference is **0.217200 Pa** from Δp = 8μQΔz/(πR⁴), with Δz = 0.30 m and a pressure-gradient magnitude of 0.724 Pa/m. CFD pressure is the difference of area-weighted static gauge pressures at z = 0.10 and 0.40 m. Face pressure is interpolated from adjacent cells and the stored kinematic pressure is multiplied by density. Relative errors use the analytical pressure drop as denominator.

## Velocity, mesh sensitivity and conservation

| Mesh | Mean velocity (m/s) | Centreline and sampled peak (m/s) | Inlet–outlet mass imbalance | Converged iteration |
|---|---:|---:|---:|---:|
| Coarse | 0.50422104 | 1.00029976 | 4.37 × 10⁻¹⁰% | 108 |
| Medium | 0.50170336 | 0.99988466 | 6.33 × 10⁻¹⁰% | 100 |
| Fine | 0.50071219 | 0.99986114 | 4.93 × 10⁻¹⁰% | 134 |

At z = 0.25 m, the centreline velocity is the interpolated on-axis face value and the mean is native face flux divided by the actual mesh area. The analytical mean and centreline speeds are 0.50 and 1.00 m/s. Coarse-to-medium relative changes in Δp, mean velocity and centreline velocity were 1.0253%, 0.50183% and 0.041515%. Medium-to-fine changes were 0.42384%, 0.19795% and 0.0023518%. Each uses the finer grid as denominator.

Both inlet and outlet mass flow round to 1.89123878 × 10⁻⁴ kg/s on all meshes. Imbalance uses the solver's written flux and the inlet mass flow as denominator. The logs explicitly record SIMPLE convergence at the iterations above. The largest final-iteration initial residual was 9.67 × 10⁻⁸ across pressure and velocity components. Medium-to-fine pressure and centreline changes met the 2% limits, the fine pressure error met the 5% limit, and every mass imbalance met the 0.5% limit. [Scientific review package](reports/phase1/review.md) · [Saved verification data](results/phase1-run-03/verification.json)

## Solver optimisation and log parsing

The early medium case used GAMG and took 70.2 s at 100 iterations. The DIC-preconditioned PCG medium case took 12.2 s at the same iteration count, about 5.7 times faster in this comparison. Their pressure drops differed by about 7.1 × 10⁻¹³ Pa. The exploratory GAMG fine case was stopped after the final method converged. The accepted three-grid study used DIC-PCG throughout. These timings are from the saved runs.

The first coarse solve converged before post-processing failed on iteration labels such as `Time = 108s`. The parser now reads the numeric iteration before the suffix. The residual test uses this log format and checks that the convergence stop, residual limits and written iteration agree. [GAMG medium metrics](results/phase1-run-02/medium/metrics.json) · [DIC-PCG medium metrics](results/phase1-run-03/medium/metrics.json)

## Automated tests

All nine passed in this checkpoint in 3.342 s, with the native solver available.

| Test | Result |
|---|---|
| Invalid physical and numerical inputs | Pass |
| Known SI analytical reference | Pass |
| Percentage error | Pass |
| Diameter scaling at fixed mean velocity | Pass |
| Constant-density flow imbalance | Pass |
| OpenFOAM ASCII field shapes | Pass |
| Face quadrature and parabolic mean | Pass |
| Residual fields, suffixed iteration label and convergence stop | Pass |
| Real OpenFOAM coarse solve, conservation and output files | Pass |

## Reproduction files and Git state

- `configs/phase1.json` stores the benchmark settings. `respiraflow/` implements geometry, solver setup, analytics, measurements and reporting. `requirements.txt` pins NumPy and Matplotlib. Tests use Python's `unittest`.
- `docs/phase1_protocol.md` and `docs/phase1_environment.md` record the method and runtime. `reports/phase1/review.md` keeps the compact results summary. The ignored local run directory `results/phase1-run-03` contains the full report, original logs, raw fields, tables and plots.
- Follow [README.md](README.md) to create `.venv`, install `requirements.txt`, verify and extract FoamWin, and set the native OpenFOAM environment. Run from the repository root.

```powershell
.\.venv\Scripts\python.exe -m respiraflow --analytical-only
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m respiraflow --output results/phase1-new-run
```

Branch `main` matches the local `origin/main` tracking ref at `fd5bdb2b62fcbc539614cff2072a338c4c1ede6e` (Update project instructions and research roadmap). This describes the local refs. The remote was not contacted. The working tree contains a modified `.gitignore` and untracked `README.md`, `requirements.txt`, `configs/`, `docs/`, `reports/`, `respiraflow/`, `tests/` and this checkpoint. No changes are staged. The runtime, virtual environment and generated results are ignored. No commit or push was made.

## Verification limits and Phase 2

The benchmark verifies this numerical workflow for steady laminar flow in a synthetic rigid pipe. The faceted mesh slightly reduces area, which explains the positive mean-velocity bias at fixed flow. The refinements change wall geometry and discretisation together, and establish sensitivity for this case without demonstrating an asymptotic convergence order. The fine mesh has a slightly larger centreline analytical error than the medium mesh. Independent physical measurements are still required for physical validation.

**Phase 2 objective.** Compare one documented idealised normal tracheal lumen with one idealised narrowed lumen whose area reduction, length and shape are specified. Generate and inspect both meshes. Run both with justified boundary conditions and matched modelling inputs so the intended geometry is the only comparison variable. Use consistent measurement definitions to report pressure drop, flow rate, estimated resistance Δp/Q, peak velocity and selected velocity profiles. Visualise pressure and velocity fields and produce a reproducible comparison report limited to the idealised model.

**Prerequisites and exit evidence.** Use the accepted Phase 1 workflow and document both geometries, their dimensions, the matched conditions and the measurement definitions before running the comparison. Justify the flow regime and boundary conditions separately for the tracheal case. Before accepting Phase 2, verify mesh quality, solver convergence and mass conservation for both cases, and show that only the intended geometry changed. The project plan specifies no exact Phase 2 dimensions or operating point yet. [Phase plan](RespiraFlow_PHASE_PLAN%20%282%29.md#phase-2--first-airway-experiment-normal-versus-narrowed-trachea)
