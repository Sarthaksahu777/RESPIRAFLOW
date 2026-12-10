# RespiraFlow project dossier

**Beyond airway anatomy. Into airflow.**

RespiraFlow is a computational airway research prototype. It reconstructs selected airway geometry from CT-derived labels, solves prescribed airflow cases with OpenFOAM, and presents computed velocity, pressure and branch-flow evidence. It is not a clinically validated diagnostic system.

## Executive summary

The project investigates whether CFD can add model-based functional information to anatomical airway geometry. Its pipeline spans image/label auditing, surface reconstruction, domain preparation, mesh generation, steady incompressible CFD, numerical checks and an offline interactive website. Evidence includes an analytical straight-pipe benchmark, Case 03 mesh and flow studies, exploratory boundary perturbations, controlled narrowing variants and a two-case AeroPath comparison. Results support engineering observations under specified assumptions; they do not establish patient physiology or clinical outcomes.

## Background, question and objectives

CT shows anatomy at acquisition. Segmentation marks a candidate lumen; its surface is an image-derived reconstruction. CFD calculates fields from equations, geometry, fluid properties, discretization and boundary conditions. The research question is: **How does CT-derived airway geometry influence simulated airflow distribution and pressure losses?** Objectives were to build a reproducible geometry-to-simulation path, check numerical behavior against a known solution, study mesh and boundary sensitivity, compare controlled geometry changes, and communicate the additional computed quantities and their limits.

## Scope and architecture

![CT-to-CFD pipeline](project_showcase/diagrams/research-pipeline.svg)

Python phase drivers under `respiraflow/` prepare and audit models and results. `configs/` stores settings; `reports/` records methods and findings; local raw inputs and native solver outputs are in ignored `local_data/` and `results/`. The React/TypeScript/Vite website uses Three.js/React Three Fiber for airway views and local checksummed result derivatives for offline field exploration. See [software architecture](project_showcase/diagrams/software-architecture.svg) and [CFD workflow](project_showcase/diagrams/cfd-workflow.svg).

## Development history, Phases 0–20

Phases 0–1 established scope and a straight circular-pipe analytical benchmark. Phases 2–4 developed idealized airway narrowing, flow sweeps, eccentricity and mesh/error analysis. Phases 5–7 audited AeroPath geometry and airway-domain preparation. Phases 8–11 reconstructed and checked Case 03 geometry, orientation, centreline and ports. Phases 12–15 added a three-mesh study, advanced pressure/velocity analysis and visualization. Phases 16–18 reproduced a published CFD benchmark where source data permitted, assessed uncertainty and prepared research interpretation. Phase 19 tested smooth 25%, 50%, 65% concentric and 50% eccentric modifications. Phase 20 compared the accepted Case 02 domain with Case 03. Phase reports retain detailed provenance, retries and failures.

## CFD configuration and methods

Case 03 uses OpenFOAM Foundation 14, steady incompressible laminar flow, rigid no-slip walls, prescribed inlet volumetric flow, fixed outlet gauge pressure, density 1.204 kg/m³ and dynamic viscosity 1.81×10⁻⁵ Pa·s. Tetrahedral meshes are checked for connectivity, patches and quality. Native pressure is converted consistently; static pressure drops use documented cap averages, while total-pressure loss includes velocity contribution and through-flow weighting. They are distinct measures. Residual convergence and mass balance are checked. See [workflow diagram](project_showcase/diagrams/cfd-workflow.svg).

## Results

### Phase 1 analytical benchmark

Hagen–Poiseuille predicts 0.217200 Pa. Coarse, medium and fine CFD errors are 1.99%, 0.96%, and 0.53%. This verifies implementation against a mathematical straight-pipe solution, not anatomical predictions. ![Analytical benchmark](project_showcase/results/analytical-benchmark.png)

### Phase 12–15 mesh sensitivity and flow sweep

At 6 L/min, the 23,250 / 66,218 / 139,858-cell meshes produce static drops 0.222309 / 0.239642 / 0.243842 Pa and total losses 0.120206 / 0.126556 / 0.125312 Pa. Static change diminishes; total loss is non-monotonic. Mesh independence is unresolved. ![Mesh sensitivity](project_showcase/results/mesh-sensitivity.png)

The refined baseline at 3/6/9 L/min produces static drops 0.0855735/0.243842/0.459589 Pa and total losses 0.0500072/0.125312/0.220040 Pa. ![Flow sweep](project_showcase/results/flow-sweep.png)

### Phase 17 boundary probes

At 6 L/min on the same mesh, center-weighted inlet: static drop 0.111933 Pa, total loss 0.168332 Pa, right share 46.132%, peak speed 1.4167 m/s. A +0.050 Pa right-outlet perturbation: 0.247526 Pa, 0.126191 Pa, 47.139%, and 0.8705 m/s. These are exploratory numerical perturbations, not physiological ranges.

### Phase 19 narrowing experiments

At 6 L/min, baseline/25/50/65% static drops are 0.243842/0.308792/0.712827/1.55728 Pa; total losses 0.125312/0.162322/0.364630/0.828681 Pa. The 10/20/30 mm lesions were geometrically infeasible. Eccentric 9 L/min failed convergence and is excluded. ![Severity comparison](project_showcase/results/stenosis-severity.png)

The 50% concentric/eccentric sampled throat areas are 107.019/107.037 mm². Static drops are 0.712827/0.916079 Pa, total losses 0.364630/0.484518 Pa, and right outlet shares 46.6049/65.4123%. Similar area alone does not encode narrowing position and orientation; this one pair is not a general physiological rule. ![Shape comparison](project_showcase/results/shape-comparison.png)

### Phase 20 multicase comparison

At 6 L/min, Case 02/Case 03 static drops are 0.061512/0.243842 Pa, total losses 0.050402/0.125312 Pa, peak/mean speeds 0.6919/0.3031 versus 0.8468/0.5250 m/s, and right shares 56.980/48.843%. Domain cuts, cap areas and segmentation differ; two cases do not establish population conclusions. ![Multicase](project_showcase/results/multicase.png)

## Interpretation and validation

Increasing imposed narrowing increased computed pressure loss. A matched-area shape pair showed different computed losses and branch split. CFD contributes calculated pressure, speed and flow distribution beyond a surface representation, conditional on model assumptions. The [evidence framework](project_showcase/diagrams/verification-framework.svg) distinguishes analytical verification, numerical checks, mesh sensitivity, external numerical benchmarking, physical validation and clinical validation. Analytical and numerical checks were performed; mesh independence is unresolved; a CFD-to-CFD benchmark is not experimental validation. No independent physical validation of the complex airway cases has been established.

## Website and demonstration

The site provides a landing page and research question, guided pipeline, Case 02/03 explorer, CT/segmentation views where available, Case 03 field laboratory, narrowing comparisons, numerical evidence and guided presentation. See genuine production captures in [the showcase index](project_showcase/README.md). Particle traces follow a steady velocity field; they do not depict transient breathing.

## Technology and verification

The repository uses Python, NumPy, Matplotlib, OpenFOAM Foundation 14, Gmsh, Slicer/VTK for applicable geometry steps, React, TypeScript, Vite, Three.js/React Three Fiber and Playwright. Final gate: 35 Python tests passed including OpenFOAM integration; website data integrity 8/8; TypeScript, production build and production-preview browser smoke passed across desktop/tablet/mobile and offline assets. Known Vite chunk-size notices are warnings, not build failures.

## Reproduction

See [reproducibility instructions](docs/REPRODUCIBILITY.md), root `README.md`, phase configurations in `configs/`, code in `respiraflow/`, tests in `tests/`, reports in `reports/`, and web asset hash inventory `web/public/assets/research-core/manifest.json`. Local CT inputs and full native solver outputs are not included. The website uses `npm.cmd --prefix web test`, `run build`, and `run preview`; CFD reproduction requires the documented OpenFOAM 14 and geometry tool environment.

## Limitations and future work

Rigid walls, steady flow and imposed boundary conditions are engineering assumptions; patient-specific physiology is not established. Wall shear is a first-cell gradient proxy on an unlayered tetrahedral mesh. Mesh independence remains unresolved. The eccentric 9 L/min run failed convergence; longer lesion geometries were infeasible. Case 02/03 are not a cohort. Clinical correlation, diagnostic accuracy and clinical utility have not been demonstrated. Future work could include justified boundary sensitivity, further refinement, phantom measurements, improved segmentation reproducibility and institutionally supervised validation research.

## Attribution and references

AeroPath: Hofstad, E., Bouget, D., Pedersen, A., Støverud, K.-H., Langø, T., & Leira, H. O. (2023). *AeroPath: An airway segmentation benchmark dataset with challenging pathology* [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.10069289. CC BY 4.0: https://creativecommons.org/licenses/by/4.0/. RespiraFlow-derived geometry and visuals are modified from the dataset; attribution does not indicate endorsement. No raw CT volumes are included. Bates et al. (2017), https://doi.org/10.1016/j.dib.2016.11.091. Mylavarapu et al. (2009), https://doi.org/10.1016/j.jbiomech.2009.03.035; its 200 L/min experimental results are not directly compared with these 3–9 L/min calculations. OpenFOAM method references are in `docs/phase1_protocol.md`.
