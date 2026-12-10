# RespiraFlow

**Beyond airway anatomy. Into airflow.**

An interactive computational airway research platform exploring how CT-derived airway geometry influences airflow through CFD simulations. RespiraFlow reconstructs selected airway geometries, applies documented engineering assumptions in OpenFOAM, and visualizes computed pressure, velocity and flow distribution. It is a research prototype, not a clinically validated diagnostic system.

**Research question:** How does CT-derived airway geometry influence simulated airflow distribution and pressure losses, and what additional functional information can CFD provide beyond anatomical imaging?

CT shows anatomy; segmentation reconstructs an approximate lumen; CFD calculates fields for a chosen geometry, solver, fluid and boundary conditions. Those calculated fields are not direct patient measurements.

## Explore and reproduce

- [Methodology](docs/RESEARCH_METHODOLOGY.md) · [Reproducibility guide](docs/REPRODUCIBILITY.md) · [Science-fair demo](docs/SCIENCE_FAIR_DEMO.md)
- [Phase reports](reports/) · [Phase 1 analytical protocol](docs/phase1_protocol.md) · [Phase 16–18 benchmark and uncertainty reports](reports/phase16-18/)
- [Interactive website](web/README.md)

## Evidence at a glance

The Phase 1 straight-pipe benchmark's analytical pressure drop is 0.217200 Pa; coarse, medium and fine errors were 1.99%, 0.96% and 0.53%. For Case 03 at 6 L/min, three meshes (23,250 / 66,218 / 139,858 cells) gave static drops of 0.222309 / 0.239642 / 0.243842 Pa and total-pressure losses of 0.120206 / 0.126556 / 0.125312 Pa. Total loss is non-monotonic; mesh independence is unresolved. Phase 19 controlled narrowing increased simulated pressure drop, while the matched-area concentric/eccentric pair differed in pressure and outlet split. These findings are numerical evidence under specified assumptions, not clinical validation.

## Project workflow

CT → segmentation → 3D reconstruction → volume meshing → OpenFOAM CFD → numerical analysis → interactive visualization.
## Run on Windows PowerShell

Use a repository and results path without spaces for native OpenFOAM. From the repository root, create the project-local Python environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Download `OF14-win.zip` and `SHA256SUMS.txt` from the [pinned FoamWin release](https://github.com/dhanninacs/foamWin/releases/tag/v14.0.0-win.9) into `.tools`. Verify the archive and extract it into the workspace.

```powershell
$manifestLine = Get-Content .tools/SHA256SUMS.txt | Where-Object { $_ -match 'OF14-win\.zip$' }
$expected = ($manifestLine -split '\s+')[0]
if ((Get-FileHash .tools/OF14-win.zip -Algorithm SHA256).Hash -ne $expected) {
    throw 'FoamWin archive SHA-256 mismatch'
}
python -m zipfile -e .tools/OF14-win.zip .tools/foamwin14
```

Set the native serial solver environment in the current PowerShell session. These assignments work when PowerShell script files are disabled.

```powershell
$phase1FoamRoot = (Resolve-Path '.tools/foamwin14/OpenFOAM-14').Path.Replace('\','/')
$phase1FoamPlatform = "$phase1FoamRoot/platforms/linuxmingw-w64GccDPInt32Opt"
$env:WM_PROJECT = 'OpenFOAM'
$env:WM_PROJECT_VERSION = '14'
$env:WM_PROJECT_DIR = $phase1FoamRoot
$env:WM_OPTIONS = 'linuxmingw-w64GccDPInt32Opt'
$env:FOAM_ETC = "$phase1FoamRoot/etc"
$env:FOAM_APPBIN = "$phase1FoamPlatform/bin"
$env:FOAM_LIBBIN = "$phase1FoamPlatform/lib"
$env:FOAM_MPI = 'dummy'
$env:WM_MPLIB = 'dummy'
$env:PATH = "$phase1FoamPlatform/bin;$phase1FoamPlatform/lib;$phase1FoamPlatform/lib/dummy;$env:PATH"
```

Use a new output directory for each run. The cache assignment keeps Matplotlib files in the workspace.

```powershell
$env:MPLCONFIGDIR = Join-Path (Get-Location) '.tools/matplotlib'
.\.venv\Scripts\python.exe -m respiraflow --analytical-only
.\.venv\Scripts\python.exe -m respiraflow --output results/phase1-run
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The analytical command and the tests in `test_benchmark.py` also work with Python's standard library alone. The real-solver integration test runs the coarse case when the OpenFOAM tools are on PATH. The full command returns exit code 0 when all numerical criteria pass, 2 when the solver produced results but a criterion failed, and 1 for reported setup or execution errors.

The run directory contains the exact configuration and package versions, a technical report, verification JSON, comparison CSV and inspection PNGs. Each mesh directory retains the OpenFOAM dictionaries, the generated mesh, solved `U`, `p` and `phi` fields, and the tool logs and sampled data. Open a case's `pipe.foam` in ParaView if available. Native `p` is kinematic pressure in mÂ²/sÂ². The Python output converts it to Pa using the configured density.

Physical values and thresholds live in [the Phase 1 configuration](configs/phase1.json). When changing the sampling locations or axial mesh counts, keep all three sampling stations on interior mesh faces for every mesh.

## Reproduce Phase 2

Phase 2 runs a matched pair of idealised tracheal cases with the same air properties, parabolic inlet flow, outlet pressure and steady laminar solver. The stenotic case has one smooth 50% area reduction. See the [comparison report](reports/phase2/report.md) and [configuration](configs/phase2.json).

With the same Windows Python and FoamWin environment loaded as above, run from the repository root and use a new output directory.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase2 --output results/phase2-new-run
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The Phase 2 driver builds the two O-grids, applies the cosine radial mapping to the stenotic mesh points, compares the geometry and case inputs, and runs `checkMesh` and `foamRun`. Reproduce the narrowed mesh with the driver, since running `blockMesh` alone produces the straight template. Exit code 0 means the numerical checks passed, 2 means a recorded check failed, and 1 means an execution error. The output includes the report, six figures, comparison CSV, verification JSON, run settings and both complete cases. Open either case's `airway.foam` in ParaView to inspect the native fields. Native pressure is kinematic and the analysis outputs static gauge pressure in Pa.

## Reproduce Phase 3

Phase 3 varies area reduction, stenosis length, eccentricity and flow rate one at a time around the Phase 2 stenotic reference. The [study configuration](configs/phase3.json) defines the levels. The [Phase 3 report](reports/phase3/report.md) gives the measured results and numerical checks.

Load the Windows Python and FoamWin environment above, then run from the repository root with a new output directory.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase3 --phase2-run results/phase2-run-03 --output results/phase3-new-run
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Replace the Phase 2 path with an accepted local run to reuse its two reference solutions. Omitting `--phase2-run` solves the references first. The cases run sequentially and save their original logs. Each completed case records mesh quality, residual history, plane averages and the velocity samples. The run directory also holds the study manifest, verification checks, comparison CSV and plots. The case folders and solver fields live under the ignored `results/` directory.

## Reproduce Phase 4

Phase 4 runs six mesh cases followed by one inlet-profile variant and two throat-radius variants. The medium symmetric mesh supplies the shared reference. See the [protocol](docs/phase4_protocol.md), [configuration](configs/phase4.json) and [technical report](reports/phase4/report.md).

Load the Python and FoamWin environment above and use fresh paths under `results/`.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase4 --output results/phase4-new-run
.\.venv\Scripts\python.exe -m respiraflow.phase4_eccentric --phase3-run results/phase3-run-01 --output results/phase4-new-run/eccentric-audit --diagnostic
.\.venv\Scripts\python.exe -m respiraflow.phase4_report --run results/phase4-new-run --audit results/phase4-new-run/eccentric-audit --output results/phase4-new-run/figures
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The study's `comparison.csv` contains signed absolute and relative changes from accepted case pairs. `verification.json` records per-case checks and the separate 2% engineering screen. Exit code 0 means all study cases were accepted, 2 means comparisons were withheld after failed checks, and 1 means a setup or execution error. The eccentric audit needs the four local Phase 3 attempts. Omit `--diagnostic` to extract their evidence without another solve.

The two local eccentric evidence archives are documented in the [retention and restore notes](docs/phase4_eccentric_evidence.md). The separate [momentum-relaxation diagnostic](reports/phase4/eccentric_relaxation_diagnostic.md) records the second Phase 4 eccentric test.

## Reproduce Phase 6

Phase 6 uses the locally retained AeroPath Case 01 CT, labels and accepted Phase 5 STL. Load the Windows Python and FoamWin 14 environment above, including bundled Gmsh 4.15.2. Install the additional Python requirements from `configs/phase6-requirements.txt`. The report gives the two commands for rebuilding and checking the initial mesh, then applying the recorded correction and running the solver. The correction expects the exact original Gmsh mesh digest. [Phase 6 reproduction instructions](reports/phase6/report.md#reproduction)

The Phase 6 tests run with `python -m unittest discover -s tests -p test_phase6.py` in the same environment. The study's raw meshes, solver fields and logs live in the ignored `results/` directory. The earlier four-outlet experiment and its evidence locations are documented in the [pilot report](reports/phase6/four_outlet_pilot.md).

## Run the Phase 7 exhibition

The static exhibit in `web/` presents the completed research, including the actual Case 01 surfaces, recorded CFD results and guided presentation. The built `web/dist/` folder runs from a local HTTP server without an internet connection. [Exhibit setup, sources and verification](web/README.md)

## Reproduce AeroPath Case 03 Phases 12â€“15

The study extends the accepted Case 03 cases under local_data/phase8/case3/cfd_prep. Keep the original source and Phase 8â€“11 evidence in place. The scientific driver uses the existing Python and Phase 6 requirements, bundled Gmsh 4.15.2 and FoamWin Foundation 14. It checks the saved configuration and source digests before starting.

Run from the repository root in PowerShell. Use a fresh output path for each new solve.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase12 --output results/case03-reproduction
.\.venv\Scripts\python.exe -m respiraflow.phase15 --output results/case03-reproduction --web-assets web/public/assets/case03 --reports reports
npm.cmd --prefix web test
npm.cmd --prefix web run build
```

The second command also works with the existing solved study at results/case03-phase12-15. Omit the last two export options to keep the regenerated reports and exhibit assets within the result directory. Each output includes an artifact manifest, native logs and verification, advanced metrics, VTP trajectories, a figure pack and lightweight offline data. The refined mesh reuses the fine exterior triangulation exactly and the 3, 6 and 9 L/min runs share the refined mesh. The earlier coarse and fine surfaces differ slightly. [Mesh convergence](reports/phase12_mesh_convergence.md) Â· [Advanced CFD analysis](reports/phase13_advanced_cfd_analysis.md) Â· [Visualization](reports/phase14_flow_visualization.md) Â· [Exhibit integration](reports/phase15_exhibition_integration.md)

## Final Case 03 research package

Phases 16â€“18 add a separately documented Bates Case B benchmark, controlled changes to the Case 03 inlet profile and right outlet pressure, and an offline poster and five-minute presentation. The [research report](reports/phase16-18/research-report.md) explains the findings and evidence limits. The [reproducibility guide](reports/phase16-18/reproducibility.md) gives the dataset retrieval, separate OpenFOAM cases, packaging and exhibit commands. The native evidence, figures, printable files and SHA-256 manifest are under results/case03-phase16-18. The downloadable exhibit assets remain available from the production website.

## Controlled Case 03 narrowing and two-case comparison

The next research cycle uses the accepted Case 03 surface and solver settings. Phase 19 applies a compact tracheal deformation and validates the matched area target and unchanged caps. The lesion-length gate is documented in the [Stage 1 report](reports/phase19_stenosis_experiments.md). Phase 20 reconstructs one additional proximal domain from already available Case 02 data using the installed headless Slicer Python/VTK runtime. The [Stage 2 report](reports/phase20_multicase_analysis.md) explains case selection and compares only accepted fields.

From the repository root, the commands below reproduce the recorded order. Use new output paths with --output to retain the existing evidence. The initial mesh commands for area50, area65 and eccentric50 preserve their failed quality checks. Run the retry commands independently of those status codes.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase19 area25
.\.venv\Scripts\python.exe -m respiraflow.phase19 area50
.\.venv\Scripts\python.exe -m respiraflow.phase19 area65
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50
.\.venv\Scripts\python.exe -m respiraflow.phase19 area50 --retry-mesh --flow-plan primary
.\.venv\Scripts\python.exe -m respiraflow.phase19 area65 --retry-mesh
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50 --retry-mesh --flow-plan mesh
.\.venv\Scripts\python.exe -m respiraflow.phase19 area65 --retry-mesh --retry-near-mm .47
.\.venv\Scripts\python.exe -m respiraflow.phase19 area65 --remesh-local-wall --flow-plan mesh
.\.venv\Scripts\python.exe -m respiraflow.phase19 area50 --resume-flow 3
.\.venv\Scripts\python.exe -m respiraflow.phase19 area50 --resume-flow 9
.\.venv\Scripts\python.exe -m respiraflow.phase19 area65 --resume-flow 6 --mesh-trial local-wall-mesh
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50 --resume-flow 3
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50 --resume-flow 6
.\.venv\Scripts\python.exe -m respiraflow.phase19 eccentric50 --resume-flow 9 --diagnostic-iterations 276
.\.venv\Scripts\python.exe -m respiraflow.phase19 summary
.\.venv\Scripts\python.exe -m respiraflow.phase20
.\.venv\Scripts\python.exe -m respiraflow.phase20 --retry-mesh .47
.\.venv\Scripts\python.exe -m respiraflow.phase20 --retry-surface .65
.\.venv\Scripts\python.exe -m respiraflow.phase20 --retry-surface .50
```

The eccentric 9 L/min diagnostic uses the archived stop iteration as a replay cap and applies the original acceptance gates. The Phase 20 initial run, volume retry and first surface retry record rejected attempts. Keep each stageâ€™s fresh output path consistent across its commands and pass a fresh `--report` path for summaries to preserve existing reports. Use `--stage1` to point to a reproduced Stage 1 and `--slicer-python` to select an installed Slicer runtime. The [execution checkpoint](reports/phase19_20_execution_checkpoint.md) records the interrupted-run recovery commands and the [artifact manifest](results/research-cycle/artifact-manifest.json) inventories the archived evidence.
