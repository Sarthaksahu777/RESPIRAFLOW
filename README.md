# RespiraFlow

Phase 1 runs a three-dimensional straight-pipe airflow benchmark and compares OpenFOAM with the Hagen–Poiseuille analytical solution. The benchmark uses a synthetic rigid cylinder. The [protocol](docs/phase1_protocol.md) defines the physical model, numerical method and acceptance criteria. The [environment assessment](docs/phase1_environment.md) records the Windows prerequisites and implementation choices. The [scientific review package](reports/phase1/review.md) records the completed benchmark and run history.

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

The run directory contains the exact configuration and package versions, a technical report, verification JSON, comparison CSV and inspection PNGs. Each mesh directory retains the OpenFOAM dictionaries, the generated mesh, solved `U`, `p` and `phi` fields, and the tool logs and sampled data. Open a case's `pipe.foam` in ParaView if available. Native `p` is kinematic pressure in m²/s². The Python output converts it to Pa using the configured density.

Physical values and thresholds live in [the Phase 1 configuration](configs/phase1.json). When changing the sampling locations or axial mesh counts, keep all three sampling stations on interior mesh faces for every mesh.
