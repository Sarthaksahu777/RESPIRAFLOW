# RespiraFlow Phase 2–3 progress checkpoint

**2 December 2026**

**Phase 2 passed all recorded numerical checks. Phase 3 has eight accepted cases out of nine.** The area, length and flow sweeps passed. The eccentric shape comparison remains blocked by steady-solver nonconvergence. Its geometry and mesh checks passed, while pressure drop, resistance, velocity and mass conservation remain unverified for that case.

## Phase 2 baseline

Phase 2 was committed as `402b17ae35f763551429e277d0e039638c50825a` with the message “Complete Phase 2: normal versus stenotic airway CFD.” The two 200 mm long synthetic airways share a 20 mm upstream diameter. The narrowed case has a symmetric cosine constriction spanning z = 0.090–0.110 m and a 50% throat area reduction. Both use inlet flow of 1.57079633 × 10⁻⁴ m³/s and the same 77,000-cell O-grid topology.

| Quantity | Normal | Symmetric 50% stenosis |
|---|---:|---:|
| Static pressure drop (Pa) | 0.0511377 | 0.361103 |
| Estimated resistance (Pa·s/m³) | 325.553 | 2,298.85 |
| Maximum cell-centre speed (m/s) | 0.999779 | 1.31118 |
| Mean axial speed at the throat station (m/s) | 0.501703 | 1.00341 |
| Inlet–outlet mass imbalance (%) | 1.31 × 10⁻⁹ | 7.89 × 10⁻¹² |
| Converged SIMPLE iteration | 163 | 177 |

The narrowing increased pressure drop and estimated resistance by 606.14% at fixed flow. The normal case was 0.903% above the Hagen–Poiseuille pressure drop over the same interval. Both meshes passed full `checkMesh` geometry and topology checks, and both final maximum initial residuals were below 10⁻⁷. The accepted Phase 2 run is the source of the two Phase 3 references. [Phase 2 report](reports/phase2/report.md) · [Phase 2 run verification](results/phase2-run-03/verification.json)

## Phase 3 design and results

The symmetric Phase 2 stenosis supplies the shared reference. Each sweep varies one input around that reference. The length sweep retains the same centre at z = 0.100 m, which changes the wall slopes as well as the length. The flow sweep retains identical mesh coordinates and scales the inlet profile amplitude. All nine meshes had 77,000 cells and passed full geometry and topology checks.

The model uses steady incompressible Newtonian air at 20 °C with density 1.204 kg/m³ and dynamic viscosity 1.81 × 10⁻⁵ Pa·s. The inlet prescribes a parabolic axial velocity profile normalised to the target flow. The rigid wall imposes no slip. The outlet fixes static gauge pressure at 0 Pa and uses a zero normal velocity gradient. The accepted solves use the Phase 2 SIMPLEC settings. The pressure drop is the difference in area-weighted static gauge pressure between z = 0.070 and 0.140 m. Resistance is that pressure difference divided by inlet flow. The peak is the largest cell-centre speed. The run record includes velocity profiles and cross-sectional mean axial speeds at z = 0.070, 0.100 and 0.140 m. Mean speeds use the native face flux divided by the mesh area.

| Sweep or reference | Tested case | Q (m³/s) | Δp (Pa) | Δp/Q (Pa·s/m³) | Peak speed (m/s) | Mean throat speed (m/s) | Nominal Re upstream / throat | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Normal | Straight airway | 1.57080 × 10⁻⁴ | 0.05114 | 325.6 | 0.9998 | 0.5017 | 665.2 / 665.2 | Accepted, reused |
| Shared reference | 50%, 20 mm, symmetric, 1× flow | 1.57080 × 10⁻⁴ | 0.36110 | 2,298.9 | 1.3112 | 1.0034 | 665.2 / 940.7 | Accepted, reused |
| Area | 25% reduction | 1.57080 × 10⁻⁴ | 0.08337 | 530.7 | 1.0644 | 0.6689 | 665.2 / 768.1 | Accepted |
| Area | 65% reduction | 1.57080 × 10⁻⁴ | 1.14119 | 7,265.1 | 1.7240 | 1.4334 | 665.2 / 1,124.4 | Accepted |
| Length | 10 mm | 1.57080 × 10⁻⁴ | 0.39506 | 2,515.0 | 1.3287 | 1.0034 | 665.2 / 940.7 | Accepted |
| Length | 30 mm | 1.57080 × 10⁻⁴ | 0.38186 | 2,431.0 | 1.3279 | 1.0034 | 665.2 / 940.7 | Accepted |
| Shape | Eccentric at 50%, 20 mm, 1× flow | — | — | — | — | — | 665.2 / 940.7 | Blocked |
| Flow | 0.5× reference | 7.85398 × 10⁻⁵ | 0.09799 | 1,247.6 | 0.6706 | 0.5017 | 332.6 / 470.4 | Accepted |
| Flow | 1.5× reference | 2.35619 × 10⁻⁴ | 0.79826 | 3,387.9 | 1.9425 | 1.5051 | 997.8 / 1,411.1 | Accepted |

The symmetric reference supplies the 50%, 20 mm, symmetric and 1× entries in the four comparisons. Reynolds numbers for the blocked case use the prescribed inputs. Its Q and other solver results are unavailable.

- **Area sweep.** At 25%, 50% and 65% reduction, static pressure drop rose from 0.08337 to 0.36110 to 1.14119 Pa. Nominal throat areas were 235.619, 157.080 and 109.956 mm². The corresponding meshed areas were 234.819, 156.546 and 109.582 mm².
- **Length sweep.** The result was non-monotonic. At 10, 20 and 30 mm, pressure drop was 0.39506, 0.36110 and 0.38186 Pa. The 20 mm reference had the lowest measured drop of the three. Pressure recovery from the throat to the downstream plane was 0.0490, 0.0872 and 0.0901 Pa, respectively. Changing length also changes contraction and expansion slopes. Three cases at one resolution leave the general length trend unresolved.
- **Shape comparison.** The eccentric geometry preserved the symmetric radius profile and shifted each circular section toward +x by the difference between the upstream radius and local radius. The maximum offset was 2.9289 mm. The eccentric and symmetric mesh throat areas both measured 156.546 mm². The eccentric mesh passed `checkMesh` with maximum non-orthogonality of 44.09°. The solver outcome prevents a quantitative shape comparison.
- **Flow sweep.** At 0.5×, 1× and 1.5× reference flow, pressure drop was 0.09799, 0.36110 and 0.79826 Pa. Estimated resistance increased from 1,247.6 to 2,298.9 to 3,387.9 Pa·s/m³. The highest-flow throat Reynolds number was 1,411.1. The minimum axial cell velocity was −0.1045 m/s in that case.

[Phase 3 report and plots](reports/phase3/report.md) · [Comparison CSV](results/phase3-run-01/comparison.csv) · [Study manifest](results/phase3-run-01/study.json)

## Eccentric solver failure and retained evidence

The four attempts used the same eccentric mesh, prescribed boundary conditions, governing equations, spatial schemes and convergence target. The changes concerned numerical relaxation, pressure–velocity coupling and the initial field. Each attempt was stopped after residuals stalled or oscillated. The table uses the last logged iteration with all four initial residuals available.

| Attempt | Coupling | Pressure / momentum relaxation | Initial field | Last logged iteration | Largest initial residual |
|---|---|---:|---|---:|---:|
| 1 | SIMPLEC | 0.90 / 0.80 | Uniform Phase 2 initial field | 562 | 0.06132 |
| 2 | SIMPLEC | 0.55 / 0.40 | Uniform Phase 2 initial field | 449 | 0.09265 |
| 3 | SIMPLE | 0.30 / 0.55 | Uniform Phase 2 initial field | 355 | 0.21793 |
| 4 | SIMPLEC | 0.65 / 0.50 | Accepted symmetric solution on matched cell ordering | 766 | 0.09584 |

The final run missed the 10⁻⁷ residual threshold and has no accepted final fields. The report and CSV leave out eccentric flow, pressure, resistance, velocity and mass imbalance values. The shape figure shows nominal eccentric geometry without velocity samples. The verification record marks convergence false and records mass and flux checks as unavailable. These runs document solver nonconvergence under the tested settings. The physical stability of the flow remains unresolved.

The first three attempts retain their logs, dictionaries and meshes in `results/phase3-run-01/attempts/eccentric.attempt-{1,2,3}/`. The final attempt and its extracted residual history are in `results/phase3-run-01/eccentric/`. The original files were left in place. The local [eccentric evidence ZIP](results/phase3-eccentric-evidence.zip) contains 73 evidence files plus a per-file SHA-256 manifest. Each entry was checked byte-for-byte by hash against the original. The archive SHA-256 is `dcebee1df23b229f0c119eed57f578864845d8e30692214cfeeb1c72d5802540`. The archive is under the ignored `results/` directory and is local to this workspace.

## Verification and reproducibility

- All **13 tests passed** with the FoamWin environment loaded using `python -m unittest discover -s tests -v`. Coverage includes the Phase 1 real OpenFOAM case, Phase 2 throat area and wall continuity, and Phase 3 area and length geometry and eccentric area matching.
- The eight accepted cases had explicit solver convergence and maximum final initial residuals below 10⁻⁷. Their inlet–outlet imbalance ranged from 7.89 × 10⁻¹²% to 1.31 × 10⁻⁹%, within the 0.5% limit. The accepted pressure drops were independently recomputed from 385 area-weighted face samples per measurement plane and matched the comparison CSV. Resistance was independently checked as Δp/Q.
- The reused reference metrics match the Phase 2 source hashes. Both flow-only cases used the same mesh point files as the symmetric reference. The three report figures and Markdown were checked against the saved Phase 3 run.
- This review inspected the existing Phase 3 solver evidence. The only new solver execution was the existing short Phase 1 integration test. No additional eccentric solver attempts were made.

[Windows setup and reproduction commands](README.md) · [Phase 3 run checks](results/phase3-run-01/verification.json)

## Dependencies and repository state

The workspace runs Windows 11 build 26200 on AMD64, Python 3.12.10, pip 25.0.1, Git 2.56.1.windows.1, NumPy 2.2.6 and Matplotlib 3.10.3. Native serial OpenFOAM Foundation 14 build `14-cf21a6baebd5` comes from the workspace-local FoamWin 14 win.9 portable release. `blockMesh`, `checkMesh` and `foamRun` handle generation, mesh checks and solves.

| Location | Contents |
|---|---|
| `configs/` | Phase 1 benchmark, Phase 2 airway pair and Phase 3 sweep settings |
| `respiraflow/` | Case setup, native execution, geometry, measurement and reporting. Phase 3 entry point is `python -m respiraflow.phase3`. |
| `tests/` | Benchmark, measurement, real-solver integration and geometry checks |
| `docs/` and `reports/` | Environment and protocol notes, results and scientific figures |
| `results/` | Ignored native cases, run logs, measurement exports and the eccentric evidence archive |
| `.tools/` and `.venv/` | Ignored portable OpenFOAM runtime and local Python environment |

Local `main`, the local `origin/main` tracking ref and remote `refs/heads/main` all point to Phase 2 commit `402b17ae35f763551429e277d0e039638c50825a`. The Phase 1 baseline is `313a7c336b6d7f70b1746502a90733a9e402af46`. Phase 3 and this checkpoint remain uncommitted. The staged files cover the Phase 3 configuration, implementation, tests, report and figures, README reproduction instructions and this checkpoint. The raw run records and eccentric archive remain local under `results/`.

## Outstanding scientific limitations and Phase 4

- Quantify mesh sensitivity and discretisation uncertainty. The reported cases use one matched mesh resolution, and the 10 mm constriction spans only ten axial cells. The finite downstream domain and outlet condition can affect pressure recovery between the measurement planes.
- **Investigate the eccentric convergence failure explicitly in Phase 4.** Start from the archived residual histories, dictionaries and meshes. Use a planned numerical verification study to assess mesh and discretisation effects and distinguish iteration instability from physically unsteady flow. Define model and convergence criteria before any new runs. Keep the eccentric aerodynamic comparison open until it has acceptable numerical evidence.
- Assess the limits of the steady laminar assumption at higher throat Reynolds numbers and where the computed field shows local reverse flow. A steady converged solution establishes numerical convergence under the model. Flow stability and transition require separate evidence.
- The airways are synthetic with rigid walls, prescribed steady inflow and no breathing cycle or wall motion. The literature comparison is qualitative because geometry, pressure intervals and modelling choices differ. Physical validation requires independent measurements.
