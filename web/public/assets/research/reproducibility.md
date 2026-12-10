# Reproducibility · Phases 16–18

Work from the repository root in PowerShell. Use the existing local Python environment, Gmsh 4.15.2 and OpenFOAM Foundation 14. The native Windows defaults reuse FoamWin already installed for Phase 6. Use the Phase 8–15 README instructions if the earlier accepted cases are absent. Keep the raw Slicer input and accepted Phase 8–15 cases intact.

1. Save the [Europe PMC supplement](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5144758/supplementaryFiles) as local_data/bates2017/europepmc.zip. The default run hashes the archive and the STL, and records the nested ZIP contents.
2. Run the separate benchmark attempts and the 6 L/min perturbations into fresh paths. The direct-source mesh run is expected to return nonzero and retains its gate evidence.

```powershell
.\.venv\Scripts\python.exe -m respiraflow.phase16 --output results/case03-new/bates-case-b
.\.venv\Scripts\python.exe -m respiraflow.phase16 --remesh-mm .70 --output results/case03-new/bates-case-b-planar
.\.venv\Scripts\python.exe -m respiraflow.phase16 --surface-case results/case03-new/bates-case-b-planar --output results/case03-new/bates-case-b-finer
.\.venv\Scripts\python.exe -m respiraflow.phase17 inlet-profile --output results/case03-new
.\.venv\Scripts\python.exe -m respiraflow.phase17 outlet-pressure --output results/case03-new
.\.venv\Scripts\python.exe -m respiraflow.phase18 --output results/case03-new
npm.cmd --prefix web test
npm.cmd --prefix web run build
npm.cmd --prefix web run preview -- --host 127.0.0.1 --port 4177
```

The direct-source and first planar-rim cases retain their quality failures. The finer run uses a 200-iteration cap and writes every 50 iterations. A normal process exit at the cap does not establish residual convergence. The Phase 18 command can regenerate the package using the existing results/case03-phase16-18 directory. Add --publish-assets to refresh the existing web exhibit's local PDFs and figures. Web preview runs offline. Exact scientific file names and hashes are in the manifest. Source archives and native meshes remain local.
