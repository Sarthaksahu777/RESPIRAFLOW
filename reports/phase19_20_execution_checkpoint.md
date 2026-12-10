# Phase 19–20 execution checkpoint

## Resume inventory

The working tree retains the existing Phase 0–18 code and exhibits, the Phase 19–20 drivers and tests, and the native Stage 1 trial directories. No accepted inputs or previous runs were replaced. At resume, the Phase 19/20 reports and manifests had yet to be finalized.

- Stage 1 native cases and solver logs are under results/research-cycle/stage1. The Phase 12–15 refined baseline and its 3, 6 and 9 L/min fields are reused from results/case03-phase12-15.
- The 25% and 50% concentric 6 L/min outputs already passed verification. The 50% concentric 3 and 9 L/min, 65% 6 L/min and eccentric 3, 6 and 9 L/min runs were inspected while in progress.
- Original-volume meshes and rejected corrections remain in their individual trial folders. The boundary-driven retries accepted both 50% meshes. The 65% local retessellation accepted after the volume-only trials failed. Its screened maximum surface movement relative to the mapped wall was 0.060 mm, and its measured reduction was 64.94%.
- The branch-length survey includes both main bronchi. Optimistic anatomical section-centroid lengths from a ridge-parallel section to the cap are approximately 7.77 mm right and 9.45 mm left, before clearance. The left raw voxel graph arc is about 11.01 mm, but its stair-step metric overstates the length of the smooth lumen-centroid path.
- Stage 2 will start once accepted or explicitly failed Stage 1 outcomes are recorded. Case 02 CT and label files are already in local_data/phase8/case2. The installed Slicer Python runtime imports VTK 9.6.2. No download is planned.

## Commands and resume rules

The root README lists the ordered trial commands. When resuming, check for verification.json and metrics.json in each run folder and confirm the mesh-quality.json for its parent mesh before launching an absent rate. A rate with a surviving native solver process should be allowed to finish. Use the existing case output as evidence for any failed run. The Phase 19 summary and Phase 20 drivers can be invoked from PowerShell once all mandatory Stage 1 attempts are accounted for.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase19 summary
.\.venv\Scripts\python.exe -m respiraflow.phase20
```

The original six unfinished solver processes were gone on resume. Their logs stop mid-iteration, and those cases contain only the initial time directory. Each rate now has an independent resumed-01 child on the accepted mesh. The previous accepted 50% concentric 6 L/min result supplies internal U and p for initialization only. Same-mesh initializations preserve cell ordering; other meshes use nearest native centers. Boundary conditions remain prescribed at the target rate. The same solver and acceptance criteria are used, with fields saved every 50 iterations to preserve new restart data.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase19 area50 --resume-flow 3
.\.venv\Scripts\python.exe -m respiraflow.phase19 area50 --resume-flow 9
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50 --resume-flow 3
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50 --resume-flow 6
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50 --resume-flow 9
.\.venv\Scripts\python.exe -m respiraflow.phase19 area65 --resume-flow 6 --mesh-trial local-wall-mesh
```

## Accepted runs and the eccentric high-flow stop

The resumed concentric 50% 3 and 9 L/min runs now pass terminal residual and flux checks. Their original logs are retained alongside resumed-01/flow-3 and resumed-01/flow-9. The eccentric 9 L/min run was stopped after repeated residual growth and rising native continuity error. At iteration 266 its Ux initial residual was 0.02784 and native local continuity error was 0.80786. The last periodic fields at iteration 250 and the diagnostic-stop.json record remain under eccentric50/boundary-driven-mesh/resumed-01/flow-9. This run does not enter the accepted matrix. The remaining 65% 6 L/min and eccentric 3 and 6 L/min runs are still advancing before Stage 2 starts.

## Stage 1 closed

Ten runs passed terminal verification. The baseline and concentric 50% cases passed at 3, 6 and 9 L/min. Eccentric 50% passed at 3 and 6 L/min. The 25% and 65% cases passed at 6 L/min. The eccentric 9 L/min failure and the three infeasible length designs have separate evidence entries. The Phase 19 summary writes the accepted rows, figures and artifact inventory without touching native cases. Stage 2 was launched after this summary.

The final Stage 1 outputs are under results/research-cycle/stage1 and in reports/phase19_stenosis_experiments.md. The sole additional candidate is the local Case 02 CT and airway label. Stage 2 output is under results/research-cycle/stage2.

## Stage 2 geometry and mesh checkpoints

The original CT and mask share a 512 × 512 × 829 LPS-oriented voxel grid at about 0.742 × 0.742 × 0.500 mm. The original 281,127 voxels reproduce the prior 42-component / 281,009-voxel dominant result with 26-neighbour connectivity. With conservative face connectivity there are 109 components and the dominant label contains 280,918 voxels. None of the excluded 209 voxels lies in all three retained half-spaces. The full-label VTK reconstruction has 214,616 triangles, 109 regions and zero boundary or non-manifold edges. The cut overlays and centreline plots use the Case 02 CT and RAS anatomy.

The 0.55 mm surface passed the three-port geometry gates. Its first volume mesh and its 0.47 mm volume-only retry retained native determinant and interpolation-weight failures. No solve started on those meshes. A 0.65 mm surface resample exceeded the 0.35 mm geometric screen at 0.366 mm and was stopped. The 0.50 mm surface resample passed geometry preparation and all native volume checks after boundary-preserving mesh conditioning.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase20
.\.venv\Scripts\python.exe -m respiraflow.phase20 --retry-mesh .47
.\.venv\Scripts\python.exe -m respiraflow.phase20 --retry-surface .65
.\.venv\Scripts\python.exe -m respiraflow.phase20 --retry-surface .50
```

## Stage 2 accepted

Case 02 is the only added case. The accepted geometry has one watertight region, 27,204 triangles, and no audited self-intersection pairs. The accepted mesh has 261,299 cells, four named patches, one connected volume region and native `Mesh OK.`. The 6 L/min solve passed residual, mass conservation and outlet-backflow checks at iteration 275. Global flux imbalance was 2.98 × 10⁻⁷%. Source digests match the saved Case 02 CT and mask, as do the accepted Case 03 inputs and native mesh digests from the earlier phase.

The native Case 02 solver archive is `results/research-cycle/stage2/surface-retry-0.5`. Its `verification.json`, `metrics.json`, `foamRun.log` and terminal `275` directory support the comparison. Both the Case 02 and Case 03 6 L/min summary rows are in `results/research-cycle/stage2/comparison.csv`. The per-port quantities, geometry and section samples are in `comparison.json`. Use `--summarize` to regenerate the comparison and figures from saved fields.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase19 summary
.\.venv\Scripts\python.exe -m respiraflow.phase20 --summarize
@'
from respiraflow.phase8 import configure_foam
import unittest
configure_foam()
unittest.main(module=None, argv=['unittest', 'discover', '-s', 'tests', '-v'])
'@ | .\.venv\Scripts\python.exe -
```

All 35 tests passed, including the native OpenFOAM solver integration and the archived Phase 19 and Phase 20 geometry and conservation checks. The full output is in `results/research-cycle/tests.log`. The cycle-wide SHA-256 inventory is `results/research-cycle/artifact-manifest.json`. The [Phase 19 report](phase19_stenosis_experiments.md) and [Phase 20 report](phase20_multicase_analysis.md) document the numerical findings and evidence limits.
