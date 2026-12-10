# Reproducibility

## Prerequisites

- Windows PowerShell, Python and the packages pinned in `requirements.txt` (NumPy 2.2.6, Matplotlib 3.10.3).
- Node.js >=22.18.0 and npm for the website, with dependencies in `web/package-lock.json`.
- OpenFOAM 14 FoamWin for native Phase 1–7 solver reproduction; Gmsh and the recorded Slicer Python/VTK runtime for geometry phases as applicable. The exact environment is phase-specific; see each phase protocol/report.

## Python environment and tests

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The later geometry/CFD phases require additional installed tools and local source datasets ignored by Git. Do not run these commands until the corresponding paths/tools are configured. Phase reports document exact historical commands, inputs and outcomes. Phase 19/20 recipes are in root `README.md` and `reports/phase19_20_execution_checkpoint.md`; use fresh output paths to preserve recorded results.

## Website

```powershell
npm.cmd --prefix web ci
npm.cmd --prefix web test
npm.cmd --prefix web run build
npm.cmd --prefix web run dev
npm.cmd --prefix web run preview -- --host 127.0.0.1
npm.cmd --prefix web run test:browser
```

The browser smoke test builds/serves the production website and checks offline assets, simulation views, comparisons, presentation stages and responsive layouts. The `research-core` public assets are locally bundled, checksummed derivatives of verified result files; the data integrity tests cross-check published values against repository reports and sources.

## Inputs, outputs and provenance

- `configs/`: versioned phase configurations.
- `local_data/`: locally sourced CT/segmentation and other inputs; ignored by Git and not redistributed here.
- `results/`: native solver outputs and manifests; ignored by Git. Preserve fields, failed attempts and logs for auditability.
- `reports/`: phase methods, measured results, external benchmark and uncertainty records.
- `web/public/assets/research-core/manifest.json`: offline website asset inventory and hashes.
- `web/scripts/prepare_research_core.py`: exporter for the website research data. Inspect its CLI before regeneration; regeneration requires original local result inputs.

Phase 1 analytical-only checks can run without OpenFOAM. Native runs are reproducible only when the pinned solver/runtime and inputs are available. The 2017 external dataset and AeroPath source data have their own access, licensing and provenance conditions described in reports; those raw data are not committed. No outputs should be interpreted as experimental validation.
