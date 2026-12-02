# Phase 1 environment assessment

The initial audit used native Windows x64, Windows build 26200, Python 3.12.10, pip 25.0.1 and Git 2.56.1.windows.1. The main branch matched its local origin/main tracking ref at fd5bdb2, with a clean worktree, a license, an empty ignore file and four research documents. The plan and instructions on disk include the (2) filename suffix. The audit found no scientific Python packages or runnable Gmsh, SimFlow, OpenFOAM or ParaView tools on PATH or in the checked installation directories.

OpenFOAM Foundation's published Windows instructions use WSL. This implementation uses the portable win.9 build of FoamWin, an independent native Windows port of OpenFOAM Foundation 14. The archive matched the publisher's SHA-256 value 6a9dc6a1514faa3f603b6c47c2e09e28d36d582e5521c21a240fd849171186cb. OpenFOAM identified its solver build as 14-cf21a6baebd5. The archive, extracted tools and Python virtual environment are workspace-local and ignored by Git. The portable package includes Gmsh, while the benchmark's five-block hexahedral grid uses blockMesh directly. Matplotlib generates mesh and field inspection plots, and the case marker allows optional inspection with ParaView.

PowerShell blocked loading the vendor's launcher script on the audit machine. The README records the equivalent environment assignments for the current PowerShell process. They enabled native serial execution with the existing PowerShell policy.

The architecture uses one JSON configuration, an independent analytical module, OpenFOAM case-generation and parsing modules, a measurement module and reporting. The sequence is to test the analytical calculations, generate and check the three meshes, execute the solver, extract numerical fields and verify the thresholds in the written protocol. The key risks are faceted wall geometry, elongated cells and a solver returning before convergence. The pipeline records the actual mesh area, solver residuals and convergence stop, and compares both successive refinements.

- [OpenFOAM Foundation Windows installation guidance](https://openfoam.org/download/windows/)
- [FoamWin Windows release](https://github.com/dhanninacs/foamWin/releases/tag/v14.0.0-win.9)
