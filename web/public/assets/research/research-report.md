# RespiraFlow · What CFD adds to airway imaging

**Research question.** How does patient-derived airway geometry influence airflow distribution and pressure losses, and what additional functional information can CFD provide beyond anatomical imaging?

## Method

CT records the airway anatomy visible at acquisition. Segmentation reconstructs an estimated three-dimensional lumen from that image. We cropped the public AeroPath Case 03 lumen to a tracheal inlet and two main bronchi, capped the openings, and recorded their RAS planes. The geometry gives the model its shape and area. OpenFOAM solves the steady incompressible flow equations on that domain. Pressure, velocity and branch flow then follow from the model, prescribed inlet flow and prescribed outlet pressures. This is one anatomical case, so it cannot isolate causal effects of anatomical variation across subjects.

## What this model calculated

At the refined 6 L/min condition the right outlet carried **48.84%**, and the left carried **51.16%**. The inlet-to-combined-outlet static pressure drop was **0.24384 Pa**, and the total-pressure loss was **0.12531 Pa**. The latter includes the local velocity contribution. The 3, 6 and 9 L/min runs showed increasing pressure differences on the same geometry and boundary settings. An inlet profile perturbation and a small imposed right-outlet pressure both changed branch balance. These are quantities an anatomical image alone does not provide.

## Strength and scope of evidence

**Numerical verification.** The straight-pipe result was checked against Hagen–Poiseuille. The three Case 03 meshes each pass native quality checks after documented conditioning. The steady runs passed residual and volume-flux checks. Refinement changed static drop by +7.80% and +1.75%. Total loss changed direction. A single fine-grid estimate should retain this uncertainty.

**External numerical benchmarking.** The project recovered and audited the independent Bates Case B reference and LES curves. OpenFOAM screening evidence remains provisional. Exact matched pressure-plane coordinates remained unavailable. This step concerns computational agreement across solvers and model choices.

**Physical validation.** Mylavarapu et al. tested a separate MRI-derived replica with matched physical and simulated expiration. Case 03 has no matched experimental flow or pressure data. It does not support a diagnosis or an individual outcome prediction. Rigid walls, segmentation, near-wall resolution and unmeasured boundary conditions are important limitations.

## Reproduce and inspect

Read the [technical appendix](technical-appendix.md), [uncertainty analysis](case03-uncertainty.md), [benchmark audit](benchmark-reproduction.md), [literature review](literature-review.md) and [reproducibility guide](reproducibility.md). The existing web exhibit shows sampled computed fields and inlet-seeded advection under a steady solution.
