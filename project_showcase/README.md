# RespiraFlow visual showcase

Screenshots below were captured from the running production website at `127.0.0.1:4177` using Playwright. Images show actual interactive app states. Results figures are generated from the cited project reports; paired series are not on a common physical pressure definition unless stated.

## Website screenshots

![Landing page and 3D hero](screenshots/website/desktop.png)

![Case 02/03 anatomy explorer](screenshots/website/airway-explorer.png)

![CT and segmentation explorer](screenshots/website/ct-explorer.png)

![Case 03 computed fields](screenshots/website/case03.png)

![CFD laboratory](screenshots/website/cfd-lab.png)

![Case 02 comparison section](screenshots/website/case02-section.png)

![Controlled geometry comparison](screenshots/website/geometry-comparison.png)

![Guided research presentation](screenshots/website/judge-mode.png)

![Mobile layout](screenshots/website/mobile.png)

## Diagrams

- [CT-to-CFD research pipeline](diagrams/research-pipeline.svg)
- [Software architecture](diagrams/software-architecture.svg)
- [CFD workflow](diagrams/cfd-workflow.svg)
- [Verification framework](diagrams/verification-framework.svg)

## Verified-data figures

- [Phase 1 analytical benchmark](results/analytical-benchmark.png) — Hagen–Poiseuille reference and three computed meshes.
- [Case 03 mesh sensitivity](results/mesh-sensitivity.png) — static drop and total-pressure loss, 6 L/min; distinct definitions, non-monotonic loss.
- [Baseline flow sweep](results/flow-sweep.png) — 3, 6, 9 L/min.
- [Narrowing severity](results/stenosis-severity.png) — 6 L/min.
- [Matched-area shape comparison](results/shape-comparison.png) — concentric/eccentric 50%, 6 L/min.
- [Case 02 / Case 03](results/multicase.png) — two reconstructed proximal domains at 6 L/min.

## Attribution and exclusions

AeroPath-derived geometry and visualization attribution: Hofstad, E., Bouget, D., Pedersen, A., Støverud, K.-H., Langø, T., & Leira, H. O. (2023). *AeroPath: An airway segmentation benchmark dataset with challenging pathology* [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.10069289. CC BY 4.0: https://creativecommons.org/licenses/by/4.0/. RespiraFlow produced or modified the derived visualizations; the dataset authors do not endorse this project.

No raw CT volumes or physical-project photographs are included. Screenshots contain app views and derived imagery only; source asset terms and attribution are recorded in `web/public/assets/ATTRIBUTION.txt`.
