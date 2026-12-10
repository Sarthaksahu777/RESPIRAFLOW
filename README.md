# RespiraFlow

**Beyond airway anatomy. Into airflow.**

An interactive computational airway research platform exploring how CT-derived airway geometry influences airflow through computational fluid dynamics.

![RespiraFlow landing page with reconstructed airway](project_showcase/screenshots/website/desktop.png)

> **Research question:** How does CT-derived airway geometry influence simulated airflow distribution and pressure losses?

RespiraFlow connects CT-derived segmentation and 3D airway reconstruction to OpenFOAM simulations and interactive analysis. It explores functional information a computational model can add to anatomy under explicit engineering assumptions. It is a research prototype, **not a clinically validated diagnostic system**.

## Navigate

[Overview](#project-overview) · [Pipeline](#research-pipeline) · [Findings](#selected-findings) · [Experience](#interactive-experience) · [Methodology](#scientific-methodology) · [Reproduce](#reproducibility) · [Dossier](PROJECT_DOSSIER.md)

## Project overview

CT shows anatomy. Segmentation reconstructs an approximate lumen; CFD calculates pressure and velocity for chosen geometry, fluid and boundary conditions. These outputs are not direct patient measurements.

## Research pipeline

![CT-to-CFD pipeline](project_showcase/diagrams/research-pipeline.svg)

## Selected findings

| Study | Verified result |
|---|---|
| Phase 1 | Hagen–Poiseuille reference 0.217200 Pa; fine CFD error 0.53%. |
| Case 03 mesh sensitivity, 6 L/min | Static drop 0.222309/0.239642/0.243842 Pa; total loss 0.120206/0.126556/0.125312 Pa across coarse/fine/refined meshes. Total loss is non-monotonic; mesh independence unresolved. |
| Narrowing, 6 L/min | Static drop 0.243842 Pa baseline; 0.308792/0.712827/1.55728 Pa for 25/50/65% reductions. |
| Matched-area shape pair | 50% concentric/eccentric areas 107.019/107.037 mm²; right shares 46.6049/65.4123%. |
| Case 02/03, 6 L/min | Static drops 0.061512/0.243842 Pa. Two cases do not establish population trends. |

![Analytical benchmark](project_showcase/results/analytical-benchmark.png)
*Phase 1 CFD pressure drop and analytical reference.*

![Mesh sensitivity](project_showcase/results/mesh-sensitivity.png)
*Case 03 pressure measures across meshes at 6 L/min.*

![Narrowing severity](project_showcase/results/stenosis-severity.png)
*Verified narrowing series at 6 L/min.*

![Concentric versus eccentric](project_showcase/results/shape-comparison.png)
*Matched-area 50% shapes at 6 L/min.*

![Case 02 and Case 03](project_showcase/results/multicase.png)
*Two reconstructed domains at 6 L/min; cut and geometry differences limit interpretation.*

Static pressure drop and total-pressure loss use different definitions. Eccentric 9 L/min failed convergence and is excluded.

## Interactive experience

The [website](web/README.md) includes a guided journey, airway explorer, saved CFD fields, comparisons and numerical evidence. Particle paths trace a steady computed field, not transient breathing.

| Anatomy explorer | CFD laboratory |
|---|---|
| ![Interactive anatomy explorer](project_showcase/screenshots/website/airway-explorer.png) | ![CFD lab](project_showcase/screenshots/website/cfd-lab.png) |
| ![CT and segmentation](project_showcase/screenshots/website/ct-explorer.png) | ![Geometry comparison](project_showcase/screenshots/website/geometry-comparison.png) |

![Guided research presentation](project_showcase/screenshots/website/judge-mode.png)

## Technical architecture

![System architecture](project_showcase/diagrams/software-architecture.svg)

Research uses Python, NumPy/Matplotlib, OpenFOAM Foundation 14 and Gmsh; the website uses React, TypeScript, Vite and Three.js/React Three Fiber. See the [showcase](project_showcase/README.md).

## Scientific methodology

Case 03 uses steady incompressible laminar flow, rigid no-slip walls, density 1.204 kg/m³, viscosity 1.81×10⁻⁵ Pa·s, prescribed inlet flow and fixed outlet gauge pressure. Analytical comparison is numerical verification; comparison with published CFD is external numerical benchmarking. Neither is experimental validation. Clinical correlation, diagnostic accuracy and clinical utility are not established.

Read [methodology](docs/RESEARCH_METHODOLOGY.md), [mesh study](reports/phase12_mesh_convergence.md), [uncertainty](reports/phase16-18/case03-uncertainty.md), [Phase 19](reports/phase19_stenosis_experiments.md), and [Phase 20](reports/phase20_multicase_analysis.md).

## Reproducibility

```powershell
npm.cmd --prefix web ci
npm.cmd --prefix web test
npm.cmd --prefix web run build
npm.cmd --prefix web run dev
```

Python tests: `\.venv\Scripts\python.exe -m unittest discover -s tests -v`. CFD reproduction needs the documented FoamWin OpenFOAM 14 environment and local data/tools. See [reproducibility guide](docs/REPRODUCIBILITY.md).

## Research documentation

[Project dossier](PROJECT_DOSSIER.md) · [Visual showcase](project_showcase/README.md) · [Science-fair guide](docs/SCIENCE_FAIR_DEMO.md) · [Methodology](docs/RESEARCH_METHODOLOGY.md) · [Reproducibility](docs/REPRODUCIBILITY.md)

## Dataset attribution

Hofstad, E., Bouget, D., Pedersen, A., Støverud, K.-H., Langø, T., & Leira, H. O. (2023). *AeroPath: An airway segmentation benchmark dataset with challenging pathology* [Dataset]. Zenodo. [doi:10.5281/zenodo.10069289](https://doi.org/10.5281/zenodo.10069289). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). RespiraFlow geometries and visualizations are modified from the dataset; authors do not endorse this project. Raw CT volumes are not included.
